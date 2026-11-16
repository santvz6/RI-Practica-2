"""
Módulo de entrenamiento de modelos neuronales para Imitation Learning (Robótica Inteligente - P2).
"""

from .config import TrainingConfig
from .models import PolicyMLP, Policy1DCNN
from .dataset import DemonstrationDataset, load_and_split_datasets
from .train import train_policy

__all__ = [
    'TrainingConfig',
    'PolicyMLP',
    'Policy1DCNN',
    'DemonstrationDataset',
    'load_and_split_datasets',
    'train_policy',
]
