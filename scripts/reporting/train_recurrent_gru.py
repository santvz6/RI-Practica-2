#!/usr/bin/env python3
"""
Entrenamiento secuencial + DAgger de PolicyGRU (Conv1D circular + GRU + fusión residual)
sobre mundos 8x8 con evasión limpia y mundos procedurales 16x14..18x14 (trampas en U simples/dobles,
chicanes, slaloms densos de cilindros y espirales; semillas 420..499 y 600..859 disjuntas del test).
En inferencia NO usa mapa global ni A*: navega únicamente con LiDAR 360° y meta relativa.
"""

import heapq
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch
from scipy.ndimage import distance_transform_edt
from torch.utils.data import DataLoader, Dataset

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.benchmark.closed_loop_sim import (
    cast_lidar_360_fast,
    local_dwa_action,
    make_neural_controller,
    run_closed_loop_episode,
    sample_valid_goals,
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
from src.training.dataset import MIRROR_LIDAR_INDICES
from src.training.models import PolicyGRU


def build_procedural_maze(seed: int) -> Tuple[List[Dict], List[Dict], Tuple[float, float], Tuple[float, float], float, float]:
    """Genera 5 arquetipos procedurales (trampa U simple, doble barrera U+muro, chicanes, slalom denso, espiral)."""
    rng = np.random.RandomState(seed)
    kind = seed % 5
    if kind in (1, 2, 3, 4):
        w_arena = float(rng.choice([16.0, 18.0]))
        h_arena = 14.0
    else:
        w_arena = float(rng.choice([12.0, 16.0, 18.0]))
        h_arena = float(rng.choice([10.0, 14.0]))
    hx, hy = w_arena * 0.5, h_arena * 0.5
    boxes: List[Dict] = [
        {"name": "north_wall", "cx": 0.0, "cy": hy, "sx": w_arena, "sy": 0.18},
        {"name": "south_wall", "cx": 0.0, "cy": -hy, "sx": w_arena, "sy": 0.18},
        {"name": "east_wall", "cx": hx, "cy": 0.0, "sx": 0.18, "sy": h_arena},
        {"name": "west_wall", "cx": -hx, "cy": 0.0, "sx": 0.18, "sy": h_arena},
    ]
    cyls: List[Dict] = []

    ux, uy, uw, ud = 0.0, 0.0, 0.0, 0.0
    if kind == 0:
        # Trampa en U orientada al azar (N/S/E/W)
        ux, uy = float(rng.uniform(-1.5, 1.5)), float(rng.uniform(-1.5, 1.5))
        uw, ud = float(rng.uniform(3.4, 5.4)), float(rng.uniform(2.8, 4.4))
        ori = int(rng.randint(0, 4))
        if ori in (0, 1):
            sgn = 1.0 if ori == 0 else -1.0
            boxes.append({"name": "u_back", "cx": ux + sgn * ud * 0.5, "cy": uy, "sx": 0.25, "sy": uw})
            boxes.append({"name": "u_top", "cx": ux, "cy": uy + uw * 0.5, "sx": ud, "sy": 0.25})
            boxes.append({"name": "u_bot", "cx": ux, "cy": uy - uw * 0.5, "sx": ud, "sy": 0.25})
            start = (ux, uy)
            goal = (float(np.clip(ux + sgn * (ud * 0.5 + 3.2), -hx + 1.2, hx - 1.2)), float(rng.uniform(-hy + 1.4, hy - 1.4)))
        else:
            sgn = 1.0 if ori == 2 else -1.0
            boxes.append({"name": "u_back", "cx": ux, "cy": uy + sgn * ud * 0.5, "sx": uw, "sy": 0.25})
            boxes.append({"name": "u_l", "cx": ux - uw * 0.5, "cy": uy, "sx": 0.25, "sy": ud})
            boxes.append({"name": "u_r", "cx": ux + uw * 0.5, "cy": uy, "sx": 0.25, "sy": ud})
            start = (ux, uy)
            goal = (float(rng.uniform(-hx + 1.4, hx - 1.4)), float(np.clip(uy + sgn * (ud * 0.5 + 3.2), -hy + 1.2, hy - 1.2)))
    elif kind == 1:
        # Doble barrera: trampa U con espolón lateral bloqueando un ala + barrera guardiana en la meta
        sgn = float(rng.choice([-1.0, 1.0]))
        ux, uy = -sgn * float(rng.uniform(2.5, 4.0)), float(rng.uniform(-1.2, 1.2))
        uw, ud = float(rng.uniform(3.8, 4.8)), float(rng.uniform(3.2, 4.4))
        boxes.append({"name": "u1_back", "cx": ux + sgn * ud * 0.5, "cy": uy, "sx": 0.25, "sy": uw})
        boxes.append({"name": "u1_top", "cx": ux, "cy": uy + uw * 0.5, "sx": ud, "sy": 0.25})
        boxes.append({"name": "u1_bot", "cx": ux, "cy": uy - uw * 0.5, "sx": ud, "sy": 0.25})
        # Espolón lateral cerrando un costado exterior de la trampa U (obliga a explorar el ala opuesta)
        spur_side = 1.0 if rng.rand() < 0.5 else -1.0
        spur_x = ux - sgn * ud * 0.35
        spur_y = uy + spur_side * (uw * 0.5 + (hy - (uy + spur_side * uw * 0.5)) * 0.5 if spur_side > 0 else 0.0)
        if spur_side > 0:
            spur_h = max(1.2, hy - (uy + uw * 0.5))
            spur_y = uy + uw * 0.5 + spur_h * 0.5
        else:
            spur_h = max(1.2, (uy - uw * 0.5) - (-hy))
            spur_y = -hy + spur_h * 0.5
        boxes.append({"name": "u1_spur", "cx": spur_x, "cy": spur_y, "sx": 0.26, "sy": spur_h})
        # Segunda U o barrera larga cerca de la meta obligando a rodear muro largo antes del sprint final
        bx = sgn * float(rng.uniform(2.5, 5.8))
        gap_top = rng.rand() < 0.5
        b_len = h_arena * float(rng.uniform(0.62, 0.78))
        by = -b_len * 0.5 + hy - 0.1 if not gap_top else b_len * 0.5 - hy + 0.1
        boxes.append({"name": "guard_wall", "cx": bx, "cy": by, "sx": 0.26, "sy": b_len})
        # Opcionalmente añade 1-2 pilares interiores dentro de la U (como warehouse_u_traps)
        for pi in range(2):
            px_p = ux + float(rng.uniform(-ud * 0.35, ud * 0.25))
            py_p = uy + float(rng.uniform(-uw * 0.28, uw * 0.28))
            if math.hypot(px_p - ux, py_p - uy) > 0.72:
                cyls.append({"name": f"in_u_cyl_{pi}", "cx": px_p, "cy": py_p, "r": float(rng.uniform(0.24, 0.36))})
        start = (ux - sgn * 0.3, uy)
        gy_side = float(rng.uniform(2.5, hy - 1.2)) * (-1.0 if gap_top else 1.0)
        goal = (float(np.clip(bx + sgn * 1.4, -hx + 1.2, hx - 1.2)), gy_side)
    elif kind == 2:
        # Chicanes / tabiques alternos múltiples
        n_baf = int(rng.choice([2, 3]))
        xs = np.linspace(-hx * 0.45, hx * 0.45, n_baf)
        for bi, bx in enumerate(xs):
            gap_side = 1.0 if (bi + seed) % 2 == 0 else -1.0
            b_len = h_arena * float(rng.uniform(0.58, 0.70))
            cy = -gap_side * (hy - b_len * 0.5)
            boxes.append({"name": f"baffle_{bi}", "cx": float(bx), "cy": float(cy), "sx": 0.25, "sy": float(b_len)})
        start = (-hx + 1.5, float(rng.uniform(-hy + 1.6, hy - 1.6)))
        goal = (hx - 1.5, float(rng.uniform(-hy + 1.6, hy - 1.6)))
    elif kind == 3:
        # Campo denso de cilindros tipo slalom (30..38 pilares)
        start = (-hx + 1.5, float(rng.uniform(-hy + 1.8, hy - 1.8)))
        goal = (hx - 1.5, float(rng.uniform(-hy + 1.8, hy - 1.8)))
        for oi in range(30 + (seed % 9)):
            ox, oy = float(rng.uniform(-hx + 1.2, hx - 1.2)), float(rng.uniform(-hy + 1.2, hy - 1.2))
            if math.hypot(ox - start[0], oy - start[1]) < 1.5 or math.hypot(ox - goal[0], oy - goal[1]) < 1.5:
                continue
            r = float(rng.uniform(0.28, 0.46))
            if any(math.hypot(ox - c["cx"], oy - c["cy"]) < c["r"] + r + 0.72 for c in cyls):
                continue
            cyls.append({"name": f"slalom_{oi}", "cx": ox, "cy": oy, "r": r})
    else:
        # Espiral / corredor concéntrico con sentido y holgura aleatorios
        spin = float(rng.choice([-1.0, 1.0]))
        cw = float(rng.uniform(2.0, 3.0))
        boxes.append({"name": "sp_right", "cx": cw, "cy": 0.0, "sx": 0.25, "sy": cw * 2.5})
        boxes.append({"name": "sp_top", "cx": 0.0, "cy": cw * 1.25 * spin, "sx": cw * 2.0, "sy": 0.25})
        boxes.append({"name": "sp_left", "cx": -cw, "cy": -0.5 * spin, "sx": 0.25, "sy": cw * 2.1})
        boxes.append({"name": "sp_bot", "cx": 0.4, "cy": -cw * 1.25 * spin, "sx": cw * 2.3, "sy": 0.25})
        start = (0.0, 0.0)
        goal = (float(rng.choice([-hx + 1.6, hx - 1.6])), float(rng.uniform(-hy + 1.8, hy - 1.8)))

    if kind != 3:
        for oi in range(10 + (seed % 8)):
            ox, oy = float(rng.uniform(-hx + 1.1, hx - 1.1)), float(rng.uniform(-hy + 1.1, hy - 1.1))
            if math.hypot(ox - start[0], oy - start[1]) < 1.5 or math.hypot(ox - goal[0], oy - goal[1]) < 1.5:
                continue
            if kind == 0 and abs(ox - ux) < max(uw, ud) * 0.85 and abs(oy - uy) < max(uw, ud) * 0.85:
                continue
            if any(abs(ox - b["cx"]) < b["sx"] * 0.5 + 0.85 and abs(oy - b["cy"]) < b["sy"] * 0.5 + 0.85 for b in boxes):
                continue
            if rng.rand() < 0.65:
                cyls.append({"name": f"cyl_{oi}", "cx": ox, "cy": oy, "r": float(rng.uniform(0.25, 0.42))})
            else:
                sz = float(rng.uniform(0.50, 0.85))
                boxes.append({"name": f"box_{oi}", "cx": ox, "cy": oy, "sx": sz, "sy": sz})

    return boxes, cyls, start, (float(goal[0]), float(goal[1])), w_arena, h_arena


def plan_astar_waypoints(boxes, cyls, start_xy, goal_xy, w_arena, h_arena, res=0.14):
    """Planifica puntos de paso óptimos libres de colisión offline para generar etiquetas de experto."""
    nx = int(round(w_arena / res))
    ny = int(round(h_arena / res))
    ox0, oy0 = -w_arena * 0.5, -h_arena * 0.5
    grid = np.zeros((ny, nx), dtype=bool)
    ys = oy0 + (np.arange(ny) + 0.5) * res
    xs = ox0 + (np.arange(nx) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    for b in boxes:
        grid |= (np.abs(xx - b["cx"]) <= b["sx"] * 0.5) & (np.abs(yy - b["cy"]) <= b["sy"] * 0.5)
    for c in cyls:
        grid |= ((xx - c["cx"]) ** 2 + (yy - c["cy"]) ** 2) <= (c["r"] ** 2)

    dist = distance_transform_edt(~grid) * res
    blocked = dist < 0.25
    cost_map = 1.0 + 3.0 * np.exp(-np.maximum(0.0, dist - 0.25) / 0.35)

    def to_cell(x, y):
        return (int(np.clip((y - oy0) / res, 0, ny - 1)), int(np.clip((x - ox0) / res, 0, nx - 1)))

    sr, sc = to_cell(*start_xy)
    gr, gc = to_cell(*goal_xy)
    if blocked[sr, sc] or blocked[gr, gc]:
        return []

    pq = [(0.0, sr, sc)]
    g = {(sr, sc): 0.0}
    par = {}
    nbrs = [
        (-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
        (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414),
    ]
    found = False
    while pq:
        _, r, c = heapq.heappop(pq)
        if (r, c) == (gr, gc):
            found = True
            break
        for dr, dc, sd in nbrs:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < ny and 0 <= nc < nx) or blocked[nr, nc]:
                continue
            ng = g[(r, c)] + sd * float(cost_map[nr, nc])
            if ng < g.get((nr, nc), 1e18):
                g[(nr, nc)] = ng
                par[(nr, nc)] = (r, c)
                heapq.heappush(pq, (ng + math.hypot(nr - gr, nc - gc), nr, nc))
    if not found:
        return []
    path = []
    cur = (gr, gc)
    while cur in par:
        path.append((ox0 + (cur[1] + 0.5) * res, oy0 + (cur[0] + 0.5) * res))
        cur = par[cur]
    path.append(start_xy)
    path.reverse()
    return path


def teacher_action_along_path(
    raw_lidar: np.ndarray,
    rx: float,
    ry: float,
    rth: float,
    path_pts: List[Tuple[float, float]],
    gx: float,
    gy: float,
    pv: float,
    pw: float,
    cursor_state: List[int] = None,
    lookahead_m: float = 0.85,
) -> Tuple[float, float]:
    """Guía DWA local hacia sub-objetivo adelantado con cursor monótono evitando saltos sobre tabiques."""
    if not path_pts:
        return local_dwa_action(raw_lidar, rx, ry, rth, gx, gy, pv, pw, min_clearance=0.22)
    arr = np.asarray(path_pts, dtype=np.float32)
    c0 = cursor_state[0] if cursor_state is not None else 0
    hi = min(len(path_pts), c0 + 30) if cursor_state is not None else len(path_pts)
    sub_arr = arr[c0:hi]
    ci = c0 + int(np.argmin(np.hypot(sub_arr[:, 0] - rx, sub_arr[:, 1] - ry)))
    if cursor_state is not None:
        cursor_state[0] = ci
    tgt = path_pts[-1]
    for p in path_pts[ci:]:
        if math.hypot(p[0] - rx, p[1] - ry) >= lookahead_m:
            tgt = p
            break
    return local_dwa_action(raw_lidar, rx, ry, rth, tgt[0], tgt[1], pv, pw, min_clearance=0.22)


class EpisodeSeqDataset(Dataset):
    """Dataset episódico sin truncar para padding dinámico por lote."""

    def __init__(self, obs_list: List[np.ndarray], act_list: List[np.ndarray], max_steps: int = 1450):
        self.items = [
            (o[:max_steps].astype(np.float32), a[:max_steps].astype(np.float32))
            for o, a in zip(obs_list, act_list)
            if len(o) >= 8
        ]

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, idx: int):
        return self.items[idx]


def collate_pad_sequences(batch):
    max_t = max(len(o) for o, _ in batch)
    bsz = len(batch)
    x = torch.zeros((bsz, max_t, 40), dtype=torch.float32)
    y = torch.zeros((bsz, max_t, 2), dtype=torch.float32)
    m = torch.zeros((bsz, max_t), dtype=torch.float32)
    for i, (o, a) in enumerate(batch):
        t = len(o)
        x[i, :t] = torch.from_numpy(o)
        y[i, :t] = torch.from_numpy(a)
        m[i, :t] = 1.0
    return x, y, m


def _rollout_teacher_episode(boxes, cyls, start_xy, init_yaw, goal_xy, path, col_cfg, lp, max_steps=1350):
    rx, ry, rth = start_xy[0], start_xy[1], float(init_yaw)
    pv, pw = 0.0, 0.0
    eo, ea = [], []
    cursor = [0]
    ok = False
    for _ in range(max_steps):
        raw = cast_lidar_360_fast(rx, ry, rth, boxes, cyls)
        if lp.get_min_distance(raw) < 0.165:
            break
        dm, _, dn, bn = calculate_relative_goal(rx, ry, rth, goal_xy[0], goal_xy[1], col_cfg.max_goal_dist)
        if dm <= 0.26:
            ok = True
            break
        ov = build_observation_vector(lp.process(raw), dn, bn, pv, pw, 0.31, 1.0)
        tv, tw = teacher_action_along_path(raw, rx, ry, rth, path, goal_xy[0], goal_xy[1], pv, pw, cursor_state=cursor)
        eo.append(ov)
        ea.append([tv, tw])
        pv, pw = tv, tw
        rth = normalize_angle(rth + pw * 0.1)
        rx += pv * math.cos(rth) * 0.1
        ry += pv * math.sin(rth) * 0.1
    return ok, eo, ea


def main():
    col_cfg = CollectorConfig(num_lidar_bins=36)
    lp = LidarProcessor(col_cfg)

    obs_eps_8x8: List[np.ndarray] = []
    act_eps_8x8: List[np.ndarray] = []

    # 1. Cargar subconjunto limpio del dataset base DWA para giros iniciales agudos
    base_p = PROJECT_ROOT / "data" / "demonstrations" / "fair_local_dwa_nav.npz"
    if base_p.exists():
        dd = np.load(base_p, allow_pickle=True)
        d_obs, d_act, d_ep = dd["observations"], dd["actions"], dd["episode_ids"]
        for eid in np.unique(d_ep)[:100]:
            mk = d_ep == eid
            obs_eps_8x8.append(d_obs[mk].astype(np.float32))
            act_eps_8x8.append(d_act[mk].astype(np.float32))
    print(f"Cargados {len(obs_eps_8x8)} episodios base 8x8.", flush=True)

    # 2. Agregar 8x8 limpios con rodeo óptimo offline (semillas 150..295 y 400..495; nunca 99/501/502)
    extra_8x8_ok = 0
    worlds_8x8_cache = []
    for seed in list(range(150, 296)) + list(range(400, 496)):
        wg = WorldGenerator(world_size=(8.0, 8.0), num_obstacles=12 + (seed % 5), robot_safe_radius=0.85, seed=seed)
        bx, cx = world_obstacles_to_primitives(wg.generate_obstacles(), world_size=(8.0, 8.0))
        rng = np.random.RandomState(seed + 4000)
        for _ in range(3):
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
            ok, eo, ea = _rollout_teacher_episode(bx, cx, (sx, sy), iyaw, (gx, gy), path, col_cfg, lp, max_steps=320)
            if ok and len(eo) >= 12:
                extra_8x8_ok += 1
                obs_eps_8x8.append(np.asarray(eo, dtype=np.float32))
                act_eps_8x8.append(np.asarray(ea, dtype=np.float32))
                worlds_8x8_cache.append((bx, cx, (sx, sy), iyaw, (gx, gy), path))
    print(f"Generados {extra_8x8_ok} episodios 8x8 de rodeo limpio.", flush=True)

    # 3. Generar mundos procedurales complejos 16x14..18x14 (semillas 600..949)
    obs_eps_maze: List[np.ndarray] = []
    act_eps_maze: List[np.ndarray] = []
    mazes_cache = []
    for seed in range(600, 950):
        boxes, cyls, start, goal, wa, ha = build_procedural_maze(seed)
        path = plan_astar_waypoints(boxes, cyls, start, goal, wa, ha, res=0.15)
        if len(path) < 6:
            continue
        if seed % 5 in (0, 1):
            # En trampas en U empezar apuntando hacia la meta (fondo de la U) igual que en escenarios reales
            init_yaw = math.atan2(goal[1] - start[1], goal[0] - start[0])
        else:
            init_yaw = math.atan2(path[min(3, len(path) - 1)][1] - start[1], path[min(3, len(path) - 1)][0] - start[0])
        yaw_in = float(init_yaw + (seed % 5 - 2) * 0.25)
        ok, eo, ea = _rollout_teacher_episode(boxes, cyls, start, yaw_in, goal, path, col_cfg, lp, max_steps=1350)
        if ok and len(eo) >= 16:
            obs_eps_maze.append(np.asarray(eo, dtype=np.float32))
            act_eps_maze.append(np.asarray(ea, dtype=np.float32))
            mazes_cache.append((boxes, cyls, start, yaw_in, goal, path))
    print(f"Generados {len(obs_eps_maze)} episodios completos en laberintos/slaloms procedurales.", flush=True)

    # Split estratificado balanceado: 12% val de 8x8 + 12% val de laberintos
    rng = np.random.RandomState(42)
    p8 = rng.permutation(len(obs_eps_8x8))
    pm = rng.permutation(len(obs_eps_maze))
    nv8, nvm = max(16, int(len(p8) * 0.12)), max(12, int(len(pm) * 0.12))

    trn_obs = [obs_eps_8x8[i] for i in p8[nv8:]] + [obs_eps_maze[i] for i in pm[nvm:]] * 2
    trn_act = [act_eps_8x8[i] for i in p8[nv8:]] + [act_eps_maze[i] for i in pm[nvm:]] * 2
    val_obs = [obs_eps_8x8[i] for i in p8[:nv8]] + [obs_eps_maze[i] for i in pm[:nvm]]
    val_act = [act_eps_8x8[i] for i in p8[:nv8]] + [act_eps_maze[i] for i in pm[:nvm]]

    # Escenarios de validación en bucle cerrado estrictamente disjuntos del test (semillas 500, 503 y 960..968)
    v8_cases = []
    for vseed in (500, 503):
        wg_val = WorldGenerator(world_size=(8.0, 8.0), num_obstacles=14, robot_safe_radius=1.0, seed=vseed)
        bx_v, cx_v = world_obstacles_to_primitives(wg_val.generate_obstacles(), world_size=(8.0, 8.0))
        v8_cases.append((bx_v, cx_v, sample_valid_goals(bx_v, cx_v, num_goals=10, seed=vseed + 5)))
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
    cfg = TrainingConfig(input_dim=40, max_linear_vel=0.31, max_angular_vel=1.0, model_filename="best_policy_gru.pth")
    model = PolicyGRU(cfg, num_lidar_bins=36, hidden_size=128).to(device)
    mirror_t = torch.tensor(MIRROR_LIDAR_INDICES, dtype=torch.long, device=device)
    ckpt_out = PROJECT_ROOT / "checkpoints" / "best_policy_gru.pth"
    best_cl_score = -1.0
    global_best_val = 1e9

    def _eval_closed_loop_score() -> Tuple[float, int, int]:
        """Evalúa éxito en bucle cerrado real sobre 20 metas 8x8 + 8 trampas U/slaloms sin mapa."""
        was_cuda = next(model.parameters()).is_cuda
        model_cpu = model.cpu()
        ctrl_v = make_neural_controller(model_cpu, col_cfg, lp)
        saf_v = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
        s8 = sum(
            1 for bx_v, cx_v, gs_v in v8_cases for gx, gy, y0 in gs_v
            if run_closed_loop_episode(ctrl_v, bx_v, cx_v, (0.0, 0.0, y0), (gx, gy), 350, safety_monitor=saf_v, lidar_processor=lp)["outcome"] == "SUCCESS"
        )
        sm = sum(
            1 for b_m, c_m, st_m, gl_m in vm_envs
            if run_closed_loop_episode(ctrl_v, b_m, c_m, st_m, gl_m, 1400, safety_monitor=saf_v, lidar_processor=lp)["outcome"] == "SUCCESS"
        )
        if was_cuda:
            model.to(device)
        score = 1.3 * (s8 / 20.0) + 1.0 * (sm / max(1, len(vm_envs)))
        return score, s8, sm

    def _run_phase(t_obs, t_act, epochs: int, lr_init: float):
        nonlocal best_cl_score, global_best_val
        trn_dl = DataLoader(EpisodeSeqDataset(t_obs, t_act), batch_size=24, shuffle=True, collate_fn=collate_pad_sequences)
        val_dl = DataLoader(EpisodeSeqDataset(val_obs, val_act), batch_size=24, collate_fn=collate_pad_sequences)
        opt = torch.optim.AdamW(model.parameters(), lr=lr_init, weight_decay=1e-4)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs, eta_min=lr_init * 0.1)

        for ep in range(1, epochs + 1):
            model.train()
            tl, tb = 0.0, 0
            for bx, by, bm in trn_dl:
                bx, by, bm = bx.to(device), by.to(device), bm.to(device)
                mir_mask = torch.rand(bx.shape[0], device=device) < 0.5
                if torch.any(mir_mask):
                    bx[mir_mask, :, :36] = bx[mir_mask][:, :, mirror_t]
                    bx[mir_mask, :, 37] = -bx[mir_mask, :, 37]
                    bx[mir_mask, :, 39] = -bx[mir_mask, :, 39]
                    by[mir_mask, :, 1] = -by[mir_mask, :, 1]
                # PolicyGRU ignora obs[38:40] internamente en forward(); enmascaramos aquí en simetría exacta
                bx[:, :, 38:] = 0.0
                bx[:, :, :36] = torch.clamp(bx[:, :, :36] + torch.randn_like(bx[:, :, :36]) * 0.015, 0.0, 1.0)

                opt.zero_grad()
                pred, _ = model(bx)
                lv = ((pred[:, :, 0] - by[:, :, 0]) ** 2) * bm
                lw = ((pred[:, :, 1] - by[:, :, 1]) ** 2) * bm
                ep_denom = bm.sum(dim=1).clamp(min=1.0)
                loss = ((lv + 1.5 * lw).sum(dim=1) / ep_denom).mean()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                tl += loss.item()
                tb += 1
            sched.step()

            model.eval()
            vl, vb = 0.0, 0
            with torch.no_grad():
                for bx, by, bm in val_dl:
                    bx, by, bm = bx.to(device), by.to(device), bm.to(device)
                    pred, _ = model(bx)
                    lv = ((pred[:, :, 0] - by[:, :, 0]) ** 2) * bm
                    lw = ((pred[:, :, 1] - by[:, :, 1]) ** 2) * bm
                    ep_denom = bm.sum(dim=1).clamp(min=1.0)
                    vl += ((lv + 1.5 * lw).sum(dim=1) / ep_denom).mean().item()
                    vb += 1
            avl = vl / max(1, vb)
            saved_mark = ""
            if ep >= 12 and (ep % 4 == 0 or ep == epochs):
                cl_score, s8, sm = _eval_closed_loop_score()
                if cl_score > best_cl_score or (abs(cl_score - best_cl_score) < 1e-6 and avl < global_best_val):
                    best_cl_score = cl_score
                    global_best_val = min(global_best_val, avl)
                    torch.save(
                        {"epoch": ep, "model_state_dict": model.state_dict(), "val_loss": avl, "cl_score": cl_score, "config": cfg, "model_type": "gru"},
                        ckpt_out,
                    )
                    saved_mark = f" * CL(8x8={s8}/20, Maze={sm}/{len(vm_envs)})"
                else:
                    saved_mark = f"   CL(8x8={s8}/20, Maze={sm}/{len(vm_envs)})"
            elif best_cl_score < 0 and avl < global_best_val:
                global_best_val = avl
                torch.save(
                    {"epoch": ep, "model_state_dict": model.state_dict(), "val_loss": avl, "config": cfg, "model_type": "gru"},
                    ckpt_out,
                )
            if ep % 4 == 0 or ep == epochs:
                print(f"  GRU Ep [{ep:02d}/{epochs}] Train={tl/max(1,tb):.5f} Val={avl:.5f}{saved_mark}", flush=True)
        ckpt = torch.load(ckpt_out, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["model_state_dict"])

    print(f"\n=== Entrenando PolicyGRU Base (2-Layer GRU + Validación Bucle Cerrado) ===", flush=True)
    _run_phase(trn_obs, trn_act, epochs=44, lr_init=1.5e-3)

    # 4. DAgger limpio on-policy: solo guardar trayectorias que alcanzan meta (sin estancamientos)
    print("\n=== PolicyGRU DAgger on-policy limpio (8x8 + laberintos) ===", flush=True)
    ctrl_cpu = make_neural_controller(model.cpu(), col_cfg, lp)
    safety = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
    roll_targets = list(worlds_8x8_cache[:55]) + list(mazes_cache[:65])
    dag_added = 0
    for boxes, cyls, start, yaw_in, goal, path in roll_targets:
        rx, ry, rth = start[0], start[1], float(yaw_in)
        pv, pw = 0.0, 0.0
        ctrl_cpu.reset()
        safety.reset()
        cursor = [0]
        eo, ea = [], []
        ok = False
        lim = 340 if len(path) < 70 else 1350
        for _ in range(lim):
            raw = cast_lidar_360_fast(rx, ry, rth, boxes, cyls)
            min_d = lp.get_min_distance(raw)
            if min_d < 0.165:
                break
            dm, _, dn, bn = calculate_relative_goal(rx, ry, rth, goal[0], goal[1], col_cfg.max_goal_dist)
            if dm <= 0.25:
                ok = True
                break
            ov = build_observation_vector(lp.process(raw), dn, bn, pv, pw, 0.31, 1.0)
            tv, tw = teacher_action_along_path(raw, rx, ry, rth, path, goal[0], goal[1], pv, pw, cursor_state=cursor)
            eo.append(ov)
            ea.append([tv, tw])
            pol_v, pol_w = ctrl_cpu(raw, rx, ry, rth, goal[0], goal[1], pv, pw)
            filt, _ = safety.filter_action(np.array([pol_v, pol_w], dtype=np.float32), min_d, dm, raw_lidar=raw)
            pv, pw = float(filt[0]), float(filt[1])
            rth = normalize_angle(rth + pw * 0.1)
            rx += pv * math.cos(rth) * 0.1
            ry += pv * math.sin(rth) * 0.1
        avg_v = float(np.mean([a[0] for a in ea])) if ea else 0.0
        if ok and len(eo) >= 12 and avg_v >= 0.13:
            trn_obs.append(np.asarray(eo, dtype=np.float32))
            trn_act.append(np.asarray(ea, dtype=np.float32))
            dag_added += 1
    print(f"  Agregados {dag_added} rollouts DAgger exitosos.", flush=True)

    model.to(device)
    if dag_added > 0:
        _run_phase(trn_obs, trn_act, epochs=20, lr_init=5e-4)
    print(f"OK PolicyGRU guardado en {ckpt_out} (global best Val={global_best_val:.5f})", flush=True)


if __name__ == "__main__":
    main()
