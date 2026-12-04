#!/usr/bin/env python3
"""
Motor de entrenamiento supervisado (Behavioral Cloning) para el agente de navegación reactiva.
"""

import argparse
import glob
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Resolver rutas para ejecución directa
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

try:
    from .config import TrainingConfig
    from .dataset import DemonstrationDataset, load_and_split_datasets
    from .models import Policy1DCNN, PolicyMLP
except (ImportError, ValueError):
    from config import TrainingConfig
    from dataset import DemonstrationDataset, load_and_split_datasets
    from models import Policy1DCNN, PolicyMLP


def compute_weighted_loss(
    predictions: torch.Tensor,
    targets: torch.Tensor,
    angular_weight: float = 1.5,
) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """
    Pérdida de regresión ponderada entre predicción (v, w) y experto (v*, w*).
    """
    mse_fn = nn.MSELoss()
    loss_v = mse_fn(predictions[:, 0], targets[:, 0])
    loss_w = mse_fn(predictions[:, 1], targets[:, 1])
    total_loss = loss_v + (angular_weight * loss_w)
    return total_loss, loss_v, loss_w


def train_policy(
    train_ds: DemonstrationDataset,
    val_ds: DemonstrationDataset,
    config: Optional[TrainingConfig] = None,
    model_type: str = "mlp",
) -> Tuple[nn.Module, Dict[str, List[float]]]:
    """
    Ejecuta el ciclo completo de entrenamiento con validación y early stopping.
    """
    cfg = config or TrainingConfig()
    device = torch.device(cfg.device)

    checkpoint_dir = Path(cfg.checkpoint_dir)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    save_path = checkpoint_dir / cfg.model_filename

    # Instanciación del modelo
    if model_type.lower() == "cnn":
        model = Policy1DCNN(cfg).to(device)
    else:
        model = PolicyMLP(cfg).to(device)

    train_loader = DataLoader(train_ds, batch_size=cfg.batch_size, shuffle=True, drop_last=False)
    val_loader = DataLoader(val_ds, batch_size=cfg.batch_size, shuffle=False)

    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg.learning_rate, weight_decay=cfg.weight_decay)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="min", factor=0.5, patience=4)

    history: Dict[str, List[float]] = {
        "train_loss": [],
        "val_loss": [],
        "val_mae_v": [],
        "val_mae_w": [],
    }

    best_val_loss = float("inf")
    patience_counter = 0

    print("======================================================================")
    print(f" INICIANDO ENTRENAMIENTO DE POLÍTICA (Modelo: {model_type.upper()})")
    print(f" Dispositivo: {device} | Muestras Train: {len(train_ds)} | Val: {len(val_ds)}")
    print(f" Épocas máx: {cfg.epochs} | Batch size: {cfg.batch_size} | LR: {cfg.learning_rate}")
    print("======================================================================")

    for epoch in range(1, cfg.epochs + 1):
        start_time = time.time()

        # --- Fase de Entrenamiento ---
        model.train()
        train_loss_accum = 0.0
        train_batches = 0

        for obs, act in train_loader:
            obs, act = obs.to(device), act.to(device)
            optimizer.zero_grad()

            preds = model(obs)
            loss, _, _ = compute_weighted_loss(preds, act, cfg.angular_loss_weight)

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()

            train_loss_accum += loss.item()
            train_batches += 1

        avg_train_loss = train_loss_accum / max(1, train_batches)

        # --- Fase de Validación ---
        model.eval()
        val_loss_accum = 0.0
        val_mae_v_accum = 0.0
        val_mae_w_accum = 0.0
        val_batches = 0

        with torch.no_grad():
            for obs, act in val_loader:
                obs, act = obs.to(device), act.to(device)
                preds = model(obs)

                loss, _, _ = compute_weighted_loss(preds, act, cfg.angular_loss_weight)
                val_loss_accum += loss.item()

                val_mae_v_accum += torch.mean(torch.abs(preds[:, 0] - act[:, 0])).item()
                val_mae_w_accum += torch.mean(torch.abs(preds[:, 1] - act[:, 1])).item()
                val_batches += 1

        avg_val_loss = val_loss_accum / max(1, val_batches)
        avg_mae_v = val_mae_v_accum / max(1, val_batches)
        avg_mae_w = val_mae_w_accum / max(1, val_batches)

        scheduler.step(avg_val_loss)
        epoch_time = time.time() - start_time

        history["train_loss"].append(avg_train_loss)
        history["val_loss"].append(avg_val_loss)
        history["val_mae_v"].append(avg_mae_v)
        history["val_mae_w"].append(avg_mae_w)

        # Early Stopping y Checkpoint
        improved = False
        if avg_val_loss < best_val_loss:
            best_val_loss = avg_val_loss
            patience_counter = 0
            improved = True
            torch.save(
                {
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "val_loss": best_val_loss,
                    "config": cfg,
                    "model_type": model_type,
                },
                save_path,
            )
        else:
            patience_counter += 1

        tag = "(* Mejor modelo guardado)" if improved else ""
        print(
            f"Época [{epoch:02d}/{cfg.epochs:02d}] "
            f"Train Loss: {avg_train_loss:.5f} | Val Loss: {avg_val_loss:.5f} | "
            f"MAE v: {avg_mae_v:.3f} m/s | MAE w: {avg_mae_w:.3f} rad/s | "
            f"{epoch_time:.2f}s {tag}"
        )

        if patience_counter >= cfg.patience:
            print(f"--> Early stopping activado tras {cfg.patience} épocas sin mejora en validación.")
            break

    print(f"======================================================================")
    print(f" Entrenamiento completado. Mejor pérdida de validación: {best_val_loss:.5f}")
    print(f" Modelo guardado en: {save_path.resolve()}")
    print("======================================================================")

    # Cargar pesos del mejor modelo guardado
    checkpoint = torch.load(save_path, map_location=device, weights_only=False)
    model.load_state_dict(checkpoint["model_state_dict"])
    return model, history


def main():
    parser = argparse.ArgumentParser(description="Entrenar política de navegación por imitación.")
    parser.add_argument("--data", nargs="+", help="Ruta(s) a los archivos .npz de demostraciones.")
    parser.add_argument("--epochs", type=int, default=60, help="Número de épocas (defecto: 60)")
    parser.add_argument("--batch-size", type=int, default=64, help="Tamaño de lote (defecto: 64)")
    parser.add_argument("--lr", type=float, default=1e-3, help="Tasa de aprendizaje (defecto: 0.001)")
    parser.add_argument("--model", type=str, choices=["mlp", "cnn"], default="mlp", help="Arquitectura (mlp o cnn)")
    parser.add_argument("--output", type=str, default=None, help="Nombre de archivo de salida en checkpoints/")
    parser.add_argument("--no-mirror", action="store_true", help="Desactivar aumentación espejo izquierda-derecha")
    parser.add_argument("--state-dropout", type=float, default=0.85, help="Dropout causal en v_prev/w_prev (defecto: 0.85)")
    args = parser.parse_args()

    files = args.data
    if not files:
        files = sorted(glob.glob("data/demonstrations/*.npz"))
        if not files:
            print("Error: No se encontraron datasets en 'data/demonstrations/'.")
            sys.exit(1)

    model_filename = args.output or f"best_policy_{args.model}.pth"
    print(f"Cargando datasets: {files}")
    cfg = TrainingConfig(
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr,
        model_filename=model_filename,
        mirror_augment=not args.no_mirror,
        state_dropout_prob=args.state_dropout,
    )
    train_ds, val_ds, _ = load_and_split_datasets(
        files,
        val_ratio=cfg.val_ratio,
        test_ratio=cfg.test_ratio,
        noise_std=cfg.noise_std,
        mirror_augment=cfg.mirror_augment,
        state_dropout_prob=cfg.state_dropout_prob,
    )

    train_policy(train_ds, val_ds, config=cfg, model_type=args.model)


if __name__ == "__main__":
    main()
