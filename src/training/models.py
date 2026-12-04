"""
Arquitecturas de redes neuronales para control reactivo por imitación.
"""

from typing import Union
import numpy as np
import torch
import torch.nn as nn

try:
    from .config import TrainingConfig
except (ImportError, ValueError):
    from config import TrainingConfig


class PolicyMLP(nn.Module):
    """
    Perceptrón multicapa profundo para mapear observaciones sensoriales
    s_t en comandos acotados de velocidad (v, w).
    """

    def __init__(self, config: TrainingConfig = None):
        super().__init__()
        self.config = config or TrainingConfig()

        input_dim = self.config.input_dim
        self.max_v = self.config.max_linear_vel
        self.max_w = self.config.max_angular_vel

        # Extractor de características denso
        self.backbone = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.LayerNorm(128),
            nn.ReLU(),
            nn.Dropout(p=0.05),
            nn.Linear(128, 128),
            nn.LayerNorm(128),
            nn.ReLU(),
            nn.Dropout(p=0.05),
            nn.Linear(128, 64),
            nn.ReLU(),
        )

        # Cabezas de predicción independientes y acotadas
        self.head_v = nn.Linear(64, 1)  # Velocidad lineal
        self.head_w = nn.Linear(64, 1)  # Velocidad angular

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        Entrada: (B, input_dim)
        Salida: (B, 2) con [v, w] acotados cinemáticamente.
        """
        feat = self.backbone(x)

        # v in [0, max_v] (Sigmoid)
        v = torch.sigmoid(self.head_v(feat)) * self.max_v

        # w in [-max_w, max_w] (Tanh)
        w = torch.tanh(self.head_w(feat)) * self.max_w

        return torch.cat([v, w], dim=-1)

    @torch.no_grad()
    def predict(self, observation: Union[np.ndarray, list]) -> np.ndarray:
        """Inferencia rápida sobre una observación NumPy para nodos ROS 2."""
        self.eval()
        arr = np.asarray(observation, dtype=np.float32)
        if arr.ndim == 1:
            arr = np.expand_dims(arr, axis=0)

        device = next(self.parameters()).device
        x_tensor = torch.from_numpy(arr).to(device)
        out_tensor = self.forward(x_tensor)
        return out_tensor.cpu().numpy().squeeze(axis=0)


class Policy1DCNN(nn.Module):
    """
    Red convolucional 1D para capturar correlaciones angulares en el LiDAR
    antes de fusionarlas con el vector de navegación a meta.
    """

    def __init__(self, config: TrainingConfig = None, num_lidar_bins: int = 36):
        super().__init__()
        self.config = config or TrainingConfig()
        self.num_lidar_bins = num_lidar_bins
        self.extra_features = self.config.input_dim - num_lidar_bins
        self.max_v = self.config.max_linear_vel
        self.max_w = self.config.max_angular_vel

        # Extractor convolucional 1D circular (preserva continuidad -90°/+270° y 9 sectores de 40°)
        self.lidar_net = nn.Sequential(
            nn.Conv1d(in_channels=1, out_channels=16, kernel_size=5, stride=1, padding=2, padding_mode="circular"),
            nn.ReLU(),
            nn.Conv1d(in_channels=16, out_channels=32, kernel_size=5, stride=2, padding=2, padding_mode="circular"),
            nn.ReLU(),
            nn.Conv1d(in_channels=32, out_channels=32, kernel_size=3, stride=2, padding=1, padding_mode="circular"),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(output_size=9),
            nn.Flatten(),
        )
        lidar_out_dim = 32 * 9  # 288

        # Fusión con vector de meta y velocidades previas
        self.fusion_net = nn.Sequential(
            nn.Linear(lidar_out_dim + self.extra_features, 192),
            nn.LayerNorm(192),
            nn.ReLU(),
            nn.Linear(192, 96),
            nn.ReLU(),
        )

        self.head_v = nn.Linear(96, 1)
        self.head_w = nn.Linear(96, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        lidar_part = x[:, : self.num_lidar_bins].unsqueeze(1)  # (B, 1, 36)
        extra_part = x[:, self.num_lidar_bins :]               # (B, extra_features)

        lidar_feat = self.lidar_net(lidar_part)
        fused = torch.cat([lidar_feat, extra_part], dim=-1)
        latent = self.fusion_net(fused)

        v = torch.sigmoid(self.head_v(latent)) * self.max_v
        w = torch.tanh(self.head_w(latent)) * self.max_w
        return torch.cat([v, w], dim=-1)

    @torch.no_grad()
    def predict(self, observation: Union[np.ndarray, list]) -> np.ndarray:
        self.eval()
        arr = np.asarray(observation, dtype=np.float32)
        if arr.ndim == 1:
            arr = np.expand_dims(arr, axis=0)
        device = next(self.parameters()).device
        x_tensor = torch.from_numpy(arr).to(device)
        return self.forward(x_tensor).cpu().numpy().squeeze(axis=0)


class PolicyGRU(nn.Module):
    """
    Política neuronal recurrente (Conv1D circular + GRU temporal) para navegación con memoria.
    Mantiene estado oculto `h_t` paso a paso en bucle cerrado para superar mínimos locales y trampas en U
    usando únicamente observaciones locales LiDAR + meta (sin mapa global ni A*).
    """

    def __init__(self, config: TrainingConfig = None, num_lidar_bins: int = 36, hidden_size: int = 128):
        super().__init__()
        self.config = config or TrainingConfig()
        self.num_lidar_bins = num_lidar_bins
        self.extra_features = self.config.input_dim - num_lidar_bins
        self.max_v = self.config.max_linear_vel
        self.max_w = self.config.max_angular_vel
        self.hidden_size = hidden_size

        self.lidar_net = nn.Sequential(
            nn.Conv1d(1, 16, kernel_size=5, stride=1, padding=2, padding_mode="circular"),
            nn.ReLU(),
            nn.Conv1d(16, 32, kernel_size=5, stride=2, padding=2, padding_mode="circular"),
            nn.ReLU(),
            nn.Conv1d(32, 32, kernel_size=3, stride=2, padding=1, padding_mode="circular"),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(output_size=9),
            nn.Flatten(),
        )
        feat_dim = 32 * 9 + self.extra_features
        self.pre_gru = nn.Sequential(
            nn.Linear(feat_dim, 128),
            nn.LayerNorm(128),
            nn.ReLU(),
        )
        # 2 capas GRU permiten abstraer evasión local (capa 1) y memoria direccional en trampas U (capa 2)
        self.gru = nn.GRU(
            input_size=128,
            hidden_size=hidden_size,
            num_layers=2,
            dropout=0.10,
            batch_first=True,
        )
        self.post_norm = nn.LayerNorm(hidden_size)
        self.head_v = nn.Linear(hidden_size, 1)
        self.head_w = nn.Linear(hidden_size, 1)
        self._hidden = None

    def reset_memory(self):
        """Reinicia el estado oculto al comenzar cada episodio."""
        self._hidden = None

    def forward(self, x: torch.Tensor, hidden: torch.Tensor = None):
        is_seq = x.ndim == 3
        if not is_seq:
            x = x.unsqueeze(1)  # (B, 1, D)
        b, t, d = x.shape
        x_flat = x.reshape(b * t, d)
        lidar_feat = self.lidar_net(x_flat[:, : self.num_lidar_bins].unsqueeze(1))
        # Usa solo dist/bearing relativos + memoria GRU propia (evita bucles por prev_v/prev_w)
        meta_goal = x_flat[:, self.num_lidar_bins : self.num_lidar_bins + 2]
        meta_zeros = torch.zeros_like(x_flat[:, self.num_lidar_bins + 2 :])
        fused = self.pre_gru(torch.cat([lidar_feat, meta_goal, meta_zeros], dim=-1))
        seq_in = fused.view(b, t, -1)
        gru_out, next_h = self.gru(seq_in, hidden)
        latent = self.post_norm(gru_out)
        v = torch.sigmoid(self.head_v(latent)) * self.max_v
        w = torch.tanh(self.head_w(latent)) * self.max_w
        out = torch.cat([v, w], dim=-1)
        if not is_seq:
            return out.squeeze(1), next_h
        return out, next_h

    @torch.no_grad()
    def predict(self, observation: Union[np.ndarray, list]) -> np.ndarray:
        self.eval()
        arr = np.asarray(observation, dtype=np.float32)
        if arr.ndim == 1:
            arr = np.expand_dims(arr, axis=0)
        device = next(self.parameters()).device
        x_tensor = torch.from_numpy(arr).to(device)
        out_tensor, next_h = self.forward(x_tensor, self._hidden)
        self._hidden = next_h.detach()
        return out_tensor.cpu().numpy().squeeze(axis=0)
