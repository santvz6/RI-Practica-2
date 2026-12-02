#!/usr/bin/env python3
"""
Generador del Estudio de Presentación Guiada (docs/presentation_studio.html).
Diseño secuencial de 7 diapositivas serenas con jerarquía visual 1-2-3 (1 Foco Principal
+ 1 Contexto Breve), divulgación progresiva sin sobrecarga cognitiva, zero CORS offline-ready
y conservación íntegra de todos los vídeos 60 FPS, mundos 2D/3D Gazebo, auditoría XAI y Archify.
"""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
STUDIO_JSON = PROJECT_ROOT / "data" / "analysis" / "studio_data.json"
OUT_HTML = PROJECT_ROOT / "docs" / "presentation_studio.html"


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RI · P2 // Presentación Oral: Navegación Autónoma &amp; XAI</title>
  <style>
    :root {
      --bg: #080c14;
      --surface: #0f1623;
      --surface-soft: #151e2e;
      --border: rgba(148, 163, 184, 0.14);
      --border-hover: rgba(148, 163, 184, 0.30);
      --ink: #f1f5f9;
      --ink-soft: #94a3b8;
      --ink-muted: #64748b;
      --accent: #38bdf8;
      --rose: #fb7185;
      --emerald: #34d399;
      --amber: #fbbf24;
      --font-sans: "Inter", "Segoe UI", "DejaVu Sans", system-ui, -apple-system, sans-serif;
      --font-mono: "JetBrains Mono", "Fira Code", "DejaVu Sans Mono", ui-monospace, monospace;
      --radius: 14px;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      height: 100%;
      width: 100%;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--font-sans);
      font-size: 15px;
      line-height: 1.55;
      overflow: hidden;
      -webkit-font-smoothing: antialiased;
    }
    .mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }

    /* Shell */
    .deck {
      display: grid;
      grid-template-rows: 58px minmax(0, 1fr) 56px;
      grid-template-columns: minmax(0, 1fr);
      height: 100vh;
      width: 100vw;
      max-width: 100vw;
      overflow: hidden;
      background: radial-gradient(ellipse 75% 45% at 50% -15%, rgba(56, 189, 248, 0.06), transparent 70%), var(--bg);
    }

    /* Quiet Top Stepper Header */
    .deck-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 clamp(18px, 3vw, 42px);
      border-bottom: 1px solid var(--border);
      background: rgba(8, 12, 20, 0.85);
      gap: 20px;
      min-width: 0;
    }
    .deck-id {
      font-size: 13px;
      font-weight: 600;
      color: var(--ink-soft);
      white-space: nowrap;
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .dot-pulse {
      width: 8px; height: 8px; border-radius: 50%;
      background: var(--accent);
    }

    .stepper {
      display: flex;
      align-items: center;
      gap: 4px;
      overflow-x: auto;
      scrollbar-width: none;
    }
    .step-pill {
      appearance: none;
      border: 1px solid transparent;
      background: transparent;
      color: var(--ink-muted);
      font-family: var(--font-sans);
      font-size: 12.5px;
      font-weight: 500;
      padding: 6px 12px;
      border-radius: 999px;
      cursor: pointer;
      white-space: nowrap;
      transition: all 150ms ease;
    }
    .step-pill:hover { color: var(--ink); background: rgba(255,255,255,0.04); }
    .step-pill.active {
      color: var(--accent);
      background: rgba(56, 189, 248, 0.10);
      border-color: rgba(56, 189, 248, 0.28);
      font-weight: 600;
    }

    /* Main Centered Stage */
    .stage {
      position: relative;
      min-height: 0;
      min-width: 0;
      display: flex;
      justify-content: center;
      padding: clamp(18px, 2.6vh, 34px) clamp(20px, 3.5vw, 56px);
      overflow: hidden;
    }

    .slide {
      display: none;
      width: 100%;
      max-width: 1360px;
      height: 100%;
      min-height: 0;
      min-width: 0;
      flex-direction: column;
      gap: 20px;
    }
    .slide.active { display: flex; }

    .slide-head {
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 20px;
      flex-shrink: 0;
    }
    .eyebrow {
      font-size: 11.5px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      color: var(--accent);
      margin-bottom: 4px;
    }
    .slide-title {
      font-size: clamp(22px, 2.2vw, 30px);
      font-weight: 700;
      letter-spacing: -0.02em;
      line-height: 1.15;
    }
    .slide-lead {
      font-size: 14.5px;
      color: var(--ink-soft);
      max-width: 72ch;
      margin-top: 4px;
    }

    /* Segmented quiet controls & buttons */
    .btn {
      appearance: none;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font-family: var(--font-sans);
      font-size: 13px;
      font-weight: 500;
      padding: 7px 14px;
      border-radius: 8px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      text-decoration: none;
      transition: border-color 140ms ease, background 140ms ease, color 140ms ease;
      white-space: nowrap;
    }
    .btn:hover { border-color: var(--border-hover); background: var(--surface-soft); }
    .btn.primary { background: rgba(56, 189, 248, 0.14); border-color: rgba(56, 189, 248, 0.4); color: var(--accent); }
    .btn.active { background: rgba(56, 189, 248, 0.14); border-color: rgba(56, 189, 248, 0.45); color: var(--accent); }

    .seg-group {
      display: inline-flex;
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 3px;
      border-radius: 10px;
      gap: 3px;
      flex-shrink: 0;
    }
    .seg-btn {
      appearance: none;
      border: 0;
      background: transparent;
      color: var(--ink-soft);
      font-family: var(--font-sans);
      font-size: 12.5px;
      font-weight: 500;
      padding: 6px 13px;
      border-radius: 7px;
      cursor: pointer;
      white-space: nowrap;
    }
    .seg-btn:hover { color: var(--ink); }
    .seg-btn.active { background: var(--surface-soft); color: var(--ink); font-weight: 600; box-shadow: 0 1px 3px rgba(0,0,0,0.3); }

    .surface-box {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      min-width: 0;
      min-height: 0;
    }

    /* ================= SLIDE 1: PORTADA & TESIS ================= */
    .hero-split {
      flex: 1;
      min-height: 0;
      display: grid;
      grid-template-columns: 1fr 1.18fr;
      gap: 32px;
      align-items: center;
    }
    .hero-copy { display: flex; flex-direction: column; gap: 22px; }
    .hero-copy h1 {
      font-size: clamp(30px, 3vw, 44px);
      font-weight: 800;
      letter-spacing: -0.03em;
      line-height: 1.08;
    }
    .hero-copy p { font-size: 16px; color: var(--ink-soft); line-height: 1.6; }
    .hero-metrics {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
    }
    .metric-clean {
      padding: 14px 16px;
      border-radius: 12px;
      background: var(--surface);
      border: 1px solid var(--border);
    }
    .metric-clean .val { font-size: 24px; font-weight: 700; line-height: 1.15; }
    .metric-clean .lbl { font-size: 12px; color: var(--ink-soft); margin-top: 4px; }

    .hero-media {
      height: 100%;
      max-height: 540px;
      display: flex;
      flex-direction: column;
      background: #04070d;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
    }
    .hero-media img { width: 100%; height: 100%; object-fit: contain; padding: 10px; cursor: zoom-in; }

    /* ================= SLIDE 2: ARQUITECTURA ================= */
    .arch-frame-wrap {
      flex: 1;
      min-height: 0;
      display: flex;
      flex-direction: column;
    }
    .arch-frame-wrap iframe { width: 100%; height: 100%; border: 0; background: #fff; }

    /* ================= SLIDE 3: 4 TOPOLOGÍAS & VÍDEOS 60 FPS ================= */
    .cinema-clean {
      flex: 1;
      min-height: 0;
      display: grid;
      grid-template-columns: minmax(0, 1.65fr) minmax(260px, 0.72fr);
      gap: 24px;
      align-items: stretch;
    }
    .cinema-video-box {
      background: #03050a;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 0;
    }
    .cinema-video-box video { width: 100%; height: 100%; object-fit: contain; }
    .cinema-notes {
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 18px;
      padding: 24px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
    }
    .note-list { list-style: none; display: flex; flex-direction: column; gap: 12px; }
    .note-list li {
      padding-left: 14px;
      border-left: 2px solid var(--border-hover);
      font-size: 13.5px;
      color: var(--ink-soft);
    }
    .note-list li strong { color: var(--ink); display: block; font-size: 13.5px; margin-bottom: 2px; }

    /* ================= SLIDE 4: EXPLORADOR 2D + GAZEBO 3D CALMO ================= */
    .explorer-body {
      flex: 1;
      min-height: 0;
      display: grid;
      grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
      gap: 18px;
    }
    .explorer-panel {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      min-height: 0;
      min-width: 0;
    }
    .ep-head {
      padding: 10px 16px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--ink-soft);
    }
    .ep-canvas { flex: 1; min-height: 0; padding: 8px; background: #05080f; display: flex; }
    .ep-canvas canvas { width: 100%; height: 100%; display: block; }
    .ep-gz { flex: 1; min-height: 0; background: #04070c; position: relative; display: flex; align-items: center; justify-content: center; }
    .ep-gz img { width: 100%; height: 100%; object-fit: contain; }
    .ep-caption {
      position: absolute;
      bottom: 12px;
      left: 12px;
      padding: 5px 11px;
      border-radius: 8px;
      background: rgba(8, 12, 20, 0.82);
      border: 1px solid var(--border);
      font-size: 12px;
      color: var(--ink);
    }

    .quiet-scrubber {
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 10px 16px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      flex-shrink: 0;
    }
    .quiet-scrubber input[type="range"] { flex: 1; accent-color: var(--accent); cursor: pointer; }

    /* Optional clean XAI drawer pill inside Slide 4 */
    .xai-inline-pill {
      padding: 8px 14px;
      border-top: 1px solid var(--border);
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      background: rgba(251, 113, 133, 0.06);
      font-size: 12.5px;
    }
    .xai-inline-pill.visible { display: flex; }

    /* ================= SLIDE 5: HALLAZGO XAI CAUSAL CONFUSION ================= */
    .xai-story-grid {
      flex: 1;
      min-height: 0;
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1.35fr);
      gap: 24px;
      align-items: stretch;
    }
    .finding-col {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 22px 24px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 16px;
      min-height: 0;
    }
    .big-callout {
      display: flex;
      align-items: baseline;
      gap: 14px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--border);
    }
    .big-callout .num { font-size: 40px; font-weight: 800; color: var(--rose); line-height: 1; }
    .big-callout .txt { font-size: 14px; color: var(--ink-soft); }

    .clean-bar-item { margin-bottom: 12px; }
    .clean-bar-item .top { display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 5px; }
    .clean-bar-track { height: 10px; border-radius: 99px; background: rgba(255,255,255,0.06); overflow: hidden; }
    .clean-bar-fill { height: 100%; border-radius: 99px; transition: width 220ms ease; }

    .xai-media-col {
      background: #04070c;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      min-height: 0;
    }
    .xai-media-body { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; background: #04070c; }
    .xai-media-body video, .xai-media-body img { width: 100%; height: 100%; object-fit: contain; }

    /* ================= SLIDE 6: RESULTADOS CUANTITATIVOS ================= */
    .figure-stage {
      flex: 1;
      min-height: 0;
      display: grid;
      grid-template-columns: minmax(0, 1.5fr) minmax(260px, 0.65fr);
      gap: 24px;
    }
    .figure-view {
      background: #ffffff;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
      min-height: 0;
    }
    .figure-view img { width: 100%; height: 100%; object-fit: contain; cursor: zoom-in; }

    /* ================= SLIDE 7: CONCLUSIONES & BÓVEDA ================= */
    .vault-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
    }
    .conclusion-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px 22px;
    }
    .conclusion-card h3 { font-size: 16px; margin-bottom: 6px; color: var(--ink); }
    .conclusion-card p { font-size: 13.5px; color: var(--ink-soft); }

    .resource-shelf {
      flex: 1;
      min-height: 0;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px 22px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      overflow-y: auto;
    }
    .res-chips { display: flex; flex-wrap: wrap; gap: 10px; }

    /* Quiet Footer Controls */
    .deck-footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 clamp(18px, 3vw, 42px);
      border-top: 1px solid var(--border);
      background: rgba(8, 12, 20, 0.85);
      font-size: 12.5px;
      color: var(--ink-muted);
    }

    /* Lightbox */
    .lightbox {
      position: fixed; inset: 0; background: rgba(4, 7, 13, 0.94); z-index: 100;
      display: none; flex-direction: column; padding: 24px 32px; gap: 14px;
    }
    .lightbox.open { display: flex; }
    .lb-head { display: flex; justify-content: space-between; align-items: center; }
    .lb-media { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }
    .lb-media img, .lb-media video { max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 10px; }
  </style>
</head>
<body>
  <div class="deck">
    <!-- HEADER -->
    <header class="deck-header">
      <div class="deck-id">
        <span class="dot-pulse"></span>
        <span>RI · Práctica 2</span>
      </div>

      <nav class="stepper" id="stepper" aria-label="Diapositivas">
        <button class="step-pill active" data-slide="0">1. Reto</button>
        <button class="step-pill" data-slide="1">2. Arquitectura</button>
        <button class="step-pill" data-slide="2">3. Mundos &amp; Vídeos</button>
        <button class="step-pill" data-slide="3">4. Simulador 2D+3D</button>
        <button class="step-pill" data-slide="4">5. Hallazgo XAI</button>
        <button class="step-pill" data-slide="5">6. Resultados</button>
        <button class="step-pill" data-slide="6">7. Conclusiones</button>
      </nav>

      <div class="mono" style="font-size:12px;color:var(--ink-muted);" id="slide-counter">01 / 07</div>
    </header>

    <!-- MAIN STAGE -->
    <main class="stage">
      <!-- SLIDE 1: INTRO -->
      <section class="slide active" data-slide-idx="0">
        <div class="hero-split">
          <div class="hero-copy">
            <div>
              <div class="eyebrow">Robótica Inteligente · Universidad de Alicante</div>
              <h1>Navegación Autónoma por Imitación y Auditoría XAI</h1>
            </div>
            <p>
              Entrenamos políticas neuronales en PyTorch (<strong style="color:var(--ink);">1D-CNN y MLP</strong>) imitando a
              <strong style="color:var(--ink);">Nav2 (Hybrid A* + DWA)</strong> en escenarios complejos, acelerando el control
              hasta <strong style="color:var(--accent);">5,099 Hz</strong> y auditando con gradientes exactos cuándo la red ignora el LiDAR.
            </p>
            <div class="hero-metrics">
              <div class="metric-clean">
                <div class="val mono" style="color:var(--emerald);">4 Mundos</div>
                <div class="lbl">39–48 obstáculos · 0 colisiones</div>
              </div>
              <div class="metric-clean">
                <div class="val mono" style="color:var(--accent);" id="h-speedup">183×</div>
                <div class="lbl" id="h-lat">0.196 ms CNN vs 35.9 ms Nav2</div>
              </div>
              <div class="metric-clean">
                <div class="val mono" style="color:var(--rose);" id="h-causal">172.3×</div>
                <div class="lbl">Dominancia causal inercial</div>
              </div>
            </div>
          </div>

          <div class="hero-media">
            <img src="figures/robot_extreme_gauntlet_timelapse.png" alt="Timelapse Chicane Extrema" data-zoom-title="Chicane Logística Extrema · 52.75 m sin colisiones" />
          </div>
        </div>
      </section>

      <!-- SLIDE 2: ARQUITECTURA -->
      <section class="slide" data-slide-idx="1">
        <div class="slide-head">
          <div>
            <div class="eyebrow">02 · Pipeline del Sistema</div>
            <h2 class="slide-title">De Gazebo Harmonic y Nav2 a Inferencia Segura en Tiempo Real</h2>
            <p class="slide-lead">Vector de entrada de 40 variables (36 rayos LiDAR + rumbo a meta + velocidad previa) filtrado por <code class="mono">SafetyMonitor</code>.</p>
          </div>
          <a href="architecture_showcase.html" target="_blank" class="btn">Abrir a Pantalla Completa ↗</a>
        </div>
        <div class="surface-box arch-frame-wrap">
          <iframe src="architecture_showcase.html" title="Arquitectura del sistema"></iframe>
        </div>
      </section>

      <!-- SLIDE 3: 4 MUNDOS COMPLEJOS & VÍDEOS 60 FPS -->
      <section class="slide" data-slide-idx="2">
        <div class="slide-head">
          <div>
            <div class="eyebrow">03 · Escenarios de Evaluación (60 FPS Full HD)</div>
            <h2 class="slide-title">Cuatro Topologías Complejas e Independientes</h2>
          </div>
          <div class="seg-group" id="reel-tabs">
            <button class="seg-btn active" data-reel="multi">4 Mundos en Paralelo</button>
            <button class="seg-btn" data-reel="extreme">Chicane Extrema (52.7 m)</button>
            <button class="seg-btn" data-reel="warehouse">Almacén Baseline</button>
          </div>
        </div>

        <div class="cinema-clean">
          <div class="cinema-video-box">
            <video id="s3-video" controls muted loop playsinline preload="metadata" poster="figures/robot_multi_scenarios_parallel.png" src="figures/robot_multi_scenarios_parallel.mp4#t=1.0"></video>
          </div>
          <aside class="cinema-notes">
            <div>
              <div class="eyebrow" id="s3-badge">1920×1080 @ 60 FPS</div>
              <h3 id="s3-title" style="font-size:18px;margin-top:4px;">Escuadrón 4-Mundos Simultáneo</h3>
            </div>
            <p id="s3-desc" style="font-size:14px;color:var(--ink-soft);">
              Compara en tiempo real cuatro geometrías opuestas de igual dificultad para evaluar generalización real sin memorizar un único mapa.
            </p>
            <ul class="note-list" id="s3-points"></ul>
          </aside>
        </div>
      </section>

      <!-- SLIDE 4: EXPLORADOR INTERACTIVO SERENO 2D + GAZEBO 3D -->
      <section class="slide" data-slide-idx="3">
        <div class="slide-head">
          <div>
            <div class="eyebrow">04 · Simulador Sincronizado</div>
            <h2 class="slide-title">Recorrido Paso a Paso: Planta 2D y Gazebo Harmonic 3D</h2>
          </div>
          <div class="seg-group" id="s4-worlds"></div>
        </div>

        <div class="explorer-body">
          <div class="explorer-panel">
            <div class="ep-head">
              <span id="s4-map-title">Mapa Táctico &amp; LiDAR 360°</span>
              <button class="btn" id="s4-toggle-xai" style="padding:4px 10px;font-size:12px;">Superponer Saliencia ∂ω/∂x</button>
            </div>
            <div class="ep-canvas">
              <canvas id="s4-canvas"></canvas>
            </div>
            <div class="xai-inline-pill mono" id="s4-xai-bar">
              <span style="color:var(--accent);" id="s4-attr-l">LiDAR --%</span>
              <span style="color:var(--amber);" id="s4-attr-g">Meta --%</span>
              <span style="color:var(--rose);" id="s4-attr-p">Inercia prev_v/w --%</span>
            </div>
          </div>

          <div class="explorer-panel">
            <div class="ep-head">
              <span>Simulador Real 3D (Ogre2)</span>
              <div class="seg-group" style="padding:2px;">
                <button class="seg-btn active" id="s4-chase" style="padding:3px 10px;font-size:11.5px;">Chase Cam</button>
                <button class="seg-btn" id="s4-iso" style="padding:3px 10px;font-size:11.5px;">Isométrica</button>
              </div>
            </div>
            <div class="ep-gz">
              <img id="s4-img" alt="Vista Gazebo Harmonic" />
              <div class="ep-caption mono" id="s4-caption">t = 0.0 s · Holgura -- m</div>
            </div>
          </div>
        </div>

        <div class="quiet-scrubber">
          <button class="btn primary" id="s4-play">▶ Reproducir</button>
          <input type="range" id="s4-slider" min="0" max="89" value="0" />
          <span class="mono" id="s4-time" style="font-size:12.5px;min-width:110px;text-align:right;">0.0 / 188.0 s</span>
        </div>
      </section>

      <!-- SLIDE 5: HALLAZGO XAI CAUSAL CONFUSION -->
      <section class="slide" data-slide-idx="4">
        <div class="slide-head">
          <div>
            <div class="eyebrow">05 · Hallazgo Científico Central</div>
            <h2 class="slide-title">Causal Confusion: Cuando la Red Copia su Propia Inercia</h2>
          </div>
          <div class="seg-group">
            <button class="seg-btn active s5-media-tab" data-media="video">Vídeo XAI En Vivo (60 FPS)</button>
            <button class="seg-btn s5-media-tab" data-media="fig">Lámina Forense Fig. 6</button>
          </div>
        </div>

        <div class="xai-story-grid">
          <div class="finding-col">
            <div>
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
                <span style="font-size:13px;font-weight:600;color:var(--ink-soft);">Modelo Auditado</span>
                <div class="seg-group">
                  <button class="seg-btn active s5-probe" data-probe="cnn_id">1D-CNN (ID)</button>
                  <button class="seg-btn s5-probe" data-probe="mlp_id">MLP</button>
                  <button class="seg-btn s5-probe" data-probe="cnn_ood">1D-CNN (OOD)</button>
                </div>
              </div>

              <div class="big-callout">
                <div class="num mono" id="s5-prev-pct">88.7%</div>
                <div class="txt">de la sensibilidad de giro <code class="mono">|∂ω/∂x|</code> recae en la velocidad previa <strong style="color:var(--ink);">(prev_v, prev_w)</strong> frente a solo <strong class="mono" style="color:var(--accent);" id="s5-lidar-pct">10.2%</strong> en todo el LiDAR 360°.</div>
              </div>
            </div>

            <div>
              <div style="font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:var(--ink-muted);margin-bottom:10px;">
                Prueba Contrafactual Directa
              </div>
              <div class="clean-bar-item">
                <div class="top"><span>1. Invertir inercia (<code class="mono">prev_w → -prev_w</code>)</span><strong class="mono" style="color:var(--rose);" id="s5-cf-flip">0.814 rad/s</strong></div>
                <div class="clean-bar-track"><div class="clean-bar-fill" id="s5-bar-flip" style="background:var(--rose);width:95%;"></div></div>
              </div>
              <div class="clean-bar-item" style="margin-bottom:0;">
                <div class="top"><span>2. Obstáculo frontal a 0.28 m</span><strong class="mono" style="color:var(--accent);" id="s5-cf-obs">0.005 rad/s</strong></div>
                <div class="clean-bar-track"><div class="clean-bar-fill" id="s5-bar-obs" style="background:var(--accent);width:2%;"></div></div>
              </div>
            </div>

            <div style="padding:12px 14px;border-radius:10px;background:rgba(52,211,153,0.08);border:1px solid rgba(52,211,153,0.24);font-size:13px;color:var(--ink-soft);">
              <strong style="color:var(--emerald);">Por qué importa:</strong> Sin nuestro módulo <code class="mono">SafetyMonitor</code>, la red imita bien en open-loop (<span class="mono">0.20 ms</span>) pero ignora obstáculos nuevos si domina la inercia previa (<span class="mono" id="s5-ratio">172.3×</span>).
            </div>
          </div>

          <div class="xai-media-col">
            <div class="xai-media-body" id="s5-media-slot">
              <video id="s5-video" controls muted loop playsinline preload="metadata" src="figures/robot_xai_neural_brain.mp4#t=1.0"></video>
              <img id="s5-fig" src="figures/fig6_xai_causal_confusion.png" alt="Figura 6 XAI" style="display:none;cursor:zoom-in;" data-zoom-title="Figura 6 · Radiografía XAI Autograd y Causal Confusion" />
            </div>
          </div>
        </div>
      </section>

      <!-- SLIDE 6: RESULTADOS CUANTITATIVOS -->
      <section class="slide" data-slide-idx="5">
        <div class="slide-head">
          <div>
            <div class="eyebrow">06 · Validación Cuantitativa (300 DPI)</div>
            <h2 class="slide-title">Métricas de Entrenamiento, Latencia y Trayectorias</h2>
          </div>
          <div class="seg-group" id="s6-tabs"></div>
        </div>

        <div class="figure-stage">
          <div class="figure-view">
            <img id="s6-img" alt="Figura científica" />
          </div>
          <aside class="cinema-notes">
            <div>
              <div class="eyebrow" id="s6-eyebrow">Benchmark</div>
              <h3 id="s6-title" style="font-size:18px;margin-top:4px;">Título</h3>
            </div>
            <p id="s6-desc" style="font-size:14px;color:var(--ink-soft);"></p>
            <ul class="note-list" id="s6-bullets"></ul>
            <button class="btn" id="s6-zoom-btn" style="align-self:flex-start;margin-top:auto;">Ampliar Imagen</button>
          </aside>
        </div>
      </section>

      <!-- SLIDE 7: CONCLUSIONES & BÓVEDA DE RECURSOS -->
      <section class="slide" data-slide-idx="6">
        <div class="slide-head">
          <div>
            <div class="eyebrow">07 · Cierre de Defensa</div>
            <h2 class="slide-title">Conclusiones y Acceso Rápido a Todos los Anexos</h2>
          </div>
        </div>

        <div class="vault-grid">
          <div class="conclusion-card">
            <h3 style="color:var(--emerald);">1. Oráculo Robusto 4×</h3>
            <p>Nav2 Hybrid A* + DWA completa los 4 escenarios complejos (<span class="mono">205.9 m</span> totales, <span class="mono">39–48</span> obstáculos c/u) con <span class="mono">0</span> colisiones verificadas.</p>
          </div>
          <div class="conclusion-card">
            <h3 style="color:var(--accent);">2. Aceleración 183× en CPU</h3>
            <p>La política neuronal <code class="mono">1D-CNN</code> ejecuta en <span class="mono">0.196 ms</span> (<span class="mono">5,099 Hz</span>) frente a <span class="mono">35.90 ms</span> de Nav2, reduciendo drásticamente el cómputo.</p>
          </div>
          <div class="conclusion-card">
            <h3 style="color:var(--rose);">3. IA Explicable Aplicada</h3>
            <p>El diagnóstico exacto <code class="mono">|∂ω/∂x|</code> expone atajos inerciales (<span class="mono">172.3×</span>) invisible en métricas MSE offline y valida la arquitectura híbrida con seguridad.</p>
          </div>
        </div>

        <div class="resource-shelf">
          <div style="font-size:12.5px;font-weight:600;color:var(--ink-soft);">Vídeos 60 FPS y Láminas Disponibles en 1 Clic (Se abren limpios sobre la presentación)</div>
          <div class="res-chips" id="s7-vault"></div>
        </div>
      </section>
    </main>

    <!-- FOOTER NAVIGATION -->
    <footer class="deck-footer">
      <div>Usa <span class="mono">←</span> <span class="mono">→</span> para cambiar de diapositiva · Clic en imágenes para ampliar</div>
      <div style="display:flex;gap:10px;">
        <button class="btn" id="btn-prev">← Anterior</button>
        <button class="btn primary" id="btn-next">Siguiente →</button>
      </div>
    </footer>
  </div>

  <!-- LIGHTBOX -->
  <div class="lightbox" id="lightbox">
    <div class="lb-head">
      <strong id="lb-title" style="font-size:15px;"></strong>
      <button class="btn" id="lb-close">Cerrar (Esc)</button>
    </div>
    <div class="lb-media" id="lb-media"></div>
  </div>

  <script id="studio-payload" type="application/json">__STUDIO_DATA_JSON__</script>
  <script>
    (function () {
      const DATA = JSON.parse(document.getElementById("studio-payload").textContent);
      const SUMMARY = DATA.summary;
      const WORLDS = DATA.worlds;

      // Sync Slide 1 summary KPIs
      document.getElementById("h-speedup").textContent = `${Math.round(35.90 / SUMMARY.cnn.latency.mean_ms)}×`;
      document.getElementById("h-lat").textContent = `${SUMMARY.cnn.latency.mean_ms.toFixed(3)} ms CNN vs 35.9 ms Nav2`;
      document.getElementById("h-causal").textContent = `${SUMMARY.cnn.counterfactual.causal_dominance_ratio.toFixed(1)}×`;

      // ---------------- SLIDE ENGINE ----------------
      const slides = Array.from(document.querySelectorAll(".slide"));
      const pills = Array.from(document.querySelectorAll(".step-pill"));
      let curSlide = 0;
      let s4Playing = false;

      function pauseAllVideosExcept(keepEl) {
        document.querySelectorAll("video").forEach(v => {
          if (v !== keepEl && !v.paused) v.pause();
        });
      }

      function goSlide(idx) {
        curSlide = Math.max(0, Math.min(slides.length - 1, idx));
        slides.forEach((s, i) => s.classList.toggle("active", i === curSlide));
        pills.forEach((p, i) => p.classList.toggle("active", i === curSlide));
        document.getElementById("slide-counter").textContent = `0${curSlide + 1} / 0${slides.length}`;
        document.getElementById("btn-prev").disabled = curSlide === 0;
        document.getElementById("btn-next").textContent = curSlide === slides.length - 1 ? "Volver al inicio ↺" : "Siguiente →";

        if (curSlide !== 3 && s4Playing) setS4Play(false);
        if (curSlide === 2) {
          pauseAllVideosExcept(document.getElementById("s3-video"));
        } else if (curSlide === 3) {
          pauseAllVideosExcept(null);
          requestAnimationFrame(() => renderS4Frame());
        } else if (curSlide === 4 && s5MediaMode === "video") {
          pauseAllVideosExcept(document.getElementById("s5-video"));
        } else {
          pauseAllVideosExcept(null);
        }
      }

      pills.forEach(p => p.addEventListener("click", () => goSlide(parseInt(p.dataset.slide, 10))));
      document.getElementById("btn-prev").addEventListener("click", () => goSlide(curSlide - 1));
      document.getElementById("btn-next").addEventListener("click", () => {
        if (curSlide === slides.length - 1) goSlide(0);
        else goSlide(curSlide + 1);
      });

      // ---------------- SLIDE 3: 60 FPS REELS ----------------
      const REEL_SPECS = {
        multi: {
          src: "figures/robot_multi_scenarios_parallel.mp4#t=1.0",
          poster: "figures/robot_multi_scenarios_parallel.png",
          badge: "1920×1080 @ 60 FPS · 25.5 s",
          title: "Escuadrón 4-Mundos en Paralelo",
          desc: "Cuatro escenarios complejos distintos ejecutados simultáneamente: cada mapa exige maniobras diferentes y evita el sobreajuste topológico.",
          points: [
            ["1. Chicane Logística", "52.75 m · 40 obstáculos · Pasillos con tabiques alternos."],
            ["2. Laberinto Espiral", "84.98 m · 39 obstáculos · Giros continuos de 1,845° al núcleo."],
            ["3. Trampas en U", "32.74 m · 40 obstáculos · Escape autónomo desde bolsillo ciego."],
            ["4. Arrecife Asteroides (OOD)", "35.44 m · 48 obstáculos · Geometría inédita fuera de distribución."]
          ]
        },
        extreme: {
          src: "figures/robot_extreme_gauntlet.mp4#t=1.0",
          poster: "figures/robot_extreme_gauntlet_timelapse.png",
          badge: "1920×1080 @ 60 FPS · 25.5 s",
          title: "Chicane Logística Extrema",
          desc: "Vista sincronizada 2D + Gazebo 3D (Chase & Isométrica) sobre un corredor denso con margen mínimo de 0.295 m.",
          points: [
            ["Planificación Global A*", "Traza ruta segura entre 4 tabiques y 36 obstáculos."],
            ["Control Local DWA", "Ajusta velocidad lineal v(t) al estrecharse el pasillo."],
            ["Cero Colisiones", "Certifica estabilidad cinemática durante 188 s continuos."]
          ]
        },
        warehouse: {
          src: "figures/robot_navigation_warehouse.mp4#t=1.0",
          poster: "figures/robot_execution_timelapse.png",
          badge: "1600×800 @ 60 FPS · 18.0 s",
          title: "Entorno Baseline (Almacén)",
          desc: "Escenario original de la asignatura donde Nav2 generó los 8,258 frames de demostración experta a 10 Hz.",
          points: [
            ["Dataset Maestro", "50 episodios filtrados con éxito estricto del 100%."],
            ["Velocidad Experta", "Media de 0.173 m/s con deceleración suave en meta."]
          ]
        }
      };

      const s3Vid = document.getElementById("s3-video");
      function selectS3Reel(key) {
        const sp = REEL_SPECS[key];
        document.querySelectorAll("#reel-tabs .seg-btn").forEach(b => b.classList.toggle("active", b.dataset.reel === key));
        s3Vid.poster = sp.poster;
        s3Vid.src = sp.src;
        document.getElementById("s3-badge").textContent = sp.badge;
        document.getElementById("s3-title").textContent = sp.title;
        document.getElementById("s3-desc").textContent = sp.desc;
        document.getElementById("s3-points").innerHTML = sp.points.map(p => `<li><strong>${p[0]}</strong>${p[1]}</li>`).join("");
      }
      document.querySelectorAll("#reel-tabs .seg-btn").forEach(b => b.addEventListener("click", () => {
        selectS3Reel(b.dataset.reel);
        s3Vid.play().catch(() => {});
      }));
      selectS3Reel("multi");

      // ---------------- SLIDE 4: CALM 2D + 3D EXPLORER ----------------
      let s4World = 0, s4Frame = 0, s4Cam = "chase", s4ShowXai = false, s4Timer = null;
      const obsCache = WORLDS.map(w => {
        const [h, cols] = w.map_shape;
        const c = document.createElement("canvas");
        c.width = cols; c.height = h;
        const ctx = c.getContext("2d");
        ctx.fillStyle = "#2b374b";
        for (const [ry, xs, xe] of w.map_runs) ctx.fillRect(xs, h - 1 - ry, xe - xs + 1, 1);
        return c;
      });
      const LIDAR_ANG = Array.from({ length: 36 }, (_, b) => -Math.PI / 2 + (b + 0.5) * (2 * Math.PI / 36));

      const s4WorldsEl = document.getElementById("s4-worlds");
      WORLDS.forEach((w, idx) => {
        const btn = document.createElement("button");
        btn.className = "seg-btn" + (idx === 0 ? " active" : "");
        btn.textContent = w.title.replace(/^\d+\.\s*/, "");
        btn.addEventListener("click", () => {
          s4World = idx; s4Frame = 0;
          document.querySelectorAll("#s4-worlds .seg-btn").forEach((b, i) => b.classList.toggle("active", i === idx));
          document.getElementById("s4-slider").max = w.frames.length - 1;
          renderS4Frame();
        });
        s4WorldsEl.appendChild(btn);
      });

      function salColor(s) {
        const t = Math.max(0, Math.min(1, s));
        if (t < 0.5) return `rgba(56,189,248,${0.32 + 0.4 * t})`;
        const u = (t - 0.5) * 2;
        const r = Math.round(56 + u * (251 - 56));
        const g = Math.round(189 + u * (113 - 189));
        const b = Math.round(248 + u * (133 - 248));
        return `rgba(${r},${g},${b},${0.6 + 0.35 * u})`;
      }

      function renderS4Frame() {
        const w = WORLDS[s4World];
        const f = w.frames[s4Frame];
        const canvas = document.getElementById("s4-canvas");
        const rect = canvas.getBoundingClientRect();
        if (rect.width > 10 && rect.height > 10) {
          const dpr = window.devicePixelRatio || 1;
          canvas.width = Math.round(rect.width * dpr);
          canvas.height = Math.round(rect.height * dpr);
          const ctx = canvas.getContext("2d");
          ctx.scale(dpr, dpr);
          const W = rect.width, H = rect.height;
          ctx.fillStyle = "#05080f";
          ctx.fillRect(0, 0, W, H);

          const scale = Math.min((W - 24) / 18.4, (H - 24) / 14.4);
          const ox = (W - 18.4 * scale) / 2, oy = (H - 14.4 * scale) / 2;
          const wx = x => ox + (x + 9.2) * scale;
          const wy = y => oy + (7.2 - y) * scale;

          // Obstacles
          const oi = obsCache[s4World];
          ctx.imageSmoothingEnabled = false;
          ctx.drawImage(oi, wx(-9.0), wy(-7.0 + oi.height * 0.09), oi.width * 0.09 * scale, oi.height * 0.09 * scale);

          // Planned path (whisper thin)
          if (w.global_path && w.global_path.length > 1) {
            ctx.save();
            ctx.setLineDash([4, 4]);
            ctx.strokeStyle = "rgba(148,163,184,0.30)";
            ctx.lineWidth = 1.4;
            ctx.beginPath();
            w.global_path.forEach((p, i) => i === 0 ? ctx.moveTo(wx(p[0]), wy(p[1])) : ctx.lineTo(wx(p[0]), wy(p[1])));
            ctx.stroke();
            ctx.restore();
          }

          // Executed trail
          ctx.strokeStyle = "#38bdf8";
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          for (let k = 0; k <= s4Frame; k++) {
            const fk = w.frames[k];
            if (k === 0) ctx.moveTo(wx(fk.x), wy(fk.y));
            else ctx.lineTo(wx(fk.x), wy(fk.y));
          }
          ctx.stroke();

          // Goal circle
          ctx.strokeStyle = "#34d399";
          ctx.lineWidth = 2;
          ctx.beginPath(); ctx.arc(wx(w.goal[0]), wy(w.goal[1]), 0.34 * scale, 0, Math.PI * 2); ctx.stroke();

          // Calm LiDAR fan (soft cyan by default; highlights saliency when toggled)
          for (let b = 0; b < 36; b++) {
            const d = Math.min(3.5, f.lidar[b]);
            const ang = f.th + LIDAR_ANG[b];
            const rx = f.x + d * Math.cos(ang), ry = f.y + d * Math.sin(ang);
            if (s4ShowXai) {
              const s = f.sal_w[b];
              ctx.strokeStyle = salColor(s);
              ctx.lineWidth = 1.0 + 2.2 * s;
            } else {
              ctx.strokeStyle = "rgba(56, 189, 248, 0.22)";
              ctx.lineWidth = 1;
            }
            ctx.beginPath(); ctx.moveTo(wx(f.x), wy(f.y)); ctx.lineTo(wx(rx), wy(ry)); ctx.stroke();
          }

          // Robot
          ctx.fillStyle = "#f1f5f9";
          ctx.beginPath(); ctx.arc(wx(f.x), wy(f.y), Math.max(6, 0.175 * scale), 0, Math.PI * 2); ctx.fill();
          ctx.strokeStyle = "#38bdf8";
          ctx.lineWidth = 2.2;
          ctx.beginPath();
          ctx.moveTo(wx(f.x), wy(f.y));
          ctx.lineTo(wx(f.x + 0.35 * Math.cos(f.th)), wy(f.y + 0.35 * Math.sin(f.th)));
          ctx.stroke();
        }

        document.getElementById("s4-img").src = s4Cam === "chase" ? f.chase : f.iso;
        document.getElementById("s4-caption").textContent = `t = ${f.t.toFixed(1)} s · Holgura = ${f.clr.toFixed(2)} m · ${f.dist.toFixed(1)} m recorridos`;
        document.getElementById("s4-time").textContent = `${f.t.toFixed(1)} / ${w.meta.duration_s.toFixed(1)} s`;
        document.getElementById("s4-slider").value = s4Frame;

        document.getElementById("s4-attr-l").textContent = `LiDAR ${f.attr[0].toFixed(1)}%`;
        document.getElementById("s4-attr-g").textContent = `Meta ${f.attr[1].toFixed(1)}%`;
        document.getElementById("s4-attr-p").textContent = `Inercia prev_v/w ${f.attr[2].toFixed(1)}%`;
      }

      document.getElementById("s4-slider").addEventListener("input", e => {
        s4Frame = parseInt(e.target.value, 10);
        renderS4Frame();
      });
      function setS4Play(on) {
        s4Playing = on;
        const btn = document.getElementById("s4-play");
        btn.textContent = on ? "⏸ Pausar" : "▶ Reproducir";
        if (s4Timer) { clearInterval(s4Timer); s4Timer = null; }
        if (on) {
          s4Timer = setInterval(() => {
            s4Frame = (s4Frame + 1) % WORLDS[s4World].frames.length;
            renderS4Frame();
          }, 180);
        }
      }
      document.getElementById("s4-play").addEventListener("click", () => setS4Play(!s4Playing));
      document.getElementById("s4-chase").addEventListener("click", () => {
        s4Cam = "chase";
        document.getElementById("s4-chase").classList.add("active");
        document.getElementById("s4-iso").classList.remove("active");
        renderS4Frame();
      });
      document.getElementById("s4-iso").addEventListener("click", () => {
        s4Cam = "iso";
        document.getElementById("s4-iso").classList.add("active");
        document.getElementById("s4-chase").classList.remove("active");
        renderS4Frame();
      });
      document.getElementById("s4-toggle-xai").addEventListener("click", e => {
        s4ShowXai = !s4ShowXai;
        e.target.classList.toggle("active", s4ShowXai);
        document.getElementById("s4-xai-bar").classList.toggle("visible", s4ShowXai);
        renderS4Frame();
      });
      window.addEventListener("resize", () => { if (curSlide === 3) renderS4Frame(); });

      // ---------------- SLIDE 5: XAI FINDING ----------------
      let s5MediaMode = "video";
      const probes = {
        cnn_id: { attr: SUMMARY.cnn.id_grad_w_attr, cf: SUMMARY.cnn.counterfactual },
        mlp_id: { attr: SUMMARY.mlp.id_grad_w_attr, cf: SUMMARY.mlp.counterfactual },
        cnn_ood: { attr: SUMMARY.cnn.ood_grad_w_attr, cf: SUMMARY.cnn.counterfactual },
      };
      function selectS5Probe(key) {
        const p = probes[key];
        document.querySelectorAll(".s5-probe").forEach(b => b.classList.toggle("active", b.dataset.probe === key));
        document.getElementById("s5-prev-pct").textContent = `${p.attr.prev_total_pct.toFixed(1)}%`;
        document.getElementById("s5-lidar-pct").textContent = `${p.attr.lidar_pct.toFixed(1)}%`;
        const dwFlip = p.cf.dw_on_prev_w_flip_rad_s;
        const dwObs = p.cf.dw_on_front_obstacle_rad_s;
        const maxDw = Math.max(0.85, dwFlip);
        document.getElementById("s5-cf-flip").textContent = `${dwFlip.toFixed(3)} rad/s`;
        document.getElementById("s5-cf-obs").textContent = `${dwObs.toFixed(3)} rad/s`;
        document.getElementById("s5-bar-flip").style.width = `${(dwFlip / maxDw) * 100}%`;
        document.getElementById("s5-bar-obs").style.width = `${Math.max(2, (dwObs / maxDw) * 100)}%`;
        document.getElementById("s5-ratio").textContent = `${p.cf.causal_dominance_ratio.toFixed(1)}×`;
      }
      document.querySelectorAll(".s5-probe").forEach(b => b.addEventListener("click", () => selectS5Probe(b.dataset.probe)));
      selectS5Probe("cnn_id");

      document.querySelectorAll(".s5-media-tab").forEach(b => {
        b.addEventListener("click", () => {
          s5MediaMode = b.dataset.media;
          document.querySelectorAll(".s5-media-tab").forEach(t => t.classList.toggle("active", t === b));
          const vid = document.getElementById("s5-video");
          const img = document.getElementById("s5-fig");
          if (s5MediaMode === "video") {
            img.style.display = "none"; vid.style.display = "block";
            vid.play().catch(() => {});
          } else {
            vid.pause(); vid.style.display = "none"; img.style.display = "block";
          }
        });
      });

      // ---------------- SLIDE 6: QUANTITATIVE FIGURES ----------------
      const FIGS = [
        {
          id: "bench", tab: "Benchmark Nav2 vs CNN", src: "figures/fig3_benchmark_comparison.png",
          eyebrow: "Validación Experimental", title: "Velocidad 183× y Eficiencia Geométrica",
          desc: "La política neuronal iguala la eficiencia geométrica de ruta reduciendo la latencia en CPU de 35.90 ms a sub-milisegundo.",
          bullets: [["Eficiencia de Ruta", "0.87 en imitación frente a 0.81 del experto."], ["Latencia en CPU", "Reducción superior al 94% del coste por ciclo."]]
        },
        {
          id: "conv", tab: "Entrenamiento MSE", src: "figures/fig2_training_convergence.png",
          eyebrow: "Optimización PyTorch", title: "Convergencia 1D-CNN vs MLP",
          desc: "Pérdida multitarea ponderada en favor del giro angular ω logrando error residual mínimo.",
          bullets: [["MAE Velocidad Lineal", "3.1 cm/s en conjunto de validación."], ["MAE Giro Angular", "0.002 rad/s en 1D-CNN frente a 0.012 rad/s en MLP."]]
        },
        {
          id: "traj", tab: "Trayectorias & Holgura", src: "figures/fig4_trajectories_reconstruction.png",
          eyebrow: "Cinemática Cerrada", title: "Perfil Dinámico y Margen de Seguridad",
          desc: "Las trayectorias reconstruidas mantienen distancia mínima a obstáculos siempre por encima del umbral crítico de 0.22 m.",
          bullets: [["Aceleración Progresiva", "Frenada suave al aproximarse a cada meta."], ["Margen Seguro", "Envolvente holgada en corredores estrechos."]]
        },
        {
          id: "data", tab: "Dataset Experto", src: "figures/fig1_dataset_analysis.png",
          eyebrow: "Datos Maestros", title: "Anatomía de los 8,258 Frames Nav2",
          desc: "Distribuciones espectrales de LiDAR 360°, metas relativas y duración de los 50 episodios sin atascos.",
          bullets: [["Cobertura Angular", "Muestreo balanceado en pasillos y giros."], ["Filtrado Estricto", "100% de episodios válidos libres de colisión."]]
        }
      ];

      const s6Tabs = document.getElementById("s6-tabs");
      let curFig = FIGS[0];
      function selectS6(f) {
        curFig = f;
        document.querySelectorAll("#s6-tabs .seg-btn").forEach(b => b.classList.toggle("active", b.dataset.fid === f.id));
        document.getElementById("s6-img").src = f.src;
        document.getElementById("s6-eyebrow").textContent = f.eyebrow;
        document.getElementById("s6-title").textContent = f.title;
        document.getElementById("s6-desc").textContent = f.desc;
        document.getElementById("s6-bullets").innerHTML = f.bullets.map(b => `<li><strong>${b[0]}</strong>${b[1]}</li>`).join("");
      }
      FIGS.forEach((f, i) => {
        const b = document.createElement("button");
        b.className = "seg-btn" + (i === 0 ? " active" : "");
        b.dataset.fid = f.id;
        b.textContent = f.tab;
        b.addEventListener("click", () => selectS6(f));
        s6Tabs.appendChild(b);
      });
      selectS6(FIGS[0]);

      // ---------------- SLIDE 7: RESOURCE VAULT & LIGHTBOX ----------------
      const lb = document.getElementById("lightbox");
      const lbMedia = document.getElementById("lb-media");
      function openLightbox(type, src, title) {
        pauseAllVideosExcept(null);
        document.getElementById("lb-title").textContent = title;
        lbMedia.innerHTML = type === "video"
          ? `<video controls autoplay loop playsinline src="${src}"></video>`
          : `<img src="${src}" alt="${title}" />`;
        lb.classList.add("open");
      }
      function closeLightbox() {
        lb.classList.remove("open");
        lbMedia.innerHTML = "";
      }
      document.getElementById("lb-close").addEventListener("click", closeLightbox);
      document.getElementById("s6-img").addEventListener("click", () => openLightbox("img", curFig.src, curFig.title));
      document.getElementById("s6-zoom-btn").addEventListener("click", () => openLightbox("img", curFig.src, curFig.title));
      document.querySelectorAll("img[data-zoom-title]").forEach(im => {
        im.addEventListener("click", () => openLightbox("img", im.getAttribute("src"), im.dataset.zoomTitle));
      });

      const VAULT = [
        ["video", "figures/robot_xai_neural_brain.mp4", "Vídeo · Cerebro XAI en Vivo (60 FPS)"],
        ["video", "figures/robot_extreme_gauntlet.mp4", "Vídeo · Chicane Extrema (60 FPS)"],
        ["video", "figures/robot_multi_scenarios_parallel.mp4", "Vídeo · 4 Mundos en Paralelo (60 FPS)"],
        ["video", "figures/robot_navigation_warehouse.mp4", "Vídeo · Almacén Baseline (60 FPS)"],
        ["img", "figures/fig6_xai_causal_confusion.png", "Fig. 6 · Radiografía Causal Confusion"],
        ["img", "figures/robot_extreme_gauntlet_timelapse.png", "Lámina · Timelapse Chicane Extrema"],
        ["img", "figures/robot_multi_scenarios_parallel.png", "Lámina · Panel 4 Mundos"],
        ["img", "figures/robot_execution_timelapse.png", "Lámina · Filmstrip Almacén Ep. 11"],
        ["img", "figures/fig3_benchmark_comparison.png", "Fig. 3 · Benchmark Nav2 vs CNN"],
        ["img", "figures/fig2_training_convergence.png", "Fig. 2 · Convergencia PyTorch"],
        ["img", "figures/fig4_trajectories_reconstruction.png", "Fig. 4 · Trayectorias & Seguridad"],
        ["img", "figures/fig1_dataset_analysis.png", "Fig. 1 · Dataset Experto"],
        ["arch", "architecture_showcase.html", "Diagrama Interactivo Archify ↗"]
      ];
      const vaultEl = document.getElementById("s7-vault");
      VAULT.forEach(([t, src, label]) => {
        const b = document.createElement("button");
        b.className = "btn";
        b.textContent = label;
        b.addEventListener("click", () => {
          if (t === "arch") window.open(src, "_blank");
          else openLightbox(t, src, label);
        });
        vaultEl.appendChild(b);
      });

      // Global Keynote Keyboard Navigation
      window.addEventListener("keydown", e => {
        if (e.key === "Escape") { closeLightbox(); return; }
        if (lb.classList.contains("open")) return;
        if (e.key === "ArrowRight") goSlide(curSlide + 1);
        else if (e.key === "ArrowLeft") goSlide(curSlide - 1);
        else if (e.key >= "1" && e.key <= "7") goSlide(parseInt(e.key, 10) - 1);
        else if (e.key === " " && curSlide === 3) { e.preventDefault(); setS4Play(!s4Playing); }
      });
    })();
  </script>
</body>
</html>
"""


def main() -> None:
    if not STUDIO_JSON.exists():
        raise FileNotFoundError(f"Falta {STUDIO_JSON}. Ejecuta primero evaluate_xai_causality.py.")

    parsed = json.loads(STUDIO_JSON.read_text(encoding="utf-8"))
    safe_json = json.dumps(parsed, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    OUT_HTML.write_text(HTML_TEMPLATE.replace("__STUDIO_DATA_JSON__", safe_json), encoding="utf-8")
    print(f"OK {OUT_HTML} reconstruido ({OUT_HTML.stat().st_size / 1024:.1f} KB · flujo lineal 7 diapositivas)")


if __name__ == "__main__":
    main()
