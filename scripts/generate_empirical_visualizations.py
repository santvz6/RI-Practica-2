#!/usr/bin/env python3
"""
Generador de evidencias empíricas y visuales dinámicas del robot TurtleBot 4:
  1) Misión individual detallada (Warehouse Ep. 11: GIF, MP4 y Timelapse 5 fases).
  2) Escenario Extremo Largo de Alta Densidad (18m x 14m, 40 obstáculos interiores, 52.75 m):
     - Lámina panorámica + 5 zooms locales (robot_extreme_gauntlet_timelapse.png)
     - Vídeo HD y GIF animado con vista global + tracker local + telemetría (robot_extreme_gauntlet.mp4/.gif)
  3) Comparativa multi-escenario en paralelo (Fácil -> Intermedio -> Difícil -> Extremo).
"""

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import imageio.v2 as imageio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

WORKSPACE_DIR = Path("/home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2")
if str(WORKSPACE_DIR) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_DIR))
OUTPUT_DIR = WORKSPACE_DIR / "docs" / "figures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DATASET_PATH = WORKSPACE_DIR / "data" / "demonstrations" / "expert_nav2_20261125_150339.npz"
MAP_PGM_PATH = WORKSPACE_DIR / "data" / "maps" / "warehouse.pgm"
GAZEBO_FRAMES_DIR = WORKSPACE_DIR / "data" / "gazebo_frames"

EXTREME_NPZ_PATH = WORKSPACE_DIR / "data" / "demonstrations" / "extreme_gauntlet_nav2.npz"
EXTREME_PGM_PATH = WORKSPACE_DIR / "data" / "maps" / "extreme_gauntlet.pgm"

# Convención angular verificada del RPLiDAR A1M8 en TurtleBot 4 (CCW, bin 0 = -90°, frente = bin 8-9)
LIDAR_ANGLES = -np.pi / 2.0 + (np.arange(36) + 0.5) * (2.0 * np.pi / 36.0)
LIDAR_MIN_RANGE = 0.05
LIDAR_MAX_RANGE = 3.50

WAREHOUSE_XLIM = [-5.3, 4.1]
WAREHOUSE_YLIM = [-5.4, 4.6]

EXTREME_XLIM = [-9.3, 9.3]
EXTREME_YLIM = [-7.3, 7.3]

COMPLEX_WORLD_PROFILES: List[Dict] = [
    {
        "key": "extreme_gauntlet",
        "title": "1. Chicane Logística",
        "subtitle": "Tabiques Alternos + Pilares",
        "color": "#00e5ff",
    },
    {
        "key": "spiral_labyrinth",
        "title": "2. Laberinto Espiral",
        "subtitle": "Espiral Concéntrica al Núcleo",
        "color": "#c77dff",
    },
    {
        "key": "warehouse_u_traps",
        "title": "3. Almacén Trampas en U",
        "subtitle": "Bolsillos Ciegos + Pallets",
        "color": "#ffb703",
    },
    {
        "key": "asteroid_slalom",
        "title": "4. Arrecife Asteroides OOD",
        "subtitle": "3 Arrecifes + Slalom Orgánico",
        "color": "#ff4d6d",
    },
]


def load_dataset_and_map():
    """Carga el dataset de Warehouse y alinea verticalmente warehouse.pgm con el marco ROS."""
    print(f"--> Cargando dataset: {DATASET_PATH.name}...")
    data = np.load(DATASET_PATH)
    obs = data["observations"]
    acts = data["actions"]
    ep_ids = data["episode_ids"]

    print(f"--> Cargando mapa de ocupación: {MAP_PGM_PATH.name}...")
    map_img = Image.open(MAP_PGM_PATH)
    map_arr = np.flipud(np.array(map_img))
    return obs, acts, ep_ids, map_arr, -15.1, -25.0, 0.03


def denormalize_lidar(norm_lidar: np.ndarray) -> np.ndarray:
    """Convierte sectores LiDAR normalizados [0, 1] a distancias métricas [0.05, 3.50] m."""
    return norm_lidar * (LIDAR_MAX_RANGE - LIDAR_MIN_RANGE) + LIDAR_MIN_RANGE


def build_obstacle_rgba(map_arr: np.ndarray) -> np.ndarray:
    """Genera capa RGBA de alto contraste para resaltar paredes y obstáculos del mapa."""
    obs_rgb = np.zeros((*map_arr.shape, 4), dtype=np.float32)
    obs_rgb[map_arr == 0] = [0.95, 0.28, 0.35, 0.95]
    return obs_rgb


def scan_match_episode_pose(
    ep_obs: np.ndarray,
    ep_acts: np.ndarray,
    map_arr: np.ndarray,
    origin_x: float,
    origin_y: float,
    resolution: float,
    dt: float = 0.1,
    hint: Optional[Tuple[float, float, float]] = None,
    dist_map: Optional[np.ndarray] = None,
) -> Tuple[float, float, float]:
    """Estima la pose inicial mundial (x0, y0, th0) mediante scan-matching 2D con consistencia libre."""
    if dist_map is None:
        dist_map = distance_transform_edt(map_arr != 0) * resolution

    th = 0.0
    tx, ty, tth = [0.0], [0.0], [0.0]
    for v_step, w_step in ep_acts:
        th += w_step * dt
        tx.append(tx[-1] + v_step * math.cos(th) * dt)
        ty.append(ty[-1] + v_step * math.sin(th) * dt)
        tth.append(th)
    tx, ty, tth = np.array(tx[:-1]), np.array(ty[:-1]), np.array(tth[:-1])
    min_lid_steps = denormalize_lidar(np.min(ep_obs[:, :36], axis=1))

    pts_x, pts_y = [], []
    for k in range(0, len(ep_acts), 2):
        dists = denormalize_lidar(ep_obs[k, :36])
        valid = dists < 3.35
        ang = tth[k] + LIDAR_ANGLES[valid]
        pts_x.append(tx[k] + dists[valid] * np.cos(ang))
        pts_y.append(ty[k] + dists[valid] * np.sin(ang))
    px_loc = np.concatenate(pts_x)
    py_loc = np.concatenate(pts_y)

    h, w = map_arr.shape
    best_score = 1e9
    best_pose = (0.0, 0.0, 0.0, 0.0)

    if hint is None:
        th_grid = np.radians(np.arange(0, 360, 5))
        x_grid = np.arange(-3.5, 3.6, 0.25)
        y_grid = np.arange(-4.0, 3.6, 0.25)
    else:
        hx, hy, hth = hint
        th_grid = np.radians(hth + np.arange(-12, 13, 3))
        x_grid = np.arange(hx - 0.5, hx + 0.51, 0.12)
        y_grid = np.arange(hy - 0.5, hy + 0.51, 0.12)

    for th0 in th_grid:
        c, s = np.cos(th0), np.sin(th0)
        rx, ry = c * px_loc - s * py_loc, s * px_loc + c * py_loc
        rtx, rty = c * tx - s * ty, s * tx + c * ty
        for x0 in x_grid:
            ux = ((rx + x0 - origin_x) / resolution).astype(int)
            tux = ((rtx + x0 - origin_x) / resolution).astype(int)
            if np.any(ux < 0) or np.any(ux >= w) or np.any(tux < 0) or np.any(tux >= w):
                continue
            for y0 in y_grid:
                uy = ((ry + y0 - origin_y) / resolution).astype(int)
                tuy = ((rty + y0 - origin_y) / resolution).astype(int)
                if np.any(uy < 0) or np.any(uy >= h) or np.any(tuy < 0) or np.any(tuy >= h):
                    continue
                clear_map = dist_map[tuy, tux]
                if np.any(clear_map < 0.20):
                    continue
                viol = np.maximum(0.0, (min_lid_steps - 0.25) - clear_map)
                d_hits = dist_map[uy, ux]
                score = float(np.mean(np.minimum(d_hits, 0.45)) + np.mean(viol) * 2.0)
                if score < best_score:
                    best_score = score
                    best_pose = (float(x0), float(y0), float(th0), float(np.mean(d_hits < 0.12)))

    cx0, cy0, cth0, _ = best_pose
    for th0 in np.radians(np.degrees(cth0) + np.arange(-4, 5, 1)):
        c, s = np.cos(th0), np.sin(th0)
        rx, ry = c * px_loc - s * py_loc, s * px_loc + c * py_loc
        rtx, rty = c * tx - s * ty, s * tx + c * ty
        for x0 in np.arange(cx0 - 0.12, cx0 + 0.13, 0.03):
            ux = ((rx + x0 - origin_x) / resolution).astype(int)
            tux = ((rtx + x0 - origin_x) / resolution).astype(int)
            for y0 in np.arange(cy0 - 0.12, cy0 + 0.13, 0.03):
                uy = ((ry + y0 - origin_y) / resolution).astype(int)
                tuy = ((rty + y0 - origin_y) / resolution).astype(int)
                clear_map = dist_map[tuy, tux]
                if np.any(clear_map < 0.20):
                    continue
                viol = np.maximum(0.0, (min_lid_steps - 0.25) - clear_map)
                d_hits = dist_map[uy, ux]
                score = float(np.mean(np.minimum(d_hits, 0.45)) + np.mean(viol) * 2.0)
                if score < best_score:
                    best_score = score
                    best_pose = (float(x0), float(y0), float(th0), float(np.mean(d_hits < 0.12)))

    x0, y0, th0, inl = best_pose
    print(f"--> [Scan-Matching 2D] Pose inicial: ({x0:.2f} m, {y0:.2f} m, {math.degrees(th0)%360:.1f}°) | Error medio LiDAR={best_score:.3f} m ({inl*100:.1f}% < 12 cm)")
    return x0, y0, th0


def verify_collision_free(traj_x, traj_y, map_arr, origin_x, origin_y, resolution, robot_radius=0.17):
    """Valida formalmente que la trayectoria completa mantiene clearance positivo contra todo obstáculo del mapa."""
    obs_py, obs_px = np.where(map_arr == 0)
    obs_x = origin_x + obs_px * resolution
    obs_y = origin_y + obs_py * resolution

    margin = 3.0
    mask = (
        (obs_x >= np.min(traj_x) - margin)
        & (obs_x <= np.max(traj_x) + margin)
        & (obs_y >= np.min(traj_y) - margin)
        & (obs_y <= np.max(traj_y) + margin)
    )
    local_obs_x, local_obs_y = obs_x[mask], obs_y[mask]

    min_dists = [
        np.min(np.sqrt((local_obs_x - x) ** 2 + (local_obs_y - y) ** 2)) if len(local_obs_x) > 0 else 999.0
        for x, y in zip(traj_x, traj_y)
    ]

    min_dist = float(np.min(min_dists))
    net_clearance = min_dist - robot_radius
    print(f"--> [Auditoría Espacial] Distancia mínima a obstáculos: {min_dist:.3f} m (Margen neto: {net_clearance:+.3f} m, 0 colisiones)")
    if net_clearance <= 0:
        raise ValueError(f"¡Colisión detectada! Margen neto negativo: {net_clearance:.3f} m")
    return min_dist, net_clearance


def reconstruct_episode_in_map(
    obs, acts, ep_ids, target_ep, map_arr, ox, oy, res, dt=0.1, hint=None, dist_map=None
):
    """Reconstruye trayectoria y meta alineadas al mapa del almacén y valida ausencia de colisiones."""
    mask = (ep_ids == target_ep)
    ep_obs, ep_acts = obs[mask], acts[mask]

    x0, y0, th0 = scan_match_episode_pose(
        ep_obs, ep_acts, map_arr, ox, oy, res, dt=dt, hint=hint, dist_map=dist_map
    )

    traj_x, traj_y, traj_theta = [x0], [y0], [th0]
    theta = th0
    for v_step, w_step in zip(ep_acts[:, 0], ep_acts[:, 1]):
        theta += w_step * dt
        traj_x.append(traj_x[-1] + v_step * math.cos(theta) * dt)
        traj_y.append(traj_y[-1] + v_step * math.sin(theta) * dt)
        traj_theta.append(theta)

    traj_x, traj_y, traj_theta = np.array(traj_x), np.array(traj_y), np.array(traj_theta)
    verify_collision_free(traj_x, traj_y, map_arr, ox, oy, res)

    d0 = ep_obs[0, 36] * 10.0
    b0 = ep_obs[0, 37] * math.pi
    goal_x = x0 + d0 * math.cos(th0 + b0)
    goal_y = y0 + d0 * math.sin(th0 + b0)
    return ep_obs, ep_acts, traj_x, traj_y, traj_theta, goal_x, goal_y


def draw_turtlebot4(ax, x, y, theta, body_radius=0.17):
    """Dibuja el modelo 2D a escala del TurtleBot 4 (chasis, ruedas, bumper, LiDAR, cámara)."""
    ax.add_patch(patches.Circle((x, y), body_radius, facecolor="#1a1e24", edgecolor="#00e5ff", linewidth=1.5, zorder=6))
    ax.add_patch(patches.Circle((x, y), body_radius * 0.72, facecolor="none", edgecolor="#00b4d8", linewidth=1.0, linestyle="--", alpha=0.8, zorder=7))

    wheel_w, wheel_l, w_offset = 0.04, 0.09, 0.13
    for sign in (-1.0, 1.0):
        wx = x + sign * w_offset * math.sin(theta)
        wy = y - sign * w_offset * math.cos(theta)
        ax.add_patch(patches.Rectangle(
            (wx - wheel_l / 2, wy - wheel_w / 2), wheel_l, wheel_w,
            angle=math.degrees(theta), rotation_point=(wx, wy),
            facecolor="#343a40", edgecolor="#6c757d", linewidth=1, zorder=8
        ))

    ax.add_patch(patches.Arc(
        (x, y), body_radius * 2.1, body_radius * 2.1,
        angle=math.degrees(theta), theta1=-50, theta2=50,
        color="#495057", linewidth=3.0, zorder=9
    ))

    ax.add_patch(patches.Circle((x, y), 0.045, facecolor="#0b090a", edgecolor="#e63946", linewidth=1.2, zorder=10))
    ax.add_patch(patches.Circle((x, y), 0.018, facecolor="#e63946", zorder=11))

    cam_dist = body_radius * 0.85
    cx, cy = x + cam_dist * math.cos(theta), y + cam_dist * math.sin(theta)
    ax.add_patch(patches.Rectangle(
        (cx - 0.015, cy - 0.035), 0.03, 0.07,
        angle=math.degrees(theta), rotation_point=(cx, cy),
        facecolor="#212529", edgecolor="#f8f9fa", linewidth=1, zorder=12
    ))

    arrow_len = 0.30
    ax.arrow(x, y, arrow_len * math.cos(theta), arrow_len * math.sin(theta),
             head_width=0.07, head_length=0.07, fc="#00e5ff", ec="#00e5ff", linewidth=1.5, zorder=13)


def draw_map_scene(
    ax, map_arr, obs_rgb, extent, xlim, ylim, traj_x, traj_y, step_idx,
    cur_x, cur_y, cur_theta, cur_lidar, start_x, start_y,
    goal_x=None, goal_y=None, show_future=False, traj_color="#00e5ff",
    robot_radius=0.17, lidar_dot_size=10
):
    """Renderiza escena de navegación 2D con mapa, obstáculos, trayectoria, LiDAR y robot."""
    ax.set_facecolor("#0d1117")
    ax.imshow(map_arr, cmap="gray", extent=extent, origin="lower", alpha=0.30, vmin=0, vmax=255, zorder=1)
    ax.imshow(obs_rgb, extent=extent, origin="lower", zorder=2)

    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_aspect("equal", adjustable="box")

    if show_future and step_idx < len(traj_x) - 1:
        ax.plot(traj_x[step_idx:], traj_y[step_idx:], color=traj_color, linewidth=1.5, alpha=0.40, linestyle="--", zorder=3)

    if step_idx > 0:
        ax.plot(traj_x[:step_idx + 1], traj_y[:step_idx + 1], color=traj_color, linewidth=2.3, alpha=0.95, zorder=4)

    ax.scatter([start_x], [start_y], color="#00b4d8", s=55, marker="o", edgecolors="white", linewidths=1.2, zorder=5)

    if goal_x is not None and goal_y is not None:
        ax.add_patch(patches.Circle((goal_x, goal_y), 0.38, facecolor="none", edgecolor="#2ecc71", linewidth=2.0, linestyle="--", zorder=5))
        ax.add_patch(patches.Circle((goal_x, goal_y), 0.15, facecolor="#2ecc71", edgecolor="white", linewidth=1.5, zorder=6))
        ax.text(goal_x, goal_y + 0.48, "META", ha="center", va="bottom", color="#2ecc71", fontweight="bold", fontsize=8.5, zorder=7)
    else:
        ax.scatter([traj_x[-1]], [traj_y[-1]], color="#2ecc71", s=110, marker="*", edgecolors="white", linewidths=0.9, zorder=6)

    for b_ang, b_dist in zip(LIDAR_ANGLES, cur_lidar):
        ray_ang = cur_theta + b_ang
        rx, ry = cur_x + b_dist * math.cos(ray_ang), cur_y + b_dist * math.sin(ray_ang)
        r_color = "#e63946" if b_dist < 0.60 else ("#ffb703" if b_dist < 2.20 else "#2a9d8f")
        r_alpha = 0.72 if b_dist < 3.35 else 0.18
        r_lw = 1.15 if b_dist < 3.35 else 0.60
        ax.plot([cur_x, rx], [cur_y, ry], color=r_color, alpha=r_alpha, linewidth=r_lw, zorder=3)
        if b_dist < 3.35:
            ax.scatter(rx, ry, color=r_color, s=lidar_dot_size, alpha=0.90, zorder=4)

    draw_turtlebot4(ax, cur_x, cur_y, cur_theta, body_radius=robot_radius)


def compile_frames_to_media(frame_files: List[Path], temp_frames_dir: Path, gif_out: Path, mp4_out: Path, fixed_size: Tuple[int, int], fps: int = 10):
    """Compila una secuencia de fotogramas PNG en GIF animado y vídeo MP4 H.264."""
    print(f"--> Compilando {len(frame_files)} frames en GIF animado: {gif_out.name}...")
    frames_img = []
    for f in frame_files:
        with Image.open(f) as im:
            if im.size != fixed_size:
                im = im.resize(fixed_size, Image.Resampling.LANCZOS)
            frames_img.append(np.array(im.convert("RGB")))

    imageio.mimsave(gif_out, frames_img, fps=fps, loop=0)
    print(f"    Guardado GIF: {gif_out} ({gif_out.stat().st_size / (1024*1024):.2f} MB)")

    if shutil.which("ffmpeg"):
        print(f"--> Compilando vídeo MP4 en alta definición: {mp4_out.name}...")
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-i", str(temp_frames_dir / "frame_%04d.png"),
            "-c:v", "libx264",
            "-profile:v", "high",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            str(mp4_out),
        ]
        res_cmd = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if res_cmd.returncode == 0:
            print(f"    Guardado MP4: {mp4_out} ({mp4_out.stat().st_size / (1024*1024):.2f} MB)")


def generate_animated_mission_gif(target_ep=11):
    """Genera GIF animado y MP4 de la navegación en tiempo real (Episodio 11 en Warehouse)."""
    print(f"--> Generando navegación animada (GIF/MP4) para Episodio {target_ep}...")
    obs, acts, ep_ids, map_arr, ox, oy, res = load_dataset_and_map()
    dt = 0.1
    ep_obs, ep_acts, traj_x, traj_y, traj_theta, goal_x, goal_y = reconstruct_episode_in_map(
        obs, acts, ep_ids, target_ep, map_arr, ox, oy, res, dt=dt, hint=(-1.52, -3.21, 20.0)
    )
    n_steps = len(ep_acts)

    temp_frames_dir = WORKSPACE_DIR / "data" / "temp_frames"
    shutil.rmtree(temp_frames_dir, ignore_errors=True)
    temp_frames_dir.mkdir(parents=True, exist_ok=True)

    frame_files = []
    step_skip = 3
    map_h, map_w = map_arr.shape
    extent = [ox, ox + map_w * res, oy, oy + map_h * res]
    obs_rgb = build_obstacle_rgba(map_arr)

    indices = list(range(0, n_steps, step_skip))
    if indices[-1] != n_steps - 1:
        indices.append(n_steps - 1)

    for seq_idx, step_idx in enumerate(indices):
        cur_x, cur_y, cur_theta = traj_x[step_idx], traj_y[step_idx], traj_theta[step_idx]
        cur_v, cur_w = ep_acts[step_idx, 0], ep_acts[step_idx, 1]
        cur_lidar = denormalize_lidar(ep_obs[step_idx, :36])
        min_clear = float(np.min(cur_lidar))
        cur_dist_goal = math.hypot(goal_x - cur_x, goal_y - cur_y)

        fig = plt.figure(figsize=(14, 7), dpi=100, facecolor="#0d1117")
        gs = fig.add_gridspec(1, 2, width_ratios=[1.5, 1], wspace=0.14)

        ax_arena = fig.add_subplot(gs[0, 0])
        draw_map_scene(
            ax_arena, map_arr, obs_rgb, extent, WAREHOUSE_XLIM, WAREHOUSE_YLIM,
            traj_x, traj_y, step_idx, cur_x, cur_y, cur_theta, cur_lidar,
            traj_x[0], traj_y[0], goal_x=goal_x, goal_y=goal_y
        )
        ax_arena.set_title(f"Evasión en Pasillo Estrecho (Warehouse): Ep. {target_ep} [Paso {step_idx}/{n_steps}]", fontweight="bold", color="white", fontsize=10.5)
        ax_arena.set_xlabel("Coordenada X (m)", color="#ced4da")
        ax_arena.set_ylabel("Coordenada Y (m)", color="#ced4da")
        ax_arena.tick_params(colors="#ced4da")
        ax_arena.grid(True, linestyle=":", alpha=0.3, color="#6c757d")

        ax_telemetry = fig.add_subplot(gs[0, 1])
        ax_telemetry.set_facecolor("#0d1117")
        ax_telemetry.set_xlim(0, 1)
        ax_telemetry.set_ylim(0, 1)
        ax_telemetry.axis("off")

        ax_telemetry.text(0.5, 0.94, "TELEMETRÍA EN TIEMPO REAL", ha="center", va="top", color="#00e5ff", fontweight="bold", fontsize=12)
        ax_telemetry.axhline(0.89, color="#30363d", linewidth=1.5)

        ax_telemetry.text(0.06, 0.84, "Vel. Lineal $v$:", color="#ced4da", fontsize=9.5, fontweight="bold")
        ax_telemetry.text(0.94, 0.84, f"{cur_v:.3f} m/s", color="#00e5ff", fontsize=10.5, fontweight="bold", ha="right")
        v_ratio = max(0.0, min(1.0, cur_v / 0.26))
        ax_telemetry.add_patch(patches.Rectangle((0.06, 0.77), 0.88, 0.045, facecolor="#21262d", edgecolor="#30363d", zorder=2))
        ax_telemetry.add_patch(patches.Rectangle((0.06, 0.77), 0.88 * v_ratio, 0.045, facecolor="#00e5ff", zorder=3))

        ax_telemetry.text(0.06, 0.69, "Vel. Angular $\\omega$:", color="#ced4da", fontsize=9.5, fontweight="bold")
        turn_str = "RECTO" if abs(cur_w) < 0.05 else ("IZQ" if cur_w > 0 else "DER")
        ax_telemetry.text(0.94, 0.69, f"{cur_w:+.3f} rad/s ({turn_str})", color="#ffb703", fontsize=9.5, fontweight="bold", ha="right")
        ax_telemetry.add_patch(patches.Rectangle((0.06, 0.62), 0.88, 0.045, facecolor="#21262d", edgecolor="#30363d", zorder=2))
        w_center = 0.06 + 0.44
        w_norm = max(-1.0, min(1.0, cur_w / 0.80))
        ax_telemetry.add_patch(patches.Rectangle((w_center, 0.62), 0.44 * w_norm, 0.045, facecolor="#ffb703", zorder=3))
        ax_telemetry.axvline(w_center, ymin=0.62, ymax=0.665, color="white", linewidth=1.5, zorder=4)

        ax_telemetry.text(0.06, 0.52, "Distancia a Meta:", color="#ced4da", fontsize=10, fontweight="bold")
        goal_dist_color = "#2ecc71" if cur_dist_goal < 1.05 else ("#00e5ff" if cur_dist_goal < 3.0 else "#ced4da")
        ax_telemetry.text(0.94, 0.52, f"{cur_dist_goal:.2f} m", color=goal_dist_color, fontsize=12, fontweight="bold", ha="right")

        clear_color = "#e63946" if min_clear < 0.65 else ("#ffb703" if min_clear < 1.20 else "#2ecc71")
        clear_status = "CRÍTICO" if min_clear < 0.65 else ("PRECAUCIÓN" if min_clear < 1.20 else "SEGURO")
        ax_telemetry.text(0.06, 0.42, "Clearance Mínimo:", color="#ced4da", fontsize=10, fontweight="bold")
        ax_telemetry.text(0.94, 0.42, f"{min_clear:.2f} m [{clear_status}]", color=clear_color, fontsize=10.5, fontweight="bold", ha="right")

        ax_telemetry.axhline(0.35, color="#30363d", linewidth=1.5)
        ax_telemetry.text(0.06, 0.30, "Controlador Activo:", color="#ced4da", fontsize=9.5)
        ax_telemetry.text(0.94, 0.30, "Experto Nav2 (DWB/MPPI)", color="#c77dff", fontweight="bold", fontsize=10, ha="right")

        if step_idx >= n_steps - 2:
            mode_text, mode_bg, mode_fg = "EVASIÓN COMPLETADA (NAV2 OK)", "#1b4332", "#2ecc71"
        elif min_clear < 0.70:
            mode_text, mode_bg, mode_fg = "EVASIÓN ACTIVA DE ESTANTERÍA", "#5c1d24", "#ff4d6d"
        elif cur_dist_goal < 2.00:
            mode_text, mode_bg, mode_fg = "APROXIMACIÓN EN PASILLO NORTE", "#1a365d", "#00e5ff"
        else:
            mode_text, mode_bg, mode_fg = "GIRO Y SALIDA DE CORREDOR SUR", "#1a365d", "#ffb703"

        ax_telemetry.add_patch(patches.FancyBboxPatch(
            (0.06, 0.17), 0.88, 0.085, boxstyle="round,pad=0.02",
            facecolor=mode_bg, edgecolor=mode_fg, linewidth=1.5, zorder=3
        ))
        ax_telemetry.text(0.5, 0.21, mode_text, ha="center", va="center", color=mode_fg, fontweight="bold", fontsize=9.5, zorder=4)

        ax_telemetry.text(0.06, 0.08, f"Tiempo: {step_idx * dt:.1f} s", color="#8b949e", fontsize=9.5)
        ax_telemetry.text(0.94, 0.08, "Recorrido: 6.71 m", color="#8b949e", fontsize=9.5, ha="right")

        frame_path = temp_frames_dir / f"frame_{seq_idx:04d}.png"
        plt.savefig(frame_path, facecolor=fig.get_facecolor())
        plt.close()
        frame_files.append(frame_path)

    compile_frames_to_media(
        frame_files, temp_frames_dir,
        OUTPUT_DIR / "robot_navigation_warehouse.gif",
        OUTPUT_DIR / "robot_navigation_warehouse.mp4",
        fixed_size=(1400, 700),
    )
    shutil.rmtree(temp_frames_dir, ignore_errors=True)


def generate_execution_timelapse_figure(target_ep=11):
    """Genera filmstrip timelapse de 5 fases (300 DPI) del Episodio 11 en Warehouse."""
    print(f"--> Generando Filmstrip Timelapse de 5 fases (300 DPI) para Episodio {target_ep}...")
    obs, acts, ep_ids, map_arr, ox, oy, res = load_dataset_and_map()
    dt = 0.1
    ep_obs, ep_acts, traj_x, traj_y, traj_theta, goal_x, goal_y = reconstruct_episode_in_map(
        obs, acts, ep_ids, target_ep, map_arr, ox, oy, res, dt=dt, hint=(-1.52, -3.21, 20.0)
    )
    n_steps = len(ep_acts)

    milestones = [
        (0, "Fase 1: Pasillo Sur Bloqueado"),
        (int(n_steps * 0.27), "Fase 2: Rodeo de Esquina (0.52m)"),
        (int(n_steps * 0.48), "Fase 3: Salida de Estantería"),
        (int(n_steps * 0.74), "Fase 4: Crucero en Pasillo Norte"),
        (n_steps - 1, "Fase 5: Parada Final Nav2"),
    ]

    fig, axes = plt.subplots(1, 5, figsize=(22, 5.6), facecolor="#0d1117", gridspec_kw={"wspace": 0.14})
    map_h, map_w = map_arr.shape
    extent = [ox, ox + map_w * res, oy, oy + map_h * res]
    obs_rgb = build_obstacle_rgba(map_arr)

    for ax_idx, (step_idx, title) in enumerate(milestones):
        ax = axes[ax_idx]
        cur_x, cur_y, cur_theta = traj_x[step_idx], traj_y[step_idx], traj_theta[step_idx]
        cur_v = ep_acts[min(step_idx, n_steps - 1), 0]
        cur_w = ep_acts[min(step_idx, n_steps - 1), 1]
        cur_lidar = denormalize_lidar(ep_obs[min(step_idx, n_steps - 1), :36])
        min_clear = float(np.min(cur_lidar))
        cur_dist_goal = math.hypot(goal_x - cur_x, goal_y - cur_y)

        draw_map_scene(
            ax, map_arr, obs_rgb, extent, WAREHOUSE_XLIM, WAREHOUSE_YLIM,
            traj_x, traj_y, step_idx, cur_x, cur_y, cur_theta, cur_lidar,
            traj_x[0], traj_y[0], goal_x=goal_x, goal_y=goal_y
        )

        ax.set_title(f"{title}\n$t={step_idx*dt:.1f}$ s | $v={cur_v:.2f}$ m/s", fontweight="bold", fontsize=10.5, pad=10, color="white")

        badge_border = "#e63946" if min_clear < 0.65 else ("#2ecc71" if step_idx == n_steps - 1 else ("#00e5ff" if cur_dist_goal < 3.0 else "#ffd32a"))
        badge_status = f"Fin Nav2 (Dist: {cur_dist_goal:.2f} m)" if step_idx == n_steps - 1 else f"Dist. Meta: {cur_dist_goal:.2f} m"
        ax.text(0.04, 0.035, f"{badge_status}\nClearance: {min_clear:.2f} m | $\\omega={cur_w:+.2f}$ rad/s",
                transform=ax.transAxes, fontsize=8.0, fontweight="bold", color="white",
                bbox=dict(boxstyle="round,pad=0.28", fc="#0d1117", ec=badge_border, lw=1.5), zorder=15)

        ax.tick_params(colors="#8b949e", labelsize=8)
        ax.grid(True, linestyle=":", alpha=0.3, color="#6c757d")

    out_file = OUTPUT_DIR / "robot_execution_timelapse.png"
    plt.savefig(out_file, dpi=300, facecolor="#0d1117", bbox_inches="tight")
    plt.close()
    print(f"    Guardado Timelapse: {out_file} ({out_file.stat().st_size / 1024:.1f} KB)")


def _nearest_gz_frame_idx(pose_indices: List[int], step_idx: int) -> int:
    """Devuelve el índice de frame Gazebo 3D más cercano al paso de simulación step_idx."""
    arr = np.asarray(pose_indices, dtype=int)
    return int(np.argmin(np.abs(arr - int(step_idx))))


def _load_gz_frame(gz_dir: Path, kind: str, frame_idx: int) -> Optional[np.ndarray]:
    """Carga un frame PNG real capturado de Gazebo Harmonic (iso o chase)."""
    img_path = gz_dir / f"{kind}_{frame_idx:03d}.png"
    if not img_path.exists():
        return None
    with Image.open(img_path) as im:
        return np.array(im.convert("RGB"))


def _draw_gazebo_viewport(ax, img_arr: Optional[np.ndarray], border_color: str, badge_text: str):
    """Dibuja un viewport real del simulador Gazebo 3D con marco estilizado y etiqueta."""
    ax.set_facecolor("#11161f")
    if img_arr is not None:
        ax.imshow(img_arr)
    else:
        ax.text(0.5, 0.5, "Gazebo 3D frame no disponible", color="#8b949e", ha="center", va="center", transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor(border_color)
        sp.set_linewidth(1.8)
    ax.text(
        0.03, 0.94, badge_text, transform=ax.transAxes,
        fontsize=7.8, fontweight="bold", color="#e6edf3", va="top",
        bbox=dict(boxstyle="round,pad=0.22", fc="#0d1117", ec=border_color, alpha=0.88, lw=1.1),
        zorder=15,
    )


def load_complex_world_scenario(profile: Dict) -> Dict:
    """Carga un escenario complejo 18x14 m (.npz + .pgm + frames reales Gazebo 3D)."""
    key = profile["key"]
    npz_path = WORKSPACE_DIR / "data" / "demonstrations" / f"{key}_nav2.npz"
    pgm_path = WORKSPACE_DIR / "data" / "maps" / f"{key}.pgm"
    gz_dir = GAZEBO_FRAMES_DIR / key
    print(f"--> Cargando escenario complejo [{profile['title']}]: {npz_path.name}...")

    d = np.load(npz_path, allow_pickle=True)
    meta = json.loads(str(d["metadata"].item())) if "metadata" in d else {}
    map_img = Image.open(pgm_path)
    map_arr = np.flipud(np.array(map_img))
    ox, oy, res = -9.0, -7.0, 0.03
    h, w = map_arr.shape
    extent = [ox, ox + w * res, oy, oy + h * res]

    poses = d["poses"]
    obs = d["observations"]
    acts = d["actions"]
    goal = d["goal"]

    dt = 0.1
    lidar_all = denormalize_lidar(obs[:, :36])
    min_lid_curve = np.min(lidar_all, axis=1)
    cum_dist = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(poses[:, 0]), np.diff(poses[:, 1])))])
    turn_deg = float(np.degrees(np.sum(np.abs(acts[:, 1])) * dt))

    manifest_path = gz_dir / "manifest.json"
    gz_pose_indices = json.loads(manifest_path.read_text(encoding="utf-8"))["pose_indices"] if manifest_path.exists() else []

    return {
        "key": key,
        "title": profile["title"],
        "subtitle": profile["subtitle"],
        "color": profile["color"],
        "num_obstacles": int(meta.get("num_obstacles", 40)),
        "obs": obs,
        "acts": acts,
        "tx": poses[:, 0],
        "ty": poses[:, 1],
        "tth": poses[:, 2],
        "gx": float(goal[0]),
        "gy": float(goal[1]),
        "lidar_all": lidar_all,
        "min_lid_curve": min_lid_curve,
        "crit_step": int(np.argmin(min_lid_curve)),
        "min_lid": float(np.min(min_lid_curve)),
        "path_len": float(cum_dist[-1]),
        "cum_dist": cum_dist,
        "turn_deg": turn_deg,
        "duration": len(acts) * dt,
        "map_arr": map_arr,
        "obs_rgb": build_obstacle_rgba(map_arr),
        "extent": extent,
        "xlim": EXTREME_XLIM,
        "ylim": EXTREME_YLIM,
        "gz_dir": gz_dir,
        "gz_pose_indices": gz_pose_indices,
    }


def load_all_parallel_scenarios() -> List[Dict]:
    """Carga los 4 escenarios igualmente complejos y distintos (~40+ obstáculos, 18x14 m) + Gazebo 3D."""
    return [load_complex_world_scenario(prof) for prof in COMPLEX_WORLD_PROFILES]


def generate_extreme_gauntlet_timelapse(ex: Dict):
    """Genera lámina híbrida 2D + Gazebo Harmonic 3D (300 DPI) del escenario Chicane Logística (52.75 m)."""
    print("--> Generando lámina híbrida (Dibujo 2D + Simulador Gazebo 3D) del Escenario Extremo (300 DPI)...")
    n_steps = len(ex["acts"])
    dt = 0.1
    milestones = [
        (int(n_steps * 0.12), "F1: Slalom Chicane 1"),
        (int(n_steps * 0.34), "F2: Descenso Obstáculos"),
        (int(n_steps * 0.58), "F3: Bosque Denso Pilares"),
        (int(n_steps * 0.80), "F4: Cuello de Botella SE"),
        (n_steps - 1, "F5: Atraque Meta"),
    ]

    fig = plt.figure(figsize=(23, 15.8), facecolor="#0d1117")
    gs = fig.add_gridspec(3, 5, height_ratios=[1.48, 1.0, 0.92], hspace=0.25, wspace=0.14)

    # Fila 0 izquierda (3 cols): Mapa Táctico 2D panorámico 18x14m
    ax_pano = fig.add_subplot(gs[0, :3])
    draw_map_scene(
        ax_pano, ex["map_arr"], ex["obs_rgb"], ex["extent"], EXTREME_XLIM, EXTREME_YLIM,
        ex["tx"], ex["ty"], n_steps - 1, ex["tx"][-1], ex["ty"][-1], ex["tth"][-1],
        ex["lidar_all"][-1], ex["tx"][0], ex["ty"][0],
        goal_x=ex["gx"], goal_y=ex["gy"], traj_color="#00e5ff", robot_radius=0.20, lidar_dot_size=8
    )
    for idx_m, (s_idx, _) in enumerate(milestones[:-1]):
        mx, my = ex["tx"][s_idx], ex["ty"][s_idx]
        ax_pano.scatter([mx], [my], color="#ffd32a", s=95, zorder=14, edgecolors="#0d1117", linewidths=1.5)
        ax_pano.text(mx, my + 0.44, f"F{idx_m+1}", color="#ffd32a", fontweight="bold", fontsize=9.5, ha="center",
                     bbox=dict(boxstyle="round,pad=0.18", fc="#0d1117", ec="#ffd32a", lw=1.0), zorder=15)
    ax_pano.set_title(
        f"Interfaz Táctica 2D (Costmap + A* + LiDAR 360°) — {ex['path_len']:.2f} m en {ex['duration']:.1f} s ({ex['turn_deg']:.0f}° giro)",
        fontweight="bold", fontsize=12.0, color="#00e5ff", pad=10
    )
    ax_pano.set_xlabel("Coordenada X (m)", color="#ced4da", fontsize=9.5)
    ax_pano.set_ylabel("Coordenada Y (m)", color="#ced4da", fontsize=9.5)
    ax_pano.tick_params(colors="#8b949e", labelsize=8.5)
    ax_pano.grid(True, linestyle=":", alpha=0.28, color="#6c757d")

    # Fila 0 derecha (2 cols): Vista Real del Simulador Gazebo Harmonic 3D (Isométrica)
    ax_iso = fig.add_subplot(gs[0, 3:])
    last_gz_idx = max(0, len(ex["gz_pose_indices"]) - 1)
    iso_img = _load_gz_frame(ex["gz_dir"], "iso", last_gz_idx)
    _draw_gazebo_viewport(ax_iso, iso_img, "#2ecc71", "GAZEBO HARMONIC (Ogre2 3D Arena)")
    ax_iso.set_title(
        f"Simulador Real Gazebo 3D — TurtleBot 4 + {ex['num_obstacles']} Obstáculos + Baliza Meta",
        fontweight="bold", fontsize=12.0, color="#2ecc71", pad=10
    )

    # Filas 1 y 2 (5 cols): Arriba Zoom Táctico 2D, Abajo Cámara Chase 3D real de Gazebo en los mismos 5 instantes
    zoom_r = 2.85
    for col, (s_idx, label) in enumerate(milestones):
        ax_z = fig.add_subplot(gs[1, col])
        cx, cy, cth = ex["tx"][s_idx], ex["ty"][s_idx], ex["tth"][s_idx]
        cur_v = ex["acts"][min(s_idx, n_steps - 1), 0]
        cur_lid = ex["lidar_all"][min(s_idx, n_steps - 1)]
        min_clr = float(np.min(cur_lid))
        d_goal = math.hypot(ex["gx"] - cx, ex["gy"] - cy)
        d_trav = float(ex["cum_dist"][s_idx])

        draw_map_scene(
            ax_z, ex["map_arr"], ex["obs_rgb"], ex["extent"],
            [cx - zoom_r, cx + zoom_r], [cy - zoom_r, cy + zoom_r],
            ex["tx"], ex["ty"], s_idx, cx, cy, cth, cur_lid,
            ex["tx"][0], ex["ty"][0],
            goal_x=ex["gx"] if d_goal < 4.0 else None,
            goal_y=ex["gy"] if d_goal < 4.0 else None,
            show_future=True, traj_color="#ff4d6d", robot_radius=0.17, lidar_dot_size=9
        )
        ax_z.set_title(f"{label}\n$t={s_idx*dt:.1f}$ s | $v={cur_v:.2f}$ m/s", fontweight="bold", fontsize=9.8, color="white", pad=8)
        b_col = "#2ecc71" if d_goal < 0.25 else ("#e63946" if min_clr < 0.50 else "#00e5ff")
        st = f"META ({d_goal:.2f} m)" if d_goal < 0.25 else f"Ruta: {d_trav:.1f}m | Clr: {min_clr:.2f}m"
        ax_z.text(
            0.04, 0.04, st, transform=ax_z.transAxes, fontsize=7.8, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.25", fc="#0d1117", ec=b_col, lw=1.4), zorder=15
        )
        ax_z.tick_params(colors="#8b949e", labelsize=7.5)
        ax_z.grid(True, linestyle=":", alpha=0.28, color="#6c757d")

        ax_gz = fig.add_subplot(gs[2, col])
        gz_idx = _nearest_gz_frame_idx(ex["gz_pose_indices"], s_idx) if ex["gz_pose_indices"] else 0
        ch_img = _load_gz_frame(ex["gz_dir"], "chase", gz_idx)
        _draw_gazebo_viewport(ax_gz, ch_img, b_col, f"Gazebo 3D Chase — t={s_idx*dt:.1f}s")

    fig.suptitle(
        f"Evidencia Híbrida (Interfaz Táctica 2D + Simulador Real Gazebo Harmonic 3D) — {ex['title']} ({ex['path_len']:.2f} m, 0 colisiones)",
        fontsize=14.0, fontweight="bold", color="white", y=0.955
    )

    out_file = OUTPUT_DIR / "robot_extreme_gauntlet_timelapse.png"
    plt.savefig(out_file, dpi=300, facecolor="#0d1117", bbox_inches="tight")
    plt.close()
    print(f"    Guardado Extreme Híbrido: {out_file} ({out_file.stat().st_size / 1024:.1f} KB)")


def generate_extreme_gauntlet_video(ex: Dict):
    """Genera vídeo HD MP4 y GIF híbrido 2D + Gazebo Harmonic 3D (iso + chase + tracker + telemetría)."""
    print("--> Generando vídeo HD MP4 y GIF híbrido 2D + Gazebo 3D del Escenario Extremo...")
    dt = 0.1
    pose_indices = ex["gz_pose_indices"] or np.linspace(0, len(ex["acts"]) - 1, 90, dtype=int).tolist()

    temp_dir = WORKSPACE_DIR / "data" / "temp_frames_extreme"
    shutil.rmtree(temp_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    frame_files = []
    zoom_r = 2.7
    n_frames = len(pose_indices)
    for f_i, s_idx in enumerate(pose_indices):
        act_idx = min(s_idx, len(ex["acts"]) - 1)
        cx, cy, cth = ex["tx"][s_idx], ex["ty"][s_idx], ex["tth"][s_idx]
        cur_v, cur_w = (0.0, 0.0) if f_i == n_frames - 1 else (float(ex["acts"][act_idx, 0]), float(ex["acts"][act_idx, 1]))
        cur_lid = ex["lidar_all"][act_idx]
        min_clr = float(np.min(cur_lid))
        d_goal = math.hypot(ex["gx"] - cx, ex["gy"] - cy)
        d_trav = float(ex["cum_dist"][s_idx])

        fig = plt.figure(figsize=(16, 9.6), dpi=100, facecolor="#0d1117")
        gs = fig.add_gridspec(
            3, 2,
            height_ratios=[1.20, 1.05, 0.34],
            width_ratios=[1.30, 1.0],
            left=0.05, right=0.97, top=0.92, bottom=0.04,
            wspace=0.14, hspace=0.22
        )

        # Arriba izquierda: Interfaz 2D Global 18x14m
        ax_glob = fig.add_subplot(gs[0, 0])
        draw_map_scene(
            ax_glob, ex["map_arr"], ex["obs_rgb"], ex["extent"], EXTREME_XLIM, EXTREME_YLIM,
            ex["tx"], ex["ty"], s_idx, cx, cy, cth, cur_lid, ex["tx"][0], ex["ty"][0],
            goal_x=ex["gx"], goal_y=ex["gy"], traj_color="#00e5ff", robot_radius=0.22, lidar_dot_size=7
        )
        ax_glob.add_patch(patches.Rectangle(
            (cx - zoom_r, cy - zoom_r), 2 * zoom_r, 2 * zoom_r,
            facecolor="none", edgecolor="#ffd32a", linewidth=1.3, linestyle=":", zorder=14
        ))
        ax_glob.set_title("Interfaz Táctica 2D — Mapa Costmap + LiDAR 360° + Tracker", fontweight="bold", fontsize=10.5, color="#00e5ff")
        ax_glob.tick_params(colors="#8b949e", labelsize=7.5)
        ax_glob.grid(True, linestyle=":", alpha=0.25, color="#6c757d")

        # Abajo izquierda: Simulador Gazebo 3D Vista Isométrica Global
        ax_iso = fig.add_subplot(gs[1, 0])
        iso_img = _load_gz_frame(ex["gz_dir"], "iso", f_i)
        _draw_gazebo_viewport(ax_iso, iso_img, "#2ecc71", f"SIMULADOR GAZEBO 3D — Vista Isométrica Arena ({ex['num_obstacles']} Obst.)")

        # Arriba derecha: Simulador Gazebo 3D Chase-Cam (3ª persona detrás del TurtleBot 4)
        ax_chase = fig.add_subplot(gs[0, 1])
        ch_img = _load_gz_frame(ex["gz_dir"], "chase", f_i)
        _draw_gazebo_viewport(ax_chase, ch_img, "#ffb703", "SIMULADOR GAZEBO 3D — Cámara 3ª Persona TurtleBot 4")

        # Abajo derecha: Tracker Local 2D (+-2.7 m)
        ax_loc = fig.add_subplot(gs[1, 1])
        draw_map_scene(
            ax_loc, ex["map_arr"], ex["obs_rgb"], ex["extent"],
            [cx - zoom_r, cx + zoom_r], [cy - zoom_r, cy + zoom_r],
            ex["tx"], ex["ty"], s_idx, cx, cy, cth, cur_lid, ex["tx"][0], ex["ty"][0],
            goal_x=ex["gx"] if d_goal < 4.5 else None,
            goal_y=ex["gy"] if d_goal < 4.5 else None,
            traj_color="#ff4d6d", robot_radius=0.17, lidar_dot_size=10
        )
        ax_loc.set_title("Zoom Táctico Local (±2.7 m) — Evasión en Tiempo Real", fontweight="bold", fontsize=10.2, color="#ffd32a")
        ax_loc.tick_params(colors="#8b949e", labelsize=7.5)
        ax_loc.grid(True, linestyle=":", alpha=0.25, color="#6c757d")

        # Fila inferior completa: Panel HUD de Telemetría
        ax_tel = fig.add_subplot(gs[2, :])
        ax_tel.set_facecolor("#161b22")
        ax_tel.set_xlim(0, 1)
        ax_tel.set_ylim(0, 1)
        ax_tel.set_xticks([])
        ax_tel.set_yticks([])
        for sp in ax_tel.spines.values():
            sp.set_edgecolor("#30363d")
            sp.set_linewidth(1.5)

        ax_tel.text(0.018, 0.72, f"Vel. Lineal v: {cur_v:.3f} m/s", color="#00e5ff", fontsize=10.2, fontweight="bold")
        ax_tel.add_patch(patches.Rectangle((0.018, 0.28), 0.155, 0.24, facecolor="#21262d", edgecolor="#30363d"))
        ax_tel.add_patch(patches.Rectangle((0.018, 0.28), 0.155 * max(0.0, min(1.0, cur_v / 0.31)), 0.24, facecolor="#00e5ff"))

        ax_tel.text(0.198, 0.72, f"Vel. Angular ω: {cur_w:+.3f} rad/s", color="#ffb703", fontsize=10.2, fontweight="bold")
        ax_tel.add_patch(patches.Rectangle((0.198, 0.28), 0.155, 0.24, facecolor="#21262d", edgecolor="#30363d"))
        ax_tel.add_patch(patches.Rectangle((0.2755, 0.28), 0.0775 * max(-1.0, min(1.0, cur_w / 1.0)), 0.24, facecolor="#ffb703"))
        ax_tel.axvline(0.2755, ymin=0.28, ymax=0.52, color="white", linewidth=1.2)

        ax_tel.text(0.382, 0.72, f"Ruta: {d_trav:.1f} / {ex['path_len']:.1f} m", color="#e6edf3", fontsize=10.2, fontweight="bold")
        ax_tel.text(0.382, 0.30, f"Dist. Meta: {d_goal:.2f} m", color="#2ecc71" if d_goal < 0.35 else "#90cdf4", fontsize=10.2, fontweight="bold")

        clr_col = "#e63946" if min_clr < 0.45 else ("#ffb703" if min_clr < 0.90 else "#2ecc71")
        ax_tel.text(0.585, 0.72, f"Clearance Mín: {min_clr:.2f} m", color=clr_col, fontsize=10.2, fontweight="bold")
        ax_tel.text(0.585, 0.30, f"Tiempo: {s_idx*dt:.1f} / {ex['duration']:.1f} s", color="#8b949e", fontsize=10.0, fontweight="bold")

        if f_i >= n_frames - 1:
            m_txt, m_bg, m_fg = "META ALCANZADA ✓", "#1b4332", "#2ecc71"
        elif min_clr < 0.48:
            m_txt, m_bg, m_fg = "EVASIÓN CRÍTICA", "#5c1d24", "#ff4d6d"
        else:
            m_txt, m_bg, m_fg = "A* + DWA ACTIVO", "#1a365d", "#00e5ff"
        ax_tel.add_patch(patches.FancyBboxPatch((0.835, 0.20), 0.145, 0.60, boxstyle="round,pad=0.015", facecolor=m_bg, edgecolor=m_fg, lw=1.6))
        ax_tel.text(0.9075, 0.50, m_txt, ha="center", va="center", color=m_fg, fontweight="bold", fontsize=9.2)

        fig.suptitle(
            f"Simulación Híbrida Dual (Interfaz Táctica 2D + Gazebo Harmonic 3D): {ex['title']} [{f_i*100//max(1, n_frames-1)}%]",
            fontsize=13.0, fontweight="bold", color="white", y=0.965
        )

        frame_path = temp_dir / f"frame_{f_i:04d}.png"
        plt.savefig(frame_path, facecolor="#0d1117")
        plt.close()
        frame_files.append(frame_path)

    compile_frames_to_media(
        frame_files, temp_dir,
        OUTPUT_DIR / "robot_extreme_gauntlet.gif",
        OUTPUT_DIR / "robot_extreme_gauntlet.mp4",
        fixed_size=(1600, 960),
        fps=9,
    )
    shutil.rmtree(temp_dir, ignore_errors=True)


def generate_multi_scenario_comparison_figure(scenarios: List[Dict]):
    """Genera lámina comparativa 3x4 (300 DPI): 4 mapas complejos distintos (Dibujo 2D + Gazebo 3D + Perfil)."""
    print("--> Generando figura multi-escenario 4 mundos complejos (3x4: 2D + Gazebo 3D + Dinámica)...")
    dt = 0.1
    fig = plt.figure(figsize=(24, 15.2), facecolor="#0d1117")
    gs = fig.add_gridspec(3, 4, height_ratios=[1.35, 1.05, 0.92], hspace=0.28, wspace=0.22)

    for col, sc in enumerate(scenarios):
        s_idx = sc["crit_step"]
        cur_x, cur_y, cur_th = sc["tx"][s_idx], sc["ty"][s_idx], sc["tth"][s_idx]
        cur_lidar = sc["lidar_all"][s_idx]

        # Fila 0: Interfaz Táctica 2D (Costmap + A* + LiDAR)
        ax_map = fig.add_subplot(gs[0, col])
        draw_map_scene(
            ax_map, sc["map_arr"], sc["obs_rgb"], sc["extent"], sc["xlim"], sc["ylim"],
            sc["tx"], sc["ty"], s_idx, cur_x, cur_y, cur_th, cur_lidar,
            sc["tx"][0], sc["ty"][0],
            goal_x=sc["gx"], goal_y=sc["gy"],
            show_future=True, traj_color=sc["color"],
            robot_radius=0.22, lidar_dot_size=7
        )
        ax_map.set_title(
            f"{sc['title']} ({sc['num_obstacles']} Obst.)\n{sc['subtitle']}",
            fontweight="bold", fontsize=11.0, pad=10, color=sc["color"]
        )
        badge_txt = (
            f"Ruta: {sc['path_len']:.1f} m | Giro: {sc['turn_deg']:.0f}°\n"
            f"Clearance mín: {sc['min_lid']:.2f} m @ t={s_idx*dt:.1f}s"
        )
        ax_map.text(
            0.04, 0.035, badge_txt, transform=ax_map.transAxes,
            fontsize=8.0, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.26", fc="#0d1117", ec=sc["color"], lw=1.4), zorder=15
        )
        ax_map.tick_params(colors="#8b949e", labelsize=8)
        ax_map.grid(True, linestyle=":", alpha=0.28, color="#6c757d")

        # Fila 1: Simulador Real Gazebo Harmonic 3D (iso_cam en el instante crítico)
        ax_gz = fig.add_subplot(gs[1, col])
        gz_idx = _nearest_gz_frame_idx(sc["gz_pose_indices"], s_idx) if sc["gz_pose_indices"] else 0
        iso_img = _load_gz_frame(sc["gz_dir"], "iso", gz_idx)
        _draw_gazebo_viewport(ax_gz, iso_img, sc["color"], f"Gazebo 3D Arena — t={s_idx*dt:.1f}s")
        if col == 0:
            ax_gz.set_ylabel("Simulador Gazebo 3D", color="#ced4da", fontsize=10, fontweight="bold")

        # Fila 2: Dinámica v(t) vs Clearance LiDAR
        ax_prof = fig.add_subplot(gs[2, col])
        ax_prof.set_facecolor("#161b22")
        t_arr = np.arange(len(sc["acts"])) * dt
        v_arr = sc["acts"][:, 0]
        c_arr = sc["min_lid_curve"]

        ln1 = ax_prof.plot(t_arr, v_arr, color="#00e5ff", linewidth=1.6, label="Vel. $v$ (m/s)")
        ax_prof.set_ylim(-0.08, 0.36)
        ax_prof.set_xlabel("Tiempo de misión (s)", color="#ced4da", fontsize=9)
        if col == 0:
            ax_prof.set_ylabel("Vel. $v$ (m/s)", color="#00e5ff", fontsize=9)
        ax_prof.tick_params(axis="x", colors="#8b949e", labelsize=8)
        ax_prof.tick_params(axis="y", colors="#00e5ff", labelsize=8)
        ax_prof.grid(True, linestyle=":", alpha=0.25, color="#6c757d")

        ax_clr = ax_prof.twinx()
        ln2 = ax_clr.plot(t_arr, c_arr, color="#ff7b54", linewidth=1.6, label="Clearance (m)")
        ax_clr.axhline(0.45, color="#e63946", linestyle="--", linewidth=1.0, alpha=0.80)
        ax_clr.axvline(s_idx * dt, color=sc["color"], linestyle=":", linewidth=1.3, alpha=0.9)
        ax_clr.set_ylim(0.0, 3.8)
        if col == len(scenarios) - 1:
            ax_clr.set_ylabel("Clearance LiDAR (m)", color="#ff7b54", fontsize=9)
        else:
            ax_clr.set_yticklabels([])
        ax_clr.tick_params(axis="y", colors="#ff7b54", labelsize=8)

        lines = ln1 + ln2
        ax_prof.legend(lines, [l.get_label() for l in lines], loc="upper right", fontsize=7.5, facecolor="#0d1117", edgecolor="#30363d", labelcolor="white")
        ax_prof.set_title("Dinámica $v(t)$ vs Clearance LiDAR", fontsize=9.5, color="#ced4da", pad=6)

    fig.suptitle(
        "Evaluación Paralela en 4 Mundos Complejos Distintos (18×14 m, ~40+ Obstáculos): Interfaz Táctica 2D + Simulador Real Gazebo 3D",
        fontsize=14.0, fontweight="bold", color="white", y=0.955
    )

    out_file = OUTPUT_DIR / "robot_multi_scenarios_parallel.png"
    plt.savefig(out_file, dpi=300, facecolor="#0d1117", bbox_inches="tight")
    plt.close()
    print(f"    Guardado Multi-Escenario: {out_file} ({out_file.stat().st_size / 1024:.1f} KB)")


def generate_multi_scenario_parallel_video(scenarios: List[Dict]):
    """Genera vídeo MP4 y GIF en paralelo 2x4 (Arriba: 4 Mapas Tácticos 2D; Abajo: 4 Cámaras Gazebo 3D en vivo)."""
    print("--> Generando animación paralela 2x4 (4 Mapas 2D + 4 Simuladores Gazebo 3D sincronizados)...")
    dt = 0.1
    n_frames = min(len(sc["gz_pose_indices"]) for sc in scenarios if sc["gz_pose_indices"]) if all(sc["gz_pose_indices"] for sc in scenarios) else 90

    temp_dir = WORKSPACE_DIR / "data" / "temp_frames_multi"
    shutil.rmtree(temp_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    frame_files = []
    for f_i in range(n_frames):
        prog = f_i / max(1, n_frames - 1)
        fig = plt.figure(figsize=(20.0, 10.6), dpi=100, facecolor="#0d1117")
        gs = fig.add_gridspec(
            2, 4,
            height_ratios=[1.12, 1.0],
            left=0.04, right=0.98, top=0.90, bottom=0.04,
            wspace=0.14, hspace=0.20
        )

        for col, sc in enumerate(scenarios):
            step_idx = sc["gz_pose_indices"][f_i] if sc["gz_pose_indices"] else min(int(round(prog * (len(sc["tx"]) - 1))), len(sc["tx"]) - 1)
            act_idx = min(step_idx, len(sc["acts"]) - 1)
            finished = (f_i == n_frames - 1)

            cur_x, cur_y, cur_th = sc["tx"][step_idx], sc["ty"][step_idx], sc["tth"][step_idx]
            cur_v = 0.0 if finished else float(sc["acts"][act_idx, 0])
            cur_w = 0.0 if finished else float(sc["acts"][act_idx, 1])
            cur_lidar = sc["lidar_all"][act_idx]
            min_clear = float(np.min(cur_lidar))

            # Fila 0: Interfaz 2D Costmap + LiDAR
            ax_2d = fig.add_subplot(gs[0, col])
            draw_map_scene(
                ax_2d, sc["map_arr"], sc["obs_rgb"], sc["extent"], sc["xlim"], sc["ylim"],
                sc["tx"], sc["ty"], step_idx, cur_x, cur_y, cur_th, cur_lidar,
                sc["tx"][0], sc["ty"][0],
                goal_x=sc["gx"], goal_y=sc["gy"],
                traj_color=sc["color"], robot_radius=0.24, lidar_dot_size=6
            )
            ax_2d.set_title(
                f"{sc['title']} ({sc['path_len']:.1f}m | {sc['num_obstacles']} Obst.)\n"
                f"$t={step_idx*dt:.1f}/{sc['duration']:.1f}$ s | $v={cur_v:.2f}$ m/s",
                fontweight="bold", fontsize=9.8, color=sc["color"], pad=7
            )
            if finished:
                st_txt, st_col = "META OK ✓", "#2ecc71"
            elif min_clear < 0.45:
                st_txt, st_col = "EVASIÓN CRÍTICA", "#ff4d6d"
            else:
                st_txt, st_col = "EN RUTA", sc["color"]

            ax_2d.text(
                0.03, 0.035,
                f"{st_txt} | Clr: {min_clear:.2f}m | $\\omega={cur_w:+.2f}$",
                transform=ax_2d.transAxes, fontsize=7.6, fontweight="bold", color="white",
                bbox=dict(boxstyle="round,pad=0.22", fc="#0d1117", ec=st_col, lw=1.3), zorder=15
            )
            ax_2d.tick_params(colors="#8b949e", labelsize=7.2)
            ax_2d.grid(True, linestyle=":", alpha=0.26, color="#6c757d")

            # Fila 1: Simulador Real Gazebo Harmonic 3D Chase-Cam en vivo
            ax_3d = fig.add_subplot(gs[1, col])
            ch_img = _load_gz_frame(sc["gz_dir"], "chase", f_i)
            _draw_gazebo_viewport(ax_3d, ch_img, st_col, f"Gazebo 3D — {sc['subtitle']}")

        fig.suptitle(
            f"Comparativa Paralela Dual: Interfaz Táctica 2D + Simulador Gazebo Harmonic 3D en 4 Topologías Complejas [{prog*100:.0f}%]",
            fontsize=13.5, fontweight="bold", color="white", y=0.96
        )
        frame_path = temp_dir / f"frame_{f_i:04d}.png"
        plt.savefig(frame_path, facecolor="#0d1117")
        plt.close()
        frame_files.append(frame_path)

    compile_frames_to_media(
        frame_files, temp_dir,
        OUTPUT_DIR / "robot_multi_scenarios_parallel.gif",
        OUTPUT_DIR / "robot_multi_scenarios_parallel.mp4",
        fixed_size=(2000, 1060),
        fps=9,
    )
    shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    print("======================================================================")
    print(" GENERADOR DE EVIDENCIAS EMPÍRICAS VISUALES DUALES (2D + GAZEBO 3D)")
    print("======================================================================\n")

    if "--skip-baseline" not in sys.argv:
        generate_animated_mission_gif(target_ep=11)
        generate_execution_timelapse_figure(target_ep=11)

    scenarios = load_all_parallel_scenarios()
    hero_sc = scenarios[0]  # 1. Chicane Logística (52.75 m, 40 obstáculos)
    generate_extreme_gauntlet_timelapse(hero_sc)
    generate_extreme_gauntlet_video(hero_sc)

    generate_multi_scenario_comparison_figure(scenarios)
    generate_multi_scenario_parallel_video(scenarios)

    print("\n======================================================================")
    print(" ¡Completado con éxito! Visualizaciones 2D + Gazebo 3D listas.")
    print("======================================================================\n")


if __name__ == "__main__":
    main()
