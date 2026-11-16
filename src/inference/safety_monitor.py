"""
Módulo de supervisión de seguridad y evasión reactiva de emergencia.
"""

from typing import Tuple
import numpy as np


class SafetyMonitor:
    """
    Capa de seguridad reflexiva que supervisa las acciones predichas por la red neuronal
    para prevenir colisiones físicas ante situaciones fuera de distribución (OOD).
    """

    def __init__(
        self,
        emergency_distance: float = 0.16,
        slowdown_distance: float = 0.30,
        goal_tolerance: float = 0.25,
    ):
        self.emergency_distance = emergency_distance
        self.slowdown_distance = slowdown_distance
        self.goal_tolerance = goal_tolerance

    def filter_action(
        self,
        predicted_action: np.ndarray,
        min_lidar_distance: float,
        distance_to_goal: float,
    ) -> Tuple[np.ndarray, str]:
        """
        Aplica reglas de seguridad prioritarias sobre el comando (v, w).

        Args:
            predicted_action: Vector [v, w] predicho por la red.
            min_lidar_distance: Distancia mínima actual en metros.
            distance_to_goal: Distancia euclídea a la meta en metros.

        Returns:
            Tuple[np.ndarray, str]:
                - Acción filtrada [v, w].
                - Estado descriptivo ("NORMAL", "GOAL_REACHED", "SLOWDOWN", "EMERGENCY_STOP").
        """
        v, w = float(predicted_action[0]), float(predicted_action[1])

        # 1. Condición de llegada a la meta
        if distance_to_goal <= self.goal_tolerance:
            return np.array([0.0, 0.0], dtype=np.float32), "GOAL_REACHED"

        # 2. Frenado de emergencia por proximidad crítica a obstáculo
        if min_lidar_distance < self.emergency_distance:
            # Forzar detención lineal y mantener/reforzar giro de escape
            safe_w = np.sign(w) * 0.8 if abs(w) > 0.1 else 0.8
            return np.array([0.0, safe_w], dtype=np.float32), "EMERGENCY_STOP"

        # 3. Reducción preventiva de velocidad en pasillos estrechos
        if min_lidar_distance < self.slowdown_distance:
            scale = (min_lidar_distance - self.emergency_distance) / (self.slowdown_distance - self.emergency_distance)
            safe_v = v * float(np.clip(scale, 0.2, 1.0))
            return np.array([safe_v, w], dtype=np.float32), "SLOWDOWN"

        return np.array([v, w], dtype=np.float32), "NORMAL"
