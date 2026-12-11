"""
Almacenamiento y estructuración de demostraciones del experto en formato comprimido (.npz).
"""

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np

try:
    from .config import CollectorConfig
except (ImportError, ValueError):
    from config import CollectorConfig


class DatasetWriter:
    """Gestiona el almacenamiento de trayectorias exitosas en disco para entrenamiento."""

    def __init__(self, config: CollectorConfig = None):
        self.config = config or CollectorConfig()
        self.output_dir = Path(self.config.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Buffers temporales del episodio actual
        self._current_obs: List[np.ndarray] = []
        self._current_acts: List[np.ndarray] = []
        self._current_timestamps: List[float] = []

        # Buffer consolidado de todos los episodios aceptados
        self.all_observations: List[np.ndarray] = []
        self.all_actions: List[np.ndarray] = []
        self.all_episode_ids: List[int] = []

        self.episode_counter = 0
        self.successful_episodes = 0
        self.failed_episodes = 0

    def start_episode(self, episode_id: Optional[int] = None) -> int:
        """Inicializa los buffers para un nuevo episodio de navegación."""
        self._current_obs.clear()
        self._current_acts.clear()
        self._current_timestamps.clear()

        if episode_id is not None:
            self.episode_counter = episode_id
        else:
            self.episode_counter += 1

        return self.episode_counter

    def add_step(self, observation: np.ndarray, action: np.ndarray, timestamp: float = 0.0) -> None:
        """Añade un par (s_t, a_t) al episodio en curso."""
        self._current_obs.append(np.array(observation, dtype=np.float32))
        self._current_acts.append(np.array(action, dtype=np.float32))
        self._current_timestamps.append(float(timestamp))

    def end_episode(self, success: bool, reason: str = "GOAL_REACHED") -> bool:
        """
        Cierra el episodio actual. Si ha sido exitoso, consolida las muestras.

        Args:
            success: True si el robot alcanzó la meta sin colisión.
            reason: Causa de finalización ("GOAL_REACHED", "COLLISION", "TIMEOUT", "ABORTED").

        Returns:
            bool: True si las muestras fueron añadidas al dataset global.
        """
        num_steps = len(self._current_obs)

        if not success:
            self.failed_episodes += 1
            self._current_obs.clear()
            self._current_acts.clear()
            self._current_timestamps.clear()
            return False

        if num_steps == 0:
            return False

        # Añadir muestras exitosas al dataset global
        self.successful_episodes += 1
        for obs, act in zip(self._current_obs, self._current_acts):
            self.all_observations.append(obs)
            self.all_actions.append(act)
            self.all_episode_ids.append(self.episode_counter)

        self._current_obs.clear()
        self._current_acts.clear()
        self._current_timestamps.clear()
        return True

    def save(self, filename: Optional[str] = None) -> str:
        """
        Serializa el dataset consolidado a un archivo comprimido .npz junto con metadatos.

        Returns:
            str: Ruta absoluta del archivo generado.
        """
        if len(self.all_observations) == 0:
            raise ValueError("No hay muestras exitosas en el buffer para guardar.")

        if filename is None:
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.config.dataset_prefix}_{timestamp_str}.npz"

        filepath = self.output_dir / filename

        obs_arr = np.array(self.all_observations, dtype=np.float32)
        acts_arr = np.array(self.all_actions, dtype=np.float32)
        eps_arr = np.array(self.all_episode_ids, dtype=np.int32)

        metadata = {
            "created_at": datetime.now().isoformat(),
            "total_samples": int(len(obs_arr)),
            "num_successful_episodes": int(self.successful_episodes),
            "num_failed_episodes": int(self.failed_episodes),
            "obs_dim": int(obs_arr.shape[1]),
            "action_dim": int(acts_arr.shape[1]),
            "config": asdict(self.config),
        }

        np.savez_compressed(
            filepath,
            observations=obs_arr,
            actions=acts_arr,
            episode_ids=eps_arr,
            metadata=json.dumps(metadata),
        )

        return str(filepath.resolve())

    @staticmethod
    def load(filepath: str) -> Dict[str, Any]:
        """Carga y valida un dataset existente en formato .npz (metadatos JSON o dict)."""
        with np.load(filepath, allow_pickle=True) as data:
            raw_meta = data["metadata"] if "metadata" in data else None
            if raw_meta is None:
                metadata: Dict[str, Any] = {}
            elif getattr(raw_meta, "dtype", None) == object and raw_meta.ndim == 0 and isinstance(raw_meta.item(), dict):
                metadata = dict(raw_meta.item())
            else:
                val = raw_meta.item() if getattr(raw_meta, "ndim", 0) == 0 else raw_meta
                metadata = val if isinstance(val, dict) else json.loads(str(val))
            return {
                "observations": np.array(data["observations"], copy=True),
                "actions": np.array(data["actions"], copy=True),
                "episode_ids": np.array(data["episode_ids"], copy=True),
                "metadata": metadata,
            }

    @property
    def total_samples(self) -> int:
        return len(self.all_observations)
