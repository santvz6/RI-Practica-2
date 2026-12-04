"""
Simulador cinemático en bucle cerrado y controlador experto local DWA puro (sin A*).
Comparte la física de raycasting 360° con `extreme_world.py` y sirve tanto para
recolección limpia de demostraciones locales como para evaluación empírica real
de modelos neuronales PyTorch y controladores clásicos.
"""

import math
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from src.benchmark.extreme_world import RAY_ANGLES_360
from src.collector.config import CollectorConfig
from src.collector.lidar_processor import LidarProcessor
from src.collector.transforms import (
    build_observation_vector,
    calculate_relative_goal,
    normalize_angle,
)

CANDIDATE_HEADINGS = np.linspace(-np.pi, np.pi, 72, endpoint=False)
COS_CAND = np.cos(CANDIDATE_HEADINGS)
SIN_CAND = np.sin(CANDIDATE_HEADINGS)


def cast_lidar_360_fast(
    rx: float,
    ry: float,
    rth: float,
    boxes: List[Dict[str, Any]],
    cylinders: List[Dict[str, Any]],
    max_range: float = 12.0,
) -> np.ndarray:
    """
    Raycasting LiDAR 360° vectorizado en NumPy con la misma semántica exacta que
    `extreme_world.cast_lidar_360`, evitando bucles por obstáculo.
    """
    angles = RAY_ANGLES_360 + rth
    dx = np.cos(angles)[:, None]
    dy = np.sin(angles)[:, None]
    min_t = np.full(len(RAY_ANGLES_360), float(max_range), dtype=np.float32)

    if boxes:
        bx = np.array([b["cx"] for b in boxes], dtype=np.float64)[None, :]
        by = np.array([b["cy"] for b in boxes], dtype=np.float64)[None, :]
        hx = np.array([b["sx"] * 0.5 for b in boxes], dtype=np.float64)[None, :]
        hy = np.array([b["sy"] * 0.5 for b in boxes], dtype=np.float64)[None, :]

        with np.errstate(divide="ignore", invalid="ignore"):
            tx1 = (bx - hx - rx) / dx
            tx2 = (bx + hx - rx) / dx
            ty1 = (by - hy - ry) / dy
            ty2 = (by + hy - ry) / dy
            tmin = np.maximum(np.minimum(tx1, tx2), np.minimum(ty1, ty2))
            tmax = np.minimum(np.maximum(tx1, tx2), np.maximum(ty1, ty2))
            hit = tmax >= np.maximum(0.0, tmin)
            t_box = np.where(hit, np.maximum(0.0, tmin), float(max_range))
            min_t = np.minimum(min_t, np.min(t_box, axis=1).astype(np.float32))

    if cylinders:
        cx = np.array([c["cx"] for c in cylinders], dtype=np.float64)[None, :]
        cy = np.array([c["cy"] for c in cylinders], dtype=np.float64)[None, :]
        cr = np.array([c["r"] for c in cylinders], dtype=np.float64)[None, :]

        fx = rx - cx
        fy = ry - cy
        b_coef = 2.0 * (fx * dx + fy * dy)
        c_coef = fx * fx + fy * fy - cr * cr
        disc = b_coef * b_coef - 4.0 * c_coef
        sqrt_d = np.sqrt(np.maximum(0.0, disc))
        t1 = (-b_coef - sqrt_d) * 0.5
        t2 = (-b_coef + sqrt_d) * 0.5
        t = np.where(t1 >= 0.0, t1, np.where(t2 >= 0.0, t2, np.inf))
        t_cyl = np.where(disc >= 0.0, t, float(max_range))
        min_t = np.minimum(min_t, np.min(t_cyl, axis=1).astype(np.float32))

    return min_t


def parse_sdf_world(sdf_path: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Extrae cajas y cilindros estáticos de un mundo SDF compatible con Gazebo."""
    root = ET.parse(str(sdf_path)).getroot()
    boxes: List[Dict[str, Any]] = []
    cylinders: List[Dict[str, Any]] = []

    for model in root.findall(".//model"):
        name = model.attrib.get("name", "")
        if name == "ground_plane":
            continue
        pose_el = model.find("pose")
        if pose_el is None or not pose_el.text:
            continue
        pose = [float(val) for val in pose_el.text.strip().split()]
        box_el = model.find(".//box/size")
        cyl_el = model.find(".//cylinder")

        if box_el is not None and box_el.text:
            sx, sy, _ = [float(val) for val in box_el.text.strip().split()]
            boxes.append({"name": name, "cx": pose[0], "cy": pose[1], "sx": sx, "sy": sy})
        elif cyl_el is not None:
            rad_el = cyl_el.find("radius")
            if rad_el is not None and rad_el.text:
                cylinders.append({"name": name, "cx": pose[0], "cy": pose[1], "r": float(rad_el.text)})

    return boxes, cylinders


def world_obstacles_to_primitives(
    obstacles: List[Tuple[float, float, float, str]],
    world_size: Tuple[float, float] = (8.0, 8.0),
    wall_thick: float = 0.15,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Convierte la lista generada por `WorldGenerator.generate_obstacles()` en cajas y cilindros
    con dimensiones exactas idénticas a `WorldGenerator.build_sdf()`.
    """
    size_x, size_y = world_size
    half_x, half_y = size_x / 2.0, size_y / 2.0
    boxes: List[Dict[str, Any]] = [
        {"name": "north_wall", "cx": 0.0, "cy": half_y, "sx": size_x, "sy": wall_thick},
        {"name": "south_wall", "cx": 0.0, "cy": -half_y, "sx": size_x, "sy": wall_thick},
        {"name": "east_wall", "cx": half_x, "cy": 0.0, "sx": wall_thick, "sy": size_y},
        {"name": "west_wall", "cx": -half_x, "cy": 0.0, "sx": wall_thick, "sy": size_y},
    ]
    cylinders: List[Dict[str, Any]] = []

    for idx, (ox, oy, size, shape) in enumerate(obstacles):
        if shape == "cylinder":
            cylinders.append({"name": f"obstacle_{idx:02d}_cylinder", "cx": ox, "cy": oy, "r": float(size)})
        else:
            boxes.append({
                "name": f"obstacle_{idx:02d}_box",
                "cx": ox,
                "cy": oy,
                "sx": float(size) * 2.0,
                "sy": float(size) * 2.0,
            })

    return boxes, cylinders


def local_dwa_action(
    raw_lidar: np.ndarray,
    rx: float,
    ry: float,
    rth: float,
    gx: float,
    gy: float,
    curr_v: float,
    curr_w: float,
    max_v: float = 0.31,
    max_w: float = 1.0,
    min_clearance: float = 0.23,
) -> Tuple[float, float]:
    """
    Controlador experto local DWA + detección cartesiana de huecos (estilo VFH+ local) vectorizado en NumPy.
    Solo observa `raw_lidar` 360° y la meta relativa `(gx, gy)`, sin mapa global ni A*.
    """
    dist_to_goal, bearing_goal, _, _ = calculate_relative_goal(rx, ry, rth, gx, gy, 10.0)
    if dist_to_goal <= 0.25:
        return 0.0, 0.0

    # Evaluación geométrica local de pasillos libres de ancho >= 0.54 m
    sub = raw_lidar[::4]
    angs = RAY_ANGLES_360[::4]
    valid = sub < 3.45
    if np.any(valid):
        ox = sub[valid] * np.cos(angs[valid])
        oy = sub[valid] * np.sin(angs[valid])
        proj = ox[None, :] * COS_CAND[:, None] + oy[None, :] * SIN_CAND[:, None]
        perp = np.abs(ox[None, :] * SIN_CAND[:, None] - oy[None, :] * COS_CAND[:, None])
        blocking = (proj > -0.05) & (perp < 0.27)
        ray_free_dist = np.min(np.where(blocking, proj, 3.5), axis=1)
    else:
        ray_free_dist = np.full(len(CANDIDATE_HEADINGS), 3.5)

    need_dist = min(dist_to_goal, 1.4)
    b_diff = np.abs(np.arctan2(np.sin(CANDIDATE_HEADINGS - bearing_goal), np.cos(CANDIDATE_HEADINGS - bearing_goal)))
    los_dist = float(ray_free_dist[int(np.argmin(b_diff))])
    target_bear = bearing_goal

    if los_dist < need_dist:
        passable = ray_free_dist >= min(1.05, max(0.55, need_dist * 0.75))
        if not np.any(passable):
            passable = ray_free_dist >= float(np.max(ray_free_dist)) * 0.85
        turn_hyst = -0.20 * np.sign(curr_w) * np.sign(CANDIDATE_HEADINGS) if abs(curr_w) > 0.1 else 0.0
        score = b_diff + 0.20 * np.maximum(0.0, np.abs(CANDIDATE_HEADINGS) - math.pi * 0.55) + turn_hyst - 0.15 * np.minimum(ray_free_dist, 2.5)
        score[~passable] = 1e6
        target_bear = float(CANDIDATE_HEADINGS[int(np.argmin(score))])

    v_cap = max_v if dist_to_goal > 0.55 else min(max_v, max(0.14, 0.38 * dist_to_goal))
    if abs(target_bear) > math.radians(60.0):
        v_cap = min(v_cap, 0.12)

    v_grid = np.unique(np.append([0.0], np.linspace(max(0.0, curr_v - 0.15), min(v_cap, curr_v + 0.15), 5))).astype(np.float32)
    w_grid = np.linspace(max(-max_w, curr_w - 0.65), min(max_w, curr_w + 0.65), 15).astype(np.float32)
    vv, ww = np.meshgrid(v_grid, w_grid, indexing="ij")
    v_cand, w_cand = vv.ravel(), ww.ravel()
    moving_mask = ~((v_cand < 0.04) & (np.abs(w_cand) < 0.25) & (dist_to_goal > 0.30))
    v_cand, w_cand = v_cand[moving_mask], w_cand[moving_mask]

    dt_roll, steps = np.float32(0.15), 6
    th_steps = w_cand[:, None] * (np.arange(1, steps + 1, dtype=np.float32)[None, :] * dt_roll)
    px = np.cumsum(v_cand[:, None] * np.cos(th_steps) * dt_roll, axis=1)
    py = np.cumsum(v_cand[:, None] * np.sin(th_steps) * dt_roll, axis=1)
    if np.any(valid):
        ox32 = ox.astype(np.float32)[None, None, :]
        oy32 = oy.astype(np.float32)[None, None, :]
        min_d = np.sqrt(np.min((px[:, :, None] - ox32) ** 2 + (py[:, :, None] - oy32) ** 2, axis=(1, 2)))
    else:
        min_d = np.full(len(v_cand), 3.5, dtype=np.float32)

    admissible = min_d > min_clearance
    if not np.any(admissible):
        front_angles = ((RAY_ANGLES_360 + np.pi) % (2.0 * np.pi)) - np.pi
        lc = float(np.mean(raw_lidar[(front_angles > 0.0) & (front_angles < 1.8)]))
        rc = float(np.mean(raw_lidar[(front_angles < 0.0) & (front_angles > -1.8)]))
        return 0.0, float((1.0 if lc >= rc else -1.0) * min(max_w, 0.95))

    end_th_l = th_steps[admissible, -1]
    h_err = np.abs(np.arctan2(np.sin(target_bear - end_th_l), np.cos(target_bear - end_th_l)))
    md = min_d[admissible]
    clr_cost = 0.38 / np.maximum(0.03, md - (min_clearance - 0.04))
    speed_cost = 2.2 * (v_cap - v_cand[admissible])
    total_cost = 2.4 * h_err + clr_cost + speed_cost
    bi = int(np.argmin(total_cost))
    return float(v_cand[admissible][bi]), float(w_cand[admissible][bi])


def sample_valid_goals(
    boxes: List[Dict[str, Any]],
    cylinders: List[Dict[str, Any]],
    num_goals: int,
    seed: int = 42,
    bounds: float = 3.3,
    min_dist_from_origin: float = 1.5,
    min_obstacle_clearance: float = 0.38,
) -> List[Tuple[float, float, float]]:
    """Muestrea metas reproducibles libres de colisión junto con orientaciones iniciales variadas."""
    rng = np.random.RandomState(seed)
    goals: List[Tuple[float, float, float]] = []
    while len(goals) < num_goals:
        gx = float(rng.uniform(-bounds, bounds))
        gy = float(rng.uniform(-bounds, bounds))
        if math.hypot(gx, gy) < min_dist_from_origin:
            continue
        if float(np.min(cast_lidar_360_fast(gx, gy, 0.0, boxes, cylinders))) > min_obstacle_clearance:
            init_yaw = float(rng.uniform(-math.pi, math.pi))
            goals.append((gx, gy, init_yaw))
    return goals


def run_closed_loop_episode(
    controller_fn: Callable[[np.ndarray, float, float, float, float, float, float, float], Tuple[float, float]],
    boxes: List[Dict[str, Any]],
    cylinders: List[Dict[str, Any]],
    start_pose: Tuple[float, float, float],
    goal_xy: Tuple[float, float],
    max_steps: int = 350,
    dt: float = 0.1,
    collision_dist: float = 0.16,
    goal_tol: float = 0.25,
    safety_monitor: Optional[Any] = None,
    lidar_processor: Optional[LidarProcessor] = None,
) -> Dict[str, Any]:
    """
    Ejecuta un episodio completo en bucle cerrado real sobre geometría SDF.
    Mantiene estrictamente `prev_v/w` del paso `t-1` para evitar fuga de datos.
    """
    lp = lidar_processor or LidarProcessor(CollectorConfig(num_lidar_bins=36))
    rx, ry, rth = start_pose
    gx, gy = goal_xy
    direct_dist = math.hypot(gx - rx, gy - ry)

    if hasattr(controller_fn, "reset"):
        controller_fn.reset()
    if safety_monitor is not None and hasattr(safety_monitor, "reset"):
        safety_monitor.reset()

    prev_v, prev_w = 0.0, 0.0
    path_len = 0.0
    min_clearance = 99.0
    inf_times_ms: List[float] = []
    outcome = "TIMEOUT"
    steps = 0

    for step_idx in range(1, max_steps + 1):
        steps = step_idx
        raw_lidar = cast_lidar_360_fast(rx, ry, rth, boxes, cylinders)
        min_d = lp.get_min_distance(raw_lidar)
        min_clearance = min(min_clearance, min_d)

        if min_d < collision_dist:
            outcome = "COLLISION"
            break

        dist_m = math.hypot(gx - rx, gy - ry)
        if dist_m <= goal_tol:
            outcome = "SUCCESS"
            break

        t0 = time.perf_counter()
        cmd_v, cmd_w = controller_fn(raw_lidar, rx, ry, rth, gx, gy, prev_v, prev_w)
        inf_times_ms.append((time.perf_counter() - t0) * 1000.0)

        if safety_monitor is not None:
            filtered, status = safety_monitor.filter_action(
                np.array([cmd_v, cmd_w], dtype=np.float32), min_d, dist_m, raw_lidar=raw_lidar
            )
            if status == "GOAL_REACHED":
                outcome = "SUCCESS"
                break
            cmd_v, cmd_w = float(filtered[0]), float(filtered[1])

        prev_v, prev_w = float(cmd_v), float(cmd_w)
        rth = normalize_angle(rth + prev_w * dt)
        nx = rx + prev_v * math.cos(rth) * dt
        ny = ry + prev_v * math.sin(rth) * dt
        path_len += math.hypot(nx - rx, ny - ry)
        rx, ry = nx, ny

    efficiency = min(1.0, direct_dist / path_len) if (outcome == "SUCCESS" and path_len > 1e-6) else 0.0
    p95_ms = float(np.percentile(inf_times_ms, 95)) if inf_times_ms else 0.0
    mean_ms = float(np.mean(inf_times_ms)) if inf_times_ms else 0.0

    return {
        "outcome": outcome,
        "steps": steps,
        "duration_s": steps * dt,
        "direct_dist_m": float(direct_dist),
        "path_length_m": float(path_len),
        "path_efficiency": float(efficiency),
        "min_clearance_m": float(min_clearance),
        "mean_inference_ms": mean_ms,
        "p95_inference_ms": p95_ms,
    }


def make_neural_controller(model: Any, cfg: CollectorConfig, lidar_processor: LidarProcessor):
    """Enuelve una política PyTorch (`Policy1DCNN` / `PolicyMLP` / `PolicyGRU` / `PolicySpatialMapIL`)."""

    def _controller(
        raw_lidar: np.ndarray,
        rx: float,
        ry: float,
        rth: float,
        gx: float,
        gy: float,
        prev_v: float,
        prev_w: float,
    ) -> Tuple[float, float]:
        lidar_feat = lidar_processor.process(raw_lidar)
        _, _, d_norm, b_norm = calculate_relative_goal(rx, ry, rth, gx, gy, cfg.max_goal_dist)
        obs = build_observation_vector(
            lidar_features=lidar_feat,
            distance_norm=d_norm,
            bearing_norm=b_norm,
            linear_vel=prev_v,
            angular_vel=prev_w,
            max_linear_vel=cfg.max_linear_vel,
            max_angular_vel=cfg.max_angular_vel,
        )
        if hasattr(model, "predict_spatial"):
            act = model.predict_spatial(obs, raw_lidar, rx, ry, rth, gx, gy)
        else:
            act = model.predict(obs)
        return float(act[0]), float(act[1])

    _controller.reset = getattr(model, "reset_memory", lambda: None)
    return _controller
