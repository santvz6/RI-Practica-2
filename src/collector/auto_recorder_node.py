#!/usr/bin/env python3
"""
Nodo ROS 2 para la recolección automatizada de demostraciones de navegación con Nav2.
Robótica Inteligente - Práctica 2 (Opción 2: Imitation Learning).
"""

import argparse
import math
import random
import sys
import time
from pathlib import Path
from typing import Optional, Tuple

# Asegurar resolucion de imports tanto como script independiente como paquete
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import QoSHistoryPolicy, QoSProfile, QoSReliabilityPolicy

from action_msgs.msg import GoalStatus
from geometry_msgs.msg import Point, PoseStamped, Quaternion, Twist
try:
    from geometry_msgs.msg import TwistStamped
except ImportError:
    TwistStamped = None
from nav_msgs.msg import Odometry
from nav2_msgs.action import NavigateToPose
from sensor_msgs.msg import LaserScan

try:
    from .config import CollectorConfig
    from .dataset_writer import DatasetWriter
    from .lidar_processor import LidarProcessor
    from .transforms import (
        build_observation_vector,
        calculate_relative_goal,
        quaternion_to_yaw,
    )
except (ImportError, ValueError):
    from config import CollectorConfig
    from dataset_writer import DatasetWriter
    from lidar_processor import LidarProcessor
    from transforms import (
        build_observation_vector,
        calculate_relative_goal,
        quaternion_to_yaw,
    )


def euler_to_quaternion(yaw: float) -> Quaternion:
    """Convierte ángulo de rotación Yaw (rad) a cuaternión ROS 2."""
    q = Quaternion()
    q.w = math.cos(yaw * 0.5)
    q.x = 0.0
    q.y = 0.0
    q.z = math.sin(yaw * 0.5)
    return q


class AutoRecorderNode(Node):
    """
    Coordina la generación de metas aleatorias en simulación y la captura sincronizada
    de pares (observacion, cmd_vel) ejecutados por el planificador experto Nav2.
    """

    def __init__(self, config: Optional[CollectorConfig] = None, target_episodes: int = 20):
        super().__init__(
            "auto_data_recorder_node",
            parameter_overrides=[
                rclpy.parameter.Parameter("use_sim_time", rclpy.Parameter.Type.BOOL, True)
            ],
        )

        self.config = config or CollectorConfig()
        self.target_episodes = target_episodes

        # Componentes de procesamiento
        self.lidar_processor = LidarProcessor(self.config)
        self.dataset_writer = DatasetWriter(self.config)

        # Estado sensorial en tiempo real
        self._latest_scan: Optional[LaserScan] = None
        self._latest_odom: Optional[Odometry] = None
        self._latest_cmd_vel: Optional[Twist] = None

        # Accion previa ejecutada (t-1) para evitar fuga temporal con cmd_vel(t)
        self._prev_executed_v: float = 0.0
        self._prev_executed_w: float = 0.0

        # Variables del episodio en curso
        self._current_goal: Optional[Tuple[float, float]] = None
        self._episode_active = False
        self._episode_start_time = 0.0
        self._current_goal_handle = None

        # Perfil QoS para sensores
        sensor_qos = QoSProfile(
            reliability=QoSReliabilityPolicy.BEST_EFFORT,
            history=QoSHistoryPolicy.KEEP_LAST,
            depth=5,
        )

        # Suscripciones
        self._scan_sub = self.create_subscription(
            LaserScan, self.config.scan_topic, self._scan_callback, sensor_qos
        )
        self._odom_sub = self.create_subscription(
            Odometry, self.config.odom_topic, self._odom_callback, 10
        )
        # Respaldo: si /odom no publica, suscripción a ground truth en simulación
        self._sim_odom_sub = self.create_subscription(
            Odometry, "/sim_ground_truth_pose", self._sim_odom_callback, sensor_qos
        )

        # Suscripción a cmd_vel (soporta TwistStamped de TB4 Gazebo y Twist estándar)
        if TwistStamped is not None:
            self._cmd_sub = self.create_subscription(
                TwistStamped, self.config.cmd_vel_topic, self._cmd_callback, 10
            )
        else:
            self._cmd_sub = self.create_subscription(
                Twist, self.config.cmd_vel_topic, self._cmd_callback, 10
            )

        # Cliente de acción de Nav2
        self._nav2_client = ActionClient(self, NavigateToPose, "navigate_to_pose")

        # Timer para muestreo periódico a la frecuencia establecida (ej. 10 Hz)
        sample_period = 1.0 / self.config.sample_rate_hz
        self._sample_timer = self.create_timer(sample_period, self._sample_step)

        # Timer para el bucle de supervisión de episodios
        self._manager_timer = self.create_timer(0.5, self._manage_episodes)

        self.get_logger().info(
            f"AutoRecorderNode inicializado. Objetivo: {self.target_episodes} episodios exitosos."
        )

    # -------------------------------------------------------------------------
    # Callbacks de Suscripción Sensorial
    # -------------------------------------------------------------------------
    def _scan_callback(self, msg: LaserScan):
        self._latest_scan = msg

    def _odom_callback(self, msg: Odometry):
        self._latest_odom = msg

    def _sim_odom_callback(self, msg: Odometry):
        if self._latest_odom is None:
            self._latest_odom = msg

    def _cmd_callback(self, msg):
        if hasattr(msg, "twist"):
            self._latest_cmd_vel = msg.twist
        else:
            self._latest_cmd_vel = msg

    # -------------------------------------------------------------------------
    # Muestreo Periódico de Pares (Estado, Acción)
    # -------------------------------------------------------------------------
    def _sample_step(self):
        if not self._episode_active or self._current_goal is None:
            return

        if self._latest_scan is None or self._latest_odom is None:
            return

        # 1. Comprobar seguridad / colisión crítica
        raw_ranges = list(self._latest_scan.ranges)
        if self.lidar_processor.is_collision(raw_ranges):
            self.get_logger().warn("¡Colisión detectada por LiDAR! Abortando episodio actual.")
            self._abort_current_episode(reason="COLLISION")
            return

        # 2. Extraer pose actual del robot desde Odometría
        pos = self._latest_odom.pose.pose.position
        ori = self._latest_odom.pose.pose.orientation
        robot_yaw = quaternion_to_yaw(ori.x, ori.y, ori.z, ori.w)

        # 3. Calcular meta relativa
        goal_x, goal_y = self._current_goal
        d_m, b_rad, d_norm, b_norm = calculate_relative_goal(
            robot_x=pos.x,
            robot_y=pos.y,
            robot_yaw=robot_yaw,
            goal_x=goal_x,
            goal_y=goal_y,
            max_goal_dist=self.config.max_goal_dist,
        )

        # 4. Procesar LiDAR
        lidar_feat = self.lidar_processor.process(raw_ranges)

        # 5. Obtener acción objetivo ejecutada por el experto Nav2 en instante t
        target_v = self._latest_cmd_vel.linear.x if self._latest_cmd_vel else 0.0
        target_w = self._latest_cmd_vel.angular.z if self._latest_cmd_vel else 0.0

        # 6. Construir vector de observación s_t usando velocidad previa (t-1), nunca el target actual
        obs_vec = build_observation_vector(
            lidar_features=lidar_feat,
            distance_norm=d_norm,
            bearing_norm=b_norm,
            linear_vel=self._prev_executed_v,
            angular_vel=self._prev_executed_w,
            max_linear_vel=self.config.max_linear_vel,
            max_angular_vel=self.config.max_angular_vel,
        )

        action_vec = [target_v, target_w]
        current_time = self.get_clock().now().nanoseconds * 1e-9

        self._prev_executed_v = float(target_v)
        self._prev_executed_w = float(target_w)

        # 7. Registrar en el buffer
        self.dataset_writer.add_step(obs_vec, action_vec, current_time)

    # -------------------------------------------------------------------------
    # Gestión y Envío de Metas Aleatorias a Nav2
    # -------------------------------------------------------------------------
    def _manage_episodes(self):
        # Si ya hemos alcanzado el número objetivo de episodios
        if self.dataset_writer.successful_episodes >= self.target_episodes:
            if not self._episode_active:
                self._finish_collection()
            return

        # Si no hay episodio activo, iniciar el siguiente
        if not self._episode_active and self._latest_odom is not None:
            self._start_next_episode()

        # Comprobar timeout de episodio
        elif self._episode_active:
            elapsed = time.time() - self._episode_start_time
            if elapsed > self.config.episode_timeout_sec:
                self.get_logger().warn(f"Episodio excedió tiempo límite ({elapsed:.1f}s). Abortando.")
                self._abort_current_episode(reason="TIMEOUT")

    def _start_next_episode(self):
        pos = self._latest_odom.pose.pose.position
        curr_x, curr_y = pos.x, pos.y

        # Muestrear una meta aleatoria a una distancia mínima del robot
        for _ in range(50):
            gx = random.uniform(*self.config.x_bounds)
            gy = random.uniform(*self.config.y_bounds)
            if math.hypot(gx - curr_x, gy - curr_y) >= self.config.min_travel_distance:
                break

        self._current_goal = (gx, gy)
        self._prev_executed_v = 0.0
        self._prev_executed_w = 0.0
        self.dataset_writer.start_episode()
        self._episode_active = True
        self._episode_start_time = time.time()

        self.get_logger().info(
            f"--> [Episodio {self.dataset_writer.episode_counter}] "
            f"Nueva meta: ({gx:.2f}, {gy:.2f}) | Progreso exitoso: "
            f"{self.dataset_writer.successful_episodes}/{self.target_episodes}"
        )

        self._send_nav2_goal(gx, gy)

    def _send_nav2_goal(self, gx: float, gy: float):
        if not self._nav2_client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error("Servidor Nav2 navigate_to_pose no disponible.")
            self._episode_active = False
            return

        goal_msg = NavigateToPose.Goal()
        goal_msg.pose.header.frame_id = "map"
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()
        goal_msg.pose.pose.position = Point(x=gx, y=gy, z=0.0)
        goal_msg.pose.pose.orientation = euler_to_quaternion(0.0)

        future = self._nav2_client.send_goal_async(goal_msg)
        future.add_done_callback(self._goal_response_callback)

    def _goal_response_callback(self, future):
        self._current_goal_handle = future.result()
        if not self._current_goal_handle.accepted:
            self.get_logger().warn("Nav2 rechazó el objetivo. Descartando episodio.")
            self._abort_current_episode(reason="REJECTED")
            return

        result_future = self._current_goal_handle.get_result_async()
        result_future.add_done_callback(self._goal_result_callback)

    def _goal_result_callback(self, future):
        status = future.result().status
        if status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info("¡Meta alcanzada con éxito por Nav2! Consolidando episodio.")
            self.dataset_writer.end_episode(success=True, reason="GOAL_REACHED")
        else:
            self.get_logger().warn(f"Navegación no completada (código {status}). Episodio descartado.")
            self.dataset_writer.end_episode(success=False, reason=f"STATUS_{status}")

        self._episode_active = False
        self._current_goal = None
        self._prev_executed_v = 0.0
        self._prev_executed_w = 0.0

    def _abort_current_episode(self, reason: str):
        if self._current_goal_handle and self._current_goal_handle.status == GoalStatus.STATUS_EXECUTING:
            self._current_goal_handle.cancel_goal_async()

        self.dataset_writer.end_episode(success=False, reason=reason)
        self._episode_active = False
        self._current_goal = None
        self._prev_executed_v = 0.0
        self._prev_executed_w = 0.0

    def _finish_collection(self):
        self.get_logger().info("==================================================")
        self.get_logger().info("Recolección finalizada con éxito.")
        try:
            saved_path = self.dataset_writer.save()
            self.get_logger().info(f"Dataset guardado en: {saved_path}")
            self.get_logger().info(f"Total muestras: {self.dataset_writer.total_samples}")
            self.get_logger().info(f"Episodios exitosos: {self.dataset_writer.successful_episodes}")
        except Exception as e:
            self.get_logger().error(f"Error al guardar dataset: {e}")

        # Parar timers y salir limpiamente
        self._sample_timer.cancel()
        self._manager_timer.cancel()
        raise SystemExit(0)


def main(args=None):
    parser = argparse.ArgumentParser(description="Recolector de demostraciones Nav2 para Imitation Learning.")
    parser.add_argument("--episodes", type=int, default=20, help="Número de episodios exitosos a recolectar")
    parser.add_argument("--rate", type=float, default=10.0, help="Frecuencia de muestreo en Hz (defecto: 10)")
    parser.add_argument("--odom-topic", type=str, default="/odom", help="Tópico de odometría (/odom o /sim_ground_truth_pose)")
    parser.add_argument("--cmd-vel-topic", type=str, default="/cmd_vel", help="Tópico de velocidad (/cmd_vel o /cmd_vel_nav)")
    parsed_args, remaining_args = parser.parse_known_args()

    rclpy.init(args=remaining_args)

    cfg = CollectorConfig(
        sample_rate_hz=parsed_args.rate,
        odom_topic=parsed_args.odom_topic,
        cmd_vel_topic=parsed_args.cmd_vel_topic,
    )
    node = AutoRecorderNode(config=cfg, target_episodes=parsed_args.episodes)

    try:
        from rclpy.executors import ExternalShutdownException
        shutdown_exceptions = (KeyboardInterrupt, ExternalShutdownException)
    except ImportError:
        shutdown_exceptions = (KeyboardInterrupt,)

    try:
        rclpy.spin(node)
    except shutdown_exceptions:
        node.get_logger().info("Interrupción por usuario. Guardando muestras acumuladas...")
        if node.dataset_writer.total_samples > 0:
            node.dataset_writer.save()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
