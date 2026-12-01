#!/usr/bin/env python3
"""
Generador del Estudio Interactivo SOTA (docs/presentation_studio.html) para defensa oral.
Incrusta docs/studio_data.json de forma autocontenida (zero CORS en file:// y offline-ready)
y articula 4 modos en tiempo real: Cinema 60 FPS, Telemetría XAI 4-Mundos, Laboratorio Forense
de Causal Confusion y Arquitectura Interactiva Archify.
"""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STUDIO_JSON = PROJECT_ROOT / "docs" / "studio_data.json"
OUT_HTML = PROJECT_ROOT / "docs" / "presentation_studio.html"


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RI · P2 // Autonomous Navigation &amp; XAI Keynote Studio</title>
  <style>
    :root {
      --bg-void: #060910;
      --bg-panel: #0b111c;
      --bg-elevated: #111928;
      --border-subtle: rgba(148, 163, 184, 0.14);
      --border-strong: rgba(148, 163, 184, 0.28);
      --ink-primary: #f1f5f9;
      --ink-muted: #94a3b8;
      --ink-dim: #64748b;
      --cyan: #22d3ee;
      --rose: #fb7185;
      --amber: #f59e0b;
      --emerald: #10b981;
      --font-sans: "Inter", "Segoe UI", "DejaVu Sans", system-ui, -apple-system, sans-serif;
      --font-mono: "JetBrains Mono", "Fira Code", "DejaVu Sans Mono", ui-monospace, monospace;
      --radius: 10px;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      height: 100%;
      background: var(--bg-void);
      color: var(--ink-primary);
      font-family: var(--font-sans);
      font-size: 13px;
      line-height: 1.4;
      overflow: hidden;
      -webkit-font-smoothing: antialiased;
    }

    .tabular { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }

    /* Shell layout */
    .studio-shell {
      display: grid;
      grid-template-rows: 54px minmax(0, 1fr);
      grid-template-columns: minmax(0, 1fr);
      height: 100vh;
      width: 100vw;
      max-width: 100vw;
      overflow: hidden;
      background:
        radial-gradient(ellipse 80% 45% at 50% -10%, rgba(34, 211, 238, 0.08), transparent 70%),
        var(--bg-void);
    }

    /* Top Command Bar */
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 16px;
      border-bottom: 1px solid var(--border-subtle);
      background: rgba(11, 17, 28, 0.92);
      backdrop-filter: blur(8px);
      gap: 12px;
      z-index: 20;
      min-width: 0;
      max-width: 100%;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
      flex: 0 1 auto;
    }

    .brand-mark {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--cyan);
      box-shadow: 0 0 12px var(--cyan);
      flex-shrink: 0;
    }

    .brand-title {
      font-weight: 700;
      font-size: 13px;
      letter-spacing: 0.02em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .brand-sub {
      color: var(--ink-muted);
      font-size: 11px;
      font-weight: 500;
      white-space: nowrap;
    }

    .mode-nav {
      display: flex;
      align-items: center;
      gap: 4px;
      background: var(--bg-void);
      border: 1px solid var(--border-subtle);
      padding: 3px;
      border-radius: 8px;
      flex-shrink: 0;
    }

    .mode-btn {
      appearance: none;
      border: 0;
      background: transparent;
      color: var(--ink-muted);
      font-family: var(--font-sans);
      font-size: 11.5px;
      font-weight: 600;
      padding: 6px 10px;
      border-radius: 6px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background 140ms ease, color 140ms ease;
      white-space: nowrap;
    }
    .mode-btn:hover { color: var(--ink-primary); background: rgba(255, 255, 255, 0.04); }
    .mode-btn.active {
      background: var(--bg-elevated);
      color: var(--cyan);
      box-shadow: inset 0 0 0 1px rgba(34, 211, 238, 0.35);
    }
    .kbd-hint {
      font-family: var(--font-mono);
      font-size: 10px;
      color: var(--ink-dim);
      padding: 1px 5px;
      border: 1px solid var(--border-subtle);
      border-radius: 4px;
    }
    .mode-btn.active .kbd-hint { color: var(--cyan); border-color: rgba(34, 211, 238, 0.35); }

    .kpi-strip {
      display: flex;
      align-items: center;
      gap: 12px;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .kpi-item {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      line-height: 1.15;
    }
    .kpi-val { font-size: 12px; font-weight: 700; }
    .kpi-lbl { font-size: 9.5px; color: var(--ink-dim); text-transform: uppercase; letter-spacing: 0.05em; }

    /* Views container */
    .stage {
      position: relative;
      overflow: hidden;
      height: 100%;
      width: 100%;
      min-width: 0;
      min-height: 0;
    }
    .view {
      display: none;
      height: 100%;
      width: 100%;
      min-width: 0;
      min-height: 0;
    }
    .view.active { display: flex; }

    /* ======================== MODE 1: CINEMA 60 FPS ======================== */
    .cinema-layout {
      flex-direction: column;
      padding: 12px 16px;
      gap: 10px;
    }

    .cinema-main {
      flex: 1;
      min-height: 0;
      min-width: 0;
      display: grid;
      grid-template-columns: minmax(0, 1fr) 295px;
      gap: 12px;
    }

    .video-stage {
      position: relative;
      min-width: 0;
      min-height: 0;
      background: #020408;
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius);
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .video-stage video {
      width: 100%;
      height: 100%;
      object-fit: contain;
      background: #020408;
    }
    .video-badge-overlay {
      position: absolute;
      top: 12px;
      left: 12px;
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 5px 10px;
      border-radius: 6px;
      background: rgba(6, 9, 16, 0.82);
      border: 1px solid var(--border-strong);
      font-size: 11.5px;
      backdrop-filter: blur(6px);
      pointer-events: none;
    }
    .rec-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--rose);
      box-shadow: 0 0 8px var(--rose);
    }

    .reel-sidebar {
      display: flex;
      flex-direction: column;
      gap: 10px;
      background: var(--bg-panel);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius);
      padding: 12px;
      overflow-y: auto;
    }
    .section-head {
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ink-muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .reel-card {
      text-align: left;
      width: 100%;
      background: var(--bg-elevated);
      border: 1px solid var(--border-subtle);
      border-radius: 8px;
      padding: 10px 11px;
      color: var(--ink-primary);
      cursor: pointer;
      transition: border-color 140ms ease, transform 140ms ease;
    }
    .reel-card:hover { border-color: var(--border-strong); }
    .reel-card.active {
      border-color: var(--cyan);
      background: linear-gradient(135deg, rgba(34, 211, 238, 0.11), rgba(17, 25, 40, 0.95));
    }
    .reel-title { font-size: 12.5px; font-weight: 700; margin-bottom: 3px; display: flex; justify-content: space-between; gap: 6px; }
    .reel-meta { font-size: 10.5px; color: var(--cyan); font-family: var(--font-mono); margin-bottom: 4px; }
    .reel-desc { font-size: 11px; color: var(--ink-muted); line-height: 1.35; }

    .talking-point-box {
      margin-top: auto;
      background: rgba(251, 113, 133, 0.07);
      border: 1px solid rgba(251, 113, 133, 0.25);
      border-radius: 8px;
      padding: 10px 11px;
    }
    .talking-point-box h4 {
      font-size: 10.5px;
      text-transform: uppercase;
      letter-spacing: 0.07em;
      color: var(--rose);
      margin-bottom: 4px;
    }
    .talking-point-box p { font-size: 11.5px; color: var(--ink-primary); line-height: 1.4; }

    .cinema-controls {
      height: 44px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: var(--bg-panel);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius);
      padding: 0 14px;
      gap: 14px;
    }
    .ctrl-group { display: flex; align-items: center; gap: 8px; }
    .btn-pill {
      appearance: none;
      border: 1px solid var(--border-subtle);
      background: var(--bg-elevated);
      color: var(--ink-primary);
      font-family: var(--font-sans);
      font-size: 11.5px;
      font-weight: 600;
      padding: 5px 11px;
      border-radius: 6px;
      cursor: pointer;
    }
    .btn-pill:hover { border-color: var(--cyan); color: var(--cyan); }
    .btn-pill.active { background: rgba(34, 211, 238, 0.16); border-color: var(--cyan); color: var(--cyan); }

    /* ======================== MODE 2: TELEMETRY XAI 4-WORLDS ======================== */
    .xai-layout {
      flex-direction: column;
      padding: 12px 16px;
      gap: 10px;
      min-width: 0;
    }

    .world-bar {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 8px;
      min-width: 0;
    }
    .world-tab {
      appearance: none;
      border: 1px solid var(--border-subtle);
      background: var(--bg-panel);
      color: var(--ink-muted);
      border-radius: 8px;
      padding: 7px 11px;
      text-align: left;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      min-width: 0;
      transition: border-color 140ms ease, background 140ms ease;
    }
    .world-tab:hover { border-color: var(--border-strong); color: var(--ink-primary); }
    .world-tab.active {
      background: var(--bg-elevated);
      color: var(--ink-primary);
      border-color: var(--world-color, var(--cyan));
      box-shadow: inset 3px 0 0 var(--world-color, var(--cyan));
    }
    .world-name { font-size: 12px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .world-sub { font-size: 10.5px; color: var(--ink-dim); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .world-stat { text-align: right; flex-shrink: 0; font-family: var(--font-mono); font-size: 10.5px; color: var(--ink-muted); }

    .xai-grid {
      flex: 1;
      min-height: 0;
      min-width: 0;
      display: grid;
      grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
      gap: 12px;
    }

    .panel {
      background: var(--bg-panel);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      min-height: 0;
      min-width: 0;
    }
    .panel-head {
      padding: 8px 12px;
      border-bottom: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      background: rgba(17, 25, 40, 0.5);
    }
    .panel-title { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.07em; color: var(--ink-muted); }
    .canvas-wrap {
      flex: 1;
      min-height: 0;
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #070b13;
      padding: 6px;
    }
    .canvas-wrap canvas {
      width: 100%;
      height: 100%;
      display: block;
    }

    .right-stack {
      display: grid;
      grid-template-rows: 1.08fr 1fr;
      gap: 10px;
      min-height: 0;
    }

    .gz-stage {
      flex: 1;
      min-height: 0;
      position: relative;
      background: #04070c;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }
    .gz-stage img {
      width: 100%;
      height: 100%;
      object-fit: contain;
    }
    .gz-hud {
      position: absolute;
      bottom: 8px;
      left: 8px;
      right: 8px;
      display: flex;
      justify-content: space-between;
      padding: 4px 9px;
      background: rgba(6, 9, 16, 0.78);
      border: 1px solid var(--border-subtle);
      border-radius: 6px;
      font-family: var(--font-mono);
      font-size: 10.5px;
      color: var(--ink-primary);
    }

    .xai-radar-body {
      flex: 1;
      min-height: 0;
      min-width: 0;
      display: grid;
      grid-template-columns: 155px minmax(0, 1fr);
      gap: 10px;
      padding: 8px 12px;
      align-items: center;
    }
    .radar-box {
      height: 100%;
      min-height: 0;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .radar-box canvas { width: 100%; height: 100%; max-height: 185px; }

    .metrics-col {
      display: flex;
      flex-direction: column;
      gap: 8px;
      min-width: 0;
    }

    .attr-bar-label {
      display: flex;
      justify-content: space-between;
      font-size: 10.5px;
      font-family: var(--font-mono);
      margin-bottom: 3px;
    }
    .attr-bar-track {
      height: 10px;
      border-radius: 5px;
      overflow: hidden;
      display: flex;
      background: var(--bg-void);
      border: 1px solid var(--border-subtle);
    }
    .attr-seg { height: 100%; transition: width 90ms linear; }

    .cmd-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 6px;
    }
    .cmd-card {
      background: var(--bg-void);
      border: 1px solid var(--border-subtle);
      border-radius: 6px;
      padding: 6px 8px;
    }
    .cmd-card .lbl { font-size: 9.5px; color: var(--ink-dim); text-transform: uppercase; letter-spacing: 0.05em; }
    .cmd-card .row { display: flex; justify-content: space-between; align-items: baseline; margin-top: 2px; font-family: var(--font-mono); font-size: 11px; }

    /* Scrubber bar */
    .scrubber-bar {
      height: 46px;
      background: var(--bg-panel);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius);
      padding: 0 12px;
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .scrubber-bar input[type="range"] {
      flex: 1;
      accent-color: var(--cyan);
      cursor: pointer;
    }
    .jump-chips { display: flex; gap: 5px; }
    .chip {
      appearance: none;
      border: 1px solid var(--border-subtle);
      background: var(--bg-void);
      color: var(--ink-muted);
      font-size: 10.5px;
      padding: 3px 8px;
      border-radius: 999px;
      cursor: pointer;
    }
    .chip:hover { color: var(--ink-primary); border-color: var(--cyan); }

    /* ======================== MODE 3: FORENSICS & BENCHMARKS ======================== */
    .forensics-layout {
      flex-direction: column;
      overflow-y: auto;
      overflow-x: hidden;
      padding: 16px 20px 26px;
      gap: 14px;
      min-width: 0;
    }

    .forensics-hero {
      display: grid;
      grid-template-columns: minmax(0, 1.12fr) minmax(0, 1fr);
      gap: 14px;
      min-width: 0;
    }
    .card {
      background: var(--bg-panel);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius);
      padding: 14px 16px;
      min-width: 0;
    }
    .card-h {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      gap: 10px;
    }
    .card-h h3 { font-size: 13.5px; font-weight: 700; }

    .big-stat-row {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
      margin-bottom: 12px;
    }
    .big-stat {
      background: var(--bg-void);
      border: 1px solid var(--border-subtle);
      border-radius: 8px;
      padding: 10px 12px;
    }
    .big-stat .num { font-size: 21px; font-weight: 800; font-family: var(--font-mono); line-height: 1.15; }
    .big-stat .desc { font-size: 11px; color: var(--ink-muted); margin-top: 3px; }

    .probe-bar { margin-bottom: 9px; }
    .probe-bar-head { display: flex; justify-content: space-between; font-size: 11.5px; margin-bottom: 4px; }
    .probe-track {
      height: 14px;
      border-radius: 6px;
      background: var(--bg-void);
      border: 1px solid var(--border-subtle);
      overflow: hidden;
    }
    .probe-fill { height: 100%; border-radius: 5px; transition: width 220ms ease; }

    .gallery-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 12px;
    }
    .fig-card {
      background: var(--bg-panel);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius);
      overflow: hidden;
      cursor: pointer;
      transition: border-color 140ms ease, transform 140ms ease;
      display: flex;
      flex-direction: column;
    }
    .fig-card:hover { border-color: var(--cyan); transform: translateY(-2px); }
    .fig-card img {
      width: 100%;
      height: 180px;
      object-fit: contain;
      padding: 4px;
      background: #060910;
      border-bottom: 1px solid var(--border-subtle);
    }
    .fig-card-body { padding: 10px 12px; }
    .fig-card-title { font-size: 12.5px; font-weight: 700; margin-bottom: 3px; }
    .fig-card-cap { font-size: 11px; color: var(--ink-muted); line-height: 1.35; }

    /* ======================== MODE 4: ARCHITECTURE SHOWCASE ======================== */
    .arch-layout {
      flex-direction: column;
      height: 100%;
    }
    .arch-toolbar {
      height: 40px;
      padding: 0 18px;
      border-bottom: 1px solid var(--border-subtle);
      background: var(--bg-panel);
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11.5px;
      color: var(--ink-muted);
    }
    .arch-iframe {
      flex: 1;
      width: 100%;
      border: 0;
      background: #060910;
    }

    /* ======================== LIGHTBOX MODAL ======================== */
    .lightbox {
      position: fixed;
      inset: 0;
      background: rgba(3, 6, 11, 0.94);
      z-index: 100;
      display: none;
      flex-direction: column;
      padding: 18px 24px;
      gap: 10px;
    }
    .lightbox.open { display: flex; }
    .lightbox-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .lightbox-body {
      flex: 1;
      min-height: 0;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .lightbox-body img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      border-radius: 8px;
      border: 1px solid var(--border-strong);
    }

    /* Hide secondary badge text cleanly on compact screens (<= 1600px) */
    @media (max-width: 1600px) {
      .brand-sub { display: none; }
      .kpi-strip { gap: 10px; }
    }
  </style>
</head>
<body>
  <div class="studio-shell">
    <!-- TOP COMMAND BAR -->
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark"></span>
        <div>
          <div class="brand-title">RI · P2 // Autonomous Navigation &amp; XAI Studio</div>
          <div class="brand-sub">ROS 2 Jazzy · Gazebo Harmonic · Nav2 Hybrid A* · PyTorch Behavioral Cloning Forensics</div>
        </div>
      </div>

      <nav class="mode-nav" aria-label="Presentation Modes">
        <button class="mode-btn active" data-mode="cinema">
          <span class="kbd-hint">1</span> Cinema 60 FPS
        </button>
        <button class="mode-btn" data-mode="xai">
          <span class="kbd-hint">2</span> Live 4-World XAI
        </button>
        <button class="mode-btn" data-mode="forensics">
          <span class="kbd-hint">3</span> Forensics &amp; Figures
        </button>
        <button class="mode-btn" data-mode="arch">
          <span class="kbd-hint">4</span> Architecture
        </button>
      </nav>

      <div class="kpi-strip tabular">
        <div class="kpi-item">
          <span class="kpi-val" style="color: var(--cyan);" id="kpi-hz">5,099 Hz</span>
          <span class="kpi-lbl">1D-CNN vs 35.9 ms Nav2</span>
        </div>
        <div class="kpi-item">
          <span class="kpi-val" style="color: var(--rose);" id="kpi-ratio">172.3×</span>
          <span class="kpi-lbl">Causal Dominance</span>
        </div>
        <div class="kpi-item">
          <span class="kpi-val" style="color: var(--emerald);">100%</span>
          <span class="kpi-lbl">4 Complex Worlds</span>
        </div>
      </div>
    </header>

    <main class="stage">
      <!-- ==================== VIEW 1: CINEMA 60 FPS ==================== -->
      <section class="view cinema-layout active" id="view-cinema">
        <div class="cinema-main">
          <div class="video-stage">
            <video id="cinema-video" controls autoplay muted loop playsinline src="figures/robot_xai_neural_brain.mp4"></video>
            <div class="video-badge-overlay tabular">
              <span class="rec-dot"></span>
              <span id="cinema-overlay-label">robot_xai_neural_brain.mp4 · 1920×1080 @ 60 FPS</span>
            </div>
          </div>

          <aside class="reel-sidebar">
            <div class="section-head">
              <span>60 FPS Presentation Reels</span>
              <span class="tabular">4 H.264 MP4</span>
            </div>
            <div id="reel-list" style="display:flex;flex-direction:column;gap:8px;"></div>

            <div class="talking-point-box">
              <h4>Guion Oral Recomendado</h4>
              <p id="cinema-talking-point"></p>
            </div>
          </aside>
        </div>

        <div class="cinema-controls">
          <div class="ctrl-group">
            <button class="btn-pill" id="vid-play-btn">Pausar <span class="kbd-hint">Space</span></button>
            <span class="tabular" id="vid-time-lbl" style="color:var(--ink-muted);font-size:11.5px;">00.0s / 00.0s</span>
          </div>
          <div class="ctrl-group">
            <span style="font-size:11px;color:var(--ink-dim);">Velocidad:</span>
            <button class="btn-pill vid-speed" data-speed="0.5">0.5×</button>
            <button class="btn-pill vid-speed active" data-speed="1">1.0×</button>
            <button class="btn-pill vid-speed" data-speed="1.5">1.5×</button>
            <button class="btn-pill vid-speed" data-speed="2">2.0×</button>
          </div>
          <div class="ctrl-group">
            <button class="btn-pill" id="vid-fs-btn">Pantalla Completa</button>
          </div>
        </div>
      </section>

      <!-- ==================== VIEW 2: LIVE 4-WORLD XAI INSPECTOR ==================== -->
      <section class="view xai-layout" id="view-xai">
        <div class="world-bar" id="world-bar"></div>

        <div class="xai-grid">
          <!-- Left: Interactive Occupancy + 36-Ray LiDAR Saliency Map -->
          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Mapa 2D · Rayos LiDAR Coloreados por Saliencia PyTorch ∂ω/∂x</span>
              <div style="display:flex;gap:6px;">
                <button class="btn-pill active" id="tog-rays">LiDAR 360°</button>
                <button class="btn-pill active" id="tog-path">Plan A*</button>
                <button class="btn-pill active" id="tog-trail">Estela</button>
              </div>
            </div>
            <div class="canvas-wrap">
              <canvas id="map-canvas"></canvas>
            </div>
          </div>

          <!-- Right: Gazebo 3D Frame + Polar Saliency Radar & Gauges -->
          <div class="right-stack">
            <div class="panel">
              <div class="panel-head">
                <span class="panel-title">Simulador 3D · Gazebo Harmonic Sincronizado</span>
                <div style="display:flex;gap:6px;">
                  <button class="btn-pill active" id="cam-chase">Chase Cam</button>
                  <button class="btn-pill" id="cam-iso">Isométrica 3D</button>
                </div>
              </div>
              <div class="gz-stage">
                <img id="gz-img" alt="Gazebo Harmonic synchronized frame" />
                <div class="gz-hud" id="gz-hud">Keyframe 00/89 · t = 0.0 s</div>
              </div>
            </div>

            <div class="panel">
              <div class="panel-head">
                <span class="panel-title">Atribución Autograd en Tiempo Real (Policy1DCNN)</span>
                <span class="tabular" id="xai-clr-pill" style="font-size:11px;color:var(--emerald);">Holgura -- m</span>
              </div>
              <div class="xai-radar-body">
                <div class="radar-box">
                  <canvas id="radar-canvas"></canvas>
                </div>
                <div class="metrics-col">
                  <div>
                    <div class="attr-bar-label">
                      <span style="color:var(--cyan);">LiDAR <b id="attr-lidar">10%</b></span>
                      <span style="color:var(--amber);">Goal <b id="attr-goal">1%</b></span>
                      <span style="color:var(--rose);">prev_v/w <b id="attr-prev">89%</b></span>
                    </div>
                    <div class="attr-bar-track">
                      <div class="attr-seg" id="bar-lidar" style="background:var(--cyan);width:10%;"></div>
                      <div class="attr-seg" id="bar-goal" style="background:var(--amber);width:1%;"></div>
                      <div class="attr-seg" id="bar-prev" style="background:var(--rose);width:89%;"></div>
                    </div>
                  </div>

                  <div class="cmd-grid">
                    <div class="cmd-card">
                      <div class="lbl">Velocidad Lineal v</div>
                      <div class="row"><span>Nav2</span><b id="val-v-nav" style="color:var(--cyan);">0.00 m/s</b></div>
                      <div class="row"><span>CNN</span><b id="val-v-cnn" style="color:var(--emerald);">0.00 m/s</b></div>
                    </div>
                    <div class="cmd-card">
                      <div class="lbl">Velocidad Angular ω</div>
                      <div class="row"><span>Nav2</span><b id="val-w-nav" style="color:var(--cyan);">0.00 rad/s</b></div>
                      <div class="row"><span>CNN</span><b id="val-w-cnn" style="color:var(--rose);">0.00 rad/s</b></div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="scrubber-bar">
          <button class="btn-pill" id="xai-play-btn">▶ Reproducir</button>
          <button class="btn-pill" id="xai-prev-btn">◀</button>
          <input type="range" id="xai-slider" min="0" max="89" value="0" />
          <button class="btn-pill" id="xai-next-btn">▶</button>
          <span class="tabular" id="xai-time-lbl" style="font-size:11.5px;min-width:115px;text-align:right;">0.0 / 188.0 s</span>
          <div class="jump-chips">
            <button class="chip" id="jump-start">Inicio</button>
            <button class="chip" id="jump-tight">Mín. Holgura</button>
            <button class="chip" id="jump-turn">Pico |ω|</button>
            <button class="chip" id="jump-goal">Meta</button>
          </div>
        </div>
      </section>

      <!-- ==================== VIEW 3: FORENSICS & FIGURES ==================== -->
      <section class="view forensics-layout" id="view-forensics">
        <div class="forensics-hero">
          <div class="card">
            <div class="card-h">
              <h3>Auditoría Empírica de Causal Confusion (|∂ω/∂x| Exacto)</h3>
              <div style="display:flex;gap:5px;">
                <button class="btn-pill probe-sel active" data-probe="cnn_id">CNN 1D (ID)</button>
                <button class="btn-pill probe-sel" data-probe="mlp_id">MLP 3-Layer</button>
                <button class="btn-pill probe-sel" data-probe="cnn_ood">CNN 1D (OOD)</button>
              </div>
            </div>

            <div class="big-stat-row">
              <div class="big-stat">
                <div class="num" style="color:var(--rose);" id="stat-prev">88.7%</div>
                <div class="desc">Peso en inercia (prev_v, prev_w)</div>
              </div>
              <div class="big-stat">
                <div class="num" style="color:var(--cyan);" id="stat-lidar">10.2%</div>
                <div class="desc">Atribución total LiDAR 360°</div>
              </div>
              <div class="big-stat">
                <div class="num" style="color:var(--emerald);" id="stat-hz">5,099 Hz</div>
                <div class="desc" id="stat-lat">0.196 ms inferencia CPU</div>
              </div>
            </div>

            <div id="probe-bars"></div>
          </div>

          <div class="card">
            <div class="card-h">
              <h3>Test Contrafactual Directo (Causal Shortcut Probe)</h3>
              <span class="tabular" id="cf-ratio-badge" style="color:var(--rose);font-weight:700;">172.3× Dominancia Inercial</span>
            </div>
            <p style="font-size:12px;color:var(--ink-muted);margin-bottom:12px;">
              Perturbaciones controladas sobre exactamente los mismos estados del robot demuestran que invertir
              <code class="tabular" style="color:var(--rose);">prev_w → -prev_w</code> dicta el giro al
              <b id="cf-flip-pct" style="color:var(--ink-primary);">100.0%</b>, mientras inyectar un obstáculo frontal a <code class="tabular">0.28 m</code> apenas altera la salida de la política neuronal sin capas de seguridad.
            </p>
            <div id="cf-bars"></div>
            <div style="margin-top:12px;padding:10px 12px;border-radius:8px;background:rgba(16,185,129,0.08);border:1px solid rgba(16,185,129,0.28);font-size:11.5px;color:var(--ink-primary);">
              <strong style="color:var(--emerald);">Conclusión Arquitectónica:</strong>
              El Policy1DCNN logra un <span class="tabular">183×</span> speedup frente a Nav2 (<span class="tabular">0.196 ms</span> vs <span class="tabular">35.90 ms</span>), pero la supervisión del módulo <code class="tabular">SafetyMonitor</code> y respaldo DWA en bucle cerrado es indispensable para evitar colisiones por copycat inercial.
            </div>
          </div>
        </div>

        <div class="section-head">
          <span>Figuras Científicas de Alta Resolución (Clic para Zoom Pantalla Completa)</span>
          <span class="tabular">7 Visualizaciones Verificadas</span>
        </div>
        <div class="gallery-grid" id="gallery-grid"></div>
      </section>

      <!-- ==================== VIEW 4: INTERACTIVE ARCHITECTURE ==================== -->
      <section class="view arch-layout" id="view-arch">
        <div class="arch-toolbar">
          <span>Diagrama Arquitectónico Interactivo Validado (Archify Showcase · Light/Dark · Pan/Zoom · Trace Flow)</span>
          <a href="architecture_showcase.html" target="_blank" class="btn-pill" style="text-decoration:none;">Abrir en Pestaña Independiente ↗</a>
        </div>
        <iframe class="arch-iframe" src="architecture_showcase.html" title="Arquitectura Interactiva ROS 2 + Gazebo + Nav2 + PyTorch XAI"></iframe>
      </section>
    </main>
  </div>

  <!-- LIGHTBOX -->
  <div class="lightbox" id="lightbox">
    <div class="lightbox-top">
      <div>
        <strong id="lb-title" style="font-size:14px;"></strong>
        <span id="lb-cap" style="color:var(--ink-muted);margin-left:10px;font-size:12px;"></span>
      </div>
      <button class="btn-pill" id="lb-close">Cerrar <span class="kbd-hint">Esc</span></button>
    </div>
    <div class="lightbox-body">
      <img id="lb-img" alt="Zoomed scientific figure" />
    </div>
  </div>

  <script id="studio-payload" type="application/json">__STUDIO_DATA_JSON__</script>
  <script>
    (function () {
      const DATA = JSON.parse(document.getElementById("studio-payload").textContent);
      const SUMMARY = DATA.summary;
      const WORLDS = DATA.worlds;

      // Update header KPI strip directly from empirical JSON
      document.getElementById("kpi-hz").textContent = `${Math.round(SUMMARY.cnn.latency.hz).toLocaleString("en-US")} Hz`;
      document.getElementById("kpi-ratio").textContent = `${SUMMARY.cnn.counterfactual.causal_dominance_ratio.toFixed(1)}×`;

      // ---------------- MODE SWITCHING & GLOBAL KEYBOARD ----------------
      const modeBtns = Array.from(document.querySelectorAll(".mode-btn"));
      const views = {
        cinema: document.getElementById("view-cinema"),
        xai: document.getElementById("view-xai"),
        forensics: document.getElementById("view-forensics"),
        arch: document.getElementById("view-arch"),
      };
      let activeMode = "cinema";
      let xaiPlaying = false;

      function switchMode(mode) {
        activeMode = mode;
        modeBtns.forEach(b => b.classList.toggle("active", b.dataset.mode === mode));
        Object.keys(views).forEach(k => views[k].classList.toggle("active", k === mode));
        if (mode === "xai") {
          requestAnimationFrame(() => renderXaiFrame());
        }
      }
      modeBtns.forEach(b => b.addEventListener("click", () => switchMode(b.dataset.mode)));

      // ---------------- MODE 1: CINEMA 60 FPS ----------------
      const REELS = [
        {
          id: "xai",
          src: "figures/robot_xai_neural_brain.mp4",
          badge: "robot_xai_neural_brain.mp4 · 1920×1080 @ 60 FPS",
          title: "1. Cerebro Neuronal XAI en Vivo",
          meta: "1080p · 60 FPS · Autograd ∂ω/∂x",
          desc: "Gazebo 3D + Radar Polar de Saliencia LiDAR + Test Causal en tiempo real en Chicane Extrema.",
          talk: "Aquí revelamos qué observa realmente la red 1D-CNN: mientras navega por una chicane de 52.7 m en Gazebo 3D, el radar polar calcula en vivo ∂ω/∂x y expone que el 85.4% de su decisión depende del giro previo (Causal Confusion)."
        },
        {
          id: "extreme",
          src: "figures/robot_extreme_gauntlet.mp4",
          badge: "robot_extreme_gauntlet.mp4 · 1920×1080 @ 60 FPS",
          title: "2. Chicane Logística Extrema",
          meta: "1080p · 60 FPS · 52.75 m · 1,800°",
          desc: "Cámara doble Gazebo 3D (Chase + Isométrica) sincronizada con mapa LiDAR y curvas cinemáticas.",
          talk: "Recorrido extremo de 188 s comprimido a 60 FPS Full HD: Nav2 ejecuta Hybrid A* + DWA superando 40 obstáculos con una holgura física mínima de 0.295 m sin colisiones."
        },
        {
          id: "multi",
          src: "figures/robot_multi_scenarios_parallel.mp4",
          badge: "robot_multi_scenarios_parallel.mp4 · 1920×1080 @ 60 FPS",
          title: "3. Escuadrón 4-Mundos en Paralelo",
          meta: "1080p · 60 FPS · Chicane / Espiral / U-Traps / OOD",
          desc: "Comparativa simultánea de topologías ortogonales, concéntricas, bahías sin salida y arrecifes orgánicos.",
          talk: "Para evaluar generalización real diseñamos 4 topologías de igual dificultad estructural pero física distinta, incluyendo un escenario Out-Of-Distribution (Arrecife de Asteroides) completamente inédito durante el entrenamiento."
        },
        {
          id: "warehouse",
          src: "figures/robot_navigation_warehouse.mp4",
          badge: "robot_navigation_warehouse.mp4 · 1600×800 @ 60 FPS",
          title: "4. Entorno Almacén Baseline (Nav2)",
          meta: "1600×800 · 60 FPS · 18.0 s",
          desc: "Línea base clásica con TurtleBot4 y mapeado LiDAR 2D para generar los 8,258 frames expertos.",
          talk: "Este almacén base permitió recolectar los 8,258 frames de demostración experta a 10 Hz con Nav2, sirviendo de dataset maestro para entrenar y comparar MLP frente a 1D-CNN."
        }
      ];

      const videoEl = document.getElementById("cinema-video");
      const reelListEl = document.getElementById("reel-list");
      const playBtn = document.getElementById("vid-play-btn");
      const timeLbl = document.getElementById("vid-time-lbl");

      function selectReel(reelId) {
        const r = REELS.find(x => x.id === reelId) || REELS[0];
        document.querySelectorAll(".reel-card").forEach(c => c.classList.toggle("active", c.dataset.id === r.id));
        const curRate = videoEl.playbackRate || 1;
        videoEl.src = r.src;
        videoEl.playbackRate = curRate;
        videoEl.play().catch(() => {});
        document.getElementById("cinema-overlay-label").textContent = r.badge;
        document.getElementById("cinema-talking-point").textContent = r.talk;
      }

      REELS.forEach((r, idx) => {
        const btn = document.createElement("button");
        btn.className = "reel-card" + (idx === 0 ? " active" : "");
        btn.dataset.id = r.id;
        btn.innerHTML = `
          <div class="reel-title"><span>${r.title}</span></div>
          <div class="reel-meta">${r.meta}</div>
          <div class="reel-desc">${r.desc}</div>
        `;
        btn.addEventListener("click", () => selectReel(r.id));
        reelListEl.appendChild(btn);
      });
      document.getElementById("cinema-talking-point").textContent = REELS[0].talk;

      playBtn.addEventListener("click", () => {
        if (videoEl.paused) { videoEl.play(); } else { videoEl.pause(); }
      });
      videoEl.addEventListener("play", () => { playBtn.innerHTML = 'Pausar <span class="kbd-hint">Space</span>'; });
      videoEl.addEventListener("pause", () => { playBtn.innerHTML = 'Reanudar <span class="kbd-hint">Space</span>'; });
      videoEl.addEventListener("timeupdate", () => {
        const cur = (videoEl.currentTime || 0).toFixed(1).padStart(4, "0");
        const dur = (videoEl.duration || 0).toFixed(1).padStart(4, "0");
        timeLbl.textContent = `${cur}s / ${dur}s`;
      });

      document.querySelectorAll(".vid-speed").forEach(btn => {
        btn.addEventListener("click", () => {
          const sp = parseFloat(btn.dataset.speed);
          videoEl.playbackRate = sp;
          document.querySelectorAll(".vid-speed").forEach(b => b.classList.toggle("active", b === btn));
        });
      });

      document.getElementById("vid-fs-btn").addEventListener("click", () => {
        if (videoEl.requestFullscreen) videoEl.requestFullscreen();
      });

      // ---------------- MODE 2: LIVE 4-WORLD XAI INSPECTOR ----------------
      let curWorldIdx = 0;
      let curFrameIdx = 0;
      let camMode = "chase";
      let showRays = true, showPath = true, showTrail = true;
      let xaiTimer = null;

      // Pre-decode obstacle canvases per world for ultra-fast 60fps Canvas drawing
      const worldObsCache = WORLDS.map(w => {
        const [h, wCols] = w.map_shape;
        const off = document.createElement("canvas");
        off.width = wCols;
        off.height = h;
        const octx = off.getContext("2d");
        octx.fillStyle = "#334155";
        // map_runs: [ry, xs, xe] where ry=0 is y=-7.0m (bottom of world), so canvas row = h - 1 - ry
        for (const [ry, xs, xe] of w.map_runs) {
          octx.fillRect(xs, h - 1 - ry, xe - xs + 1, 1);
        }
        return off;
      });

      const LIDAR_ANGLES = Array.from({ length: 36 }, (_, b) => -Math.PI / 2 + (b + 0.5) * (2 * Math.PI / 36));
      const worldBarEl = document.getElementById("world-bar");
      const sliderEl = document.getElementById("xai-slider");
      const mapCanvas = document.getElementById("map-canvas");
      const radarCanvas = document.getElementById("radar-canvas");
      const gzImg = document.getElementById("gz-img");

      WORLDS.forEach((w, idx) => {
        const btn = document.createElement("button");
        btn.className = "world-tab" + (idx === 0 ? " active" : "");
        btn.style.setProperty("--world-color", w.color);
        btn.innerHTML = `
          <div style="min-width:0;">
            <div class="world-name">${w.title}</div>
            <div class="world-sub">${w.subtitle}</div>
          </div>
          <div class="world-stat">
            <div>${w.meta.path_length_m.toFixed(1)} m</div>
            <div>${w.meta.num_obstacles} obst.</div>
          </div>
        `;
        btn.addEventListener("click", () => {
          curWorldIdx = idx;
          curFrameIdx = 0;
          sliderEl.max = w.frames.length - 1;
          sliderEl.value = 0;
          document.querySelectorAll(".world-tab").forEach((t, i) => t.classList.toggle("active", i === idx));
          renderXaiFrame();
        });
        worldBarEl.appendChild(btn);
      });

      function saliencyColor(s, alpha = 0.85) {
        // 0.0 -> cool dim cyan rgba(34,211,238,0.28), 0.5 -> amber, 1.0 -> bright rose #fb7185
        const t = Math.max(0, Math.min(1, s));
        let r, g, b;
        if (t < 0.5) {
          const u = t * 2;
          r = Math.round(34 + u * (245 - 34));
          g = Math.round(211 + u * (158 - 211));
          b = Math.round(238 + u * (11 - 238));
        } else {
          const u = (t - 0.5) * 2;
          r = Math.round(245 + u * (251 - 245));
          g = Math.round(158 + u * (113 - 158));
          b = Math.round(11 + u * (133 - 11));
        }
        return `rgba(${r},${g},${b},${alpha})`;
      }

      function renderMapCanvas(w, f, wIdx) {
        const dpr = window.devicePixelRatio || 1;
        const rect = mapCanvas.getBoundingClientRect();
        if (rect.width < 10 || rect.height < 10) return;
        const cw = Math.round(rect.width * dpr);
        const ch = Math.round(rect.height * dpr);
        if (mapCanvas.width !== cw || mapCanvas.height !== ch) {
          mapCanvas.width = cw;
          mapCanvas.height = ch;
        }
        const ctx = mapCanvas.getContext("2d");
        ctx.save();
        ctx.scale(dpr, dpr);
        const W = rect.width;
        const H = rect.height;

        ctx.fillStyle = "#060910";
        ctx.fillRect(0, 0, W, H);

        // World bounds: X in [-9.2, 9.2] (18.4 m), Y in [-7.2, 7.2] (14.4 m)
        const scale = Math.min((W - 24) / 18.4, (H - 24) / 14.4);
        const ox = (W - 18.4 * scale) / 2;
        const oy = (H - 14.4 * scale) / 2;
        const wx = x => ox + (x + 9.2) * scale;
        const wy = y => oy + (7.2 - y) * scale;

        // Grid 2m
        ctx.strokeStyle = "rgba(148,163,184,0.08)";
        ctx.lineWidth = 1;
        for (let gx = -8; gx <= 8; gx += 2) {
          ctx.beginPath(); ctx.moveTo(wx(gx), wy(7.0)); ctx.lineTo(wx(gx), wy(-7.0)); ctx.stroke();
        }
        for (let gy = -6; gy <= 6; gy += 2) {
          ctx.beginPath(); ctx.moveTo(wx(-9.0), wy(gy)); ctx.lineTo(wx(9.0), wy(gy)); ctx.stroke();
        }

        // Obstacles from PGM RLE offscreen cache covering X in [-9, 9], Y in [-7, -7 + 156*0.09]
        const obsImg = worldObsCache[wIdx];
        const mapW = obsImg.width * 0.09 * scale;
        const mapH = obsImg.height * 0.09 * scale;
        const topWorldY = -7.0 + obsImg.height * 0.09;
        ctx.imageSmoothingEnabled = false;
        ctx.drawImage(obsImg, wx(-9.0), wy(topWorldY), mapW, mapH);

        // Global A* path
        if (showPath && w.global_path && w.global_path.length > 1) {
          ctx.save();
          ctx.setLineDash([5, 4]);
          ctx.strokeStyle = "rgba(148,163,184,0.42)";
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          w.global_path.forEach((p, idx) => idx === 0 ? ctx.moveTo(wx(p[0]), wy(p[1])) : ctx.lineTo(wx(p[0]), wy(p[1])));
          ctx.stroke();
          ctx.restore();
        }

        // Full trail
        if (showTrail && w.full_trail && w.full_trail.length > 1) {
          ctx.strokeStyle = "rgba(34, 211, 238, 0.25)";
          ctx.lineWidth = 2;
          ctx.beginPath();
          w.full_trail.forEach((p, idx) => idx === 0 ? ctx.moveTo(wx(p[0]), wy(p[1])) : ctx.lineTo(wx(p[0]), wy(p[1])));
          ctx.stroke();
        }

        // Executed trail up to current keyframe f
        ctx.strokeStyle = w.color;
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        for (let k = 0; k <= curFrameIdx; k++) {
          const fk = w.frames[k];
          if (k === 0) ctx.moveTo(wx(fk.x), wy(fk.y));
          else ctx.lineTo(wx(fk.x), wy(fk.y));
        }
        ctx.stroke();

        // Goal target
        const gx = wx(w.goal[0]), gy = wy(w.goal[1]);
        ctx.strokeStyle = "#10b981";
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(gx, gy, 0.35 * scale, 0, Math.PI * 2); ctx.stroke();
        ctx.fillStyle = "rgba(16,185,129,0.22)";
        ctx.fill();

        // 36 LiDAR Rays colored by PyTorch saliency sal_w
        if (showRays) {
          for (let b = 0; b < 36; b++) {
            const dist = Math.min(3.5, f.lidar[b]);
            const sal = f.sal_w[b];
            const ang = f.th + LIDAR_ANGLES[b];
            const rx = f.x + dist * Math.cos(ang);
            const ry = f.y + dist * Math.sin(ang);
            ctx.strokeStyle = saliencyColor(sal, 0.22 + 0.72 * sal);
            ctx.lineWidth = 1.0 + 2.2 * sal;
            ctx.beginPath();
            ctx.moveTo(wx(f.x), wy(f.y));
            ctx.lineTo(wx(rx), wy(ry));
            ctx.stroke();

            if (dist < 3.45) {
              ctx.fillStyle = saliencyColor(sal, 0.95);
              ctx.beginPath();
              ctx.arc(wx(rx), wy(ry), 1.8 + 2.2 * sal, 0, Math.PI * 2);
              ctx.fill();
            }
          }
        }

        // Robot TurtleBot4 circular footprint (r = 0.175m)
        const rPx = Math.max(6, 0.175 * scale);
        ctx.fillStyle = "#f1f5f9";
        ctx.strokeStyle = "#060910";
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(wx(f.x), wy(f.y), rPx, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        // Heading vector
        ctx.strokeStyle = w.color;
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.moveTo(wx(f.x), wy(f.y));
        ctx.lineTo(wx(f.x + 0.36 * Math.cos(f.th)), wy(f.y + 0.36 * Math.sin(f.th)));
        ctx.stroke();

        // Legend bar top-left
        ctx.fillStyle = "rgba(11,17,28,0.85)";
        ctx.fillRect(10, 10, 215, 24);
        ctx.strokeStyle = "rgba(148,163,184,0.22)";
        ctx.strokeRect(10, 10, 215, 24);
        ctx.font = "600 10.5px JetBrains Mono, monospace";
        ctx.fillStyle = "#94a3b8";
        ctx.fillText("∂ω/∂LiDAR:", 16, 26);
        ctx.fillStyle = "#22d3ee"; ctx.fillText("Baja", 96, 26);
        ctx.fillStyle = "#f59e0b"; ctx.fillText("Media", 132, 26);
        ctx.fillStyle = "#fb7185"; ctx.fillText("Crítica", 174, 26);

        ctx.restore();
      }

      function renderRadarCanvas(f) {
        const dpr = window.devicePixelRatio || 1;
        const rect = radarCanvas.getBoundingClientRect();
        if (rect.width < 10 || rect.height < 10) return;
        const cw = Math.round(rect.width * dpr);
        const ch = Math.round(rect.height * dpr);
        if (radarCanvas.width !== cw || radarCanvas.height !== ch) {
          radarCanvas.width = cw;
          radarCanvas.height = ch;
        }
        const ctx = radarCanvas.getContext("2d");
        ctx.save();
        ctx.scale(dpr, dpr);
        const W = rect.width;
        const H = rect.height;
        const cx = W / 2, cy = H / 2;
        const maxR = Math.min(W, H) * 0.42;

        ctx.clearRect(0, 0, W, H);

        // Rings
        ctx.strokeStyle = "rgba(148,163,184,0.16)";
        ctx.lineWidth = 1;
        [0.33, 0.66, 1.0].forEach(r => {
          ctx.beginPath(); ctx.arc(cx, cy, maxR * r, 0, Math.PI * 2); ctx.stroke();
        });

        // Robot-up convention: angle 0 in robot frame points UP (-PI/2 on screen)
        for (let b = 0; b < 36; b++) {
          const sal = f.sal_w[b];
          const a = -Math.PI / 2 - LIDAR_ANGLES[b];
          const rLen = maxR * (0.18 + 0.82 * sal);
          ctx.strokeStyle = saliencyColor(sal, 0.45 + 0.55 * sal);
          ctx.lineWidth = 2.6;
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.lineTo(cx + rLen * Math.cos(a), cy + rLen * Math.sin(a));
          ctx.stroke();
        }

        // Nose marker at top
        ctx.fillStyle = "#22d3ee";
        ctx.beginPath();
        ctx.moveTo(cx, cy - maxR - 6);
        ctx.lineTo(cx - 4, cy - maxR + 2);
        ctx.lineTo(cx + 4, cy - maxR + 2);
        ctx.closePath();
        ctx.fill();

        ctx.fillStyle = "#94a3b8";
        ctx.font = "600 9.5px JetBrains Mono, monospace";
        ctx.textAlign = "center";
        ctx.fillText("FRONT", cx, cy - maxR - 8);
        ctx.restore();
      }

      function renderXaiFrame() {
        const w = WORLDS[curWorldIdx];
        const f = w.frames[curFrameIdx];

        renderMapCanvas(w, f, curWorldIdx);
        renderRadarCanvas(f);

        gzImg.src = camMode === "chase" ? f.chase : f.iso;
        document.getElementById("gz-hud").textContent =
          `Keyframe ${String(curFrameIdx).padStart(2, "0")}/${w.frames.length - 1} · t = ${f.t.toFixed(1)} s · dist = ${f.dist.toFixed(1)} m · x=${f.x.toFixed(2)}, y=${f.y.toFixed(2)}`;

        const [al, ag, ap] = f.attr;
        document.getElementById("attr-lidar").textContent = `${al.toFixed(1)}%`;
        document.getElementById("attr-goal").textContent = `${ag.toFixed(1)}%`;
        document.getElementById("attr-prev").textContent = `${ap.toFixed(1)}%`;
        document.getElementById("bar-lidar").style.width = `${al}%`;
        document.getElementById("bar-goal").style.width = `${ag}%`;
        document.getElementById("bar-prev").style.width = `${ap}%`;

        document.getElementById("val-v-nav").textContent = `${f.v.toFixed(3)} m/s`;
        document.getElementById("val-v-cnn").textContent = `${f.v_cnn.toFixed(3)} m/s`;
        document.getElementById("val-w-nav").textContent = `${f.w >= 0 ? "+" : ""}${f.w.toFixed(3)}`;
        document.getElementById("val-w-cnn").textContent = `${f.w_cnn >= 0 ? "+" : ""}${f.w_cnn.toFixed(3)}`;

        const clrEl = document.getElementById("xai-clr-pill");
        clrEl.textContent = `Holgura LiDAR: ${f.clr.toFixed(2)} m`;
        clrEl.style.color = f.clr < 0.38 ? "var(--rose)" : f.clr < 0.55 ? "var(--amber)" : "var(--emerald)";

        document.getElementById("xai-time-lbl").textContent = `${f.t.toFixed(1)} / ${w.meta.duration_s.toFixed(1)} s`;
        sliderEl.value = curFrameIdx;
      }

      sliderEl.addEventListener("input", () => {
        curFrameIdx = parseInt(sliderEl.value, 10);
        renderXaiFrame();
      });

      document.getElementById("xai-prev-btn").addEventListener("click", () => {
        curFrameIdx = (curFrameIdx - 1 + WORLDS[curWorldIdx].frames.length) % WORLDS[curWorldIdx].frames.length;
        renderXaiFrame();
      });
      document.getElementById("xai-next-btn").addEventListener("click", () => {
        curFrameIdx = (curFrameIdx + 1) % WORLDS[curWorldIdx].frames.length;
        renderXaiFrame();
      });

      function setXaiPlay(state) {
        xaiPlaying = state;
        const btn = document.getElementById("xai-play-btn");
        btn.textContent = xaiPlaying ? "⏸ Pausar" : "▶ Reproducir";
        btn.classList.toggle("active", xaiPlaying);
        if (xaiTimer) { clearInterval(xaiTimer); xaiTimer = null; }
        if (xaiPlaying) {
          xaiTimer = setInterval(() => {
            curFrameIdx = (curFrameIdx + 1) % WORLDS[curWorldIdx].frames.length;
            renderXaiFrame();
          }, 165);
        }
      }
      document.getElementById("xai-play-btn").addEventListener("click", () => setXaiPlay(!xaiPlaying));

      document.getElementById("cam-chase").addEventListener("click", () => {
        camMode = "chase";
        document.getElementById("cam-chase").classList.add("active");
        document.getElementById("cam-iso").classList.remove("active");
        renderXaiFrame();
      });
      document.getElementById("cam-iso").addEventListener("click", () => {
        camMode = "iso";
        document.getElementById("cam-iso").classList.add("active");
        document.getElementById("cam-chase").classList.remove("active");
        renderXaiFrame();
      });

      document.getElementById("tog-rays").addEventListener("click", e => { showRays = !showRays; e.target.classList.toggle("active", showRays); renderXaiFrame(); });
      document.getElementById("tog-path").addEventListener("click", e => { showPath = !showPath; e.target.classList.toggle("active", showPath); renderXaiFrame(); });
      document.getElementById("tog-trail").addEventListener("click", e => { showTrail = !showTrail; e.target.classList.toggle("active", showTrail); renderXaiFrame(); });

      // Smart Key Moment Chips
      document.getElementById("jump-start").addEventListener("click", () => { curFrameIdx = 0; renderXaiFrame(); });
      document.getElementById("jump-goal").addEventListener("click", () => { curFrameIdx = WORLDS[curWorldIdx].frames.length - 1; renderXaiFrame(); });
      document.getElementById("jump-tight").addEventListener("click", () => {
        const fs = WORLDS[curWorldIdx].frames;
        let best = 0;
        fs.forEach((f, i) => { if (f.clr < fs[best].clr) best = i; });
        curFrameIdx = best;
        renderXaiFrame();
      });
      document.getElementById("jump-turn").addEventListener("click", () => {
        const fs = WORLDS[curWorldIdx].frames;
        let best = 0;
        fs.forEach((f, i) => { if (Math.abs(f.w) > Math.abs(fs[best].w)) best = i; });
        curFrameIdx = best;
        renderXaiFrame();
      });

      window.addEventListener("resize", () => { if (activeMode === "xai") renderXaiFrame(); });

      // ---------------- MODE 3: FORENSICS & FIGURES ----------------
      const probeSpecs = {
        cnn_id: {
          attr: SUMMARY.cnn.id_grad_w_attr,
          hz: `${Math.round(SUMMARY.cnn.latency.hz).toLocaleString("en-US")} Hz`,
          lat: `${SUMMARY.cnn.latency.mean_ms.toFixed(3)} ms · p95 ${SUMMARY.cnn.latency.p95_ms.toFixed(2)} ms`,
          cf: SUMMARY.cnn.counterfactual,
        },
        mlp_id: {
          attr: SUMMARY.mlp.id_grad_w_attr,
          hz: `${Math.round(SUMMARY.mlp.latency.hz).toLocaleString("en-US")} Hz`,
          lat: `${SUMMARY.mlp.latency.mean_ms.toFixed(3)} ms · p95 ${SUMMARY.mlp.latency.p95_ms.toFixed(2)} ms`,
          cf: SUMMARY.mlp.counterfactual,
        },
        cnn_ood: {
          attr: SUMMARY.cnn.ood_grad_w_attr,
          hz: `${Math.round(SUMMARY.cnn.latency.hz).toLocaleString("en-US")} Hz`,
          lat: `${SUMMARY.cnn.latency.mean_ms.toFixed(3)} ms · Chicane OOD (${SUMMARY.dataset_ood_samples} samples)`,
          cf: SUMMARY.cnn.counterfactual,
        }
      };

      function renderProbe(key) {
        const p = probeSpecs[key];
        document.getElementById("stat-prev").textContent = `${p.attr.prev_total_pct.toFixed(1)}%`;
        document.getElementById("stat-lidar").textContent = `${p.attr.lidar_pct.toFixed(1)}%`;
        document.getElementById("stat-hz").textContent = p.hz;
        document.getElementById("stat-lat").textContent = p.lat;

        const rows = [
          { lbl: "prev_w (velocidad angular t-1)", val: p.attr.prev_w_pct, col: "var(--rose)" },
          { lbl: "36 Rayos LiDAR 360° (percepción espacial)", val: p.attr.lidar_pct, col: "var(--cyan)" },
          { lbl: "prev_v (velocidad lineal t-1)", val: p.attr.prev_v_pct, col: "#f97316" },
          { lbl: "Goal Vector (distancia + ángulo a meta)", val: p.attr.goal_pct, col: "var(--amber)" }
        ];
        document.getElementById("probe-bars").innerHTML = rows.map(r => `
          <div class="probe-bar">
            <div class="probe-bar-head"><span>${r.lbl}</span><b class="tabular">${r.val.toFixed(2)}%</b></div>
            <div class="probe-track"><div class="probe-fill" style="width:${Math.max(2, r.val)}%;background:${r.col};"></div></div>
          </div>
        `).join("");

        const cf = p.cf;
        const maxDw = Math.max(0.85, cf.dw_on_prev_w_flip_rad_s);
        document.getElementById("cf-ratio-badge").textContent = `${cf.causal_dominance_ratio.toFixed(1)}× Dominancia Inercial`;
        document.getElementById("cf-flip-pct").textContent = `${cf.sign_flip_rate_pct.toFixed(1)}%`;
        document.getElementById("cf-bars").innerHTML = `
          <div class="probe-bar">
            <div class="probe-bar-head">
              <span>Perturbación A: Invertir inercia prev_w → -prev_w</span>
              <b class="tabular" style="color:var(--rose);">|Δω| = ${cf.dw_on_prev_w_flip_rad_s.toFixed(3)} rad/s</b>
            </div>
            <div class="probe-track"><div class="probe-fill" style="width:${(cf.dw_on_prev_w_flip_rad_s / maxDw) * 100}%;background:var(--rose);"></div></div>
          </div>
          <div class="probe-bar">
            <div class="probe-bar-head">
              <span>Perturbación B: Bloquear frente con obstáculo a 0.28 m</span>
              <b class="tabular" style="color:var(--cyan);">|Δω| = ${cf.dw_on_front_obstacle_rad_s.toFixed(3)} rad/s</b>
            </div>
            <div class="probe-track"><div class="probe-fill" style="width:${Math.max(2, (cf.dw_on_front_obstacle_rad_s / maxDw) * 100)}%;background:var(--cyan);"></div></div>
          </div>
        `;
      }

      document.querySelectorAll(".probe-sel").forEach(btn => {
        btn.addEventListener("click", () => {
          document.querySelectorAll(".probe-sel").forEach(b => b.classList.toggle("active", b === btn));
          renderProbe(btn.dataset.probe);
        });
      });
      renderProbe("cnn_id");

      const FIGURES = [
        { src: "figures/fig6_xai_causal_confusion.png", title: "Fig 6 · Radiografía XAI & Causal Confusion", cap: "Atribución exacta ∂ω/∂x (10.2% LiDAR vs 88.7% prev_v/w) y prueba contrafactual 172.3×." },
        { src: "figures/robot_extreme_gauntlet_timelapse.png", title: "Timelapse Chicane Extrema (52.75 m)", cap: "Secuencia completa sobre mapa de costes con perfil espacial de velocidad v y giro ω." },
        { src: "figures/robot_multi_scenarios_parallel.png", title: "Panel 4 Topologías Complejas", cap: "Comparativa espacial simultánea: Chicane, Espiral, Trampas en U y Bosque Denso OOD." },
        { src: "figures/fig3_benchmark_comparison.png", title: "Fig 3 · Benchmark Nav2 vs Políticas", cap: "Comparativa de latencia (35.9 ms vs 0.20 ms), MAE de velocidad y seguridad en bucle cerrado." },
        { src: "figures/fig2_training_convergence.png", title: "Fig 2 · Convergencia de Entrenamiento", cap: "Curvas MSE Train/Val para MLP (0.00660) y 1D-CNN (0.00599) sobre 100 épocas." },
        { src: "figures/fig4_trajectories_reconstruction.png", title: "Fig 4 · Reconstrucción Trayectorias", cap: "Predicción open-loop vs trayectorias Nav2 sobre 40 características normalizadas." },
        { src: "figures/fig1_dataset_analysis.png", title: "Fig 1 · Anatomía Dataset Experto", cap: "Distribución cinemática y espectral de los 8,258 frames recolectados con Nav2." }
      ];

      const galleryEl = document.getElementById("gallery-grid");
      const lb = document.getElementById("lightbox");
      FIGURES.forEach(fg => {
        const card = document.createElement("div");
        card.className = "fig-card";
        card.innerHTML = `
          <img src="${fg.src}" alt="${fg.title}" loading="lazy" />
          <div class="fig-card-body">
            <div class="fig-card-title">${fg.title}</div>
            <div class="fig-card-cap">${fg.cap}</div>
          </div>
        `;
        card.addEventListener("click", () => {
          document.getElementById("lb-img").src = fg.src;
          document.getElementById("lb-title").textContent = fg.title;
          document.getElementById("lb-cap").textContent = fg.cap;
          lb.classList.add("open");
        });
        galleryEl.appendChild(card);
      });
      document.getElementById("lb-close").addEventListener("click", () => lb.classList.remove("open"));

      // Global Keyboard Shortcuts
      window.addEventListener("keydown", e => {
        if (e.target.tagName === "INPUT" && e.target.type !== "range") return;
        if (e.key === "Escape") { lb.classList.remove("open"); return; }
        if (e.key === "1") switchMode("cinema");
        else if (e.key === "2") switchMode("xai");
        else if (e.key === "3") switchMode("forensics");
        else if (e.key === "4") switchMode("arch");
        else if (e.key === " ") {
          e.preventDefault();
          if (activeMode === "cinema") {
            if (videoEl.paused) videoEl.play(); else videoEl.pause();
          } else if (activeMode === "xai") {
            setXaiPlay(!xaiPlaying);
          }
        } else if (e.key === "ArrowRight" && activeMode === "xai") {
          curFrameIdx = (curFrameIdx + 1) % WORLDS[curWorldIdx].frames.length;
          renderXaiFrame();
        } else if (e.key === "ArrowLeft" && activeMode === "xai") {
          curFrameIdx = (curFrameIdx - 1 + WORLDS[curWorldIdx].frames.length) % WORLDS[curWorldIdx].frames.length;
          renderXaiFrame();
        }
      });

      // Expose test hook & pre-render XAI once quietly
      window.__studioReady = true;
    })();
  </script>
</body>
</html>
"""


def main() -> None:
    if not STUDIO_JSON.exists():
        raise FileNotFoundError(f"Falta {STUDIO_JSON}. Ejecuta primero evaluate_xai_causality.py.")

    raw_json = STUDIO_JSON.read_text(encoding="utf-8").strip()
    # Validate JSON structure cleanly and prevent </script> injection inside HTML
    parsed = json.loads(raw_json)
    safe_json = json.dumps(parsed, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")

    html_out = HTML_TEMPLATE.replace("__STUDIO_DATA_JSON__", safe_json)
    OUT_HTML.write_text(html_out, encoding="utf-8")
    size_kb = OUT_HTML.stat().st_size / 1024.0
    print(f"OK {OUT_HTML} generado ({size_kb:.1f} KB, 4 modos interactivos, zero CORS offline-ready)")


if __name__ == "__main__":
    main()
