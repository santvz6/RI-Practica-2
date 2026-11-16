"""
Preprocesamiento y normalización de lecturas LiDAR 2D.
"""

from typing import List, Sequence, Union
import numpy as np

try:
    from .config import CollectorConfig
except (ImportError, ValueError):
    from config import CollectorConfig


class LidarProcessor:
    """Procesa y reduce las nubes de escaneo LiDAR 2D a un vector compacto normalizado."""

    def __init__(self, config: CollectorConfig = None):
        self.config = config or CollectorConfig()
        self.num_bins = self.config.num_lidar_bins
        self.min_range = self.config.lidar_min_range
        self.max_range = self.config.lidar_max_range
        self.collision_dist = self.config.collision_threshold

    def process(self, raw_ranges: Sequence[float]) -> np.ndarray:
        """
        Limpia, submuestrea y normaliza el vector de distancias LiDAR.

        Args:
            raw_ranges: Lista o array de distancias en metros de sensor_msgs/LaserScan.

        Returns:
            np.ndarray: Vector 1D de tamaño (num_lidar_bins,) normalizado en [0.0, 1.0].
        """
        arr = np.array(raw_ranges, dtype=np.float32)

        if len(arr) == 0:
            return np.ones(self.num_bins, dtype=np.float32)

        # 1. Tratar valores inválidos (nan e inf)
        # nan -> distancia mínima; inf o mayores que max_range -> max_range
        nan_mask = np.isnan(arr)
        inf_mask = np.isinf(arr) | (arr > self.max_range)
        arr[nan_mask] = self.min_range
        arr[inf_mask] = self.max_range

        # Clamping dentro del rango operativo válido
        arr = np.clip(arr, self.min_range, self.max_range)

        # 2. Submuestreo por sectores angulares (tomando el mínimo por sector por seguridad)
        if len(arr) == self.num_bins:
            binned = arr
        else:
            chunks = np.array_split(arr, self.num_bins)
            binned = np.array([np.min(c) if len(c) > 0 else self.max_range for c in chunks], dtype=np.float32)

        # 3. Normalización lineal a [0.0, 1.0]
        normalized = (binned - self.min_range) / (self.max_range - self.min_range)
        return np.clip(normalized, 0.0, 1.0).astype(np.float32)

    def is_collision(self, raw_ranges: Sequence[float]) -> bool:
        """Determina si alguna lectura cae por debajo del umbral de colisión."""
        arr = np.array(raw_ranges, dtype=np.float32)
        valid = arr[~np.isnan(arr) & (arr > 0.0)]
        if len(valid) == 0:
            return False
        return bool(np.any(valid < self.collision_dist))

    def get_min_distance(self, raw_ranges: Sequence[float]) -> float:
        """Devuelve la distancia mínima válida observada en el escaneo."""
        arr = np.array(raw_ranges, dtype=np.float32)
        valid = arr[~np.isnan(arr) & (arr > 0.0)]
        if len(valid) == 0:
            return float(self.max_range)
        return float(np.min(valid))
