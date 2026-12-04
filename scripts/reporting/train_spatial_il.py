#!/usr/bin/env python3
"""
Entrenamiento + DAgger multi-ronda en VRAM GPU para PolicySpatialMapIL (Gen 4):
  - Red neuronal Conv2D + Conv1D circular con Memoria Espacial Egocéntrica Online (4×32×32).
  - La memoria espacial comienza 100% vacía en t=0 y se construye únicamente desde /scan y /odom.
  - En inferencia NO utiliza mapa global previo ni planificador A*.
  - Almacena mapas uint8 directamente en VRAM GPU (~400 MiB) evitando thrashing en CPU RAM.
"""

import gc
import math
import sys
from pathlib import Path
from typing import List, Tuple

import numpy as np
import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.reporting.train_recurrent_gru import (
    build_procedural_maze,
    plan_astar_waypoints,
    teacher_action_along_path,
)
from src.benchmark.closed_loop_sim import (
    cast_lidar_360_fast,
    make_neural_controller,
    run_closed_loop_episode,
    sample_valid_goals,
    world_obstacles_to_primitives,
)
from src.benchmark.world_generator import WorldGenerator
from src.collector.config import CollectorConfig
from src.collector.lidar_processor import LidarProcessor
from src.collector.spatial_memory import OnlineSpatialMemory
from src.collector.transforms import (
    build_observation_vector,
    calculate_relative_goal,
    normalize_angle,
)
from src.inference.safety_monitor import SafetyMonitor
from src.training.config import TrainingConfig
from src.training.dataset import MIRROR_LIDAR_INDICES
from src.training.models import PolicySpatialMapIL


def _gpu_augment_batch(bx: torch.Tensor, bm: torch.Tensor, by: torch.Tensor, mirror_t: torch.Tensor):
    """Aumentación vectorizada directa en GPU: simetría izq-der y ruido LiDAR sin sobrecarga CPU."""
    mir = torch.rand(bx.shape[0], device=bx.device) < 0.5
    if torch.any(mir):
        bx[mir, :36] = bx[mir][:, mirror_t]
        bx[mir, 37] = -bx[mir, 37]
        bx[mir, 39] = -bx[mir, 39]
        by[mir, 1] = -by[mir, 1]
        bm[mir] = torch.flip(bm[mir], dims=[2])  # eje rows = Y egocéntrico
    bx[:, :36] = torch.clamp(bx[:, :36] + torch.randn_like(bx[:, :36]) * 0.015, 0.0, 1.0)
    bx[:, 38:] = 0.0
    return bx, bm, by


def _rollout_teacher_with_map(
    boxes,
    cyls,
    start_xy: Tuple[float, float],
    init_yaw: float,
    goal_xy: Tuple[float, float],
    path,
    col_cfg: CollectorConfig,
    lp: LidarProcessor,
    max_steps: int = 1450,
    subsample_straights: bool = False,
):
    mem = OnlineSpatialMemory(world_span_m=40.0, grid_res=0.50, ego_size=32, ego_span_m=16.0)
    rx, ry, rth = start_xy[0], start_xy[1], float(init_yaw)
    pv, pw = 0.0, 0.0
    eo, em, ea = [], [], []
    cursor = [0]
    ok = False
    for step_i in range(max_steps):
        raw = cast_lidar_360_fast(rx, ry, rth, boxes, cyls)
        min_d = lp.get_min_distance(raw)
        if min_d < 0.165:
            break
        dm, _, dn, bn = calculate_relative_goal(rx, ry, rth, goal_xy[0], goal_xy[1], col_cfg.max_goal_dist)
        if dm <= 0.26:
            ok = True
            break
        mem.update(raw, rx, ry, rth)
        ego = mem.extract_egocentric_map(rx, ry, rth, goal_xy[0], goal_xy[1])
        ov = build_observation_vector(lp.process(raw), dn, bn, 0.0, 0.0, 0.31, 1.0)
        tv, tw = teacher_action_along_path(raw, rx, ry, rth, path, goal_xy[0], goal_xy[1], pv, pw, cursor_state=cursor, lookahead_m=0.80)

        # Submuestreo ligero en rectas despejadas para reducir redundancia manteniendo giros/esquinas al 100%
        keep = (not subsample_straights) or (abs(tw) >= 0.14 or min_d < 0.55 or step_i % 2 == 0)
        if keep:
            eo.append(ov)
            em.append(np.clip(np.round(ego * 255.0), 0, 255).astype(np.uint8))
            ea.append([tv, tw])

        pv, pw = tv, tw
        rth = normalize_angle(rth + pw * 0.1)
        rx += pv * math.cos(rth) * 0.1
        ry += pv * math.sin(rth) * 0.1
    return ok, eo, em, ea


def _collect_spatial_dagger(model: PolicySpatialMapIL, targets: List, col_cfg: CollectorConfig, lp: LidarProcessor):
    ctrl_cpu = make_neural_controller(model.cpu(), col_cfg, lp)
    safety = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
    o_out, m_out, a_out = [], [], []
    kept = 0
    for boxes, cyls, start, yaw_in, goal, path in targets:
        rx, ry, rth = start[0], start[1], float(yaw_in)
        pv, pw = 0.0, 0.0
        ctrl_cpu.reset()
        safety.reset()
        cursor = [0]
        eo, em, ea = [], [], []
        ok = False
        lim = 320 if len(path) < 70 else 1350
        for step_i in range(lim):
            raw = cast_lidar_360_fast(rx, ry, rth, boxes, cyls)
            min_d = lp.get_min_distance(raw)
            if min_d < 0.165:
                break
            dm, _, dn, bn = calculate_relative_goal(rx, ry, rth, goal[0], goal[1], col_cfg.max_goal_dist)
            if dm <= 0.25:
                ok = True
                break
            pol_v, pol_w = ctrl_cpu(raw, rx, ry, rth, goal[0], goal[1], pv, pw)
            ego_now = model._spatial_mem.extract_egocentric_map(rx, ry, rth, goal[0], goal[1])
            ov = build_observation_vector(lp.process(raw), dn, bn, 0.0, 0.0, 0.31, 1.0)
            tv, tw = teacher_action_along_path(raw, rx, ry, rth, path, goal[0], goal[1], pv, pw, cursor_state=cursor, lookahead_m=0.80)
            if abs(tw) >= 0.12 or min_d < 0.55 or step_i % 2 == 0:
                eo.append(ov)
                em.append(np.clip(np.round(ego_now * 255.0), 0, 255).astype(np.uint8))
                ea.append([tv, tw])

            filt, _ = safety.filter_action(np.array([pol_v, pol_w], dtype=np.float32), min_d, dm, raw_lidar=raw)
            pv, pw = float(filt[0]), float(filt[1])
            rth = normalize_angle(rth + pw * 0.1)
            rx += pv * math.cos(rth) * 0.1
            ry += pv * math.sin(rth) * 0.1

        avg_v = float(np.mean([x[0] for x in ea])) if ea else 0.0
        # Conservar ESTRICTAMENTE episodios que llegan a la meta (evita contaminar DAgger con bucles)
        if ok and len(eo) >= 12 and avg_v >= 0.14:
            kept += 1
            o_out.append(np.asarray(eo, dtype=np.float32))
            m_out.append(np.asarray(em, dtype=np.uint8))
            a_out.append(np.asarray(ea, dtype=np.float32))
    print(f"  DAgger Spatial: +{kept} episodios útiles capturados.", flush=True)
    return o_out, m_out, a_out


def main():
    col_cfg = CollectorConfig(num_lidar_bins=36)
    lp = LidarProcessor(col_cfg)

    o_8x8, m_8x8, a_8x8 = [], [], []
    cache_8x8 = []
    for seed in list(range(150, 260)) + list(range(400, 460)):
        wg = WorldGenerator(world_size=(8.0, 8.0), num_obstacles=12 + (seed % 5), robot_safe_radius=0.85, seed=seed)
        bx, cx = world_obstacles_to_primitives(wg.generate_obstacles(), world_size=(8.0, 8.0))
        rng = np.random.RandomState(seed + 4500)
        for _ in range(2):
            sx, sy, gx, gy = 0.0, 0.0, 2.0, 2.0
            found = False
            for _ in range(40):
                sx, sy = float(rng.uniform(-3.0, 3.0)), float(rng.uniform(-3.0, 3.0))
                gx, gy = float(rng.uniform(-3.2, 3.2)), float(rng.uniform(-3.2, 3.2))
                if math.hypot(gx - sx, gy - sy) < 2.2:
                    continue
                if (
                    float(np.min(cast_lidar_360_fast(sx, sy, 0.0, bx, cx))) > 0.36
                    and float(np.min(cast_lidar_360_fast(gx, gy, 0.0, bx, cx))) > 0.38
                ):
                    found = True
                    break
            if not found:
                continue
            path = plan_astar_waypoints(bx, cx, (sx, sy), (gx, gy), 8.0, 8.0, res=0.11)
            if len(path) < 4:
                continue
            iyaw = float(rng.uniform(-math.pi, math.pi))
            ok, eo, em, ea = _rollout_teacher_with_map(bx, cx, (sx, sy), iyaw, (gx, gy), path, col_cfg, lp, max_steps=320)
            if ok and len(eo) >= 12:
                o_8x8.append(np.asarray(eo, dtype=np.float32))
                m_8x8.append(np.asarray(em, dtype=np.uint8))
                a_8x8.append(np.asarray(ea, dtype=np.float32))
                cache_8x8.append((bx, cx, (sx, sy), iyaw, (gx, gy), path))
    print(f"Generados {len(o_8x8)} episodios 8x8 con mapa online.", flush=True)

    o_maze, m_maze, a_maze = [], [], []
    cache_maze = []
    for seed in range(600, 960):
        boxes, cyls, start, goal, wa, ha = build_procedural_maze(seed)
        path = plan_astar_waypoints(boxes, cyls, start, goal, wa, ha, res=0.15)
        if len(path) < 6:
            continue
        iyaw = math.atan2(goal[1] - start[1], goal[0] - start[0]) if seed % 5 in (0, 1) else math.atan2(path[3][1] - start[1], path[3][0] - start[0])
        yaw_in = float(iyaw + (seed % 5 - 2) * 0.25)
        ok, eo, em, ea = _rollout_teacher_with_map(boxes, cyls, start, yaw_in, goal, path, col_cfg, lp, max_steps=1450, subsample_straights=True)
        if ok and len(eo) >= 16:
            o_maze.append(np.asarray(eo, dtype=np.float32))
            m_maze.append(np.asarray(em, dtype=np.uint8))
            a_maze.append(np.asarray(ea, dtype=np.float32))
            cache_maze.append((boxes, cyls, start, yaw_in, goal, path))
    print(f"Generados {len(o_maze)} laberintos 18x14 completos con mapa online.", flush=True)

    rng = np.random.RandomState(42)
    p8 = rng.permutation(len(o_8x8))
    pm = rng.permutation(len(o_maze))
    nv8, nvm = max(20, int(len(p8) * 0.12)), max(16, int(len(pm) * 0.12))

    trn_o = np.concatenate([o_8x8[i] for i in p8[nv8:]] * 2 + [o_maze[i] for i in pm[nvm:]], axis=0)
    trn_m = np.concatenate([m_8x8[i] for i in p8[nv8:]] * 2 + [m_maze[i] for i in pm[nvm:]], axis=0)
    trn_a = np.concatenate([a_8x8[i] for i in p8[nv8:]] * 2 + [a_maze[i] for i in pm[nvm:]], axis=0)
    val_o = np.concatenate([o_8x8[i] for i in p8[:nv8]] + [o_maze[i] for i in pm[:nvm]], axis=0)
    val_m = np.concatenate([m_8x8[i] for i in p8[:nv8]] + [m_maze[i] for i in pm[:nvm]], axis=0)
    val_a = np.concatenate([a_8x8[i] for i in p8[:nv8]] + [a_maze[i] for i in pm[:nvm]], axis=0)

    del o_8x8, m_8x8, a_8x8, o_maze, m_maze, a_maze
    gc.collect()

    v8_cases = []
    for vs in (500, 503):
        wg_v = WorldGenerator(world_size=(8.0, 8.0), num_obstacles=14, robot_safe_radius=1.0, seed=vs)
        bx_v, cx_v = world_obstacles_to_primitives(wg_v.generate_obstacles(), world_size=(8.0, 8.0))
        v8_cases.append((bx_v, cx_v, sample_valid_goals(bx_v, cx_v, num_goals=10, seed=vs + 5)))
    vm_envs = []
    for vs in range(960, 976):
        b_m, c_m, st_m, gl_m, wa_m, ha_m = build_procedural_maze(vs)
        p_m = plan_astar_waypoints(b_m, c_m, st_m, gl_m, wa_m, ha_m, res=0.16)
        if len(p_m) >= 6:
            iy_m = math.atan2(gl_m[1] - st_m[1], gl_m[0] - st_m[0]) if vs % 5 in (0, 1) else math.atan2(p_m[3][1] - st_m[1], p_m[3][0] - st_m[0])
            vm_envs.append((b_m, c_m, (st_m[0], st_m[1], iy_m), gl_m))
        if len(vm_envs) >= 8:
            break

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    cfg = TrainingConfig(input_dim=40, max_linear_vel=0.31, max_angular_vel=1.0, model_filename="best_policy_spatial.pth")
    model = PolicySpatialMapIL(cfg, num_lidar_bins=36, ego_size=32).to(device)
    mirror_t = torch.tensor(MIRROR_LIDAR_INDICES, dtype=torch.long, device=device)
    ckpt_out = PROJECT_ROOT / "checkpoints" / "best_policy_spatial.pth"
    best_cl_score = -1.0
    global_best_val = 1e9

    val_o_gpu = torch.from_numpy(val_o).float().to(device)
    val_m_gpu = torch.from_numpy(val_m).to(device)
    val_a_gpu = torch.from_numpy(val_a).float().to(device)
    del val_o, val_m, val_a
    gc.collect()

    def _eval_cl():
        was_cuda = next(model.parameters()).is_cuda
        m_cpu = model.cpu()
        ctrl_v = make_neural_controller(m_cpu, col_cfg, lp)
        saf_v = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
        s8 = sum(
            1 for bx_v, cx_v, gs_v in v8_cases for gx, gy, y0 in gs_v
            if run_closed_loop_episode(ctrl_v, bx_v, cx_v, (0.0, 0.0, y0), (gx, gy), 350, safety_monitor=saf_v, lidar_processor=lp)["outcome"] == "SUCCESS"
        )
        sm = sum(
            1 for b_m, c_m, st_m, gl_m in vm_envs
            if run_closed_loop_episode(ctrl_v, b_m, c_m, st_m, gl_m, 1500, safety_monitor=saf_v, lidar_processor=lp)["outcome"] == "SUCCESS"
        )
        if was_cuda:
            model.to(device)
        score = 1.2 * (s8 / 20.0) + 1.4 * (sm / max(1, len(vm_envs)))
        return score, s8, sm

    def _train_stage(epochs: int, lr_init: float, tag: str):
        nonlocal best_cl_score, global_best_val
        to_gpu = torch.from_numpy(trn_o).float().to(device)
        tm_gpu = torch.from_numpy(trn_m).to(device)
        ta_gpu = torch.from_numpy(trn_a).float().to(device)
        n_trn = len(to_gpu)
        n_val = len(val_o_gpu)
        bsz = 512
        opt = torch.optim.AdamW(model.parameters(), lr=lr_init, weight_decay=3e-4)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs, eta_min=lr_init * 0.1)
        print(f"\n=== {tag} ({n_trn} muestras en VRAM | {n_val} val) ===", flush=True)

        for ep in range(1, epochs + 1):
            model.train()
            tl, tb = 0.0, 0
            perm = torch.randperm(n_trn, device=device)
            for s in range(0, n_trn, bsz):
                idx = perm[s : s + bsz]
                bx = to_gpu[idx].clone()
                bm = tm_gpu[idx].float() / 255.0
                by = ta_gpu[idx].clone()
                bx, bm, by = _gpu_augment_batch(bx, bm, by, mirror_t)
                opt.zero_grad()
                pred = model(bx, bm)
                loss = ((pred[:, 0] - by[:, 0]) ** 2 + 1.5 * (pred[:, 1] - by[:, 1]) ** 2).mean()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                tl += loss.item(); tb += 1
            sched.step()

            model.eval()
            vl, vb = 0.0, 0
            with torch.no_grad():
                for s in range(0, n_val, 512):
                    bx = val_o_gpu[s : s + 512].clone()
                    bm = val_m_gpu[s : s + 512].float() / 255.0
                    by = val_a_gpu[s : s + 512]
                    bx[:, 38:] = 0.0
                    pred = model(bx, bm)
                    vl += ((pred[:, 0] - by[:, 0]) ** 2 + 1.5 * (pred[:, 1] - by[:, 1]) ** 2).mean().item()
                    vb += 1
            avl = vl / max(1, vb)
            mark = ""
            if ep >= 8 and (ep % 4 == 0 or ep == epochs):
                cl_score, s8, sm = _eval_cl()
                if cl_score > best_cl_score or (abs(cl_score - best_cl_score) < 1e-6 and avl < global_best_val):
                    best_cl_score = cl_score
                    global_best_val = min(global_best_val, avl)
                    torch.save(
                        {"epoch": ep, "model_state_dict": model.state_dict(), "val_loss": avl, "cl_score": cl_score, "config": cfg, "model_type": "spatial"},
                        ckpt_out,
                    )
                    mark = f" * CL(8x8={s8}/20, Maze={sm}/{len(vm_envs)})"
                else:
                    mark = f"   CL(8x8={s8}/20, Maze={sm}/{len(vm_envs)})"
            elif best_cl_score < 0 and avl < global_best_val:
                global_best_val = avl
                torch.save(
                    {"epoch": ep, "model_state_dict": model.state_dict(), "val_loss": avl, "config": cfg, "model_type": "spatial"},
                    ckpt_out,
                )
            if ep % 4 == 0 or ep == epochs:
                print(f"  Spatial Ep [{ep:02d}/{epochs}] Train={tl/max(1,tb):.5f} Val={avl:.5f}{mark}", flush=True)
        del to_gpu, tm_gpu, ta_gpu
        torch.cuda.empty_cache()
        ckpt = torch.load(ckpt_out, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["model_state_dict"])

    _train_stage(epochs=24, lr_init=1.5e-3, tag="PolicySpatialMapIL Fase 1 (BC)")

    for rnd, (sl8, slm) in enumerate([(slice(0, 35), slice(0, 50)), (slice(35, 70), slice(50, 100))], start=1):
        print(f"\n=== PolicySpatialMapIL DAgger Ronda {rnd} ===", flush=True)
        targets = list(cache_8x8[sl8]) + list(cache_maze[slm])
        do, dm, da = _collect_spatial_dagger(model, targets, col_cfg, lp)
        if do:
            trn_o = np.concatenate([trn_o] + do, axis=0)
            trn_m = np.concatenate([trn_m] + dm, axis=0)
            trn_a = np.concatenate([trn_a] + da, axis=0)
            del do, dm, da
            gc.collect()
        model.to(device)
        _train_stage(epochs=16, lr_init=6e-4, tag=f"PolicySpatialMapIL Fase DAgger {rnd}")

    print(f"\nOK PolicySpatialMapIL guardado en {ckpt_out} (best CL score={best_cl_score:.3f}, Val={global_best_val:.5f})")


if __name__ == "__main__":
    main()
