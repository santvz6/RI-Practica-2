"""
Generador de escenario extremo de alta densidad y larga distancia (18m x 14m, >40 obstáculos)
junto con simulación física 2D de bucle cerrado (LiDAR analítico 360°, A* + DWA + SafetyMonitor).
"""

import heapq
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.collector.config import CollectorConfig
from src.collector.lidar_processor import LidarProcessor
from src.collector.transforms import build_observation_vector, calculate_relative_goal, normalize_angle
from src.inference.safety_monitor import SafetyMonitor

# Dimensiones del recinto extremo (metros)
WORLD_W = 18.0
WORLD_H = 14.0
RESOLUTION = 0.03
ORIGIN_X = -WORLD_W / 2.0  # -9.0
ORIGIN_Y = -WORLD_H / 2.0  # -7.0
LIDAR_MIN_RANGE = 0.05
LIDAR_MAX_RANGE = 3.50

# Convención angular exacta del RPLiDAR A1M8 en TurtleBot 4 (CCW, bin 0 = -90°)
RAY_ANGLES_360 = np.linspace(-np.pi / 2.0, 3.0 * np.pi / 2.0, 360, endpoint=False)


def build_extreme_gauntlet_layout() -> Tuple[List[Dict], List[Dict]]:
    """
    Construye una geometría de 44 obstáculos (muros perimetrales, tabiques en chicane,
    bosque de pilares cilíndricos y cajas desfasadas) que fuerza un recorrido serpentino > 40 m.
    """
    boxes: List[Dict] = []
    cylinders: List[Dict] = []

    wall_thick = 0.20
    # 1. Muros perimetrales (4)
    boxes.extend([
        {"name": "north_wall", "cx": 0.0, "cy": WORLD_H / 2.0, "sx": WORLD_W, "sy": wall_thick},
        {"name": "south_wall", "cx": 0.0, "cy": -WORLD_H / 2.0, "sx": WORLD_W, "sy": wall_thick},
        {"name": "east_wall", "cx": WORLD_W / 2.0, "cy": 0.0, "sx": wall_thick, "sy": WORLD_H},
        {"name": "west_wall", "cx": -WORLD_W / 2.0, "cy": 0.0, "sx": wall_thick, "sy": WORLD_H},
    ])

    # 2. Tabiques interiores en chicane (4 grandes separadores de zona)
    boxes.extend([
        # Tabique 1A: fuerza subida al norte en X in [-8.8, -5.8]
        {"name": "baffle_1A", "cx": -5.6, "cy": -2.2, "sx": 0.35, "sy": 9.4},
        # Tabique 1B: fuerza bajada al sur en X in [-5.3, -2.6]
        {"name": "baffle_1B", "cx": -2.4, "cy": 2.2, "sx": 0.35, "sy": 9.4},
        # Tabique 2A: fuerza subida al norte por bosque denso en X in [-2.1, +1.0]
        {"name": "baffle_2A", "cx": 1.2, "cy": -2.2, "sx": 0.35, "sy": 9.4},
        # Tabique 3A: fuerza bajada al sur en X in [+1.5, +4.4] y subida final a meta
        {"name": "baffle_3A", "cx": 4.6, "cy": 2.1, "sx": 0.35, "sy": 9.6},
    ])

    # 3. Cajas rectangulares estratégicas y islas (12 cajas)
    crate_specs = [
        ("crate_01", -6.9, 5.4, 0.95, 0.65),
        ("crate_02", -4.4, 4.6, 0.90, 0.90),
        ("crate_03", -3.9, 1.0, 0.85, 0.70),
        ("crate_04", -4.1, -3.3, 0.90, 0.70),
        ("crate_05", -2.2, -4.9, 0.80, 0.80),
        ("crate_06", -0.5, 0.2, 1.35, 0.55),
        ("crate_07", -0.6, 4.6, 0.95, 0.75),
        ("crate_08", 2.9, 3.6, 0.95, 0.75),
        ("crate_09", 2.6, -1.6, 1.00, 0.65),
        ("crate_10", 3.1, -5.0, 0.85, 0.75),
        ("crate_11", 6.2, -1.5, 1.05, 0.70),
        ("crate_12", 7.3, 2.2, 1.10, 0.70),
    ]
    for name, cx, cy, sx, sy in crate_specs:
        boxes.append({"name": name, "cx": cx, "cy": cy, "sx": sx, "sy": sy})

    # 4. Pilares cilíndricos de slalom (24 cilindros)
    pillar_specs = [
        # Pasillo 1 (Subida norte)
        ("pillar_01", -7.5, -3.1, 0.36),
        ("pillar_02", -6.5, -1.2, 0.34),
        ("pillar_03", -7.7, 0.7, 0.38),
        ("pillar_04", -6.6, 2.6, 0.34),
        ("pillar_05", -5.2, 5.7, 0.34),
        # Pasillo 2 (Bajada sur)
        ("pillar_06", -3.4, 2.9, 0.35),
        ("pillar_07", -4.6, -0.7, 0.34),
        ("pillar_08", -3.3, -1.9, 0.32),
        ("pillar_09", -4.4, -5.3, 0.36),
        ("pillar_10", -3.5, -5.9, 0.30),
        # Pasillo 3 (Bosque denso hacia el norte)
        ("pillar_11", -1.4, -3.0, 0.34),
        ("pillar_12", 0.0, -4.1, 0.38),
        ("pillar_13", -0.1, -1.7, 0.36),
        ("pillar_14", -1.5, 1.8, 0.35),
        ("pillar_15", 0.2, 2.7, 0.34),
        ("pillar_16", 1.2, 5.5, 0.34),
        # Pasillo 4 (Bajada hacia esquina SE)
        ("pillar_17", 2.4, 5.0, 0.33),
        ("pillar_18", 2.3, 1.3, 0.36),
        ("pillar_19", 3.6, 0.4, 0.32),
        ("pillar_20", 2.2, -3.5, 0.35),
        # Pasillo 5 (Ascenso final a Meta)
        ("pillar_21", 5.8, -4.9, 0.38),
        ("pillar_22", 7.6, -4.1, 0.35),
        ("pillar_23", 7.6, 0.2, 0.34),
        ("pillar_24", 5.9, 3.6, 0.38),
    ]
    for name, cx, cy, r in pillar_specs:
        cylinders.append({"name": name, "cx": cx, "cy": cy, "r": r})

    return boxes, cylinders


def export_sdf_and_pgm(
    boxes: List[Dict],
    cylinders: List[Dict],
    sdf_path: Path,
    pgm_path: Path,
    yaml_path: Path,
) -> np.ndarray:
    """Exporta la geometría a formato Gazebo SDF 1.9 y mapa ROS PGM/YAML alineado."""
    wall_h = 1.0
    sdf_lines = [
        '<?xml version="1.0" ?>',
        '<sdf version="1.9">',
        '  <world name="extreme_gauntlet_world">',
        '    <physics type="ode">',
        '      <max_step_size>0.001</max_step_size>',
        '      <real_time_factor>1.0</real_time_factor>',
        '      <real_time_update_rate>1000</real_time_update_rate>',
        '    </physics>',
        '    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>',
        '    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>',
        '    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>',
        '    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>',
        '    <light type="directional" name="sun"><cast_shadows>true</cast_shadows><pose>0 0 12 0 0 0</pose><diffuse>0.85 0.85 0.85 1</diffuse><direction>-0.5 0.1 -0.9</direction></light>',
        f'    <model name="ground_plane"><static>true</static><link name="link"><collision name="collision"><geometry><plane><normal>0 0 1</normal><size>{WORLD_W*2} {WORLD_H*2}</size></plane></geometry></collision><visual name="visual"><geometry><plane><normal>0 0 1</normal><size>{WORLD_W*2} {WORLD_H*2}</size></plane></geometry><material><ambient>0.8 0.8 0.8 1</ambient></material></visual></link></model>',
    ]

    for b in boxes:
        geom = f"<box><size>{b['sx']:.3f} {b['sy']:.3f} {wall_h:.3f}</size></box>"
        color = "0.45 0.48 0.52 1" if "wall" in b["name"] or "baffle" in b["name"] else "0.80 0.30 0.25 1"
        sdf_lines.append(
            f'    <model name="{b["name"]}"><static>true</static><pose>{b["cx"]:.3f} {b["cy"]:.3f} {wall_h/2:.3f} 0 0 0</pose>'
            f'<link name="link"><collision name="collision"><geometry>{geom}</geometry></collision>'
            f'<visual name="visual"><geometry>{geom}</geometry><material><ambient>{color}</ambient><diffuse>{color}</diffuse></material></visual></link></model>'
        )

    for c in cylinders:
        geom = f"<cylinder><radius>{c['r']:.3f}</radius><length>{wall_h:.3f}</length></cylinder>"
        sdf_lines.append(
            f'    <model name="{c["name"]}"><static>true</static><pose>{c["cx"]:.3f} {c["cy"]:.3f} {wall_h/2:.3f} 0 0 0</pose>'
            f'<link name="link"><collision name="collision"><geometry>{geom}</geometry></collision>'
            f'<visual name="visual"><geometry>{geom}</geometry><material><ambient>0.85 0.25 0.30 1</ambient><diffuse>0.85 0.25 0.30 1</diffuse></material></visual></link></model>'
        )

    sdf_lines.append("  </world>\n</sdf>\n")
    sdf_path.parent.mkdir(parents=True, exist_ok=True)
    sdf_path.write_text("\n".join(sdf_lines), encoding="utf-8")

    # Rasterizar mapa de ocupación (fila 0 abajo = ORIGIN_Y, invertido al guardar PGM)
    w_px = int(round(WORLD_W / RESOLUTION))
    h_px = int(round(WORLD_H / RESOLUTION))
    grid_bottom_up = np.full((h_px, w_px), 254, dtype=np.uint8)

    xs = ORIGIN_X + (np.arange(w_px) + 0.5) * RESOLUTION
    ys = ORIGIN_Y + (np.arange(h_px) + 0.5) * RESOLUTION
    xg, yg = np.meshgrid(xs, ys)

    for b in boxes:
        hx, hy = b["sx"] / 2.0, b["sy"] / 2.0
        mask = (np.abs(xg - b["cx"]) <= hx) & (np.abs(yg - b["cy"]) <= hy)
        grid_bottom_up[mask] = 0

    for c in cylinders:
        mask = ((xg - c["cx"]) ** 2 + (yg - c["cy"]) ** 2) <= (c["r"] ** 2)
        grid_bottom_up[mask] = 0

    pgm_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.flipud(grid_bottom_up), mode="L").save(pgm_path)
    yaml_content = (
        f"image: {pgm_path.name}\n"
        f"mode: trinary\n"
        f"resolution: {RESOLUTION}\n"
        f"origin: [{ORIGIN_X}, {ORIGIN_Y}, 0]\n"
        f"negate: 0\n"
        f"occupied_thresh: 0.65\n"
        f"free_thresh: 0.1\n"
    )
    yaml_path.write_text(yaml_content, encoding="utf-8")
    return grid_bottom_up


def cast_lidar_360(rx: float, ry: float, rth: float, boxes: List[Dict], cylinders: List[Dict]) -> np.ndarray:
    """Ray-casting analítico exacto de 360 haces sobre cajas AABB y cilindros del SDF."""
    angs = rth + RAY_ANGLES_360
    dx, dy = np.cos(angs), np.sin(angs)
    min_t = np.full(360, 12.0, dtype=np.float32)

    for b in boxes:
        hx, hy = b["sx"] / 2.0, b["sy"] / 2.0
        with np.errstate(divide="ignore", invalid="ignore"):
            tx1, tx2 = (b["cx"] - hx - rx) / dx, (b["cx"] + hx - rx) / dx
            ty1, ty2 = (b["cy"] - hy - ry) / dy, (b["cy"] + hy - ry) / dy
            tmin = np.maximum(np.minimum(tx1, tx2), np.minimum(ty1, ty2))
            tmax = np.minimum(np.maximum(tx1, tx2), np.maximum(ty1, ty2))
            hit = tmax >= np.maximum(0.0, tmin)
            min_t = np.where(hit & (tmin < min_t), np.maximum(0.0, tmin), min_t)

    for c in cylinders:
        fx, fy = rx - c["cx"], ry - c["cy"]
        b_coef = 2.0 * (fx * dx + fy * dy)
        c_coef = fx * fx + fy * fy - c["r"] * c["r"]
        disc = b_coef * b_coef - 4.0 * c_coef
        sqrt_d = np.sqrt(np.maximum(0.0, disc))
        t1 = (-b_coef - sqrt_d) / 2.0
        t2 = (-b_coef + sqrt_d) / 2.0
        t = np.where(t1 >= 0.0, t1, np.where(t2 >= 0.0, t2, np.inf))
        min_t = np.where((disc >= 0.0) & (t < min_t), t, min_t)

    return min_t


def compute_astar_path(
    grid_bottom_up: np.ndarray,
    start_xy: Tuple[float, float],
    goal_xy: Tuple[float, float],
    robot_inflation_m: float = 0.34,
) -> List[Tuple[float, float]]:
    """Planificador global A* con inflación de seguridad y penalización por cercanía a muros."""
    # Submuestreo 3x -> 0.09 m por celda para planificación rápida y limpia
    factor = 3
    cell_res = RESOLUTION * factor
    h_full, w_full = grid_bottom_up.shape
    h_c, w_c = h_full // factor, w_full // factor

    coarse_obs = np.zeros((h_c, w_c), dtype=bool)
    for dy in range(factor):
        for dx in range(factor):
            coarse_obs |= (grid_bottom_up[dy:h_c * factor:factor, dx:w_c * factor:factor] == 0)

    dist_m = distance_transform_edt(~coarse_obs) * cell_res
    blocked = dist_m < robot_inflation_m
    cost_field = 1.0 + 3.5 * np.exp(-np.maximum(0.0, dist_m - robot_inflation_m) / 0.35)

    def to_cell(x, y):
        return (int((y - ORIGIN_Y) / cell_res), int((x - ORIGIN_X) / cell_res))

    def to_world(r, c):
        return (ORIGIN_X + (c + 0.5) * cell_res, ORIGIN_Y + (r + 0.5) * cell_res)

    sr, sc = to_cell(*start_xy)
    gr, gc = to_cell(*goal_xy)
    if blocked[sr, sc] or blocked[gr, gc]:
        raise RuntimeError(f"Inicio {start_xy} o meta {goal_xy} dentro de zona inflada.")

    pq = [(0.0, sr, sc)]
    g_score = {(sr, sc): 0.0}
    parent = {}
    neighbors = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                 (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]

    found = False
    while pq:
        _, r, c = heapq.heappop(pq)
        if (r, c) == (gr, gc):
            found = True
            break
        for dr, dc, step_d in neighbors:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < h_c and 0 <= nc < w_c) or blocked[nr, nc]:
                continue
            tent = g_score[(r, c)] + step_d * float(cost_field[nr, nc])
            if tent < g_score.get((nr, nc), 1e18):
                g_score[(nr, nc)] = tent
                parent[(nr, nc)] = (r, c)
                h_est = math.hypot(gr - nr, gc - nc)
                heapq.heappush(pq, (tent + h_est, nr, nc))

    if not found:
        raise RuntimeError("A* no encontró ruta factible entre inicio y meta.")

    cells = []
    curr = (gr, gc)
    while curr != (sr, sc):
        cells.append(curr)
        curr = parent[curr]
    cells.append((sr, sc))
    cells.reverse()
    return [to_world(r, c) for r, c in cells]


def run_dwa_simulation(
    boxes: List[Dict],
    cylinders: List[Dict],
    grid_bottom_up: np.ndarray,
    start_pose: Tuple[float, float, float],
    goal_xy: Tuple[float, float],
    dt: float = 0.1,
    max_steps: int = 2800,
) -> Dict:
    """Ejecuta navegación cerrada A* + Controlador Local DWA + LiDAR 360° + SafetyMonitor."""
    global_path = compute_astar_path(grid_bottom_up, (start_pose[0], start_pose[1]), goal_xy)
    dist_map_fine = distance_transform_edt(grid_bottom_up != 0) * RESOLUTION

    lidar_proc = LidarProcessor(CollectorConfig(num_lidar_bins=36))
    safety = SafetyMonitor(emergency_distance=0.22, slowdown_distance=0.40, goal_tolerance=0.22)

    rx, ry, rth = start_pose
    curr_v, curr_w = 0.0, 0.0
    gx_final, gy_final = goal_xy

    # Límites cinemáticos reales TurtleBot 4 (Create 3)
    v_max, w_max = 0.31, 1.00
    acc_v, acc_w = 0.60, 2.50
    predict_horizon = 0.8
    pred_steps = 8

    obs_list, act_list, pose_list = [], [], [(rx, ry, rth)]
    nearest_idx = 0

    for step in range(max_steps):
        raw_ranges = cast_lidar_360(rx, ry, rth, boxes, cylinders)
        lidar_feat = lidar_proc.process(raw_ranges)
        min_lid = lidar_proc.get_min_distance(raw_ranges)

        dist_goal, bear_rad, d_norm, b_norm = calculate_relative_goal(rx, ry, rth, gx_final, gy_final, max_goal_dist=25.0)
        obs_vec = build_observation_vector(lidar_feat, d_norm, b_norm, curr_v, curr_w, v_max, w_max)

        if dist_goal <= 0.22:
            break

        # Seguir punto más cercano en ruta global A* y tomar lookahead dinámico ~0.65m adelante
        search_end = min(len(global_path), nearest_idx + 25)
        dists_gp = [math.hypot(global_path[i][0] - rx, global_path[i][1] - ry) for i in range(nearest_idx, search_end)]
        nearest_idx += int(np.argmin(dists_gp))
        wp_idx = nearest_idx
        while wp_idx < len(global_path) - 1 and math.hypot(global_path[wp_idx][0] - rx, global_path[wp_idx][1] - ry) < 0.65:
            wp_idx += 1
        target_x, target_y = global_path[wp_idx]

        # Ventana dinámica de velocidades admisibles
        v_low = max(0.0, curr_v - acc_v * dt)
        v_high = min(v_max if dist_goal > 0.7 else max(0.14, 0.30 * dist_goal), curr_v + acc_v * dt)
        w_low = max(-w_max, curr_w - acc_w * dt)
        w_high = min(w_max, curr_w + acc_w * dt)

        best_cost = 1e18
        best_u = (0.0, 0.0)

        for v_cand in np.linspace(v_low, v_high, 6):
            for w_cand in np.linspace(w_low, w_high, 11):
                # Evitar parálisis en punto muerto lejos de la meta
                if float(v_cand) < 0.05 and abs(float(w_cand)) < 0.20 and dist_goal > 0.30:
                    continue
                px, py, pth = rx, ry, rth
                min_clr_traj = 999.0
                for _ in range(pred_steps):
                    px += float(v_cand) * math.cos(pth) * (predict_horizon / pred_steps)
                    py += float(v_cand) * math.sin(pth) * (predict_horizon / pred_steps)
                    pth = normalize_angle(pth + float(w_cand) * (predict_horizon / pred_steps))
                    ux = int(np.clip((px - ORIGIN_X) / RESOLUTION, 0, grid_bottom_up.shape[1] - 1))
                    uy = int(np.clip((py - ORIGIN_Y) / RESOLUTION, 0, grid_bottom_up.shape[0] - 1))
                    min_clr_traj = min(min_clr_traj, float(dist_map_fine[uy, ux]))

                if min_clr_traj <= 0.21:
                    continue

                heading_err = abs(normalize_angle(math.atan2(target_y - py, target_x - px) - pth))
                dist_wp = math.hypot(target_x - px, target_y - py)
                obs_cost = 0.20 / max(0.04, min_clr_traj - 0.17)
                vel_cost = (v_max - float(v_cand)) * 2.5
                cost = 2.6 * heading_err + 1.8 * dist_wp + obs_cost + vel_cost
                if cost < best_cost:
                    best_cost = cost
                    best_u = (float(v_cand), float(w_cand))

        if best_cost > 1e17:
            ang_wp = normalize_angle(math.atan2(target_y - ry, target_x - rx) - rth)
            best_u = (0.0, float(np.clip(np.sign(ang_wp) * 0.90 if abs(ang_wp) > 0.05 else 0.90, w_low, w_high)))

        safe_act, status = safety.filter_action(np.array(best_u, dtype=np.float32), min_lid, dist_goal)
        curr_v, curr_w = float(safe_act[0]), float(safe_act[1])
        if status == "GOAL_REACHED":
            break

        obs_list.append(obs_vec)
        act_list.append([curr_v, curr_w])

        rth = normalize_angle(rth + curr_w * dt)
        rx += curr_v * math.cos(rth) * dt
        ry += curr_v * math.sin(rth) * dt
        pose_list.append((rx, ry, rth))

    poses_arr = np.array(pose_list, dtype=np.float32)
    obs_arr = np.array(obs_list, dtype=np.float32)
    act_arr = np.array(act_list, dtype=np.float32)

    # Verificar distancia física exacta a obstáculos
    min_phys_dists = []
    for px, py, _ in poses_arr:
        ux = int(np.clip((px - ORIGIN_X) / RESOLUTION, 0, grid_bottom_up.shape[1] - 1))
        uy = int(np.clip((py - ORIGIN_Y) / RESOLUTION, 0, grid_bottom_up.shape[0] - 1))
        min_phys_dists.append(float(dist_map_fine[uy, ux]))

    min_phys = min(min_phys_dists)
    if min_phys <= 0.17:
        raise ValueError(f"Colisión física detectada en Extreme Gauntlet: {min_phys:.3f} m")

    path_len = float(np.sum(np.hypot(np.diff(poses_arr[:, 0]), np.diff(poses_arr[:, 1]))))
    turn_deg = float(np.degrees(np.sum(np.abs(act_arr[:, 1])) * dt))
    end_err = float(math.hypot(gx_final - poses_arr[-1, 0], gy_final - poses_arr[-1, 1]))
    min_lidar_m = float(np.min(obs_arr[:, :36]) * (LIDAR_MAX_RANGE - LIDAR_MIN_RANGE) + LIDAR_MIN_RANGE)

    return {
        "observations": obs_arr,
        "actions": act_arr,
        "poses": poses_arr,
        "goal": np.array([gx_final, gy_final], dtype=np.float32),
        "global_path": np.array(global_path, dtype=np.float32),
        "path_length_m": path_len,
        "turn_deg": turn_deg,
        "duration_s": len(act_arr) * dt,
        "end_error_m": end_err,
        "min_phys_dist_m": min_phys,
        "net_margin_m": min_phys - 0.17,
        "min_lidar_m": min_lidar_m,
    }


def generate_and_solve_extreme_gauntlet() -> Dict:
    """Genera el escenario extremo SDF/PGM, ejecuta el rollout cerrado y guarda el dataset .npz."""
    boxes, cylinders = build_extreme_gauntlet_layout()
    sdf_path = PROJECT_ROOT / "worlds" / "extreme_gauntlet_world.sdf"
    pgm_path = PROJECT_ROOT / "data" / "maps" / "extreme_gauntlet.pgm"
    yaml_path = PROJECT_ROOT / "data" / "maps" / "extreme_gauntlet.yaml"
    npz_path = PROJECT_ROOT / "data" / "demonstrations" / "extreme_gauntlet_nav2.npz"

    grid_bottom_up = export_sdf_and_pgm(boxes, cylinders, sdf_path, pgm_path, yaml_path)
    start_pose = (-7.6, -5.4, math.pi / 2.0)
    goal_xy = (7.6, 5.2)

    print(f"--> Generado SDF extremo: {len(boxes)} cajas/muros + {len(cylinders)} cilindros ({len(boxes)+len(cylinders)} modelos)")
    res = run_dwa_simulation(boxes, cylinders, grid_bottom_up, start_pose, goal_xy)

    metadata = {
        "world_name": "extreme_gauntlet_world",
        "world_size_m": [WORLD_W, WORLD_H],
        "num_obstacles": len(boxes) - 4 + len(cylinders),
        "num_walls": 4,
        "start_pose": list(start_pose),
        "goal_xy": list(goal_xy),
        "path_length_m": res["path_length_m"],
        "duration_s": res["duration_s"],
        "turn_deg": res["turn_deg"],
        "end_error_m": res["end_error_m"],
        "min_phys_dist_m": res["min_phys_dist_m"],
        "min_lidar_m": res["min_lidar_m"],
        "planner": "A* Global Costmap + DWA Local Controller + SafetyMonitor",
    }
    np.savez_compressed(
        npz_path,
        observations=res["observations"],
        actions=res["actions"],
        poses=res["poses"],
        goal=res["goal"],
        global_path=res["global_path"],
        episode_ids=np.full(len(res["actions"]), 999, dtype=np.int32),
        metadata=json.dumps(metadata),
    )

    print(f"--> [Extreme Gauntlet] Ruta completada: {res['path_length_m']:.2f} m en {res['duration_s']:.1f} s ({len(res['actions'])} pasos)")
    print(f"--> [Extreme Gauntlet] Giro acumulado:  {res['turn_deg']:.1f}° | Error meta: {res['end_error_m']:.3f} m")
    print(f"--> [Extreme Gauntlet] Min LiDAR:       {res['min_lidar_m']:.3f} m | Dist. física mín: {res['min_phys_dist_m']:.3f} m (margen +{res['net_margin_m']:.3f} m)")
    return {**res, "map_arr": grid_bottom_up, "boxes": boxes, "cylinders": cylinders, "metadata": metadata}


if __name__ == "__main__":
    generate_and_solve_extreme_gauntlet()
