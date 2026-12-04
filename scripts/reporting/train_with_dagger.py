#!/usr/bin/env python3
"""
Entrenamiento iterativo con DAgger (Dataset Aggregation - Tema 5) sobre políticas CNN 1D y MLP.
Usa mundos de entrenamiento disjuntos (semillas 300..394) con etiquetado offline A*+DWA para enseñar
rodeos limpios de mínimos locales manteniendo la inferencia estrictamente reactiva (sin mapa ni A*).
"""

import math
import sys
from pathlib import Path
from typing import Tuple

import numpy as np
import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.reporting.train_recurrent_gru import plan_astar_waypoints, teacher_action_along_path
from src.benchmark.closed_loop_sim import (
    cast_lidar_360_fast,
    make_neural_controller,
    world_obstacles_to_primitives,
)
from src.benchmark.world_generator import WorldGenerator
from src.collector.config import CollectorConfig
from src.collector.lidar_processor import LidarProcessor
from src.collector.transforms import (
    build_observation_vector,
    calculate_relative_goal,
    normalize_angle,
)
from src.inference.safety_monitor import SafetyMonitor
from src.training.config import TrainingConfig
from src.training.dataset import load_and_split_datasets
from src.training.train import train_policy


def collect_dagger_rollouts(
    model: torch.nn.Module,
    seed_start: int,
    num_worlds: int,
    eps_per_world: int,
    ep_id_offset: int,
    col_cfg: CollectorConfig,
    lp: LidarProcessor,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Ejecuta la política en mundos disjuntos y etiqueta on-policy con el experto offline."""
    ctrl = make_neural_controller(model, col_cfg, lp)
    safety = SafetyMonitor(emergency_distance=0.19, slowdown_distance=0.34, goal_tolerance=0.25)

    obs_buf, act_buf, ep_buf = [], [], []
    ep_id = ep_id_offset
    kept, near_recoveries = 0, 0

    for world_seed in range(seed_start, seed_start + num_worlds):
        num_obs = 11 + (world_seed % 6)
        wg = WorldGenerator(world_size=(8.0, 8.0), num_obstacles=num_obs, robot_safe_radius=0.85, seed=world_seed)
        boxes, cyls = world_obstacles_to_primitives(wg.generate_obstacles(), world_size=(8.0, 8.0))
        rng = np.random.RandomState(world_seed + 9000)

        for _ in range(eps_per_world):
            sx, sy, gx, gy = 0.0, 0.0, 2.0, 2.0
            ok_pts = False
            for _ in range(60):
                sx, sy = float(rng.uniform(-3.1, 3.1)), float(rng.uniform(-3.1, 3.1))
                gx, gy = float(rng.uniform(-3.2, 3.2)), float(rng.uniform(-3.2, 3.2))
                if math.hypot(gx - sx, gy - sy) < 2.0:
                    continue
                if (
                    float(np.min(cast_lidar_360_fast(sx, sy, 0.0, boxes, cyls))) > 0.36
                    and float(np.min(cast_lidar_360_fast(gx, gy, 0.0, boxes, cyls))) > 0.38
                ):
                    ok_pts = True
                    break
            if not ok_pts:
                continue

            path = plan_astar_waypoints(boxes, cyls, (sx, sy), (gx, gy), 8.0, 8.0, res=0.11)
            rx, ry, rth = sx, sy, float(rng.uniform(-math.pi, math.pi))
            prev_v, prev_w = 0.0, 0.0
            ctrl.reset()
            safety.reset()
            cursor = [0]
            ep_obs, ep_act = [], []
            min_seen = 99.0
            reached = False

            for _ in range(280):
                raw = cast_lidar_360_fast(rx, ry, rth, boxes, cyls)
                min_d = lp.get_min_distance(raw)
                min_seen = min(min_seen, min_d)
                if min_d < 0.165:
                    break
                dm, _, dn, bn = calculate_relative_goal(rx, ry, rth, gx, gy, col_cfg.max_goal_dist)
                if dm <= 0.25:
                    reached = True
                    break

                obs_vec = build_observation_vector(
                    lidar_features=lp.process(raw),
                    distance_norm=dn,
                    bearing_norm=bn,
                    linear_vel=prev_v,
                    angular_vel=prev_w,
                    max_linear_vel=col_cfg.max_linear_vel,
                    max_angular_vel=col_cfg.max_angular_vel,
                )
                exp_v, exp_w = teacher_action_along_path(raw, rx, ry, rth, path, gx, gy, prev_v, prev_w, cursor_state=cursor)
                ep_obs.append(obs_vec)
                ep_act.append([exp_v, exp_w])

                pol_v, pol_w = ctrl(raw, rx, ry, rth, gx, gy, prev_v, prev_w)
                filt, _ = safety.filter_action(np.array([pol_v, pol_w], dtype=np.float32), min_d, dm, raw_lidar=raw)
                prev_v, prev_w = float(filt[0]), float(filt[1])
                rth = normalize_angle(rth + prev_w * 0.1)
                rx += prev_v * math.cos(rth) * 0.1
                ry += prev_v * math.sin(rth) * 0.1

            dist_prog = math.hypot(rx - sx, ry - sy)
            avg_v = float(np.mean([a[0] for a in ep_act])) if ep_act else 0.0
            if len(ep_obs) >= 12 and reached and avg_v >= 0.13 and dist_prog >= 0.8:
                ep_id += 1
                kept += 1
                if min_seen < 0.32:
                    near_recoveries += 1
                obs_buf.extend(ep_obs)
                act_buf.extend(ep_act)
                ep_buf.extend([ep_id] * len(ep_obs))

    print(
        f"  DAgger rollout: {len(obs_buf)} pasos nuevos | {kept} episodios exitosos "
        f"({near_recoveries} recuperaciones cercanas)",
        flush=True,
    )
    return (
        np.asarray(obs_buf, dtype=np.float32),
        np.asarray(act_buf, dtype=np.float32),
        np.asarray(ep_buf, dtype=np.int32),
        ep_id,
    )


def _write_history_log(history: dict, total_epochs: int, out_path: Path):
    lines = []
    for i in range(len(history["train_loss"])):
        lines.append(
            f"Época [{i+1:02d}/{total_epochs:02d}] "
            f"Train Loss: {history['train_loss'][i]:.5f} | Val Loss: {history['val_loss'][i]:.5f} | "
            f"MAE v: {history['val_mae_v'][i]:.3f} m/s | MAE w: {history['val_mae_w'][i]:.3f} rad/s"
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    base_npz = PROJECT_ROOT / "data" / "demonstrations" / "fair_local_dwa_nav.npz"
    dagger_npz = PROJECT_ROOT / "data" / "demonstrations" / "fair_local_dwa_dagger.npz"
    d = np.load(base_npz, allow_pickle=True)
    obs_all = d["observations"].astype(np.float32)
    act_all = d["actions"].astype(np.float32)
    ep_all = d["episode_ids"].astype(np.int32)
    max_ep = int(np.max(ep_all))

    col_cfg = CollectorConfig(num_lidar_bins=36)
    lp = LidarProcessor(col_cfg)

    print("\n=== DAgger Ronda 0: Entrenando Policy1DCNN base ===", flush=True)
    cfg_cnn = TrainingConfig(
        epochs=40, batch_size=128, learning_rate=1.5e-3,
        patience=8, model_filename="best_policy_cnn.pth",
        noise_std=0.015, mirror_augment=True, state_dropout_prob=0.85,
    )
    train_ds, val_ds, _ = load_and_split_datasets(
        [str(base_npz)], noise_std=cfg_cnn.noise_std,
        mirror_augment=True, state_dropout_prob=cfg_cnn.state_dropout_prob,
    )
    cnn_model, _ = train_policy(train_ds, val_ds, config=cfg_cnn, model_type="cnn")

    for r_idx, s_start in enumerate((300, 335), start=1):
        print(f"\n=== DAgger Ronda {r_idx} CNN: Recolección on-policy (semillas {s_start}..{s_start+34}) ===", flush=True)
        d_obs, d_act, d_ep, max_ep = collect_dagger_rollouts(
            cnn_model, seed_start=s_start, num_worlds=35, eps_per_world=4,
            ep_id_offset=max_ep, col_cfg=col_cfg, lp=lp,
        )
        if len(d_obs) > 0:
            obs_all = np.concatenate([obs_all, d_obs], axis=0)
            act_all = np.concatenate([act_all, d_act], axis=0)
            ep_all = np.concatenate([ep_all, d_ep], axis=0)

        np.savez_compressed(
            dagger_npz, observations=obs_all, actions=act_all, episode_ids=ep_all,
            metadata={"source": "fair_local_dwa + 2x DAgger on-policy", "total_samples": int(len(obs_all))},
        )
        cfg_cnn.epochs = 45
        cfg_cnn.patience = 9
        train_ds, val_ds, _ = load_and_split_datasets(
            [str(dagger_npz)], noise_std=cfg_cnn.noise_std,
            mirror_augment=True, state_dropout_prob=cfg_cnn.state_dropout_prob,
        )
        cnn_model, hist_cnn = train_policy(train_ds, val_ds, config=cfg_cnn, model_type="cnn")

    _write_history_log(hist_cnn, cfg_cnn.epochs, PROJECT_ROOT / "data" / "analysis" / "train_cnn.log")

    print("\n=== Entrenando PolicyMLP base sobre dataset agregado + DAgger propio ===", flush=True)
    cfg_mlp = TrainingConfig(
        epochs=45, batch_size=128, learning_rate=1.5e-3,
        patience=9, model_filename="best_policy_mlp.pth",
        noise_std=0.015, mirror_augment=True, state_dropout_prob=0.85,
    )
    train_ds_m, val_ds_m, _ = load_and_split_datasets(
        [str(dagger_npz)], noise_std=cfg_mlp.noise_std,
        mirror_augment=True, state_dropout_prob=cfg_mlp.state_dropout_prob,
    )
    mlp_model, hist_mlp = train_policy(train_ds_m, val_ds_m, config=cfg_mlp, model_type="mlp")

    m_obs, m_act, m_ep, max_ep = collect_dagger_rollouts(
        mlp_model, seed_start=370, num_worlds=25, eps_per_world=4,
        ep_id_offset=max_ep, col_cfg=col_cfg, lp=lp,
    )
    if len(m_obs) > 0:
        obs_all = np.concatenate([obs_all, m_obs], axis=0)
        act_all = np.concatenate([act_all, m_act], axis=0)
        ep_all = np.concatenate([ep_all, m_ep], axis=0)
        np.savez_compressed(
            dagger_npz, observations=obs_all, actions=act_all, episode_ids=ep_all,
            metadata={"source": "fair_local_dwa + CNN & MLP DAgger", "total_samples": int(len(obs_all))},
        )
        train_ds_m, val_ds_m, _ = load_and_split_datasets(
            [str(dagger_npz)], noise_std=cfg_mlp.noise_std,
            mirror_augment=True, state_dropout_prob=cfg_mlp.state_dropout_prob,
        )
        _, hist_mlp = train_policy(train_ds_m, val_ds_m, config=cfg_mlp, model_type="mlp")

    _write_history_log(hist_mlp, cfg_mlp.epochs, PROJECT_ROOT / "data" / "analysis" / "train_mlp.log")
    print(f"\nDataset agregado final: {dagger_npz} ({len(obs_all)} muestras, {len(np.unique(ep_all))} episodios)")


if __name__ == "__main__":
    main()
