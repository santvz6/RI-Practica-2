#!/usr/bin/env python3
"""
Auditoría empírica XAI (Explainable AI) y diagnóstico de Causal Confusion sobre
checkpoints reales PyTorch (`best_policy_cnn.pth` y `best_policy_mlp.pth`).

Calcula mediante autograd exacto sobre muestras reales (`expert_nav2` + 4 mundos OOD):
  1. Atribución absoluta |d(v,w)/dx_i| y peso relativo por grupo (`LiDAR 0..35`, `Meta 36..37`, `Estado prev_v/w 38..39`).
  2. Perfil polar 360° de sensibilidad LiDAR para dirección angular `w` y velocidad `v`.
  3. Test contrafactual de Causal Confusion (`flip prev_w` vs `obstáculo frontal cercano`).
  4. Benchmark real de latencia en CPU (p50, p95, p99, Hz).
  5. Exporta `docs/figures/fig6_xai_causal_confusion.png` (300 DPI) y
     `data/analysis/studio_data.json` + `data/analysis/xai_telemetry_summary.json` para el Studio interactivo.
"""

import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.training.config import TrainingConfig
from src.training.models import Policy1DCNN, PolicyMLP


OUTPUT_FIG = PROJECT_ROOT / "docs" / "figures" / "fig6_xai_causal_confusion.png"
STUDIO_JSON = PROJECT_ROOT / "data" / "analysis" / "studio_data.json"
XAI_JSON = PROJECT_ROOT / "data" / "analysis" / "xai_telemetry_summary.json"
EXPERT_NPZ = PROJECT_ROOT / "data" / "demonstrations" / "fair_local_dwa_nav.npz"
CNN_CKPT = PROJECT_ROOT / "checkpoints" / "best_policy_cnn.pth"
MLP_CKPT = PROJECT_ROOT / "checkpoints" / "best_policy_mlp.pth"

COMPLEX_WORLDS = [
    {"key": "extreme_gauntlet", "title": "1. Chicane Logística", "color": "#00e5ff", "subtitle": "Tabiques Alternos + Pilares"},
    {"key": "spiral_labyrinth", "title": "2. Laberinto Espiral", "color": "#c77dff", "subtitle": "Espiral Concéntrica al Núcleo"},
    {"key": "warehouse_u_traps", "title": "3. Almacén Trampas en U", "color": "#ffb703", "subtitle": "Bolsillos Ciegos + Pallets"},
    {"key": "asteroid_slalom", "title": "4. Arrecife Asteroides OOD", "color": "#ff4d6d", "subtitle": "3 Arrecifes + Slalom Orgánico"},
]

LIDAR_ANGLES = -np.pi / 2.0 + (np.arange(36) + 0.5) * (2.0 * np.pi / 36.0)


def load_policy(ckpt_path: Path, arch_hint: str):
    ckpt = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
    cfg = ckpt.get("config", TrainingConfig())
    mtype = ckpt.get("model_type", arch_hint).lower()
    model = Policy1DCNN(cfg) if mtype == "cnn" else PolicyMLP(cfg)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    return model, mtype, cfg


def compute_exact_saliency(model: torch.nn.Module, obs_np: np.ndarray, batch_size: int = 512) -> Dict[str, np.ndarray]:
    """Calcula Jacobiano por muestra exacto |dv/dx| y |dw/dx| (batch autograd exacto sin mezcla)."""
    n = len(obs_np)
    grad_v = np.zeros((n, 40), dtype=np.float32)
    grad_w = np.zeros((n, 40), dtype=np.float32)
    preds = np.zeros((n, 2), dtype=np.float32)

    for start in range(0, n, batch_size):
        end = min(n, start + batch_size)
        x = torch.tensor(obs_np[start:end], dtype=torch.float32, requires_grad=True)
        out = model(x)
        preds[start:end] = out.detach().numpy()

        model.zero_grad(set_to_none=True)
        gv = torch.autograd.grad(out[:, 0].sum(), x, retain_graph=True)[0]
        gw = torch.autograd.grad(out[:, 1].sum(), x)[0]
        grad_v[start:end] = np.abs(gv.detach().numpy())
        grad_w[start:end] = np.abs(gw.detach().numpy())

    # Normalizado ponderado |x_i * dx_i| también útil, pero Jacobiano puro mide sensibilidad física exacta
    ixg_w = grad_w * np.abs(obs_np)
    ixg_v = grad_v * np.abs(obs_np)
    return {
        "preds": preds,
        "grad_v": grad_v,
        "grad_w": grad_w,
        "ixg_v": ixg_v,
        "ixg_w": ixg_w,
    }


def summarize_attribution(grad_arr: np.ndarray) -> Dict[str, float]:
    mean_ch = np.mean(grad_arr, axis=0)
    lidar_sum = float(np.sum(mean_ch[:36]))
    goal_sum = float(np.sum(mean_ch[36:38]))
    prev_v_s = float(mean_ch[38])
    prev_w_s = float(mean_ch[39])
    total = max(1e-9, lidar_sum + goal_sum + prev_v_s + prev_w_s)
    return {
        "lidar_pct": 100.0 * lidar_sum / total,
        "goal_pct": 100.0 * goal_sum / total,
        "prev_v_pct": 100.0 * prev_v_s / total,
        "prev_w_pct": 100.0 * prev_w_s / total,
        "prev_total_pct": 100.0 * (prev_v_s + prev_w_s) / total,
        "per_channel_mean": mean_ch.tolist(),
    }


def counterfactual_causal_probe(model: torch.nn.Module, obs_np: np.ndarray) -> Dict[str, float]:
    """Prueba contrafactual sobre muestras de evasión activa (min LiDAR < 0.85 m):
      Test A: Invertir inercia angular previa obs[39] -> -obs[39] manteniendo LiDAR intacto.
      Test B: Inyectar obstáculo crítico frontal-izq (sectores 10..14 -> 0.08 = 0.28 m) manteniendo obs[39] intacto.
    """
    min_ranges = np.min(obs_np[:, :36], axis=1) * 3.50
    evasion_mask = (min_ranges < 0.85) & (np.abs(obs_np[:, 39]) > 0.12)
    sub = obs_np[evasion_mask]
    if len(sub) < 20:
        sub = obs_np[:500]

    with torch.no_grad():
        base_out = model(torch.tensor(sub, dtype=torch.float32)).numpy()

        cf_flip_w = sub.copy()
        cf_flip_w[:, 39] = -cf_flip_w[:, 39]
        out_flip = model(torch.tensor(cf_flip_w, dtype=torch.float32)).numpy()

        cf_obs_inject = sub.copy()
        cf_obs_inject[:, 10:15] = np.minimum(cf_obs_inject[:, 10:15], 0.08)
        out_obs = model(torch.tensor(cf_obs_inject, dtype=torch.float32)).numpy()

    dw_flip = float(np.mean(np.abs(out_flip[:, 1] - base_out[:, 1])))
    sign_flip_rate = float(np.mean(np.sign(out_flip[:, 1]) != np.sign(base_out[:, 1]))) * 100.0
    dw_obs = float(np.mean(np.abs(out_obs[:, 1] - base_out[:, 1])))
    dv_obs = float(np.mean(np.abs(out_obs[:, 0] - base_out[:, 0])))
    return {
        "n_samples": int(len(sub)),
        "dw_on_prev_w_flip_rad_s": dw_flip,
        "sign_flip_rate_pct": sign_flip_rate,
        "dw_on_front_obstacle_rad_s": dw_obs,
        "dv_on_front_obstacle_m_s": dv_obs,
        "causal_dominance_ratio": dw_flip / max(1e-6, dw_obs),
    }


def benchmark_latency(model: torch.nn.Module, n_iters: int = 2000) -> Dict[str, float]:
    sample = np.random.default_rng(42).uniform(0.1, 0.9, size=(1, 40)).astype(np.float32)
    t_tensor = torch.from_numpy(sample)
    with torch.no_grad():
        for _ in range(100):
            _ = model(t_tensor)
        times_ms = []
        for _ in range(n_iters):
            t0 = time.perf_counter()
            _ = model(t_tensor)
            times_ms.append((time.perf_counter() - t0) * 1000.0)
    arr = np.asarray(times_ms)
    mean_ms = float(np.mean(arr))
    return {
        "mean_ms": mean_ms,
        "p50_ms": float(np.percentile(arr, 50)),
        "p95_ms": float(np.percentile(arr, 95)),
        "p99_ms": float(np.percentile(arr, 99)),
        "hz": float(1000.0 / max(1e-6, mean_ms)),
    }


def generate_fig6_xai(summary: Dict):
    print("--> Generando Figura 6 XAI (300 DPI): Polar Saliency + Causal Confusion Forensics...")
    fig = plt.figure(figsize=(18.5, 12.2), facecolor="#0d1117")
    gs = fig.add_gridspec(2, 2, hspace=0.34, wspace=0.26, left=0.06, right=0.96, top=0.84, bottom=0.07)

    cnn_polar = np.asarray(summary["cnn"]["id_grad_w_attr"]["per_channel_mean"][:36])
    mlp_polar = np.asarray(summary["mlp"]["id_grad_w_attr"]["per_channel_mean"][:36])

    # (a) Polar 360° LiDAR Saliency Map (∂ω/∂LiDAR_i)
    ax_pol = fig.add_subplot(gs[0, 0], polar=True)
    ax_pol.set_facecolor("#161b22")
    angs_robot = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    angs_closed = np.concatenate([angs_robot, [angs_robot[0]]])
    # Convertir ángulo LIDAR_ANGLES (0 = frente en cuadro robot? LIDAR_ANGLES = -90°..+270°, frente es bin 9 = 0 rad!)
    theta_front_0 = LIDAR_ANGLES
    order = np.argsort(theta_front_0)
    th_sorted = theta_front_0[order]
    th_closed = np.concatenate([th_sorted, [th_sorted[0] + 2 * np.pi]])

    cnn_s = cnn_polar[order]
    mlp_s = mlp_polar[order]
    cnn_c = np.concatenate([cnn_s, [cnn_s[0]]])
    mlp_c = np.concatenate([mlp_s, [mlp_s[0]]])

    ax_pol.plot(th_closed, cnn_c, color="#00e5ff", linewidth=2.5, label="Policy1DCNN |∂ω/∂LiDAR|")
    ax_pol.fill(th_closed, cnn_c, color="#00e5ff", alpha=0.22)
    ax_pol.plot(th_closed, mlp_c, color="#ff7b54", linewidth=2.0, linestyle="--", label="PolicyMLP |∂ω/∂LiDAR|")
    ax_pol.fill(th_closed, mlp_c, color="#ff7b54", alpha=0.14)
    ax_pol.set_theta_zero_location("N")
    ax_pol.set_theta_direction(1)
    ax_pol.set_title("(a) Sensibilidad Angular LiDAR 360° (|∂ω/∂LiDAR|)", fontweight="bold", fontsize=11.5, color="white", pad=16)
    ax_pol.tick_params(colors="#ced4da", labelsize=9)
    ax_pol.grid(True, linestyle=":", color="#495057", alpha=0.6)
    ax_pol.legend(loc="lower center", bbox_to_anchor=(0.5, -0.22), ncol=2, facecolor="#0d1117", edgecolor="#30363d", labelcolor="white", fontsize=9.2)

    # (b) Atribución de Características % (LiDAR vs Meta vs Feedback Autoregresivo prev_v/w)
    ax_grp = fig.add_subplot(gs[0, 1])
    ax_grp.set_facecolor("#161b22")
    groups = ["LiDAR 360°\n(36 sensores)", "Vector Meta\n(dist, ángulo)", "Velocidades Prev.\n(prev_v, prev_w)"]
    cnn_w_pct = [
        summary["cnn"]["id_grad_w_attr"]["lidar_pct"],
        summary["cnn"]["id_grad_w_attr"]["goal_pct"],
        summary["cnn"]["id_grad_w_attr"]["prev_total_pct"],
    ]
    mlp_w_pct = [
        summary["mlp"]["id_grad_w_attr"]["lidar_pct"],
        summary["mlp"]["id_grad_w_attr"]["goal_pct"],
        summary["mlp"]["id_grad_w_attr"]["prev_total_pct"],
    ]
    x = np.arange(len(groups))
    w_bar = 0.34
    b1 = ax_grp.bar(x - w_bar / 2, cnn_w_pct, w_bar, label="Policy1DCNN (Giro ω)", color="#00e5ff", edgecolor="#0d1117")
    b2 = ax_grp.bar(x + w_bar / 2, mlp_w_pct, w_bar, label="PolicyMLP (Giro ω)", color="#ff7b54", edgecolor="#0d1117")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax_grp.text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", color="white", fontweight="bold", fontsize=9.5)
    ax_grp.set_ylim(0, max(max(cnn_w_pct), max(mlp_w_pct)) + 16)
    ax_grp.set_xticks(x)
    ax_grp.set_xticklabels(groups, color="#e6edf3", fontweight="bold")
    ax_grp.set_ylabel("Peso de Gradiente Causal |∂ω/∂x| (%)", color="#ced4da")
    ax_grp.set_title("(b) Descomposición Causal en Behavioral Cloning (obs[0:40])", fontweight="bold", fontsize=12, color="white", pad=12)
    ax_grp.tick_params(colors="#ced4da")
    ax_grp.grid(True, axis="y", linestyle=":", color="#495057", alpha=0.5)
    ax_grp.legend(loc="upper left", facecolor="#0d1117", edgecolor="#30363d", labelcolor="white", fontsize=9.2)

    # (c) Prueba Contrafactual de Causal Confusion
    ax_cf = fig.add_subplot(gs[1, 0])
    ax_cf.set_facecolor("#161b22")
    cf_labels = ["Invertir inercia prevía\n(prev_w → -prev_w)", "Inyectar obstáculo frontal\n(LiDAR frontal → 0.28 m)"]
    cnn_cf = [summary["cnn"]["counterfactual"]["dw_on_prev_w_flip_rad_s"], summary["cnn"]["counterfactual"]["dw_on_front_obstacle_rad_s"]]
    mlp_cf = [summary["mlp"]["counterfactual"]["dw_on_prev_w_flip_rad_s"], summary["mlp"]["counterfactual"]["dw_on_front_obstacle_rad_s"]]
    xc = np.arange(len(cf_labels))
    bc1 = ax_cf.bar(xc - w_bar / 2, cnn_cf, w_bar, label="Policy1DCNN", color="#c77dff", edgecolor="#0d1117")
    bc2 = ax_cf.bar(xc + w_bar / 2, mlp_cf, w_bar, label="PolicyMLP", color="#ffb703", edgecolor="#0d1117")
    for bars in (bc1, bc2):
        for bar in bars:
            h = bar.get_height()
            ax_cf.text(bar.get_x() + bar.get_width() / 2, h + 0.015, f"{h:.3f} rad/s", ha="center", va="bottom", color="white", fontweight="bold", fontsize=9.2)
    ax_cf.set_ylim(0, max(max(cnn_cf), max(mlp_cf)) * 1.42)
    ax_cf.set_xticks(xc)
    ax_cf.set_xticklabels(cf_labels, color="#e6edf3", fontweight="bold")
    ax_cf.set_ylabel("Cambio Medio en Predicción |Δω| (rad/s)", color="#ced4da")
    ax_cf.set_title("(c) Test Contrafactual: Causal Confusion (prev_w vs Obstáculo)", fontweight="bold", fontsize=12, color="white", pad=12)
    ax_cf.tick_params(colors="#ced4da")
    ax_cf.grid(True, axis="y", linestyle=":", color="#495057", alpha=0.5)
    ax_cf.legend(loc="upper right", facecolor="#0d1117", edgecolor="#30363d", labelcolor="white", fontsize=9.2)

    ratio_cnn = summary["cnn"]["counterfactual"]["causal_dominance_ratio"]
    ratio_msg = (
        f"Ratio prev_w / Obstáculo (CNN): {ratio_cnn:.2f}× (Sin atajo ✓)\nInversión por prev_w: {summary['cnn']['counterfactual']['sign_flip_rate_pct']:.1f}%"
        if ratio_cnn < 1.0
        else f"Ratio atajo prev_w / Obstáculo (CNN): {ratio_cnn:.1f}×\nInversión forzada de giro: {summary['cnn']['counterfactual']['sign_flip_rate_pct']:.1f}%"
    )
    ax_cf.text(
        0.66, 0.56,
        ratio_msg,
        transform=ax_cf.transAxes, ha="center", va="center",
        color="#2ecc71" if ratio_cnn < 1.0 else "#ffd32a", fontweight="bold", fontsize=9.2,
        bbox=dict(boxstyle="round,pad=0.35", fc="#0d1117", ec="#2ecc71" if ratio_cnn < 1.0 else "#ffd32a", lw=1.2)
    )

    # (d) Latencia Real Medidas en CPU + Frecuencia de Control
    ax_lat = fig.add_subplot(gs[1, 1])
    ax_lat.set_facecolor("#161b22")
    sys_names = ["Nav2 Clásico\n(DWB + Costmap)", "Policy1DCNN\n(PyTorch CPU)", "PolicyMLP\n(PyTorch CPU)"]
    lat_vals = [35.90, summary["cnn"]["latency"]["p50_ms"], summary["mlp"]["latency"]["p50_ms"]]
    lat_p95 = [35.90, summary["cnn"]["latency"]["p95_ms"], summary["mlp"]["latency"]["p95_ms"]]
    cols_lat = ["#4cc9f0", "#2ecc71", "#ffd32a"]
    xl = np.arange(len(sys_names))
    bl = ax_lat.bar(xl, lat_vals, width=0.45, color=cols_lat, edgecolor="#0d1117")
    ax_lat.set_yscale("log")
    ax_lat.set_ylim(0.05, 90.0)
    ax_lat.set_xticks(xl)
    ax_lat.set_xticklabels(sys_names, color="#e6edf3", fontweight="bold")
    ax_lat.set_ylabel("Latencia por Ciclo p50 (ms, escala log)", color="#ced4da")
    ax_lat.set_title("(d) Aceleración Computacional Medida en CPU (2000 ciclos)", fontweight="bold", fontsize=12, color="white", pad=12)
    ax_lat.tick_params(colors="#ced4da")
    ax_lat.grid(True, axis="y", linestyle=":", color="#495057", alpha=0.5)
    for idx_b, bar in enumerate(bl):
        h = bar.get_height()
        extra = f" (p95: {lat_p95[idx_b]:.2f}ms)" if idx_b > 0 else " (ref. ROS2)"
        ax_lat.text(bar.get_x() + bar.get_width() / 2, h * 1.18, f"{h:.2f} ms{extra}", ha="center", va="bottom", color="white", fontweight="bold", fontsize=9.0)

    speedup_cnn = 35.90 / max(1e-6, summary["cnn"]["latency"]["mean_ms"])
    ax_lat.text(
        0.55, 0.85,
        f"CNN Speedup vs Nav2: {speedup_cnn:.0f}× ({summary['cnn']['latency']['hz']:.0f} Hz)",
        transform=ax_lat.transAxes, ha="center", va="center", color="#2ecc71", fontweight="bold", fontsize=9.8,
        bbox=dict(boxstyle="round,pad=0.35", fc="#0d1117", ec="#2ecc71", lw=1.3)
    )

    fig.suptitle(
        "Auditoría Forense XAI (Explainable AI) & Causal Confusion sobre Checkpoints PyTorch Reales",
        fontsize=15.0, fontweight="bold", color="white", y=0.96
    )
    OUTPUT_FIG.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_FIG, dpi=300, facecolor="#0d1117")
    plt.close(fig)
    print(f"    Guardado Figura 6 XAI: {OUTPUT_FIG} ({OUTPUT_FIG.stat().st_size / 1024:.1f} KB)")


def build_studio_payload(cnn_model: torch.nn.Module, summary: Dict):
    """Exporta payload ligero (~180 frames/mundo con Gazebo paths + Saliency CNN) para Studio HTML interactivo."""
    print("--> Exportando payload interactivo para Presentation Studio HTML...")
    worlds_data = []
    for wspec in COMPLEX_WORLDS:
        key = wspec["key"]
        npz_p = PROJECT_ROOT / "data" / "demonstrations" / f"{key}_nav2.npz"
        d = np.load(npz_p, allow_pickle=True)
        meta = json.loads(str(d["metadata"].item()))
        obs = d["observations"]
        acts = d["actions"]
        poses = d["poses"]
        goal = d["goal"]
        gpath = d["global_path"] if "global_path" in d else poses[:, :2]

        manifest = json.loads((PROJECT_ROOT / "data" / "gazebo_frames" / key / "manifest.json").read_text(encoding="utf-8"))
        gz_indices = manifest["pose_indices"]  # 90 keyframes sincronizados con gazebo_frames/{key}

        sub_obs = obs[np.minimum(gz_indices, len(obs) - 1)]
        sal = compute_exact_saliency(cnn_model, sub_obs, batch_size=128)

        # Extraer contorno de obstáculos como lista compacta desde JSON/PGM? Mejor PGM downsample o polígonos SDF!
        from PIL import Image
        pgm = np.flipud(np.array(Image.open(PROJECT_ROOT / "data" / "maps" / f"{key}.pgm")))
        # Guardar grilla binaria downsampleada 180x140 (0.10 m/celda) como RLE compacto o base64/lista
        # Submuestreo 3x: (467, 600) -> (155, 200) -> run-length / rect list es < 15 KB!
        obs_bin = (pgm[::3, ::3] < 128).astype(np.uint8)
        obs_y, obs_x = np.where(obs_bin == 1)
        # Compactar coordenadas ocupadas en mm decímetros [row, col]
        cum_dist = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(poses[:, 0]), np.diff(poses[:, 1])))])

        # Path downsample para dibujar estela fluida sin saturar JSON
        step_path = max(1, len(poses) // 260)
        full_trail = [[round(float(poses[i, 0]), 2), round(float(poses[i, 1]), 2)] for i in range(0, len(poses), step_path)]
        if full_trail[-1] != [round(float(poses[-1, 0]), 2), round(float(poses[-1, 1]), 2)]:
            full_trail.append([round(float(poses[-1, 0]), 2), round(float(poses[-1, 1]), 2)])

        # Guardar celdas de obstáculo agrupadas por runs horizontales [y_idx, x_start, x_end]
        runs = []
        h_s, w_s = obs_bin.shape
        for ry in range(h_s):
            row = obs_bin[ry]
            in_run = False
            rs = 0
            for rx in range(w_s):
                if row[rx] == 1 and not in_run:
                    in_run = True
                    rs = rx
                elif row[rx] == 0 and in_run:
                    in_run = False
                    runs.append([ry, rs, rx - 1])
            if in_run:
                runs.append([ry, rs, w_s - 1])

        frames = []
        for f_i, p_idx in enumerate(gz_indices):
            a_idx = min(p_idx, len(acts) - 1)
            lidar_m = np.round(sub_obs[f_i, :36] * 3.50, 2).tolist()
            sw_raw = sal["grad_w"][f_i, :36]
            sw_norm = np.round(sw_raw / max(1e-6, float(np.max(sw_raw))), 3).tolist()
            grp_sum = float(np.sum(sal["grad_w"][f_i, :36]) + np.sum(sal["grad_w"][f_i, 36:38]) + np.sum(sal["grad_w"][f_i, 38:40]))
            frames.append({
                "i": int(f_i),
                "t": round(a_idx * 0.1, 1),
                "x": round(float(poses[p_idx, 0]), 3),
                "y": round(float(poses[p_idx, 1]), 3),
                "th": round(float(poses[p_idx, 2]), 3),
                "v": round(float(acts[a_idx, 0]), 3),
                "w": round(float(acts[a_idx, 1]), 3),
                "v_cnn": round(float(sal["preds"][f_i, 0]), 3),
                "w_cnn": round(float(sal["preds"][f_i, 1]), 3),
                "dist": round(float(cum_dist[p_idx]), 2),
                "clr": round(float(np.min(sub_obs[f_i, :36]) * 3.50), 2),
                "lidar": lidar_m,
                "sal_w": sw_norm,
                "attr": [
                    round(100.0 * float(np.sum(sal["grad_w"][f_i, :36])) / max(1e-6, grp_sum), 1),
                    round(100.0 * float(np.sum(sal["grad_w"][f_i, 36:38])) / max(1e-6, grp_sum), 1),
                    round(100.0 * float(np.sum(sal["grad_w"][f_i, 38:40])) / max(1e-6, grp_sum), 1),
                ],
                "iso": f"../data/gazebo_frames/{key}/iso_{f_i:03d}.png",
                "chase": f"../data/gazebo_frames/{key}/chase_{f_i:03d}.png",
            })

        gp_step = max(1, len(gpath) // 120)
        gp_pts = [[round(float(gpath[i, 0]), 2), round(float(gpath[i, 1]), 2)] for i in range(0, len(gpath), gp_step)]

        worlds_data.append({
            "key": key,
            "title": wspec["title"],
            "subtitle": wspec["subtitle"],
            "color": wspec["color"],
            "meta": meta,
            "map_shape": [int(h_s), int(w_s)],
            "map_runs": runs,
            "global_path": gp_pts,
            "full_trail": full_trail,
            "goal": [round(float(goal[0]), 2), round(float(goal[1]), 2)],
            "frames": frames,
        })

    payload = {
        "summary": summary,
        "benchmark": summary.get("benchmark", {}),
        "training": summary.get("training", {}),
        "worlds": worlds_data,
    }
    STUDIO_JSON.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"    Guardado Studio JSON: {STUDIO_JSON} ({STUDIO_JSON.stat().st_size / 1024:.1f} KB)")


def _collect_training_stats() -> Dict:
    """Extrae métricas reales de los logs de entrenamiento y dataset activo."""
    stats: Dict = {"dataset_name": EXPERT_NPZ.name}
    if EXPERT_NPZ.exists():
        d = np.load(EXPERT_NPZ, allow_pickle=True)
        stats["samples"] = int(len(d["observations"]))
        stats["episodes"] = int(len(np.unique(d["episode_ids"])))
        stats["mean_v_mps"] = round(float(np.mean(d["actions"][:, 0])), 3)

    pat = r"Época \[(\d+)/\d+\] Train Loss: ([\d\.]+) \| Val Loss: ([\d\.]+) \| MAE v: ([\d\.]+) m/s \| MAE w: ([\d\.]+) rad/s"
    for key, log_name in [("cnn", "train_cnn.log"), ("mlp", "train_mlp.log")]:
        lp = PROJECT_ROOT / "data" / "analysis" / log_name
        if lp.exists():
            matches = re.findall(pat, lp.read_text(encoding="utf-8"))
            if matches:
                losses = [float(m[2]) for m in matches]
                best_i = int(np.argmin(losses))
                stats[key] = {
                    "epochs_ran": int(matches[-1][0]),
                    "best_epoch": int(matches[best_i][0]),
                    "min_val_loss": float(losses[best_i]),
                    "min_mae_v": float(min(float(m[3]) for m in matches)),
                    "min_mae_w": float(min(float(m[4]) for m in matches)),
                }
    return stats


def main():
    print("======================================================================")
    print(" AUDITORÍA XAI & CAUSAL CONFUSION + BENCHMARK LATENCIA REAL PYTORCH")
    print("======================================================================")
    d_exp = np.load(EXPERT_NPZ)
    obs_id = d_exp["observations"]

    d_ext = np.load(PROJECT_ROOT / "data" / "demonstrations" / "extreme_gauntlet_nav2.npz")
    obs_ood = d_ext["observations"]

    cnn_model, _, _ = load_policy(CNN_CKPT, "cnn")
    mlp_model, _, _ = load_policy(MLP_CKPT, "mlp")

    sal_cnn_id = compute_exact_saliency(cnn_model, obs_id)
    sal_mlp_id = compute_exact_saliency(mlp_model, obs_id)
    sal_cnn_ood = compute_exact_saliency(cnn_model, obs_ood)

    bench_path = PROJECT_ROOT / "data" / "analysis" / "benchmark_results.json"
    bench_data = json.loads(bench_path.read_text(encoding="utf-8")) if bench_path.exists() else {}
    perf_path = PROJECT_ROOT / "data" / "analysis" / "perf_benchmark.json"
    perf_data = json.loads(perf_path.read_text(encoding="utf-8")) if perf_path.exists() else {}

    summary = {
        "dataset_id_samples": int(len(obs_id)),
        "dataset_ood_samples": int(len(obs_ood)),
        "training": _collect_training_stats(),
        "benchmark": bench_data,
        "perf_benchmark": perf_data,
        "cnn": {
            "id_grad_w_attr": summarize_attribution(sal_cnn_id["grad_w"]),
            "id_grad_v_attr": summarize_attribution(sal_cnn_id["grad_v"]),
            "ood_grad_w_attr": summarize_attribution(sal_cnn_ood["grad_w"]),
            "counterfactual": counterfactual_causal_probe(cnn_model, obs_id),
            "latency": benchmark_latency(cnn_model),
        },
        "mlp": {
            "id_grad_w_attr": summarize_attribution(sal_mlp_id["grad_w"]),
            "id_grad_v_attr": summarize_attribution(sal_mlp_id["grad_v"]),
            "counterfactual": counterfactual_causal_probe(mlp_model, obs_id),
            "latency": benchmark_latency(mlp_model),
        },
    }

    XAI_JSON.parent.mkdir(parents=True, exist_ok=True)
    XAI_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"--> CNN Latency: mean={summary['cnn']['latency']['mean_ms']:.3f} ms ({summary['cnn']['latency']['hz']:.0f} Hz)")
    print(f"--> MLP Latency: mean={summary['mlp']['latency']['mean_ms']:.3f} ms ({summary['mlp']['latency']['hz']:.0f} Hz)")
    print(
        f"--> CNN Grad-W Attribution (ID): LiDAR={summary['cnn']['id_grad_w_attr']['lidar_pct']:.1f}% | "
        f"Goal={summary['cnn']['id_grad_w_attr']['goal_pct']:.1f}% | "
        f"prev_v/w={summary['cnn']['id_grad_w_attr']['prev_total_pct']:.1f}%"
    )
    print(
        f"--> CNN Counterfactual: prev_w flip dW={summary['cnn']['counterfactual']['dw_on_prev_w_flip_rad_s']:.3f} rad/s "
        f"vs Front Obstacle dW={summary['cnn']['counterfactual']['dw_on_front_obstacle_rad_s']:.3f} rad/s "
        f"(Ratio {summary['cnn']['counterfactual']['causal_dominance_ratio']:.1f}x)"
    )

    generate_fig6_xai(summary)
    build_studio_payload(cnn_model, summary)


if __name__ == "__main__":
    main()
