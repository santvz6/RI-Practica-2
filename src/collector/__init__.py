"""
Módulo de recolección automatizada de datos para Imitation Learning (Robótica Inteligente - P2).
"""

from .config import CollectorConfig
from .lidar_processor import LidarProcessor
from .transforms import calculate_relative_goal, normalize_angle, quaternion_to_yaw
from .dataset_writer import DatasetWriter

__all__ = [
    'CollectorConfig',
    'LidarProcessor',
    'calculate_relative_goal',
    'normalize_angle',
    'quaternion_to_yaw',
    'DatasetWriter',
]
