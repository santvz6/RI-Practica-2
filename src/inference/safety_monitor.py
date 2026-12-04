"""
Módulo de supervisión de seguridad y evasión reactiva de emergencia.
"""

from typing import Optional, Tuple
import math
import numpy as np

_RAY_ANGLES_360 = np.linspace(-np.pi / 2.0, 3.0 * np.pi / 2.0, 360, endpoint=False)
_ANG_WRAPPED = ((_RAY_ANGLES_360 + np.pi) % (2.0 * np.pi)) - np.pi
_FRONT_CONE_MASK = np.abs(_ANG_WRAPPED) <= math.radians(72.0)
_LEFT_ARC_MASK = (_ANG_WRAPPED > 0.0) & (_ANG_WRAPPED <= math.radians(110.0))
_RIGHT_ARC_MASK = (_ANG_WRAPPED < 0.0) & (_ANG_WRAPPED >= -math.radians(110.0))


class SafetyMonitor:
    """
    Capa de seguridad reflexiva que supervisa las acciones predichas por la red neuronal
    para prevenir colisiones frontales sin bloquear al robot cuando la vía delantera ya está despejada.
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
        self._escape_sign: Optional[float] = None

    def reset(self):
        """Reinicia la histéresis de giro de emergencia al comenzar un episodio."""
        self._escape_sign = None

    def filter_action(
        self,
        predicted_action: np.ndarray,
        min_lidar_distance: float,
        distance_to_goal: float,
        raw_lidar: Optional[np.ndarray] = None,
    ) -> Tuple[np.ndarray, str]:
        """
        Aplica reglas de seguridad prioritarias sobre el comando (v, w).
        Si recibe `raw_lidar` (360 haces), evalúa el cono frontal con histéresis de escape
        para evitar bloqueos y oscilaciones (+/-) junto a esquinas o paredes cercanas.
        """
        v, w = float(predicted_action[0]), float(predicted_action[1])

        # 1. Condición de llegada a la meta
        if distance_to_goal <= self.goal_tolerance:
            self._escape_sign = None
            return np.array([0.0, 0.0], dtype=np.float32), "GOAL_REACHED"

        front_dist = min_lidar_distance
        cand_sign = 1.0 if (w >= 0.0) else -1.0

        if raw_lidar is not None and len(raw_lidar) == len(_RAY_ANGLES_360):
            arr = np.asarray(raw_lidar, dtype=np.float32)
            arr = np.where(np.isfinite(arr) & (arr > 0.0), arr, 3.5)
            front_dist = float(np.min(arr[_FRONT_CONE_MASK]))
            left_clear = float(np.mean(arr[_LEFT_ARC_MASK]))
            right_clear = float(np.mean(arr[_RIGHT_ARC_MASK]))
            cand_sign = 1.0 if left_clear >= right_clear else -1.0

        # 2. Frenado de emergencia solo si el peligro está en el cono frontal de avance
        if front_dist < self.emergency_distance:
            if self._escape_sign is None:
                self._escape_sign = cand_sign
            return np.array([0.0, float(0.90 * self._escape_sign)], dtype=np.float32), "EMERGENCY_STOP"

        if front_dist >= self.emergency_distance + 0.04:
            self._escape_sign = None

        # Si el muro cercano quedó atrás/lateral y el frente está libre, permitir alejamiento suave alejando el giro
        if min_lidar_distance < self.emergency_distance and raw_lidar is not None:
            safe_v = float(np.clip(max(v, 0.12), 0.10, 0.15))
            min_ang = float(_ANG_WRAPPED[int(np.argmin(arr))])
            if abs(min_ang) < math.radians(115.0):
                # Empujar giro alejándose del costado cercano para no rozar al salir
                away_sgn = -1.0 if min_ang > 0.0 else 1.0
                w = away_sgn * max(0.35, abs(w))
            return np.array([safe_v, w], dtype=np.float32), "SLOWDOWN"

        # 3. Limitador preventivo de velocidad máxima en pasillos estrechos (sin frenar giros lentos a cero)
        check_dist = min(front_dist, min_lidar_distance)
        if check_dist < self.slowdown_distance:
            scale = (check_dist - self.emergency_distance) / max(1e-4, self.slowdown_distance - self.emergency_distance)
            v_cap = max(0.09, 0.31 * float(np.clip(scale, 0.25, 1.0)))
            safe_v = min(v, v_cap)
            return np.array([safe_v, w], dtype=np.float32), "SLOWDOWN"

        return np.array([v, w], dtype=np.float32), "NORMAL"
