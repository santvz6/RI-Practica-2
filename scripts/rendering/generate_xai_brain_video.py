#!/usr/bin/env python3
"""
Generador del vídeo Explainable AI (XAI) "Recorrido + Atribución Causal" (1920x1080 @ 60 FPS):
Muestra únicamente:
  - Recorrido en tiempo real (Vista Local LiDAR 360° + Simulador Gazebo Harmonic 3D Chase-Cam)
  - Gráfica de Atribución Causal En Vivo (LiDAR vs Meta vs prev_v/w)
"""

import gc
import math
import multiprocessing as mp
import os
import shutil
import sys
from pathlib import Path
from typing import Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.reporting.evaluate_xai_causality import compute_exact_saliency, load_policy, LIDAR_ANGLES
from scripts.rendering.generate_empirical_visualizations import (
    build_obstacle_rgba,
    compile_frames_to_media,
    draw_map_scene,
)

OUTPUT_DIR = PROJECT_ROOT / "docs" / "figures"
GZ_CACHE_60 = Path("/dev/shm/gz_frames_60fps/extreme_gauntlet")
GZ_CACHE = Path("/dev/shm/gz_xai_hero/extreme_gauntlet")
GZ_FALLBACK = PROJECT_ROOT / "data" / "gazebo_frames" / "extreme_gauntlet"

_XAI_STATE: Dict = {}


def _init_xai_worker(state: Dict):
    global _XAI_STATE
    _XAI_STATE = state


def _load_frame_img(gz_dir: Path, ext: str, pad: int, idx: int):
    p = gz_dir / f"chase_{idx:0{pad}d}.{ext}"
    if not p.exists():
        p = GZ_FALLBACK / f"chase_{min(89, idx // 10):03d}.png"
    with Image.open(p) as im:
        return np.array(im.convert("RGB"))


def _render_xai_frame(args: Tuple[int, str]):
    f_i, out_path = args
    st = _XAI_STATE
    n_intro, n_motion = st["n_intro"], st["n_motion"]
    if f_i < n_intro:
        m_i, finished, pulse = 0, False, 0.0
    elif f_i < n_intro + n_motion:
        m_i, finished, pulse = f_i - n_intro, False, 0.0
    else:
        m_i, finished = n_motion - 1, True
        pulse = (f_i - (n_intro + n_motion)) / 40.0 + 0.01

    sig = st["sig"]
    cx, cy, cth = float(sig["tx"][m_i]), float(sig["ty"][m_i]), float(sig["tth"][m_i])
    v_ora = 0.0 if finished else float(sig["v_ora"][m_i])
    w_ora = 0.0 if finished else float(sig["w_ora"][m_i])
    cur_lid = sig["lidar"][m_i]
    min_clr = float(sig["min_clr"][m_i])
    cur_t = float(sig["t_sec"][m_i])
    attr_cnn = sig["attr_cnn"][m_i]  # [lidar%, goal%, prev%]
    attr_mlp = sig["attr_mlp"][m_i]
    prog = m_i / max(1, n_motion - 1)
    zoom_r = 2.6

    fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor="#0d1117")
    gs = fig.add_gridspec(
        2, 2,
        width_ratios=[1.02, 1.18],
        height_ratios=[1.04, 0.96],
        left=0.045, right=0.97, top=0.870, bottom=0.110,
        wspace=0.24, hspace=0.26
    )

    # Top Header + Progress
    fig.text(
        0.045, 0.960,
        "RECORRIDO AUTÓNOMO EN DIRECTO Y ATRIBUCIÓN CAUSAL",
        fontsize=15.0, fontweight="bold", color="white"
    )
    fig.text(
        0.97, 0.960,
        f"60 FPS · {prog * 100:5.1f}%",
        fontsize=12.0, fontweight="bold", color="#2ecc71" if finished else "#00e5ff", ha="right"
    )
    ax_pbar = fig.add_axes([0.045, 0.935, 0.925, 0.008])
    ax_pbar.set_facecolor("#21262d")
    ax_pbar.set_xlim(0, 1)
    ax_pbar.set_ylim(0, 1)
    ax_pbar.axis("off")
    ax_pbar.add_patch(patches.Rectangle((0, 0), max(0.004, prog), 1, facecolor="#2ecc71" if finished else "#00e5ff"))

    # Col 0 Top: Zoom Táctico Local 2D + Anillos Safety
    ax_loc = fig.add_subplot(gs[0, 0])
    draw_map_scene(
        ax_loc, st["map_arr"], st["obs_rgb"], st["extent"],
        [cx - zoom_r, cx + zoom_r], [cy - zoom_r, cy + zoom_r],
        sig["tx"], sig["ty"], m_i, cx, cy, cth, cur_lid, sig["tx"][0], sig["ty"][0],
        goal_x=st["gx"] if math.hypot(st["gx"] - cx, st["gy"] - cy) < 4.5 else None,
        goal_y=st["gy"] if math.hypot(st["gx"] - cx, st["gy"] - cy) < 4.5 else None,
        traj_color="#00e5ff", robot_radius=0.18, lidar_dot_size=11,
        glow_trail=True, show_safety_rings=True,
        motion_vw=(v_ora, w_ora) if not finished else None, pulse_goal=pulse,
    )
    ax_loc.set_title(f"Recorrido Sensor Local LiDAR 360° (±2.6 m) · t={cur_t:.1f}s", fontweight="bold", color="#00e5ff", fontsize=11.5)
    ax_loc.tick_params(colors="#8b949e", labelsize=8.0)
    ax_loc.grid(True, linestyle=":", alpha=0.25, color="#6c757d")

    # Col 0 Bottom: Simulador Real Gazebo Harmonic 3D Chase-Cam
    ax_gz = fig.add_subplot(gs[1, 0])
    gz_idx = min(st["n_gz"] - 1, int(round(prog * (st["n_gz"] - 1))))
    ch_img = _load_frame_img(st["gz_dir"], st["gz_ext"], st["gz_pad"], gz_idx)
    ax_gz.set_facecolor("#11161f")
    ax_gz.imshow(ch_img)
    ax_gz.set_xticks([])
    ax_gz.set_yticks([])
    for sp in ax_gz.spines.values():
        sp.set_edgecolor("#ffb703")
        sp.set_linewidth(1.8)
    ax_gz.text(
        0.03, 0.94, f"GAZEBO 3D CHASE-CAM · Distancia mín={min_clr:.2f}m",
        transform=ax_gz.transAxes, fontsize=9.2, fontweight="bold", color="#e6edf3", va="top",
        bbox=dict(boxstyle="round,pad=0.25", fc="#0d1117", ec="#ffb703", alpha=0.9, lw=1.2)
    )

    # Col 1 (altura completa): Descomposición Causal En Vivo (Barras apiladas horizontales CNN vs MLP)
    ax_bar = fig.add_subplot(gs[:, 1])
    ax_bar.set_facecolor("#161b22")
    ax_bar.set_xlim(0, 100)
    ax_bar.set_ylim(-0.45, 2.25)
    ax_bar.set_yticks([0.35, 1.45])
    mean_lid_mlp = float(np.mean(sig["attr_mlp"][:, 0] + sig["attr_mlp"][:, 1]))
    mean_lid_cnn = float(np.mean(sig["attr_cnn"][:, 0] + sig["attr_cnn"][:, 1]))
    ax_bar.set_yticklabels(
        [f"PolicyMLP\n({mean_lid_mlp:.0f}% Entorno)", f"CNN 1D Circular\n({mean_lid_cnn:.0f}% Entorno)"],
        color="white", fontweight="bold", fontsize=11.5,
    )
    ax_bar.set_xlabel("De dónde sale la decisión de giro en cada instante (%)", color="#ced4da", fontsize=11.0, labelpad=8)
    ax_bar.set_title("Atribución Causal En Vivo: LiDAR vs Meta vs Velocidad Previa", fontweight="bold", color="#ffd32a", fontsize=13.5, pad=14)
    ax_bar.grid(True, axis="x", linestyle=":", color="#495057", alpha=0.45)

    for row_y, attr in [(1.45, attr_cnn), (0.35, attr_mlp)]:
        l_p, g_p, p_p = float(attr[0]), float(attr[1]), float(attr[2])
        ax_bar.barh([row_y], [l_p], height=0.56, color="#00e5ff", edgecolor="#0d1117", lw=1.5)
        ax_bar.barh([row_y], [g_p], left=[l_p], height=0.56, color="#2ecc71", edgecolor="#0d1117", lw=1.5)
        ax_bar.barh([row_y], [p_p], left=[l_p + g_p], height=0.56, color="#ff4d6d", edgecolor="#0d1117", lw=1.5)
        if l_p > 10:
            ax_bar.text(l_p / 2, row_y, f"Láser LiDAR\n{l_p:.0f}%", ha="center", va="center", color="#0d1117", fontweight="bold", fontsize=11.0)
        if g_p > 10:
            ax_bar.text(l_p + g_p / 2, row_y, f"Meta\n{g_p:.0f}%", ha="center", va="center", color="#0d1117", fontweight="bold", fontsize=10.8)
        if p_p > 8:
            ax_bar.text(l_p + g_p + p_p / 2, row_y, f"Vel. previa\n{p_p:.0f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=10.5)

    ax_bar.tick_params(colors="#ced4da", labelsize=10.0)
    legend_handles = [
        patches.Patch(facecolor="#00e5ff", label="Láser LiDAR 360° (obstáculos)"),
        patches.Patch(facecolor="#2ecc71", label="Rumbo a Meta"),
        patches.Patch(facecolor="#ff4d6d", label="Velocidad previa (atajo bloqueado)"),
    ]
    ax_bar.legend(
        handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, -0.10),
        ncol=3, fontsize=9.8, facecolor="#0d1117", edgecolor="#30363d", labelcolor="white"
    )

    if f_i < n_intro:
        alpha_fade = 0.88 * ((1.0 - f_i / max(1, n_intro)) ** 1.4)
        fig.patches.append(patches.Rectangle((0, 0), 1, 1, transform=fig.transFigure, facecolor="#0d1117", alpha=alpha_fade, zorder=100))

    plt.savefig(out_path, facecolor="#0d1117", pil_kwargs={"compress_level": 1})
    plt.close("all")


def main():
    print("======================================================================")
    print(" RENDERIZADOR VÍDEO SOTA XAI 'NEURAL BRAIN IN REAL-TIME' (60 FPS)")
    print("======================================================================")
    d = np.load(PROJECT_ROOT / "data" / "demonstrations" / "extreme_gauntlet_nav2.npz", allow_pickle=True)
    poses = d["poses"]
    obs = d["observations"]
    acts = d["actions"]
    goal = d["goal"]

    from PIL import Image as PILImg
    map_arr = np.flipud(np.array(PILImg.open(PROJECT_ROOT / "data" / "maps" / "extreme_gauntlet.pgm")))
    obs_rgb = build_obstacle_rgba(map_arr)
    h, w = map_arr.shape
    extent = [-9.0, -9.0 + w * 0.03, -7.0, -7.0 + h * 0.03]

    cnn_m, _, _ = load_policy(PROJECT_ROOT / "checkpoints" / "best_policy_cnn.pth", "cnn")
    mlp_m, _, _ = load_policy(PROJECT_ROOT / "checkpoints" / "best_policy_mlp.pth", "mlp")

    sal_c = compute_exact_saliency(cnn_m, obs, batch_size=256)
    sal_m = compute_exact_saliency(mlp_m, obs, batch_size=256)

    gz_dir = GZ_CACHE_60 if (GZ_CACHE_60 / "manifest.json").exists() else (GZ_CACHE if (GZ_CACHE / "manifest.json").exists() else GZ_FALLBACK)
    gz_ext = "jpg" if (gz_dir == GZ_CACHE_60 or gz_dir == GZ_CACHE) else "png"
    n_gz = len(list(gz_dir.glob(f"chase_*.{gz_ext}")))
    gz_pad = 5 if n_gz >= 1000 else (3 if n_gz <= 999 and gz_dir == GZ_FALLBACK else 3)
    if (gz_dir / "manifest.json").exists():
        import json
        man = json.loads((gz_dir / "manifest.json").read_text(encoding="utf-8"))
        gz_ext = man.get("ext", gz_ext)
        gz_pad = int(man.get("pad", gz_pad))
        n_gz = int(man.get("num_frames", n_gz))

    n_intro, n_motion, n_outro = 30, 900, 120  # 1050 frames @ 60 FPS = 17.5 s ultra-nítido
    t_a = np.linspace(0.0, 1.0, len(acts))
    t_p = np.linspace(0.0, 1.0, len(poses))
    t_o = np.linspace(0.0, 1.0, n_motion)

    tx = np.interp(t_o, t_p, poses[:, 0])
    ty = np.interp(t_o, t_p, poses[:, 1])
    tth = np.interp(t_o, t_p, np.unwrap(poses[:, 2]))
    v_ora = np.interp(t_o, t_a, acts[:, 0])
    w_ora = np.interp(t_o, t_a, acts[:, 1])
    v_cnn = np.interp(t_o, t_a, sal_c["preds"][:, 0])
    w_cnn = np.interp(t_o, t_a, sal_c["preds"][:, 1])
    v_mlp = np.interp(t_o, t_a, sal_m["preds"][:, 0])
    w_mlp = np.interp(t_o, t_a, sal_m["preds"][:, 1])

    lid = np.column_stack([np.interp(t_o, t_a, obs[:, b] * 3.50) for b in range(36)])
    sw_c = np.column_stack([np.interp(t_o, t_a, sal_c["grad_w"][:, b]) for b in range(36)])
    sw_m = np.column_stack([np.interp(t_o, t_a, sal_m["grad_w"][:, b]) for b in range(36)])

    def grp_series(gw):
        s_lid = np.sum(gw[:, :36], axis=1)
        s_goal = np.sum(gw[:, 36:38], axis=1)
        s_prev = np.sum(gw[:, 38:40], axis=1)
        tot = np.maximum(1e-6, s_lid + s_goal + s_prev)
        raw = np.column_stack([100 * s_lid / tot, 100 * s_goal / tot, 100 * s_prev / tot])
        return np.column_stack([np.interp(t_o, t_a, raw[:, k]) for k in range(3)])

    order = np.argsort(LIDAR_ANGLES)
    th_s = LIDAR_ANGLES[order]
    th_closed = np.concatenate([th_s, [th_s[0] + 2 * np.pi]])
    polar_rmax = float(max(np.percentile(sw_m, 99), np.percentile(sw_c, 99), 0.03) * 1.15)

    cnn_lat_ms, mlp_lat_ms, cf_ratio = 0.20, 0.10, 1.0
    xai_sum_p = PROJECT_ROOT / "data" / "analysis" / "xai_telemetry_summary.json"
    if xai_sum_p.exists():
        import json
        xs = json.loads(xai_sum_p.read_text(encoding="utf-8"))
        cnn_lat_ms = float(xs["cnn"]["latency"]["p50_ms"])
        mlp_lat_ms = float(xs["mlp"]["latency"]["p50_ms"])
        cf_ratio = float(xs["cnn"]["counterfactual"]["causal_dominance_ratio"])

    state = {
        "n_intro": n_intro,
        "n_motion": n_motion,
        "duration": len(acts) * 0.1,
        "gx": float(goal[0]),
        "gy": float(goal[1]),
        "cnn_lat_ms": cnn_lat_ms,
        "mlp_lat_ms": mlp_lat_ms,
        "cf_ratio": cf_ratio,
        "map_arr": map_arr,
        "obs_rgb": obs_rgb,
        "extent": extent,
        "gz_dir": gz_dir,
        "gz_ext": gz_ext,
        "gz_pad": gz_pad,
        "n_gz": n_gz,
        "polar_order": order,
        "th_closed": th_closed,
        "polar_rmax": polar_rmax,
        "sig": {
            "tx": tx, "ty": ty, "tth": tth,
            "v_ora": v_ora, "w_ora": w_ora,
            "v_cnn": v_cnn, "w_cnn": w_cnn,
            "v_mlp": v_mlp, "w_mlp": w_mlp,
            "lidar": lid, "min_clr": np.min(lid, axis=1),
            "t_sec": t_o * (len(acts) * 0.1),
            "sal_w_cnn": sw_c, "sal_w_mlp": sw_m,
            "attr_cnn": grp_series(sal_c["grad_w"]),
            "attr_mlp": grp_series(sal_m["grad_w"]),
        },
    }

    tmp_dir = PROJECT_ROOT / "data" / ".tmp_mp4_xai"
    shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        n_total = n_intro + n_motion + n_outro
        n_workers = max(1, min(5, os.cpu_count() or 4))
        ctx = mp.get_context("fork")
        tasks = [(i, str(tmp_dir / f"frame_{i:05d}.png")) for i in range(n_total)]
        with ctx.Pool(processes=n_workers, initializer=_init_xai_worker, initargs=(state,), maxtasksperchild=45) as pool:
            pool.map(_render_xai_frame, tasks, chunksize=10)
        frame_files = [tmp_dir / f"frame_{i:05d}.png" for i in range(n_total)]
        compile_frames_to_media(
            frame_files, tmp_dir,
            OUTPUT_DIR / "robot_xai_neural_brain.gif",
            OUTPUT_DIR / "robot_xai_neural_brain.mp4",
            fixed_size=(1920, 1080),
            fps=60,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        gc.collect()


if __name__ == "__main__":
    main()
