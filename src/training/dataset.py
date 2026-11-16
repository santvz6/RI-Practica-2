"""
Gestión de datasets de demostración y partición estratificada por episodios.
"""

from typing import List, Sequence, Tuple, Union
from pathlib import Path
import numpy as np
import torch
from torch.utils.data import Dataset


class DemonstrationDataset(Dataset):
    """Dataset PyTorch para pares supervisados (observación, acción)."""

    def __init__(
        self,
        observations: np.ndarray,
        actions: np.ndarray,
        episode_ids: np.ndarray,
        noise_std: float = 0.0,
        num_lidar_bins: int = 36,
    ):
        self.observations = torch.from_numpy(observations).float()
        self.actions = torch.from_numpy(actions).float()
        self.episode_ids = torch.from_numpy(episode_ids).long()
        self.noise_std = noise_std
        self.num_lidar_bins = num_lidar_bins

    def __len__(self) -> int:
        return len(self.observations)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        obs = self.observations[idx].clone()
        act = self.actions[idx]

        # Inyección de ruido en el haz LiDAR para robustez y mitigación de covariate shift
        if self.noise_std > 0.0:
            noise = torch.randn(self.num_lidar_bins) * self.noise_std
            obs[: self.num_lidar_bins] = torch.clamp(obs[: self.num_lidar_bins] + noise, 0.0, 1.0)

        return obs, act


def load_and_split_datasets(
    file_paths: Union[str, Sequence[str]],
    val_ratio: float = 0.15,
    test_ratio: float = 0.10,
    seed: int = 42,
    noise_std: float = 0.01,
) -> Tuple[DemonstrationDataset, DemonstrationDataset, DemonstrationDataset]:
    """
    Carga uno o múltiples archivos .npz y divide los datos por EPISODIOS COMPLETOS
    para evitar fuga de datos (data leakage) entre pasos temporales contiguos.
    """
    if isinstance(file_paths, (str, Path)):
        file_paths = [file_paths]

    all_obs: List[np.ndarray] = []
    all_acts: List[np.ndarray] = []
    all_eps: List[np.ndarray] = []

    episode_offset = 0
    for p in file_paths:
        data = np.load(str(p), allow_pickle=True)
        obs = data["observations"]
        acts = data["actions"]
        eps = data["episode_ids"] + episode_offset

        all_obs.append(obs)
        all_acts.append(acts)
        all_eps.append(eps)
        episode_offset = int(np.max(eps)) + 1 if len(eps) > 0 else episode_offset

    if len(all_obs) == 0:
        raise ValueError("No se encontraron observaciones en los archivos proporcionados.")

    concat_obs = np.concatenate(all_obs, axis=0)
    concat_acts = np.concatenate(all_acts, axis=0)
    concat_eps = np.concatenate(all_eps, axis=0)

    # Identificar episodios únicos y barajar
    unique_eps = np.unique(concat_eps)
    rng = np.random.RandomState(seed)
    rng.shuffle(unique_eps)

    n_total_eps = len(unique_eps)
    n_test = max(1, int(n_total_eps * test_ratio)) if n_total_eps > 2 else 0
    n_val = max(1, int(n_total_eps * val_ratio)) if n_total_eps > 2 else 0
    n_train = n_total_eps - n_val - n_test

    if n_train <= 0:
        # En caso de datasets muy reducidos
        test_eps = []
        val_eps = []
        train_eps = unique_eps
    else:
        test_eps = unique_eps[:n_test]
        val_eps = unique_eps[n_test : n_test + n_val]
        train_eps = unique_eps[n_test + n_val :]

    train_mask = np.isin(concat_eps, train_eps)
    val_mask = np.isin(concat_eps, val_eps)
    test_mask = np.isin(concat_eps, test_eps)

    train_ds = DemonstrationDataset(
        concat_obs[train_mask],
        concat_acts[train_mask],
        concat_eps[train_mask],
        noise_std=noise_std,
    )
    val_ds = DemonstrationDataset(
        concat_obs[val_mask] if np.any(val_mask) else concat_obs[train_mask],
        concat_acts[val_mask] if np.any(val_mask) else concat_acts[train_mask],
        concat_eps[val_mask] if np.any(val_mask) else concat_eps[train_mask],
        noise_std=0.0,
    )
    test_ds = DemonstrationDataset(
        concat_obs[test_mask] if np.any(test_mask) else concat_obs[train_mask],
        concat_acts[test_mask] if np.any(test_mask) else concat_acts[train_mask],
        concat_eps[test_mask] if np.any(test_mask) else concat_eps[train_mask],
        noise_std=0.0,
    )

    return train_ds, val_ds, test_ds
