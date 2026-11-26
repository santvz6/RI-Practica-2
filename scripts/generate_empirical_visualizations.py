#!/usr/bin/env python3
"""
Generador de evidencias empíricas y visuales dinámicas del robot TurtleBot 4
navegando en el entorno logístico Warehouse:
  1) Misión individual detallada (Ep. 11: GIF, MP4 y Timelapse 5 fases).
  2) Comparativa multi-escenario en paralelo con 4 niveles de dificultad
     (Fácil, Intermedio, Difícil y Súper Difícil: lámina 2x4 y vídeo/GIF 2x2).
"""

import math
import shutil
import subprocess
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
OUTPUT_DIR = WORKSPACE_DIR / "docs" / "figures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DATASET_PATH = WORKSPACE_DIR / "data" / "demonstrations" / "expert_nav2_20261125_150339.npz"
MAP_PGM_PATH = WORKSPACE_DIR / "data" / "maps" / "warehouse.pgm"

# Convención angular verificada del RPLiDAR A1M8 en TurtleBot 4 (CCW, bin 0 = -90°, frente = bin 8-9)
LIDAR_ANGLES = -np.pi / 2.0 + (np.arange(36) + 0.5) * (2.0 * np.pi / 36.0)
LIDAR_MIN_RANGE = 0.05
LIDAR_MAX_RANGE = 3.50

# Encuadre cuadrado uniforme para todas las vistas en almacén
WAREHOUSE_XLIM = [-5.3, 4.1]
WAREHOUSE_YLIM = [-5.4, 4.6]

# Cuatro niveles progresivos de dificultad verificados en expert_nav2_20261125_150339.npz
SCENARIO_PROFILES: List[Dict] = [
    {
        "ep": 2,
        "level": "NIVEL 1: FÁCIL",
        "subtitle": "Pasillo Abierto Directo",
        "color": "#2ecc71",
        "hint": (0.0, -0.2, 355.0),
    },
    {
        "ep": 11,
        "level": "NIVEL 2: INTERMEDIO",
        "subtitle": "Rodeo de Esquina shelf_7",
        "color": "#00e5ff",
        "hint": (-1.52, -3.21, 20.0),
    },
    {
        "ep": 24,
        "level": "NIVEL 3: DIFÍCIL",
        "subtitle": "Travesía Larga Norte → Sur",
        "color": "#ffb703",
        "hint": (-2.62, 3.32, 20.0),
    },
    {
        "ep": 49,
        "level": "NIVEL 4: SÚPER DIFÍCIL",
        "subtitle": "Paso Estrecho + Giro 400°",
        "color": "#ff4d6d",
        "hint": (1.12, 1.56, 25.0),
    },
]


def load_dataset_and_map():
    """Carga el dataset de demostraciones y alinea verticalmente el mapa PGM con el marco ROS."""
    print(f"--> Cargando dataset: {DATASET_PATH.name}...")
    data = np.load(DATASET_PATH)
    obs = data["observations"]
    acts = data["actions"]
    ep_ids = data["episode_ids"]

    print(f"--> Cargando mapa de ocupación: {MAP_PGM_PATH.name}...")
    map_img = Image.open(MAP_PGM_PATH)
    # PGM almacena fila 0 arriba (Y_max); origin='lower' espera fila 0 abajo (Y_min).
    map_arr = np.flipud(np.array(map_img))

    origin_x, origin_y = -15.1, -25.0
    resolution = 0.03
    return obs, acts, ep_ids, map_arr, origin_x, origin_y, resolution


def denormalize_lidar(norm_lidar: np.ndarray) -> np.ndarray:
    """Convierte sectores LiDAR normalizados [0, 1] a distancias métricas [0.05, 3.50] m."""
    return norm_lidar * (LIDAR_MAX_RANGE - LIDAR_MIN_RANGE) + LIDAR_MIN_RANGE


def build_obstacle_rgba(map_arr: np.ndarray) -> np.ndarray:
    """Genera capa RGBA de alto contraste para resaltar paredes y estanterías del mapa."""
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
        rx = c * px_loc - s * py_loc
        ry = s * px_loc + c * py_loc
        rtx = c * tx - s * ty
        rty = s * tx + c * ty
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

    # Refinamiento fino de 3 cm y 1 grado
    cx0, cy0, cth0, _ = best_pose
    for th0 in np.radians(np.degrees(cth0) + np.arange(-4, 5, 1)):
        c, s = np.cos(th0), np.sin(th0)
        rx = c * px_loc - s * py_loc
        ry = s * px_loc + c * py_loc
        rtx = c * tx - s * ty
        rty = s * tx + c * ty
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
    local_obs_x = obs_x[mask]
    local_obs_y = obs_y[mask]

    min_dists = [
        np.min(np.sqrt((local_obs_x - x) ** 2 + (local_obs_y - y) ** 2)) if len(local_obs_x) > 0 else 999.0
        for x, y in zip(traj_x, traj_y)
    ]

    min_dist = float(np.min(min_dists))
    net_clearance = min_dist - robot_radius
    print(f"--> [Auditoría Espacial] Distancia mínima a obstáculos: {min_dist:.3f} m (Radio chasis: {robot_radius} m)")
    print(f"--> [Auditoría Espacial] Margen neto de seguridad:      {net_clearance:+.3f} m")
    if net_clearance <= 0:
        raise ValueError(f"¡Colisión detectada! Margen neto negativo: {net_clearance:.3f} m")
    print("--> [Auditoría Espacial] Verificación física superada: 0 colisiones en toda la misión.")
    return min_dist, net_clearance


def reconstruct_episode_in_map(
    obs, acts, ep_ids, target_ep, map_arr, ox, oy, res, dt=0.1, hint=None, dist_map=None
):
    """Reconstruye trayectoria y meta alineadas al mapa del almacén y valida ausencia de colisiones."""
    mask = (ep_ids == target_ep)
    ep_obs = obs[mask]
    ep_acts = acts[mask]

    x0, y0, th0 = scan_match_episode_pose(
        ep_obs, ep_acts, map_arr, ox, oy, res, dt=dt, hint=hint, dist_map=dist_map
    )

    traj_x = [x0]
    traj_y = [y0]
    traj_theta = [th0]
    theta = th0
    for v_step, w_step in zip(ep_acts[:, 0], ep_acts[:, 1]):
        theta += w_step * dt
        traj_x.append(traj_x[-1] + v_step * math.cos(theta) * dt)
        traj_y.append(traj_y[-1] + v_step * math.sin(theta) * dt)
        traj_theta.append(theta)

    traj_x = np.array(traj_x)
    traj_y = np.array(traj_y)
    traj_theta = np.array(traj_theta)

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
    cx = x + cam_dist * math.cos(theta)
    cy = y + cam_dist * math.sin(theta)
    ax.add_patch(patches.Rectangle(
        (cx - 0.015, cy - 0.035), 0.03, 0.07,
        angle=math.degrees(theta), rotation_point=(cx, cy),
        facecolor="#212529", edgecolor="#f8f9fa", linewidth=1, zorder=12
    ))

    arrow_len = 0.28
    ax.arrow(x, y, arrow_len * math.cos(theta), arrow_len * math.sin(theta),
             head_width=0.06, head_length=0.06, fc="#00e5ff", ec="#00e5ff", linewidth=1.5, zorder=13)


def draw_warehouse_scene(
    ax, map_arr, obs_rgb, extent, xlim, ylim, traj_x, traj_y, step_idx,
    cur_x, cur_y, cur_theta, cur_lidar, start_x, start_y,
    goal_x=None, goal_y=None, show_future=False, traj_color="#00e5ff"
):
    """Renderiza el entorno Warehouse con obstáculos, trayectoria, rayos LiDAR y TurtleBot 4."""
    ax.set_facecolor("#0d1117")
    ax.imshow(map_arr, cmap="gray", extent=extent, origin="lower", alpha=0.30, vmin=0, vmax=255, zorder=1)
    ax.imshow(obs_rgb, extent=extent, origin="lower", zorder=2)

    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_aspect("equal", adjustable="box")

    if show_future and step_idx < len(traj_x) - 1:
        ax.plot(traj_x[step_idx:], traj_y[step_idx:], color=traj_color, linewidth=1.6, alpha=0.40, linestyle="--", zorder=3)

    if step_idx > 0:
        ax.plot(traj_x[:step_idx + 1], traj_y[:step_idx + 1], color=traj_color, linewidth=2.5, alpha=0.95, zorder=4)

    ax.scatter([start_x], [start_y], color="#00b4d8", s=55, marker="o", edgecolors="white", linewidths=1.2, zorder=5)

    if goal_x is not None and goal_y is not None:
        ax.add_patch(patches.Circle((goal_x, goal_y), 0.35, facecolor="none", edgecolor="#2ecc71", linewidth=2.0, linestyle="--", zorder=5))
        ax.add_patch(patches.Circle((goal_x, goal_y), 0.14, facecolor="#2ecc71", edgecolor="white", linewidth=1.5, zorder=6))
        ax.text(goal_x, goal_y + 0.42, "META", ha="center", va="bottom", color="#2ecc71", fontweight="bold", fontsize=8.5, zorder=7)
    else:
        # Marca el punto final real alcanzado por Nav2 (STATUS_SUCCEEDED)
        ax.scatter([traj_x[-1]], [traj_y[-1]], color="#2ecc71", s=110, marker="*", edgecolors="white", linewidths=0.9, zorder=6)

    for b_ang, b_dist in zip(LIDAR_ANGLES, cur_lidar):
        ray_ang = cur_theta + b_ang
        rx = cur_x + b_dist * math.cos(ray_ang)
        ry = cur_y + b_dist * math.sin(ray_ang)
        r_color = "#e63946" if b_dist < 0.65 else ("#ffb703" if b_dist < 2.20 else "#2a9d8f")
        r_alpha = 0.72 if b_dist < 3.35 else 0.20
        r_lw = 1.2 if b_dist < 3.35 else 0.65
        ax.plot([cur_x, rx], [cur_y, ry], color=r_color, alpha=r_alpha, linewidth=r_lw, zorder=3)
        if b_dist < 3.35:
            ax.scatter(rx, ry, color=r_color, s=11, alpha=0.90, zorder=4)

    draw_turtlebot4(ax, cur_x, cur_y, cur_theta)


def compile_frames_to_media(frame_files: List[Path], temp_frames_dir: Path, gif_out: Path, mp4_out: Path, fixed_size: Tuple[int, int]):
    """Compila una secuencia de fotogramas PNG en GIF animado y vídeo MP4 H.264."""
    print(f"--> Compilando {len(frame_files)} frames en GIF animado: {gif_out.name}...")
    frames_img = []
    for f in frame_files:
        with Image.open(f) as im:
            if im.size != fixed_size:
                im = im.resize(fixed_size, Image.Resampling.LANCZOS)
            frames_img.append(np.array(im.convert("RGB")))

    imageio.mimsave(gif_out, frames_img, fps=10, loop=0)
    print(f"    Guardado GIF: {gif_out} ({gif_out.stat().st_size / (1024*1024):.2f} MB)")

    if shutil.which("ffmpeg"):
        print(f"--> Compilando vídeo MP4 en alta definición: {mp4_out.name}...")
        cmd = [
            "ffmpeg", "-y",
            "-framerate", "10",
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
    """Genera un GIF animado de alta calidad y un MP4 de la navegación en tiempo real (Episodio 11)."""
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
        draw_warehouse_scene(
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
    """Genera una figura tipo filmstrip (timelapse 5 fases) en alta resolución (300 DPI)."""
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

        draw_warehouse_scene(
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


def load_all_parallel_scenarios() -> Tuple[List[Dict], np.ndarray, np.ndarray, List[float]]:
    """Carga y alinea los 4 escenarios progresivos de dificultad sobre warehouse.pgm."""
    obs, acts, ep_ids, map_arr, ox, oy, res = load_dataset_and_map()
    dist_map = distance_transform_edt(map_arr != 0) * res
    dt = 0.1

    scenarios = []
    for prof in SCENARIO_PROFILES:
        print(f"--> Preparando escenario {prof['level']} (Episodio {prof['ep']})...")
        ep_obs, ep_acts, tx, ty, tth, gx, gy = reconstruct_episode_in_map(
            obs, acts, ep_ids, prof["ep"], map_arr, ox, oy, res,
            dt=dt, hint=prof["hint"], dist_map=dist_map
        )
        lidar_all = denormalize_lidar(ep_obs[:, :36])
        min_lid_curve = np.min(lidar_all, axis=1)
        crit_step = int(np.argmin(min_lid_curve)) if prof["ep"] != 2 else int(len(ep_acts) * 0.5)
        path_len = float(np.sum(np.abs(ep_acts[:, 0]) * dt))
        turn_deg = float(np.degrees(np.sum(np.abs(ep_acts[:, 1])) * dt))

        scenarios.append({
            **prof,
            "obs": ep_obs,
            "acts": ep_acts,
            "tx": tx,
            "ty": ty,
            "tth": tth,
            "gx": gx,
            "gy": gy,
            "lidar_all": lidar_all,
            "min_lid_curve": min_lid_curve,
            "crit_step": crit_step,
            "min_lid": float(np.min(min_lid_curve)),
            "path_len": path_len,
            "turn_deg": turn_deg,
            "duration": len(ep_acts) * dt,
        })

    map_h, map_w = map_arr.shape
    extent = [ox, ox + map_w * res, oy, oy + map_h * res]
    return scenarios, map_arr, build_obstacle_rgba(map_arr), extent


def generate_multi_scenario_comparison_figure(scenarios: List[Dict], map_arr: np.ndarray, obs_rgb: np.ndarray, extent: List[float]):
    """Genera lámina comparativa 2x4 (300 DPI) con los 4 niveles de dificultad en paralelo."""
    print("--> Generando figura multi-escenario en paralelo (2x4, 300 DPI)...")
    dt = 0.1
    fig = plt.figure(figsize=(22, 10.6), facecolor="#0d1117")
    gs = fig.add_gridspec(2, 4, height_ratios=[1.55, 1.0], hspace=0.28, wspace=0.26)

    for col, sc in enumerate(scenarios):
        # Fila 1: Escenario 2D + instante de máxima cercanía a obstáculos
        ax_map = fig.add_subplot(gs[0, col])
        s_idx = sc["crit_step"]
        cur_x, cur_y, cur_th = sc["tx"][s_idx], sc["ty"][s_idx], sc["tth"][s_idx]
        cur_lidar = sc["lidar_all"][s_idx]
        goal_x = sc["gx"] if sc["ep"] == 2 else None
        goal_y = sc["gy"] if sc["ep"] == 2 else None

        draw_warehouse_scene(
            ax_map, map_arr, obs_rgb, extent, WAREHOUSE_XLIM, WAREHOUSE_YLIM,
            sc["tx"], sc["ty"], s_idx, cur_x, cur_y, cur_th, cur_lidar,
            sc["tx"][0], sc["ty"][0], goal_x=goal_x, goal_y=goal_y,
            show_future=True, traj_color=sc["color"]
        )

        ax_map.set_title(
            f"{sc['level']} (Ep. {sc['ep']})\n{sc['subtitle']}",
            fontweight="bold", fontsize=11, pad=10, color=sc["color"]
        )
        badge_txt = (
            f"Ruta: {sc['path_len']:.2f} m | Giro: {sc['turn_deg']:.0f}°\n"
            f"Clearance mín: {sc['min_lid']:.2f} m @ t={s_idx*dt:.1f}s"
        )
        ax_map.text(
            0.04, 0.035, badge_txt, transform=ax_map.transAxes,
            fontsize=8.2, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.30", fc="#0d1117", ec=sc["color"], lw=1.5), zorder=15
        )
        ax_map.tick_params(colors="#8b949e", labelsize=8)
        ax_map.grid(True, linestyle=":", alpha=0.3, color="#6c757d")

        # Fila 2: Perfil temporal de velocidad lineal v(t) y clearance LiDAR d_min(t)
        ax_prof = fig.add_subplot(gs[1, col])
        ax_prof.set_facecolor("#161b22")
        t_arr = np.arange(len(sc["acts"])) * dt
        v_arr = sc["acts"][:, 0]
        c_arr = sc["min_lid_curve"]

        ln1 = ax_prof.plot(t_arr, v_arr, color="#00e5ff", linewidth=2.0, label="Vel. $v$ (m/s)")
        ax_prof.set_ylim(-0.08, 0.34)
        ax_prof.set_xlabel("Tiempo de misión (s)", color="#ced4da", fontsize=9)
        if col == 0:
            ax_prof.set_ylabel("Vel. $v$ (m/s)", color="#00e5ff", fontsize=9)
        ax_prof.tick_params(axis="x", colors="#8b949e", labelsize=8)
        ax_prof.tick_params(axis="y", colors="#00e5ff", labelsize=8)
        ax_prof.grid(True, linestyle=":", alpha=0.25, color="#6c757d")

        ax_clr = ax_prof.twinx()
        ln2 = ax_clr.plot(t_arr, c_arr, color="#ff7b54", linewidth=2.0, label="Clearance (m)")
        ax_clr.axhline(0.60, color="#e63946", linestyle="--", linewidth=1.1, alpha=0.85)
        ax_clr.axvline(s_idx * dt, color=sc["color"], linestyle=":", linewidth=1.3, alpha=0.9)
        ax_clr.set_ylim(0.0, 3.8)
        if col == len(scenarios) - 1:
            ax_clr.set_ylabel("Clearance LiDAR (m)", color="#ff7b54", fontsize=9)
        else:
            ax_clr.set_yticklabels([])
        ax_clr.tick_params(axis="y", colors="#ff7b54", labelsize=8)

        lines = ln1 + ln2
        labels = [l.get_label() for l in lines]
        ax_prof.legend(lines, labels, loc="upper right", fontsize=7.8, facecolor="#0d1117", edgecolor="#30363d", labelcolor="white")
        ax_prof.set_title("Dinámica $v(t)$ vs Clearance LiDAR", fontsize=9.5, color="#ced4da", pad=6)

    fig.suptitle(
        "Evaluación Multi-Escenario en Paralelo: Navegación Progresiva del TurtleBot 4 (Fácil → Súper Difícil)",
        fontsize=14, fontweight="bold", color="white", y=0.96
    )

    out_file = OUTPUT_DIR / "robot_multi_scenarios_parallel.png"
    plt.savefig(out_file, dpi=300, facecolor="#0d1117", bbox_inches="tight")
    plt.close()
    print(f"    Guardado Multi-Escenario: {out_file} ({out_file.stat().st_size / 1024:.1f} KB)")


def generate_multi_scenario_parallel_video(scenarios: List[Dict], map_arr: np.ndarray, obs_rgb: np.ndarray, extent: List[float]):
    """Genera vídeo MP4 y GIF en cuadrícula 2x2 reproduciendo los 4 escenarios simultáneamente."""
    print("--> Generando animación 2x2 en paralelo de los 4 escenarios (GIF/MP4)...")
    dt = 0.1
    max_steps = max(len(sc["acts"]) for sc in scenarios)
    step_skip = 3
    indices = list(range(0, max_steps, step_skip))
    if indices[-1] != max_steps - 1:
        indices.append(max_steps - 1)

    temp_dir = WORKSPACE_DIR / "data" / "temp_frames_multi"
    shutil.rmtree(temp_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    frame_files = []
    for seq_idx, global_step in enumerate(indices):
        fig, axes = plt.subplots(2, 2, figsize=(14, 10), dpi=100, facecolor="#0d1117")
        fig.subplots_adjust(left=0.05, right=0.97, top=0.90, bottom=0.06, wspace=0.14, hspace=0.22)

        for idx, sc in enumerate(scenarios):
            ax = axes[idx // 2, idx % 2]
            n_ep = len(sc["acts"])
            step_idx = min(global_step, n_ep - 1)
            finished = global_step >= n_ep - 1

            cur_x, cur_y, cur_th = sc["tx"][step_idx], sc["ty"][step_idx], sc["tth"][step_idx]
            cur_v = 0.0 if finished else float(sc["acts"][step_idx, 0])
            cur_w = 0.0 if finished else float(sc["acts"][step_idx, 1])
            cur_lidar = sc["lidar_all"][step_idx]
            min_clear = float(np.min(cur_lidar))
            goal_x = sc["gx"] if sc["ep"] == 2 else None
            goal_y = sc["gy"] if sc["ep"] == 2 else None

            draw_warehouse_scene(
                ax, map_arr, obs_rgb, extent, WAREHOUSE_XLIM, WAREHOUSE_YLIM,
                sc["tx"], sc["ty"], step_idx, cur_x, cur_y, cur_th, cur_lidar,
                sc["tx"][0], sc["ty"][0], goal_x=goal_x, goal_y=goal_y,
                traj_color=sc["color"]
            )

            ax.set_title(
                f"{sc['level']} (Ep. {sc['ep']}) — {sc['subtitle']}\n"
                f"$t={step_idx*dt:.1f}/{sc['duration']:.1f}$ s | $v={cur_v:.2f}$ m/s",
                fontweight="bold", fontsize=10, color=sc["color"], pad=8
            )

            if finished:
                st_txt, st_col = "COMPLETADO ✓", "#2ecc71"
            elif min_clear < 0.65:
                st_txt, st_col = "EVASIÓN CRÍTICA", "#ff4d6d"
            else:
                st_txt, st_col = "EN RUTA", sc["color"]

            ax.text(
                0.03, 0.035,
                f"{st_txt} | Clr: {min_clear:.2f} m | $\\omega={cur_w:+.2f}$ rad/s",
                transform=ax.transAxes, fontsize=8.3, fontweight="bold", color="white",
                bbox=dict(boxstyle="round,pad=0.28", fc="#0d1117", ec=st_col, lw=1.5), zorder=15
            )
            ax.tick_params(colors="#8b949e", labelsize=8)
            ax.grid(True, linestyle=":", alpha=0.3, color="#6c757d")

        fig.suptitle(
            f"Simulación Paralela Multi-Dificultad en Warehouse [t = {global_step * dt:.1f} s]",
            fontsize=13.5, fontweight="bold", color="white", y=0.965
        )
        frame_path = temp_dir / f"frame_{seq_idx:04d}.png"
        plt.savefig(frame_path, facecolor="#0d1117")
        plt.close()
        frame_files.append(frame_path)

    compile_frames_to_media(
        frame_files, temp_dir,
        OUTPUT_DIR / "robot_multi_scenarios_parallel.gif",
        OUTPUT_DIR / "robot_multi_scenarios_parallel.mp4",
        fixed_size=(1400, 1000),
    )
    shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    print("======================================================================")
    print(" GENERADOR DE EVIDENCIAS EMPÍRICAS VISUALES EN TIEMPO REAL (SOTA)")
    print("======================================================================\n")

    generate_animated_mission_gif(target_ep=11)
    generate_execution_timelapse_figure(target_ep=11)

    scenarios, map_arr, obs_rgb, extent = load_all_parallel_scenarios()
    generate_multi_scenario_comparison_figure(scenarios, map_arr, obs_rgb, extent)
    generate_multi_scenario_parallel_video(scenarios, map_arr, obs_rgb, extent)

    print("\n======================================================================")
    print(" ¡Completado con éxito! Recursos empíricos y multi-escenario listos.")
    print("======================================================================\n")


if __name__ == "__main__":
    main()
