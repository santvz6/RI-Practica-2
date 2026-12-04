"""
Configuración e hiperparámetros de entrenamiento para Imitation Learning.
"""

from dataclasses import dataclass
from typing import Optional
import torch


@dataclass
class TrainingConfig:
    """Hiperparámetros del proceso de aprendizaje supervisado (Behavioral Cloning)."""

    # Dimensiones del espacio de observación y acción
    input_dim: int = 40              # 36 LiDAR + 2 meta relativa + 2 vel actual
    action_dim: int = 2              # 2 acciones: (v, w)

    # Restricciones cinemáticas del robot
    max_linear_vel: float = 0.31     # m/s
    max_angular_vel: float = 1.00    # rad/s

    # Hiperparámetros de optimización
    batch_size: int = 64
    learning_rate: float = 1e-3
    weight_decay: float = 1e-4
    epochs: int = 60
    patience: int = 10               # Early stopping (épocas sin mejora)
    angular_loss_weight: float = 1.5 # Peso lambda para la pérdida angular

    # Partición del dataset (estratificada por episodios)
    val_ratio: float = 0.15
    test_ratio: float = 0.10

    # Data augmentation y regularizacion causal
    noise_std: float = 0.015
    state_dropout_prob: float = 0.85
    mirror_augment: bool = True

    # Rutas y guardado
    checkpoint_dir: str = "checkpoints"
    model_filename: str = "best_policy_cnn.pth"

    # Dispositivo de cómputo
    device: str = "cuda" if torch.cuda.is_available() else "cpu"
