#!/usr/bin/env python3
"""
Herramienta de inspección y análisis estadístico de datasets generados para Imitation Learning.
"""

import argparse
import glob
import os
import sys
from pathlib import Path

# Asegurar resolucion de imports tanto como script independiente como paquete
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import numpy as np

try:
    from .dataset_writer import DatasetWriter
except (ImportError, ValueError):
    from dataset_writer import DatasetWriter


def analyze_dataset(filepath: str):
    """Carga y analiza estadísticamente un dataset .npz."""
    path = Path(filepath)
    if not path.exists():
        print(f"Error: El archivo '{filepath}' no existe.")
        sys.exit(1)

    print(f"\n======================================================================")
    print(f" ANÁLISIS DE DATASET: {path.name}")
    print(f"======================================================================")

    data = DatasetWriter.load(str(path))
    obs = data["observations"]
    acts = data["actions"]
    eps = data["episode_ids"]
    meta = data["metadata"]

    total_samples = len(obs)
    unique_episodes = np.unique(eps)
    num_episodes = len(unique_episodes)

    print(f" Tamaño total:               {total_samples:,} pares (estado, acción)")
    print(f" Número de episodios:        {num_episodes}")
    print(f" Pasos promedio por episodio: {total_samples / max(1, num_episodes):.1f}")
    print(f" Dimensión de observación:   {obs.shape[1]}")
    print(f" Dimensión de acción:        {acts.shape[1]}")

    if meta:
        print(f" Creado en:                  {meta.get('created_at', 'N/A')}")
        print(f" Tasa de éxito recolección:  {meta.get('num_successful_episodes', 'N/A')} exitosos / {meta.get('num_failed_episodes', 'N/A')} fallidos")

    # Estadísticas de acciones (v, w)
    v = acts[:, 0]
    w = acts[:, 1]

    print(f"\n--- Distribución de Velocidad Lineal (v) [m/s] ---")
    print(f"  Media ± Desv:   {np.mean(v):.3f} ± {np.std(v):.3f} m/s")
    print(f"  Mín / Máx:      {np.min(v):.3f} / {np.max(v):.3f} m/s")
    print(f"  % Tiempo parado (v < 0.02): {100.0 * np.sum(v < 0.02) / total_samples:.1f}%")

    print(f"\n--- Distribución de Velocidad Angular (w) [rad/s] ---")
    print(f"  Media ± Desv:   {np.mean(w):.3f} ± {np.std(w):.3f} rad/s")
    print(f"  Mín / Máx:      {np.min(w):.3f} / {np.max(w):.3f} rad/s")

    # Estadísticas sensoriales LiDAR (asumiendo primeras 36 columnas)
    lidar_features = obs[:, :36]
    min_lidar_per_step = np.min(lidar_features, axis=1)

    print(f"\n--- Margen de Proximidad a Obstáculos (LiDAR Normalizado [0,1]) ---")
    print(f"  Distancia mínima promedio al obstáculo más cercano: {np.mean(min_lidar_per_step):.3f}")
    print(f"  Mínimo absoluto registrado:                         {np.min(min_lidar_per_step):.3f}")

    # Meta relativa (columnas 36 y 37)
    if obs.shape[1] >= 38:
        goal_dist_norm = obs[:, 36]
        goal_bearing_norm = obs[:, 37]
        print(f"\n--- Navegación hacia la Meta ---")
        print(f"  Distancia normalizada promedio: {np.mean(goal_dist_norm):.3f}")
        print(f"  Desvío angular hacia meta:       {np.mean(goal_bearing_norm):.3f} ± {np.std(goal_bearing_norm):.3f}")

    # Auditoría de fuga temporal entre velocidades previas obs[38:40] y target actual
    if obs.shape[1] >= 40 and len(acts) > 1:
        same_w_diff = float(np.mean(np.abs(obs[:, 39] - w)))
        prev_diff_list = []
        for eid in unique_episodes[:40]:
            idx = np.where(eps == eid)[0]
            if len(idx) >= 2:
                prev_diff_list.append(float(np.mean(np.abs(obs[idx[1:], 39] - acts[idx[:-1], 1]))))
        prev_w_err = float(np.mean(prev_diff_list)) if prev_diff_list else 0.0
        leak_flag = "OK (prev_w=a_{t-1})" if prev_w_err < same_w_diff or prev_w_err < 1e-3 else "AVISO POSIBLE TARGET LEAK (obs[39]==a_t)"
        print(f"\n--- Auditoría Causal Temporal ---")
        print(f"  mean|obs[39] - w_t|:    {same_w_diff:.5f} rad/s")
        print(f"  mean|obs[39] - w_{{t-1}}|: {prev_w_err:.5f} rad/s -> {leak_flag}")

    print(f"======================================================================\n")


def main():
    parser = argparse.ArgumentParser(description="Inspeccionar archivos .npz de demostraciones.")
    parser.add_argument("file", nargs="?", help="Ruta al archivo .npz (si se omite, analiza el más reciente en data/)")
    args = parser.parse_args()

    target_file = args.file
    if not target_file:
        files = glob.glob("data/demonstrations/*.npz")
        if not files:
            print("No se encontraron datasets en 'data/demonstrations/'. Especifique una ruta.")
            sys.exit(1)
        target_file = max(files, key=os.path.getmtime)
        print(f"Analizando dataset más reciente: {target_file}")

    analyze_dataset(target_file)


if __name__ == "__main__":
    main()
