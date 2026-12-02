#!/usr/bin/env python3
"""
Evaluación cuantitativa y diagnóstico del modelo de imitación frente a datos de prueba.
"""

import argparse
import glob
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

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


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Calcula el coeficiente de determinación R2."""
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    if ss_tot == 0:
        return 1.0 if ss_res == 0 else 0.0
    return float(1.0 - (ss_res / ss_tot))


def evaluate_checkpoint(
    checkpoint_path: str,
    test_ds: DemonstrationDataset,
    device: Optional[str] = None,
) -> Dict[str, float]:
    """Evalúa el checkpoint contra el conjunto de prueba."""
    dev = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    checkpoint = torch.load(checkpoint_path, map_location=dev, weights_only=False)

    cfg = checkpoint.get("config", TrainingConfig())
    model_type = checkpoint.get("model_type", "mlp")

    if model_type.lower() == "cnn":
        model = Policy1DCNN(cfg).to(dev)
    else:
        model = PolicyMLP(cfg).to(dev)

    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    loader = DataLoader(test_ds, batch_size=128, shuffle=False)

    all_preds: List[np.ndarray] = []
    all_targets: List[np.ndarray] = []

    with torch.no_grad():
        for obs, act in loader:
            obs = obs.to(dev)
            preds = model(obs)
            all_preds.append(preds.cpu().numpy())
            all_targets.append(act.numpy())

    preds_arr = np.concatenate(all_preds, axis=0)
    targets_arr = np.concatenate(all_targets, axis=0)

    v_true, w_true = targets_arr[:, 0], targets_arr[:, 1]
    v_pred, w_pred = preds_arr[:, 0], preds_arr[:, 1]

    mse_v = float(np.mean((v_true - v_pred) ** 2))
    mae_v = float(np.mean(np.abs(v_true - v_pred)))
    rmse_v = float(np.sqrt(mse_v))
    r2_v = r2_score(v_true, v_pred)

    mse_w = float(np.mean((w_true - w_pred) ** 2))
    mae_w = float(np.mean(np.abs(w_true - w_pred)))
    rmse_w = float(np.sqrt(mse_w))
    r2_w = r2_score(w_true, w_pred)

    # Coincidencia de signo de giro (giro a la izquierda vs derecha vs recto)
    turn_tol = 0.05
    sign_true = np.where(np.abs(w_true) < turn_tol, 0, np.sign(w_true))
    sign_pred = np.where(np.abs(w_pred) < turn_tol, 0, np.sign(w_pred))
    turn_agreement = float(np.mean(sign_true == sign_pred)) * 100.0

    print("\n======================================================================")
    print(f" RESULTADOS DE EVALUACIÓN EN CONJUNTO DE PRUEBA ({len(test_ds)} muestras)")
    print(f" Modelo: {model_type.upper()} | Checkpoint: {Path(checkpoint_path).name}")
    print("======================================================================")
    print(f" Velocidad Lineal (v):")
    print(f"   MAE:   {mae_v:.4f} m/s")
    print(f"   RMSE:  {rmse_v:.4f} m/s")
    print(f"   R²:    {r2_v:.4f}")
    print(f"\n Velocidad Angular (w):")
    print(f"   MAE:   {mae_w:.4f} rad/s")
    print(f"   RMSE:  {rmse_w:.4f} rad/s")
    print(f"   R²:    {r2_w:.4f}")
    print(f"\n Concordancia de Maniobra de Giro: {turn_agreement:.2f}%")
    print("======================================================================\n")

    return {
        "mae_v": mae_v,
        "rmse_v": rmse_v,
        "r2_v": r2_v,
        "mae_w": mae_w,
        "rmse_w": rmse_w,
        "r2_w": r2_w,
        "turn_agreement": turn_agreement,
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluar modelo entrenado.")
    parser.add_argument("--model", type=str, default="checkpoints/best_policy_cnn.pth", help="Ruta al checkpoint")
    parser.add_argument("--data", nargs="+", help="Datasets para test")
    args = parser.parse_args()

    files = args.data
    if not files:
        files = sorted(glob.glob("data/demonstrations/*.npz"))
        if not files:
            print("Error: No se encontraron datasets.")
            sys.exit(1)

    _, _, test_ds = load_and_split_datasets(files)
    evaluate_checkpoint(args.model, test_ds)


if __name__ == "__main__":
    main()
