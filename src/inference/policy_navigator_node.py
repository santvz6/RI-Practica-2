#!/usr/bin/env python3
"""
Nodo de navegación reactiva en tiempo real mediante política aprendida (Imitation Learning).
Sustituye al planificador local de Nav2 ejecutando inferencia neuronal a alta frecuencia.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence, Tuple

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import numpy as np
import torch

try:
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSHistoryPolicy, QoSProfile, QoSReliabilityPolicy
    from geometry_msgs.msg import PoseStamped, Twist
    try:
        from geometry_msgs.msg import TwistStamped
    except ImportError:
        TwistStamped = None
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    HAS_ROS2 = True
except (ImportError, ModuleNotFoundError):
    HAS_ROS2 = False
    Node = object
    LaserScan = object
    Odometry = object
    PoseStamped = object
    Twist = object
    TwistStamped = None

try:
    from src.collector.config import CollectorConfig
    from src.collector.lidar_processor import LidarProcessor
    from src.collector.spatial_memory import CognitiveSpatialNavigator
    from src.collector.transforms import (
        build_observation_vector,
        calculate_relative_goal,
        quaternion_to_yaw,
    )
    from src.inference.safety_monitor import SafetyMonitor
    from src.training.config import TrainingConfig
    from src.training.models import build_policy
except (ImportError, ValueError):
    from collector.config import CollectorConfig
    from collector.lidar_processor import LidarProcessor
    from collector.spatial_memory import CognitiveSpatialNavigator
    from collector.transforms import (
        build_observation_vector,
        calculate_relative_goal,
        quaternion_to_yaw,
    )
    from safety_monitor import SafetyMonitor
    from training.config import TrainingConfig
    from training.models import build_policy


def _coerce_bool(val, default: bool) -> bool:
    """Convierte valores booleanos o cadenas ('true'/'false') procedentes de launch ROS 2."""
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in ("true", "1", "yes", "on"):
        return True
    if s in ("false", "0", "no", "off"):
        return False
    return default


def parse_cli_args(argv: Optional[Sequence[str]] = None):
    """Analiza flags CLI del nodo preservando argumentos internos --ros-args."""
    parser = argparse.ArgumentParser(description="Nodo de navegación por imitación en tiempo real.")
    parser.add_argument("--model", type=str, default="checkpoints/best_policy_cnn.pth", help="Ruta al modelo .pth")
    parser.add_argument("--rate", type=float, default=15.0, help="Frecuencia de control en Hz (defecto: 15)")
    parser.add_argument("--tolerance", type=float, default=0.25, help="Tolerancia de llegada a meta (m)")
    parser.add_argument("--no-safety", action="store_true", help="Desactivar filtro de seguridad reflexivo")
    parser.add_argument("--cognitive-map", action="store_true", help="Activar navegador cognitivo online sin mapa previo")
    parser.add_argument("--goal", nargs=2, type=float, metavar=("X", "Y"), help="Meta inicial opcional X Y")
    return parser.parse_known_args(argv)


class PolicyNavigatorNode(Node):
    """
    Controlador reactivo basado en red neuronal que recibe lecturas sensoriales
    y guía al robot hacia el objetivo esquivando obstáculos sin usar Nav2.
    """

    def __init__(
        self,
        model_path: str = "checkpoints/best_policy_cnn.pth",
        rate_hz: float = 15.0,
        goal_tolerance: float = 0.25,
        enable_safety: bool = True,
        cognitive_map: bool = False,
    ):
        if not HAS_ROS2:
            raise RuntimeError("ROS 2 (rclpy y geometry_msgs) es requerido para ejecutar PolicyNavigatorNode.")

        super().__init__(
            "policy_navigator_node",
            automatically_declare_parameters_from_overrides=True,
            parameter_overrides=[
                rclpy.parameter.Parameter("use_sim_time", rclpy.Parameter.Type.BOOL, True)
            ],
        )

        # Respetar parámetros ROS 2 inyectados por policy_navigation.launch.py si fueron definidos
        model_path = str(self._read_ros_param("model_path", model_path))
        self.rate_hz = float(self._read_ros_param("rate_hz", rate_hz))
        self.goal_tolerance = float(self._read_ros_param("goal_tolerance", goal_tolerance))
        self.enable_safety = _coerce_bool(self._read_ros_param("enable_safety", enable_safety), enable_safety)
        cognitive_map = _coerce_bool(self._read_ros_param("cognitive_map", cognitive_map), cognitive_map)

        # 1. Cargar modelo neuronal entrenado
        self.model, self.model_type, self.train_cfg = self._load_model(model_path)
        self.lidar_processor = LidarProcessor(CollectorConfig(num_lidar_bins=36))
        self.safety_monitor = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=self.goal_tolerance)
        self.cognitive_nav = (
            CognitiveSpatialNavigator(self.model, CollectorConfig(num_lidar_bins=36), self.lidar_processor)
            if cognitive_map
            else None
        )

        # 2. Estado interno
        self._latest_scan: Optional[LaserScan] = None
        self._latest_odom: Optional[Odometry] = None
        self._active_goal: Optional[Tuple[float, float]] = None
        self._goal_active = False

        # 3. QoS para sensores
        sensor_qos = QoSProfile(
            reliability=QoSReliabilityPolicy.BEST_EFFORT,
            history=QoSHistoryPolicy.KEEP_LAST,
            depth=5,
        )

        # 4. Suscriptores y Publicadores
        self._scan_sub = self.create_subscription(LaserScan, "/scan", self._scan_cb, sensor_qos)
        self._odom_sub = self.create_subscription(Odometry, "/odom", self._odom_cb, 10)
        self._sim_odom_sub = self.create_subscription(Odometry, "/sim_ground_truth_pose", self._sim_odom_cb, sensor_qos)
        self._goal_sub = self.create_subscription(PoseStamped, "/goal_pose", self._goal_cb, 10)
        
        # Publicadores: soporta TwistStamped (/cmd_vel) y Twist (/cmd_vel_unstamped)
        if TwistStamped is not None:
            self._cmd_pub = self.create_publisher(TwistStamped, "/cmd_vel", 10)
        else:
            self._cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self._cmd_unstamped_pub = self.create_publisher(Twist, "/cmd_vel_unstamped", 10)

        # 5. Timer del bucle de control reactivo
        period = 1.0 / self.rate_hz
        self._control_timer = self.create_timer(period, self._control_loop)

        self.get_logger().info(
            f"PolicyNavigatorNode listo ({self.model_type.upper()}) a {self.rate_hz} Hz. "
            f"Esperando objetivo en tópico /goal_pose..."
        )

    def _read_ros_param(self, name: str, default):
        if self.has_parameter(name):
            return self.get_parameter(name).value
        self.declare_parameter(name, default)
        return default

    def _load_model(self, model_path: str):
        path = Path(model_path)
        if not path.exists():
            self.get_logger().error(f"Checkpoint no encontrado: {path.resolve()}")
            sys.exit(1)

        device = "cuda" if torch.cuda.is_available() else "cpu"
        checkpoint = torch.load(str(path), map_location=device, weights_only=False)

        train_cfg = checkpoint.get("config", TrainingConfig())
        model_type = checkpoint.get("model_type", "mlp")
        model = build_policy(model_type, train_cfg).to(device)

        model.load_state_dict(checkpoint["model_state_dict"])
        model.eval()
        self.get_logger().info(f"Modelo cargado exitosamente desde {path.name} (Dispositivo: {device}).")
        return model, model_type, train_cfg

    def _scan_cb(self, msg: LaserScan):
        self._latest_scan = msg

    def _odom_cb(self, msg: Odometry):
        self._latest_odom = msg

    def _sim_odom_cb(self, msg: Odometry):
        if self._latest_odom is None:
            self._latest_odom = msg

    def _goal_cb(self, msg: PoseStamped):
        gx = msg.pose.position.x
        gy = msg.pose.position.y
        self._active_goal = (gx, gy)
        self._goal_active = True
        if self.cognitive_nav is not None:
            self.cognitive_nav.reset()
        elif hasattr(self.model, "reset_memory"):
            self.model.reset_memory()
        self.get_logger().info(f"Nuevo objetivo recibido: ({gx:.2f}, {gy:.2f}) m. Iniciando navegación por imitación.")

    def set_goal(self, x: float, y: float):
        """Permite fijar meta programáticamente por código."""
        self._active_goal = (x, y)
        self._goal_active = True
        if self.cognitive_nav is not None:
            self.cognitive_nav.reset()
        elif hasattr(self.model, "reset_memory"):
            self.model.reset_memory()

    def _control_loop(self):
        # Si no hay meta activa o no se reciben sensores, detener el robot
        if not self._goal_active or self._active_goal is None:
            return

        if self._latest_scan is None or self._latest_odom is None:
            return

        # 1. Extraer pose y orientación del robot
        pos = self._latest_odom.pose.pose.position
        ori = self._latest_odom.pose.pose.orientation
        robot_yaw = quaternion_to_yaw(ori.x, ori.y, ori.z, ori.w)
        curr_v = self._latest_odom.twist.twist.linear.x
        curr_w = self._latest_odom.twist.twist.angular.z

        # 2. Calcular meta relativa
        gx, gy = self._active_goal
        dist_m, bearing_rad, d_norm, b_norm = calculate_relative_goal(
            robot_x=pos.x,
            robot_y=pos.y,
            robot_yaw=robot_yaw,
            goal_x=gx,
            goal_y=gy,
            max_goal_dist=10.0,
        )

        # 3. Procesar escaneo LiDAR
        raw_ranges = list(self._latest_scan.ranges)
        lidar_feat = self.lidar_processor.process(raw_ranges)
        min_dist = self.lidar_processor.get_min_distance(raw_ranges)

        # 4. Construir observación y predecir con la red neuronal
        obs_vec = build_observation_vector(
            lidar_features=lidar_feat,
            distance_norm=d_norm,
            bearing_norm=b_norm,
            linear_vel=curr_v,
            angular_vel=curr_w,
            max_linear_vel=self.train_cfg.max_linear_vel,
            max_angular_vel=self.train_cfg.max_angular_vel,
        )

        if self.cognitive_nav is not None:
            raw_action = np.array(
                self.cognitive_nav(np.asarray(raw_ranges, dtype=np.float32), pos.x, pos.y, robot_yaw, gx, gy, curr_v, curr_w),
                dtype=np.float32,
            )
        elif hasattr(self.model, "predict_spatial"):
            raw_action = self.model.predict_spatial(
                obs_vec,
                np.asarray(raw_ranges, dtype=np.float32),
                pos.x,
                pos.y,
                robot_yaw,
                gx,
                gy,
            )
        else:
            raw_action = self.model.predict(obs_vec)

        # 5. Aplicar monitor de seguridad reflexivo direccional
        if self.enable_safety:
            final_action, safety_status = self.safety_monitor.filter_action(
                predicted_action=raw_action,
                min_lidar_distance=min_dist,
                distance_to_goal=dist_m,
                raw_lidar=np.asarray(raw_ranges, dtype=np.float32) if len(raw_ranges) == 360 else None,
            )
        else:
            final_action = raw_action
            safety_status = "NORMAL"

        # 6. Comprobar si se ha alcanzado la meta
        if safety_status == "GOAL_REACHED" or dist_m <= self.goal_tolerance:
            self._stop_robot()
            self._goal_active = False
            self.get_logger().info(
                f"¡META ALCANZADA! Posición actual: ({pos.x:.2f}, {pos.y:.2f}) m. "
                f"Distancia restante: {dist_m:.3f} m."
            )
            return

        # 7. Publicar comando de velocidad (TwistStamped y Twist)
        v_cmd = float(final_action[0])
        w_cmd = float(final_action[1])
        if TwistStamped is not None:
            ts_cmd = TwistStamped()
            ts_cmd.header.stamp = self.get_clock().now().to_msg()
            ts_cmd.header.frame_id = "base_link"
            ts_cmd.twist.linear.x = v_cmd
            ts_cmd.twist.angular.z = w_cmd
            self._cmd_pub.publish(ts_cmd)
        else:
            cmd = Twist()
            cmd.linear.x = v_cmd
            cmd.angular.z = w_cmd
            self._cmd_pub.publish(cmd)

        unstamped_cmd = Twist()
        unstamped_cmd.linear.x = v_cmd
        unstamped_cmd.angular.z = w_cmd
        self._cmd_unstamped_pub.publish(unstamped_cmd)

        # Log informativo periódico
        sys.stdout.write(
            f"\r[IL Nav] Distancia: {dist_m:5.2f}m | Meta: ({gx:.1f}, {gy:.1f}) | "
            f"Cmd: v={v_cmd:4.2f} m/s, w={w_cmd:5.2f} rad/s | "
            f"Min LiDAR: {min_dist:4.2f}m | Estado: {safety_status}   "
        )
        sys.stdout.flush()

    def _stop_robot(self):
        if TwistStamped is not None:
            ts_cmd = TwistStamped()
            ts_cmd.header.stamp = self.get_clock().now().to_msg()
            ts_cmd.header.frame_id = "base_link"
            self._cmd_pub.publish(ts_cmd)
        else:
            stop_cmd = Twist()
            self._cmd_pub.publish(stop_cmd)
        stop_unstamped = Twist()
        self._cmd_unstamped_pub.publish(stop_unstamped)


def main():
    args, remaining = parse_cli_args()

    rclpy.init(args=remaining)
    node = PolicyNavigatorNode(
        model_path=args.model,
        rate_hz=args.rate,
        goal_tolerance=args.tolerance,
        enable_safety=not args.no_safety,
        cognitive_map=args.cognitive_map,
    )

    if args.goal:
        node.set_goal(args.goal[0], args.goal[1])

    try:
        from rclpy.executors import ExternalShutdownException
        shutdown_exceptions = (KeyboardInterrupt, ExternalShutdownException)
    except ImportError:
        shutdown_exceptions = (KeyboardInterrupt,)

    try:
        rclpy.spin(node)
    except shutdown_exceptions:
        pass
    finally:
        try:
            if rclpy.ok():
                node._stop_robot()
        except Exception:
            pass
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
