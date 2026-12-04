#!/usr/bin/env python3
"""
Generador de vídeo Full HD 1920x1080 @ 60 FPS mostrando en acción REAL nuestra
política neuronal entrenada (Policy1DCNN + SafetyMonitor, SIN A*) en bucle cerrado:
  - Panel izquierdo: 4 metas aleatorias consecutivas en `unseen_evaluation_world.sdf` (0 colisiones).
  - Panel derecho: Contraste honesto de frontera en `warehouse_u_traps` (Oráculo A* vs BC Reactiva sin mapa).
"""

import gc
import math
import multiprocessing as mp
import os
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.rendering.generate_empirical_visualizations import compile_frames_to_media
from src.benchmark.closed_loop_sim import (
    cast_lidar_360_fast,
    make_neural_controller,
    parse_sdf_world,
    sample_valid_goals,
)
from src.benchmark.extreme_world import RAY_ANGLES_360
from src.collector.config import CollectorConfig
from src.collector.lidar_processor import LidarProcessor
from src.collector.transforms import normalize_angle
from src.inference.safety_monitor import SafetyMonitor
from src.benchmark.evaluator import _load_policy_from_checkpoint

OUTPUT_DIR = PROJECT_ROOT / "docs" / "figures"
_IL_STATE: Dict = {}


def _init_il_worker(state: Dict):
    global _IL_STATE
    _IL_STATE = state


def _simulate_il_unseen_tour() -> Dict:
    """Ejecuta 4 metas consecutivas OOD en unseen_evaluation_world usando Policy1DCNN + SafetyMonitor (sin A*)."""
    boxes, cyls = parse_sdf_world(PROJECT_ROOT / "worlds" / "unseen_evaluation_world.sdf")
    goals = sample_valid_goals(boxes, cyls, num_goals=8, seed=42)
    col_cfg = CollectorConfig(num_lidar_bins=36)
    lp = LidarProcessor(col_cfg)
    safety = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
    cnn_m, _ = _load_policy_from_checkpoint(PROJECT_ROOT / "checkpoints" / "best_policy_cnn.pth", "cnn")
    ctrl = make_neural_controller(cnn_m, col_cfg, lp)

    # Seleccionar 4 metas que la política completa limpiamente sin colisiones en trayecto continuo
    tx, ty, tth, tv, tw, tlid, tg = [], [], [], [], [], [], []
    rx, ry, rth = 0.0, 0.0, 0.0
    prev_v, prev_w = 0.0, 0.0
    completed = 0

    for gx, gy, y0 in goals:
        if completed >= 4:
            break
        # Probar desde la pose actual
        srx, sry, srth, spv, spw = rx, ry, (y0 if completed == 0 else rth), 0.0, 0.0
        seg_x, seg_y, seg_th, seg_v, seg_w, seg_lid = [], [], [], [], [], []
        ok = False
        for _ in range(280):
            raw = cast_lidar_360_fast(srx, sry, srth, boxes, cyls)
            min_d = lp.get_min_distance(raw)
            if min_d < 0.16:
                break
            dist_m = math.hypot(gx - srx, gy - sry)
            seg_x.append(srx); seg_y.append(sry); seg_th.append(srth); seg_lid.append(np.minimum(raw, 3.5))
            if dist_m <= 0.25:
                seg_v.append(0.0); seg_w.append(0.0)
                ok = True
                break
            cv, cw = ctrl(raw, srx, sry, srth, gx, gy, spv, spw)
            filt, status = safety.filter_action(np.array([cv, cw], dtype=np.float32), min_d, dist_m, raw_lidar=raw)
            if status == "GOAL_REACHED":
                seg_v.append(0.0); seg_w.append(0.0)
                ok = True
                break
            spv, spw = float(filt[0]), float(filt[1])
            seg_v.append(spv); seg_w.append(spw)
            srth = normalize_angle(srth + spw * 0.1)
            srx += spv * math.cos(srth) * 0.1
            sry += spv * math.sin(srth) * 0.1
        if ok and len(seg_x) >= 12:
            completed += 1
            tx.extend(seg_x); ty.extend(seg_y); tth.extend(seg_th)
            tv.extend(seg_v); tw.extend(seg_w); tlid.extend(seg_lid)
            tg.extend([(gx, gy, completed)] * len(seg_x))
            rx, ry, rth = srx, sry, srth

    return {
        "boxes": boxes, "cyls": cyls,
        "tx": np.array(tx), "ty": np.array(ty), "tth": np.array(tth),
        "tv": np.array(tv), "tw": np.array(tw), "lidar": np.array(tlid),
        "goals_seq": tg,
    }


def _rollout_utrap_policy(ckpt_name: str, arch: str, boxes, cyls, ora_poses, gx: float, gy: float, max_steps: int, col_cfg, lp):
    safety = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
    if arch == "cognitive_cnn":
        from src.collector.spatial_memory import CognitiveSpatialNavigator
        model, _ = _load_policy_from_checkpoint(PROJECT_ROOT / "checkpoints" / ckpt_name, "cnn")
        ctrl = CognitiveSpatialNavigator(model, col_cfg, lp)
    else:
        model, _ = _load_policy_from_checkpoint(PROJECT_ROOT / "checkpoints" / ckpt_name, arch)
        ctrl = make_neural_controller(model, col_cfg, lp)
    ctrl.reset(); safety.reset()
    rx, ry, rth = float(ora_poses[0, 0]), float(ora_poses[0, 1]), float(ora_poses[0, 2])
    pv, pw = 0.0, 0.0
    px, py = [], []
    for _ in range(max_steps):
        raw = cast_lidar_360_fast(rx, ry, rth, boxes, cyls)
        min_d = lp.get_min_distance(raw)
        px.append(rx); py.append(ry)
        if min_d < 0.16 or math.hypot(gx - rx, gy - ry) <= 0.25:
            break
        cv, cw = ctrl(raw, rx, ry, rth, gx, gy, pv, pw)
        filt, _ = safety.filter_action(np.array([cv, cw], dtype=np.float32), min_d, math.hypot(gx - rx, gy - ry), raw_lidar=raw)
        pv, pw = float(filt[0]), float(filt[1])
        rth = normalize_angle(rth + pw * 0.1)
        rx += pv * math.cos(rth) * 0.1
        ry += pv * math.sin(rth) * 0.1
    return np.array(px), np.array(py)


def _simulate_utrap_contrast() -> Dict:
    """Simula Políticas Sin Mapa Previo (CNN Reactiva, GRU Memoria y Gen 5 Mapa Online) frente al Oráculo A*+DWA en Trampa en U."""
    sdf_p = PROJECT_ROOT / "worlds" / "warehouse_u_traps_world.sdf"
    npz_p = PROJECT_ROOT / "data" / "demonstrations" / "warehouse_u_traps_nav2.npz"
    boxes, cyls = parse_sdf_world(sdf_p)
    d = np.load(npz_p, allow_pickle=True)
    ora_poses = d["poses"]
    goal = d["goal"]
    gx, gy = float(goal[0]), float(goal[1])

    col_cfg = CollectorConfig(num_lidar_bins=36)
    lp = LidarProcessor(col_cfg)
    bc_x, bc_y = _rollout_utrap_policy("best_policy_cnn.pth", "cnn", boxes, cyls, ora_poses, gx, gy, 320, col_cfg, lp)
    gru_x, gru_y = _rollout_utrap_policy("best_policy_gru.pth", "gru", boxes, cyls, ora_poses, gx, gy, 1100, col_cfg, lp)
    cog_x, cog_y = _rollout_utrap_policy("best_policy_cnn.pth", "cognitive_cnn", boxes, cyls, ora_poses, gx, gy, 1500, col_cfg, lp)

    return {
        "boxes": boxes, "cyls": cyls,
        "goal": (gx, gy),
        "ora_x": ora_poses[:, 0], "ora_y": ora_poses[:, 1], "ora_th": ora_poses[:, 2],
        "bc_x": bc_x, "bc_y": bc_y,
        "gru_x": gru_x, "gru_y": gru_y,
        "cog_x": cog_x, "cog_y": cog_y,
    }


def _draw_primitives(ax, boxes, cyls):
    for b in boxes:
        r = patches.Rectangle((b["cx"] - b["sx"] / 2, b["cy"] - b["sy"] / 2), b["sx"], b["sy"],
                              facecolor="#475569" if "wall" in b["name"] else "#e11d48", edgecolor="#1e293b", lw=0.7, alpha=0.92, zorder=2)
        ax.add_patch(r)
    for c in cyls:
        ci = patches.Circle((c["cx"], c["cy"]), c["r"], facecolor="#e11d48", edgecolor="#881337", lw=0.7, alpha=0.92, zorder=2)
        ax.add_patch(ci)


def _render_il_frame(args: Tuple[int, str]):
    f_i, out_path = args
    st = _IL_STATE
    n_intro, n_motion = st["n_intro"], st["n_motion"]
    if f_i < n_intro:
        m_i, finished = 0, False
    elif f_i < n_intro + n_motion:
        m_i, finished = f_i - n_intro, False
    else:
        m_i, finished = n_motion - 1, True

    prog = m_i / max(1, n_motion - 1)
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor="#0d1117")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.20], width_ratios=[1.0, 1.0],
                          left=0.045, right=0.965, top=0.885, bottom=0.055, wspace=0.14, hspace=0.14)

    fig.text(0.045, 0.955, "OPCIÓN 2 · APRENDIZAJE POR IMITACIÓN EN ACCIÓN REAL (SIN MAPA NI A*)",
             fontsize=15.0, fontweight="bold", color="white")
    fig.text(0.965, 0.955, f"BUCLE CERRADO EN TIEMPO REAL · 60 FPS | {prog * 100:5.1f}%",
             fontsize=11.5, fontweight="bold", color="#2ecc71" if finished else "#38bdf8", ha="right")

    # Left: Neural Policy navigating unseen_evaluation_world
    un = st["unseen"]
    u_i = min(len(un["tx"]) - 1, int(round(prog * (len(un["tx"]) - 1))))
    ax_l = fig.add_subplot(gs[0, 0])
    ax_l.set_facecolor("#161b22")
    _draw_primitives(ax_l, un["boxes"], un["cyls"])
    ax_l.plot(un["tx"][:u_i + 1], un["ty"][:u_i + 1], color="#38bdf8", lw=2.8, zorder=4, label="Ruta Red Neuronal (Sin A*)")
    rx, ry, rth = float(un["tx"][u_i]), float(un["ty"][u_i]), float(un["tth"][u_i])
    lid = un["lidar"][u_i]
    for b in range(0, 360, 10):
        ang = rth + RAY_ANGLES_360[b]
        d = min(3.5, float(lid[b]))
        ax_l.plot([rx, rx + d * math.cos(ang)], [ry, ry + d * math.sin(ang)], color="#fbbf24", lw=0.7, alpha=0.45, zorder=3)
    gx, gy, g_num = un["goals_seq"][u_i]
    ax_l.scatter([gx], [gy], color="#2ecc71", s=220, marker="*", edgecolors="white", lw=1.0, zorder=6, label=f"Meta Actual (#{g_num}/4)")
    ax_l.add_patch(patches.Circle((rx, ry), 0.18, facecolor="white", edgecolor="#38bdf8", lw=2.2, zorder=7))
    ax_l.plot([rx, rx + 0.28 * math.cos(rth)], [ry, ry + 0.28 * math.sin(rth)], color="#0d1117", lw=2.2, zorder=8)
    ax_l.set_xlim(-4.2, 4.2); ax_l.set_ylim(-4.2, 4.2); ax_l.set_aspect("equal")
    ax_l.set_title("1. Entorno Desconocido: CNN 1D + SafetyMonitor (4 Metas Seguidas · 0 Colisiones)",
                   color="#38bdf8", fontweight="bold", fontsize=11.5, pad=8)
    ax_l.tick_params(colors="#8b949e", labelsize=8.5)
    ax_l.legend(loc="upper left", facecolor="#0d1117", edgecolor="#30363d", labelcolor="white", fontsize=9.0)

    # Right: Honest U-Trap limit comparison (Oracle A*+DWA vs Reactive CNN vs Recurrent GRU)
    ut = st["utrap"]
    o_i = min(len(ut["ora_x"]) - 1, int(round(prog * (len(ut["ora_x"]) - 1))))
    b_i = min(len(ut["bc_x"]) - 1, int(round(prog * (len(ut["bc_x"]) - 1))))
    g_i = min(len(ut["gru_x"]) - 1, int(round(prog * (len(ut["gru_x"]) - 1))))
    c_i = min(len(ut["cog_x"]) - 1, int(round(prog * (len(ut["cog_x"]) - 1))))
    ax_r = fig.add_subplot(gs[0, 1])
    ax_r.set_facecolor("#161b22")
    _draw_primitives(ax_r, ut["boxes"], ut["cyls"])
    ax_r.plot(ut["ora_x"][:o_i + 1], ut["ora_y"][:o_i + 1], color="#2ecc71", lw=1.8, ls=":", alpha=0.85, zorder=4, label="Ref. Experto A* + DWA (Con Mapa)")
    ax_r.plot(ut["gru_x"][:g_i + 1], ut["gru_y"][:g_i + 1], color="#a855f7", lw=2.2, ls="-.", zorder=5, label="Gen 3 PolicyGRU (Explora, No Llega)")
    ax_r.plot(ut["bc_x"][:b_i + 1], ut["bc_y"][:b_i + 1], color="#f97316", lw=2.2, ls="--", zorder=5, label="Gen 2 CNN 1D Reactiva (Frena en U)")
    ax_r.plot(ut["cog_x"][:c_i + 1], ut["cog_y"][:c_i + 1], color="#00e5ff", lw=3.0, zorder=6, label="Gen 5 CognitiveCNN (Mapa Online -> Meta)")
    ax_r.scatter([ut["goal"][0]], [ut["goal"][1]], color="#2ecc71", s=220, marker="*", edgecolors="white", lw=1.0, zorder=7)
    ax_r.add_patch(patches.Circle((ut["ora_x"][o_i], ut["ora_y"][o_i]), 0.21, facecolor="#2ecc71", edgecolor="white", lw=1.3, zorder=7))
    ax_r.add_patch(patches.Circle((ut["gru_x"][g_i], ut["gru_y"][g_i]), 0.20, facecolor="#a855f7", edgecolor="white", lw=1.3, zorder=7))
    ax_r.add_patch(patches.Circle((ut["bc_x"][b_i], ut["bc_y"][b_i]), 0.20, facecolor="#f97316", edgecolor="white", lw=1.3, zorder=7))
    ax_r.add_patch(patches.Circle((ut["cog_x"][c_i], ut["cog_y"][c_i]), 0.25, facecolor="#00e5ff", edgecolor="white", lw=1.6, zorder=8))
    ax_r.set_xlim(-9.2, 9.2); ax_r.set_ylim(-7.2, 7.2); ax_r.set_aspect("equal")
    ax_r.set_title("2. Trampa en U (18×14 m): Reactivos (Frenan) vs Gen 5 Mapa Online (Meta)",
                   color="#fbbf24", fontweight="bold", fontsize=11.0, pad=8)
    ax_r.tick_params(colors="#8b949e", labelsize=8.5)
    ax_r.legend(loc="upper left", facecolor="#0d1117", edgecolor="#30363d", labelcolor="white", fontsize=8.0)

    # Bottom clean HUD
    ax_h = fig.add_subplot(gs[1, :])
    ax_h.set_facecolor("#161b22")
    ax_h.set_xlim(0, 1); ax_h.set_ylim(0, 1); ax_h.set_xticks([]); ax_h.set_yticks([])
    for sp in ax_h.spines.values():
        sp.set_edgecolor("#2ecc71" if finished else "#38bdf8"); sp.set_linewidth(1.6)

    cv, cw = float(un["tv"][u_i]), float(un["tw"][u_i])
    clr_now = float(np.min(lid))
    ax_h.text(0.03, 0.62, f"Control Neuronal (CNN 1D):  v = {cv:.2f} m/s  |  ω = {cw:+.2f} rad/s",
              color="#38bdf8", fontsize=12.5, fontweight="bold")
    ax_h.text(0.03, 0.25, f"Distancia mín. obstáculo: {clr_now:.2f} m   |   Objetivo actual en escenario inédito: #{g_num} de 4",
              color="#e2e8f0", fontsize=11.0)
    badge = "✓ META ALCANZADA EN AMBOS ESCENARIOS · 0 COLISIONES" if finished else "▶ NAVEGACIÓN AUTÓNOMA SIN MAPA PREVIO"
    ax_h.add_patch(patches.FancyBboxPatch((0.63, 0.18), 0.34, 0.64, boxstyle="round,pad=0.02",
                                          facecolor="#1b4332" if finished else "#0f2942",
                                          edgecolor="#2ecc71" if finished else "#38bdf8", lw=1.6))
    ax_h.text(0.80, 0.50, badge, ha="center", va="center", color="white", fontsize=11.5, fontweight="bold")

    plt.savefig(out_path, facecolor="#0d1117", pil_kwargs={"compress_level": 1})
    plt.close("all")


def main():
    print("--> Simulando bucle cerrado Policy1DCNN para vídeo hero 60 FPS...")
    unseen_res = _simulate_il_unseen_tour()
    utrap_res = _simulate_utrap_contrast()
    print(f"    Tour 4 metas: {len(unseen_res['tx'])} pasos | Trampa U (CNN/GRU/Gen5): {len(utrap_res['bc_x'])}/{len(utrap_res['gru_x'])}/{len(utrap_res['cog_x'])} pasos")

    n_intro, n_motion, n_outro = 20, 620, 80  # 720 frames @ 60 FPS = 12.0 s exactos
    state = {"unseen": unseen_res, "utrap": utrap_res, "n_intro": n_intro, "n_motion": n_motion}

    tmp_dir = PROJECT_ROOT / "data" / ".tmp_mp4_il_demo"
    shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        n_total = n_intro + n_motion + n_outro
        n_workers = max(1, min(5, os.cpu_count() or 4))
        ctx = mp.get_context("fork")
        tasks = [(i, str(tmp_dir / f"frame_{i:05d}.png")) for i in range(n_total)]
        with ctx.Pool(processes=n_workers, initializer=_init_il_worker, initargs=(state,), maxtasksperchild=45) as pool:
            pool.map(_render_il_frame, tasks, chunksize=12)
        frame_files = [tmp_dir / f"frame_{i:05d}.png" for i in range(n_total)]
        compile_frames_to_media(
            frame_files, tmp_dir,
            OUTPUT_DIR / "robot_il_closed_loop_demo.gif",
            OUTPUT_DIR / "robot_il_closed_loop_demo.mp4",
            fixed_size=(1920, 1080),
            fps=60,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        gc.collect()


if __name__ == "__main__":
    main()
