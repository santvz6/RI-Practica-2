"""
Configuración centralizada para la recolección de datos de Imitation Learning.
"""

from dataclasses import dataclass, field
from typing import Tuple


@dataclass
class CollectorConfig:
    """Parámetros de configuración del sistema de recolección de trayectorias."""

    # Tópicos ROS 2
    odom_topic: str = "/odom"
    cmd_vel_topic: str = "/cmd_vel"
    scan_topic: str = "/scan"

    # Parámetros del sensor LiDAR
    num_lidar_bins: int = 36          # Número de sectores equiespaciados (360° / 36 = 10° por haz)
    lidar_min_range: float = 0.05     # Distancia mínima detectable (m)
    lidar_max_range: float = 3.50     # Distancia máxima considerada para normalización (m)

    # Parámetros de la meta y navegación
    max_goal_dist: float = 10.0       # Distancia máxima de meta para normalización (m)
    goal_reached_threshold: float = 0.25  # Distancia euclídea para considerar meta alcanzada (m)
    collision_threshold: float = 0.18    # Distancia LiDAR mínima que indica colisión inminente (m)
    episode_timeout_sec: float = 45.0    # Tiempo máximo por episodio antes de considerar timeout (s)

    # Límites cinemáticos del robot (TurtleBot 4)
    max_linear_vel: float = 0.31      # Velocidad lineal máxima hacia adelante (m/s)
    min_linear_vel: float = 0.00      # Velocidad lineal mínima (no retrocede en navegación normal)
    max_angular_vel: float = 1.00     # Velocidad angular máxima en valor absoluto (rad/s)

    # Frecuencia de control y muestreo
    sample_rate_hz: float = 10.0      # Frecuencia de muestreo y almacenamiento de pares (s, a) (Hz)

    # Rutas de almacenamiento
    output_dir: str = "data/demonstrations"
    dataset_prefix: str = "expert_nav2"

    # Límites para el generador de metas aleatorias en el mapa
    x_bounds: Tuple[float, float] = (-3.5, 3.5)
    y_bounds: Tuple[float, float] = (-3.5, 3.5)
    min_travel_distance: float = 1.0   # Distancia euclídea mínima entre inicio y meta (m)
