"""
Transformaciones geométricas y cálculo de metas relativas en marco base_link.
"""

import math
from typing import Tuple
import numpy as np


def normalize_angle(angle_rad: float) -> float:
    """Envuelve cualquier ángulo en radianes al rango [-pi, pi]."""
    while angle_rad > math.pi:
        angle_rad -= 2.0 * math.pi
    while angle_rad < -math.pi:
        angle_rad += 2.0 * math.pi
    return angle_rad


def quaternion_to_yaw(x: float, y: float, z: float, w: float) -> float:
    """Extrae el ángulo Yaw (rotación en Z) a partir de componentes de cuaternión."""
    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    return math.atan2(siny_cosp, cosy_cosp)


def calculate_relative_goal(
    robot_x: float,
    robot_y: float,
    robot_yaw: float,
    goal_x: float,
    goal_y: float,
    max_goal_dist: float = 10.0,
) -> Tuple[float, float, float, float]:
    """
    Calcula el vector de posición de la meta respecto al marco local del robot (base_link).

    Args:
        robot_x: Posición X actual del robot en marco global (map / odom).
        robot_y: Posición Y actual del robot en marco global.
        robot_yaw: Orientación Yaw del robot en radianes.
        goal_x: Posición X de la meta en marco global.
        goal_y: Posición Y de la meta en marco global.
        max_goal_dist: Distancia máxima para la normalización.

    Returns:
        Tuple[float, float, float, float]:
            - distance_meters: Distancia euclídea absoluta (m).
            - bearing_rad: Ángulo relativo hacia la meta en base_link [-pi, pi] (rad).
            - distance_norm: Distancia normalizada en [0.0, 1.0].
            - bearing_norm: Ángulo normalizado en [-1.0, 1.0].
    """
    dx = goal_x - robot_x
    dy = goal_y - robot_y

    # Rotación inversa al marco del robot
    cos_yaw = math.cos(robot_yaw)
    sin_yaw = math.sin(robot_yaw)
    local_x = dx * cos_yaw + dy * sin_yaw
    local_y = -dx * sin_yaw + dy * cos_yaw

    distance_m = math.hypot(local_x, local_y)
    bearing_rad = normalize_angle(math.atan2(local_y, local_x))

    distance_norm = float(np.clip(distance_m / max_goal_dist, 0.0, 1.0))
    bearing_norm = float(np.clip(bearing_rad / math.pi, -1.0, 1.0))

    return distance_m, bearing_rad, distance_norm, bearing_norm


def build_observation_vector(
    lidar_features: np.ndarray,
    distance_norm: float,
    bearing_norm: float,
    linear_vel: float = 0.0,
    angular_vel: float = 0.0,
    max_linear_vel: float = 0.31,
    max_angular_vel: float = 1.0,
    include_current_vel: bool = True,
) -> np.ndarray:
    """
    Concatena las características sensoriales y de meta en un vector 1D de estado s_t.

    Estructura del vector de observación:
      [0..K-1]: Lecturas LiDAR normalizadas [0.0, 1.0]
      [K]: Distancia normalizada a meta [0.0, 1.0]
      [K+1]: Ángulo relativo normalizado a meta [-1.0, 1.0]
      [K+2]: Velocidad lineal actual normalizada [0.0, 1.0] (opcional)
      [K+3]: Velocidad angular actual normalizada [-1.0, 1.0] (opcional)
    """
    goal_features = np.array([distance_norm, bearing_norm], dtype=np.float32)

    if include_current_vel:
        v_norm = np.clip(linear_vel / max_linear_vel, 0.0, 1.0)
        w_norm = np.clip(angular_vel / max_angular_vel, -1.0, 1.0)
        vel_features = np.array([v_norm, w_norm], dtype=np.float32)
        return np.concatenate([lidar_features, goal_features, vel_features]).astype(np.float32)

    return np.concatenate([lidar_features, goal_features]).astype(np.float32)
