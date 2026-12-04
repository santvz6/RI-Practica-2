#!/usr/bin/env python3
"""
Suite de evaluación de rendimiento en bucle cerrado real sobre múltiples mundos OOD.
Mide tasa de éxito, colisiones, tiempo muerto, distancia alcanzada en mapas complejos y latencia CPU.
"""

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.benchmark.closed_loop_sim import (
    make_neural_controller,
    parse_sdf_world,
    run_closed_loop_episode,
    sample_valid_goals,
    world_obstacles_to_primitives,
)
from src.benchmark.evaluator import _load_policy_from_checkpoint, evaluate_controller_on_world
from src.benchmark.world_generator import WorldGenerator
from src.collector.config import CollectorConfig
from src.collector.lidar_processor import LidarProcessor
from src.collector.spatial_memory import CognitiveSpatialNavigator
from src.inference.safety_monitor import SafetyMonitor


def evaluate_full_performance(ckpt_path: Path, arch_hint: str) -> Dict[str, Any]:
    col_cfg = CollectorConfig(num_lidar_bins=36)
    lp = LidarProcessor(col_cfg)
    safety = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
    is_cog = arch_hint == "cognitive_cnn"
    model, is_fallback = _load_policy_from_checkpoint(ckpt_path, "cnn" if is_cog else arch_hint)
    ctrl = CognitiveSpatialNavigator(model, col_cfg, lp) if is_cog else make_neural_controller(model, col_cfg, lp)

    # 1. Mundo oficial no visto (20 metas)
    ub, uc = parse_sdf_world(PROJECT_ROOT / "worlds" / "unseen_evaluation_world.sdf")
    goals_u = sample_valid_goals(ub, uc, num_goals=20, seed=42)
    unseen_res = evaluate_controller_on_world(arch_hint, ctrl, ub, uc, goals_u, safety_monitor=safety, lidar_processor=lp)

    # 2. Dos mundos extra inéditos (semillas 501 y 502, 10 metas cada uno = 20 metas)
    extra_eps: List[Dict[str, Any]] = []
    for seed_x in (501, 502):
        wg = WorldGenerator(world_size=(8.0, 8.0), num_obstacles=14, robot_safe_radius=1.0, seed=seed_x)
        bx, cx = world_obstacles_to_primitives(wg.generate_obstacles(), world_size=(8.0, 8.0))
        gx_list = sample_valid_goals(bx, cx, num_goals=10, seed=seed_x + 10)
        r_x = evaluate_controller_on_world(f"{arch_hint}_s{seed_x}", ctrl, bx, cx, gx_list, safety_monitor=safety, lidar_processor=lp)
        extra_eps.append(r_x)

    extra_succ = sum(r["success_count"] for r in extra_eps)
    extra_coll = sum(r["collision_count"] for r in extra_eps)
    extra_tot = sum(r["episodes"] for r in extra_eps)

    # 3. 4 Mundos Complejos 18x14 m (sin mapa previo ni A* global)
    step_budgets = {
        "asteroid_slalom": 2000,
        "warehouse_u_traps": 2000,
        "extreme_gauntlet": 2900,
        "spiral_labyrinth": 3800,
    }
    complex_res = {}
    for key, budget in step_budgets.items():
        sdf_p = PROJECT_ROOT / "worlds" / f"{key}_world.sdf"
        npz_p = PROJECT_ROOT / "data" / "demonstrations" / f"{key}_nav2.npz"
        bx, cx = parse_sdf_world(sdf_p)
        d = np.load(npz_p, allow_pickle=True)
        start = (float(d["poses"][0, 0]), float(d["poses"][0, 1]), float(d["poses"][0, 2]))
        goal = (float(d["goal"][0]), float(d["goal"][1]))
        ep = run_closed_loop_episode(ctrl, bx, cx, start, goal, max_steps=budget, safety_monitor=safety, lidar_processor=lp)
        complex_res[key] = {
            "outcome": ep["outcome"],
            "path_length_m": round(ep["path_length_m"], 2),
            "steps": ep["steps"],
            "budget": budget,
            "direct_dist_m": round(ep["direct_dist_m"], 2),
            "efficiency": round(ep["path_efficiency"], 3),
        }

    return {
        "model": ckpt_path.name,
        "arch": "CognitiveSpatialCNN" if is_cog else getattr(model, "__class__").__name__,
        "fallback": is_fallback,
        "unseen_world": unseen_res,
        "extra_unseen": {
            "episodes": extra_tot,
            "success_count": extra_succ,
            "success_rate_pct": round(100.0 * extra_succ / max(1, extra_tot), 1),
            "collision_count": extra_coll,
        },
        "complex_worlds": complex_res,
    }


def main():
    candidates = [
        ("cnn", PROJECT_ROOT / "checkpoints" / "best_policy_cnn.pth"),
        ("mlp", PROJECT_ROOT / "checkpoints" / "best_policy_mlp.pth"),
    ]
    gru_p = PROJECT_ROOT / "checkpoints" / "best_policy_gru.pth"
    if gru_p.exists():
        candidates.append(("gru", gru_p))
    sp_p = PROJECT_ROOT / "checkpoints" / "best_policy_spatial.pth"
    if sp_p.exists():
        candidates.append(("spatial", sp_p))
    if (PROJECT_ROOT / "checkpoints" / "best_policy_cnn.pth").exists():
        candidates.append(("cognitive_cnn", PROJECT_ROOT / "checkpoints" / "best_policy_cnn.pth"))

    out = {}
    for hint, p in candidates:
        res = evaluate_full_performance(p, hint)
        out[hint] = res
        u = res["unseen_world"]
        e = res["extra_unseen"]
        print(f"=== {res['arch']} ({res['model']}) ===")
        print(f"  Unseen (20):  {u['success_rate_pct']:5.1f}% ({u['success_count']}/20) | coll={u['collision_count']} | lat={u['mean_latency_ms']:.3f} ms")
        print(f"  Extra (20):   {e['success_rate_pct']:5.1f}% ({e['success_count']}/20) | coll={e['collision_count']}")
        for k, v in res["complex_worlds"].items():
            print(f"  {k:<18}: {v['outcome']:<10} path={v['path_length_m']:6.2f}m steps={v['steps']}")

    perf_path = PROJECT_ROOT / "data" / "analysis" / "perf_benchmark.json"
    perf_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Guardado: {perf_path}")


if __name__ == "__main__":
    main()
