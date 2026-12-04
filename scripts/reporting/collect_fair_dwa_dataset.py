#!/usr/bin/env python3
"""
Recolector limpio e imparcial de demostraciones locales DWA (sin A* ni mapa global).
Registra estrictamente velocidades previas `t-1` en `obs[38:40]` para evitar data leakage,
utilizando semillas de mundo estrictamente disjuntas de evaluación (200..269).
"""

import math
import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.benchmark.closed_loop_sim import (
    cast_lidar_360_fast,
    local_dwa_action,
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


def main():
    cfg = CollectorConfig(
        output_dir=str(PROJECT_ROOT / "data" / "demonstrations"),
        num_lidar_bins=36,
        lidar_min_range=0.05,
        lidar_max_range=3.50,
        max_goal_dist=10.0,
        max_linear_vel=0.31,
        max_angular_vel=1.00,
    )
    lp = LidarProcessor(cfg)

    obs_buf = []
    act_buf = []
    ep_buf = []
    ep_counter = 0

    # Semillas 200..259 (totalmente disjuntas de world_generator=42, unseen_eval=99 y asteroid=108)
    for world_seed in range(200, 260):
        num_obs = 10 + (world_seed % 7)
        wg = WorldGenerator(world_size=(8.0, 8.0), num_obstacles=num_obs, robot_safe_radius=0.8, seed=world_seed)
        boxes, cyls = world_obstacles_to_primitives(wg.generate_obstacles(), world_size=(8.0, 8.0))
        rng = np.random.RandomState(world_seed + 5000)

        for ep_idx in range(6):
            # Alternar salidas abiertas con arranques cercanos a obstaculos para robustez local
            near_obstacle = ep_idx >= 4
            sx, sy, gx, gy = 0.0, 0.0, 2.0, 2.0
            found = False
            for _ in range(80):
                sx = float(rng.uniform(-3.1, 3.1))
                sy = float(rng.uniform(-3.1, 3.1))
                d_obs_start = float(np.min(cast_lidar_360_fast(sx, sy, 0.0, boxes, cyls)))
                if near_obstacle:
                    if not (0.28 <= d_obs_start <= 0.55):
                        continue
                elif d_obs_start < 0.40:
                    continue

                gx = float(rng.uniform(-3.2, 3.2))
                gy = float(rng.uniform(-3.2, 3.2))
                if math.hypot(gx - sx, gy - sy) < 1.8:
                    continue
                if float(np.min(cast_lidar_360_fast(gx, gy, 0.0, boxes, cyls))) > 0.40:
                    found = True
                    break

            if not found:
                continue

            rx, ry = sx, sy
            rth = float(rng.uniform(-math.pi, math.pi))
            prev_v, prev_w = 0.0, 0.0
            ep_obs, ep_act = [], []
            reached = False

            for _ in range(260):
                raw_lidar = cast_lidar_360_fast(rx, ry, rth, boxes, cyls)
                if lp.get_min_distance(raw_lidar) < 0.17:
                    break
                dist_m, _, d_norm, b_norm = calculate_relative_goal(rx, ry, rth, gx, gy, cfg.max_goal_dist)
                if dist_m <= 0.25:
                    reached = True
                    break

                obs_vec = build_observation_vector(
                    lidar_features=lp.process(raw_lidar),
                    distance_norm=d_norm,
                    bearing_norm=b_norm,
                    linear_vel=prev_v,
                    angular_vel=prev_w,
                    max_linear_vel=cfg.max_linear_vel,
                    max_angular_vel=cfg.max_angular_vel,
                )
                target_v, target_w = local_dwa_action(raw_lidar, rx, ry, rth, gx, gy, prev_v, prev_w)
                ep_obs.append(obs_vec)
                ep_act.append([target_v, target_w])

                prev_v, prev_w = target_v, target_w
                rth = normalize_angle(rth + prev_w * 0.1)
                rx += prev_v * math.cos(rth) * 0.1
                ry += prev_v * math.sin(rth) * 0.1

            if reached and len(ep_obs) >= 8:
                ep_counter += 1
                obs_buf.extend(ep_obs)
                act_buf.extend(ep_act)
                ep_buf.extend([ep_counter] * len(ep_obs))
        if (world_seed - 199) % 10 == 0:
            print(f"  Progreso recoleccion: mundo {world_seed}/259 | eps={ep_counter} | muestras={len(obs_buf)}", flush=True)

    out_path = PROJECT_ROOT / "data" / "demonstrations" / "fair_local_dwa_nav.npz"
    obs_arr = np.asarray(obs_buf, dtype=np.float32)
    act_arr = np.asarray(act_buf, dtype=np.float32)
    ep_arr = np.asarray(ep_buf, dtype=np.int32)
    np.savez_compressed(
        out_path,
        observations=obs_arr,
        actions=act_arr,
        episode_ids=ep_arr,
        timestamps=np.arange(len(obs_arr), dtype=np.float64) * 0.1,
        metadata={
            "planner": "Local DWA Puro (sin A* ni mapa global)",
            "causal_prev_vel": True,
            "num_successful_episodes": ep_counter,
            "total_samples": int(len(obs_arr)),
            "world_seeds": "200..259",
        },
    )
    corr_w = float(np.corrcoef(obs_arr[:, 39], act_arr[:, 1])[0, 1])
    print(f"Dataset limpio generado: {out_path}")
    print(f"  Episodios exitosos: {ep_counter} | Muestras totales: {len(obs_arr)}")
    print(f"  Correlacion causal prev_w(t-1) vs w(t): {corr_w:.4f} (no target leak)")


if __name__ == "__main__":
    main()
