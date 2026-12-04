#!/usr/bin/env python3
"""
Generador de la Presentación Universitaria de Defensa Oral (docs/presentation_studio.html).
Enfocada en una exposición clara de 10 minutos (4º Curso, Grado en Ingeniería en IA -
Robótica Inteligente 33683, EPS UA) centrada en la Opción 2 del guion (Tema 5:
Aprendizaje por Imitación / Behavioral Cloning sobre TurtleBot 4 en ROS 2 y Gazebo).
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
  <link rel="icon" href="data:," />
  <title>Práctica 2 · Aprendizaje por Imitación en TurtleBot 4 (RI - 33683)</title>
  <style>
    :root {
      --bg: #f4f6f9;
      --paper: #ffffff;
      --ink: #0f172a;
      --ink-sec: #334155;
      --ink-mut: #64748b;
      --line: #cbd5e1;
      --line-soft: #e2e8f0;
      --blue: #0369a1;
      --blue-bg: #e0f2fe;
      --emerald: #047857;
      --emerald-bg: #d1fae5;
      --crimson: #be123c;
      --crimson-bg: #ffe4e6;
      --amber: #b45309;
      --amber-bg: #fef3c7;
      --font-sans: "Inter", "Segoe UI", "DejaVu Sans", system-ui, -apple-system, sans-serif;
      --font-mono: "JetBrains Mono", "Fira Code", "DejaVu Sans Mono", ui-monospace, monospace;
      --radius: 12px;
      --shadow: 0 4px 20px rgba(15, 23, 42, 0.05);
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      height: 100%;
      width: 100%;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--font-sans);
      font-size: 16px;
      line-height: 1.5;
      overflow: hidden;
      -webkit-font-smoothing: antialiased;
    }
    .mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }

    /* Shell */
    .deck {
      display: grid;
      grid-template-rows: 4px 48px minmax(0, 1fr) 50px;
      grid-template-columns: minmax(0, 1fr);
      height: 100vh;
      width: 100vw;
      overflow: hidden;
    }

    .progress-track { background: var(--line-soft); width: 100%; height: 4px; }
    .progress-fill { background: var(--blue); height: 100%; transition: width 200ms ease; width: 12.5%; }

    /* Header */
    .deck-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 clamp(14px, 2vw, 36px);
      background: var(--paper);
      border-bottom: 1px solid var(--line-soft);
      font-size: 12.5px;
      color: var(--ink-mut);
      gap: 8px;
    }
    .deck-brand { font-weight: 600; color: var(--ink-sec); white-space: nowrap; }
    .nav-dots { display: flex; gap: 3px; align-items: center; overflow-x: auto; }
    .dot-btn {
      appearance: none; border: 1px solid transparent; background: transparent;
      color: var(--ink-mut); font-family: var(--font-sans); font-size: 11.8px; font-weight: 500;
      padding: 4px 7px; border-radius: 6px; cursor: pointer; white-space: nowrap;
    }
    .dot-btn:hover { background: var(--bg); color: var(--ink); }
    .dot-btn.active { background: var(--blue-bg); color: var(--blue); font-weight: 600; border-color: #bae6fd; }
    .slide-num { font-weight: 600; color: var(--ink-sec); white-space: nowrap; }

    /* Stage */
    .stage {
      display: flex;
      justify-content: center;
      padding: clamp(18px, 2.5vh, 32px) clamp(24px, 3.5vw, 56px);
      min-height: 0;
      min-width: 0;
      overflow: hidden;
    }
    .slide {
      display: none;
      width: 100%;
      max-width: 1340px;
      height: 100%;
      min-height: 0;
      min-width: 0;
      flex-direction: column;
      gap: 18px;
    }
    .slide.active { display: flex; }

    .slide-head {
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 20px;
      flex-shrink: 0;
      border-bottom: 1px solid var(--line-soft);
      padding-bottom: 12px;
    }
    .kicker {
      font-size: 12px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.08em; color: var(--blue); margin-bottom: 3px;
    }
    h2 { font-size: clamp(22px, 2.2vw, 28px); font-weight: 700; letter-spacing: -0.02em; line-height: 1.18; color: var(--ink); }
    .subtitle { font-size: 15px; color: var(--ink-mut); margin-top: 3px; }

    /* Buttons & Tabs */
    .btn {
      appearance: none; border: 1px solid var(--line); background: var(--paper); color: var(--ink-sec);
      font-family: var(--font-sans); font-size: 13.5px; font-weight: 600;
      padding: 7px 14px; border-radius: 8px; cursor: pointer; transition: all 140ms ease;
    }
    .btn:hover:not(:disabled) { border-color: var(--blue); color: var(--blue); }
    .btn.primary { background: var(--blue); border-color: var(--blue); color: #ffffff; }
    .btn.primary:hover { background: #075985; color: #ffffff; }
    .btn:disabled { opacity: 0.4; cursor: not-allowed; }

    .tabs {
      display: inline-flex; background: var(--bg); border: 1px solid var(--line-soft);
      padding: 3px; border-radius: 9px; gap: 4px; flex-shrink: 0;
    }
    .tab-btn {
      appearance: none; border: none; background: transparent; color: var(--ink-mut);
      font-family: var(--font-sans); font-size: 13px; font-weight: 600;
      padding: 6px 12px; border-radius: 6px; cursor: pointer; white-space: nowrap;
    }
    .tab-btn.active { background: var(--paper); color: var(--blue); box-shadow: 0 1px 4px rgba(0,0,0,0.08); }

    .card {
      background: var(--paper); border: 1px solid var(--line-soft);
      border-radius: var(--radius); box-shadow: var(--shadow); padding: 20px 24px; min-height: 0;
    }

    /* Slide 1: Cover */
    .cover-grid {
      flex: 1; min-height: 0;
      display: grid; grid-template-columns: 1.05fr 1fr; gap: 28px; align-items: center;
    }
    .cover-meta {
      display: inline-block; font-size: 12.5px; font-weight: 700; letter-spacing: 0.06em;
      text-transform: uppercase; color: var(--blue); background: var(--blue-bg);
      padding: 5px 12px; border-radius: 99px; margin-bottom: 14px;
    }
    .cover-title {
      font-size: clamp(28px, 3vw, 39px); font-weight: 800; line-height: 1.12;
      letter-spacing: -0.025em; color: var(--ink); margin-bottom: 14px;
    }
    .cover-desc { font-size: 16.5px; color: var(--ink-sec); margin-bottom: 22px; max-width: 58ch; }
    .cover-kpis {
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 20px;
    }
    .kpi-box { background: var(--paper); border: 1px solid var(--line-soft); border-radius: 10px; padding: 13px 15px; }
    .kpi-box .big { font-size: 21px; font-weight: 800; line-height: 1.15; }
    .kpi-box .small { font-size: 12.5px; color: var(--ink-mut); margin-top: 4px; line-height: 1.35; }
    .cover-img-box {
      height: 100%; max-height: 520px; background: #0d1117; border-radius: var(--radius);
      border: 1px solid var(--line); overflow: hidden; display: flex; align-items: center; justify-content: center;
    }
    .cover-img-box img { width: 100%; height: 100%; object-fit: contain; padding: 8px; cursor: zoom-in; }

    /* Editorial columns & bullets */
    .two-col {
      flex: 1; min-height: 0;
      display: grid; grid-template-columns: 1fr 1fr; gap: 22px; align-items: stretch;
    }
    .bullets { list-style: none; display: flex; flex-direction: column; gap: 12px; margin-top: 10px; }
    .bullets li { padding-left: 14px; border-left: 3px solid var(--line); font-size: 15px; color: var(--ink-sec); }
    .bullets li > strong:first-child { color: var(--ink); display: block; margin-bottom: 2px; font-size: 15.5px; }

    .step-box {
      background: var(--bg); border: 1px solid var(--line-soft); border-radius: 10px;
      padding: 14px 16px; font-size: 14.5px; color: var(--ink-sec);
    }
    .step-box .label { font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--blue); margin-bottom: 3px; }

    /* Slide 3: Vector Architecture Diagram */
    .arch-card {
      flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px;
    }
    .arch-svg-wrap { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }
    .arch-svg-wrap svg { width: 100%; height: 100%; max-height: 450px; }
    .qa-note {
      font-size: 13.5px; color: var(--ink-mut); background: var(--bg);
      padding: 9px 14px; border-radius: 8px; border: 1px solid var(--line-soft);
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
    }

    /* Media + Talking points layouts */
    .media-layout {
      flex: 1; min-height: 0;
      display: grid; grid-template-columns: 1.5fr 0.85fr; gap: 22px; align-items: stretch;
    }
    .fig-plate {
      background: var(--paper); border: 1px solid var(--line-soft); border-radius: var(--radius);
      box-shadow: var(--shadow); padding: 14px; display: flex; align-items: center; justify-content: center; min-height: 0;
    }
    .fig-plate img { width: 100%; height: 100%; object-fit: contain; cursor: zoom-in; }
    .vid-plate {
      background: #0d1117; border: 1px solid var(--line); border-radius: var(--radius);
      overflow: hidden; display: flex; align-items: center; justify-content: center; min-height: 0;
    }
    .vid-plate video, .vid-plate img { width: 100%; height: 100%; object-fit: contain; }

    /* Slide 6 Explorer */
    .s6-explorer { flex: 1; min-height: 0; display: none; flex-direction: column; gap: 12px; }
    .s6-explorer.visible { display: flex; }
    .exp-cols { flex: 1; min-height: 0; display: grid; grid-template-columns: 1.1fr 1fr; gap: 16px; }
    .exp-box {
      background: var(--paper); border: 1px solid var(--line-soft); border-radius: var(--radius);
      overflow: hidden; display: flex; flex-direction: column; min-height: 0;
    }
    .exp-head { padding: 8px 14px; border-bottom: 1px solid var(--line-soft); font-size: 13px; font-weight: 600; display: flex; justify-content: space-between; align-items: center; }
    .exp-canvas { flex: 1; min-height: 0; background: #0f172a; padding: 6px; display: flex; }
    .exp-canvas canvas { width: 100%; height: 100%; }
    .exp-gz { flex: 1; min-height: 0; background: #0b111c; position: relative; display: flex; align-items: center; justify-content: center; }
    .exp-gz img { width: 100%; height: 100%; object-fit: contain; }
    .exp-cap { position: absolute; bottom: 10px; left: 10px; background: rgba(15,23,42,0.85); color: #fff; font-size: 12px; padding: 4px 10px; border-radius: 6px; }
    .scrubber { display: flex; align-items: center; gap: 12px; background: var(--paper); padding: 8px 14px; border: 1px solid var(--line-soft); border-radius: 10px; }
    .scrubber input { flex: 1; accent-color: var(--blue); cursor: pointer; }

    /* Slide 8: Conclusions */
    .three-col { flex: 1; min-height: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; }
    .concl-num { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 6px; }
    .concl-h { font-size: 18px; font-weight: 700; margin-bottom: 10px; color: var(--ink); }

    /* Footer */
    .deck-footer {
      display: flex; align-items: center; justify-content: space-between;
      padding: 0 clamp(20px, 3vw, 48px); background: var(--paper);
      border-top: 1px solid var(--line-soft); font-size: 12.5px; color: var(--ink-mut);
    }
    .presenter-bar {
      display: none; font-size: 12.5px; color: var(--amber); background: var(--amber-bg);
      padding: 4px 12px; border-radius: 6px; font-weight: 600;
    }
    .presenter-bar.visible { display: inline-block; }

    /* Modal & Lightbox */
    .modal {
      position: fixed; inset: 0; background: rgba(15, 23, 42, 0.72); z-index: 100;
      display: none; align-items: center; justify-content: center; padding: 28px;
      backdrop-filter: blur(3px);
    }
    .modal.open { display: flex; }
    .modal-panel {
      background: var(--paper); border-radius: 14px; border: 1px solid var(--line);
      max-width: 1120px; width: 100%; max-height: 90vh; display: flex; flex-direction: column; overflow: hidden;
      box-shadow: 0 24px 60px rgba(0,0,0,0.28);
    }
    .modal-head {
      padding: 14px 20px; border-bottom: 1px solid var(--line-soft);
      display: flex; justify-content: space-between; align-items: center;
    }
    .modal-body { padding: 18px 22px; overflow-y: auto; flex: 1; }
    .qa-grid { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 8px; margin-bottom: 16px; }
    .qa-table { width: 100%; border-collapse: collapse; font-size: 13px; margin: 10px 0 16px; }
    .qa-table th, .qa-table td { padding: 7px 10px; border-bottom: 1px solid var(--line-soft); text-align: left; }
    .qa-table th { background: var(--bg); font-weight: 700; color: var(--ink-sec); }

    .lb-dark .modal-panel { background: #0b111c; color: #f8fafc; max-width: 92vw; height: 88vh; }
    .lb-dark .modal-head { border-color: #1e293b; }
    .lb-dark .modal-body { display: flex; align-items: center; justify-content: center; background: #04070c; padding: 12px; }
    .lb-dark img, .lb-dark video { max-width: 100%; max-height: 100%; object-fit: contain; }
  </style>
</head>
<body>
  <div class="deck">
    <div class="progress-track"><div class="progress-fill" id="progress-fill"></div></div>

    <header class="deck-header">
      <div class="deck-brand">Robótica Inteligente (33683) · Práctica 2</div>
      <nav class="nav-dots" id="nav-dots" aria-label="Diapositivas">
        <button class="dot-btn active" data-slide="0">1. Portada</button>
        <button class="dot-btn" data-slide="1">2. Objetivo</button>
        <button class="dot-btn" data-slide="2">3. Arquitectura</button>
        <button class="dot-btn" data-slide="3">4. Entrenamiento</button>
        <button class="dot-btn" data-slide="4">5. Demo Neuronal</button>
        <button class="dot-btn" data-slide="5">6. Límites 3D</button>
        <button class="dot-btn" data-slide="6">7. Causalidad</button>
        <button class="dot-btn" data-slide="7">8. Conclusiones</button>
      </nav>
      <div class="mono slide-num" id="slide-counter">1 / 8</div>
    </header>

    <main class="stage">
      <!-- ==================== SLIDE 1: PORTADA ==================== -->
      <section class="slide active">
        <div class="cover-grid">
          <div>
            <div class="cover-meta">Opción 2 del Guion · Tema 5: Aprendizaje por Imitación</div>
            <h1 class="cover-title">Navegación Autónoma por Imitación en TurtleBot 4</h1>
            <p class="cover-desc">
              Entrenamos una red neuronal para conducir y esquivar obstáculos imitando a un controlador experto en ROS 2 y Gazebo Harmonic, sustituyendo la planificación local clásica de Nav2 por una política reactiva ligera.
            </p>
            <div class="cover-kpis">
              <div class="kpi-box">
                <div class="big" style="color:var(--blue);">Imitación</div>
                <div class="small">Aprende a conducir directamente desde LiDAR 360° y dirección a meta</div>
              </div>
              <div class="kpi-box">
                <div class="big mono" style="color:var(--emerald);" id="kpi-succ">100% · 0 col.</div>
                <div class="small">Éxito sin A* en entorno nuevo con capa de seguridad</div>
              </div>
              <div class="kpi-box">
                <div class="big mono" style="color:var(--ink);">&lt; 1 ms</div>
                <div class="small">Decisión directa en CPU sin construir mapas de coste</div>
              </div>
            </div>
            <div style="font-size:13.5px;color:var(--ink-mut);line-height:1.6;">
              <div><strong>Equipo:</strong> Santiago Álvarez Geanta · Guillermo García Blázquez · David Martínez Gómez · Tarón Sargsyan</div>
              <div>Grado en Ingeniería en Inteligencia Artificial (4º Curso) · EPS Universidad de Alicante</div>
            </div>
          </div>

          <div class="cover-img-box">
            <img src="figures/robot_extreme_gauntlet_timelapse.png" alt="TurtleBot 4 en Gazebo Harmonic y mapa 2D" data-zoom="Simulación ROS 2 Jazzy + Gazebo Harmonic con TurtleBot 4" />
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 2: OBJETIVO Y ENFOQUE ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Núcleo del Proyecto · Tema 5 (Opción 2)</div>
            <h2>¿Qué Buscamos Con el Aprendizaje por Imitación?</h2>
          </div>
        </div>

        <div class="two-col">
          <div class="card">
            <h3 style="font-size:17.5px;color:var(--blue);">Motivación frente a Otros Métodos</h3>
            <ul class="bullets">
              <li>
                <strong>Navegación Clásica (Nav2)</strong>
                Muy robusta, pero necesita mapa global y evaluar muchas trayectorias en cada instante.
              </li>
              <li>
                <strong>Aprendizaje por Refuerzo (RL)</strong>
                Requiere millones de pruebas y choques para aprender desde cero qué es navegar bien.
              </li>
              <li>
                <strong>Nuestra Opción 2: Behavioral Cloning</strong>
                Aprovechamos demostraciones válidas de un experto: el robot observa su entorno e imita qué velocidad aplicar en cada momento.
              </li>
            </ul>
          </div>

          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;gap:14px;">
            <h3 style="font-size:17.5px;color:var(--ink);">Cómo Funciona Nuestra Política Neuronal</h3>
            <div class="step-box">
              <div class="label">1. Qué Percibe el Robot (Entrada)</div>
              <div>Lectura del sensor láser <strong>LiDAR 360°</strong> alrededor del robot + distancia y orientación hacia la <strong>meta</strong>.</div>
            </div>
            <div class="step-box" style="background:var(--blue-bg);border-color:#bae6fd;">
              <div class="label">2. Decisión Instantánea (Red Neuronal)</div>
              <div>La red predice directamente el comando de movimiento <strong>sin usar Nav2</strong> al conducir.</div>
            </div>
            <div class="step-box" style="background:var(--emerald-bg);border-color:#a7f3d0;">
              <div class="label">3. Qué Ejecuta (Salida)</div>
              <div>Velocidad de avance (<strong>v</strong>) y giro (<strong>ω</strong>) hacia las ruedas del TurtleBot 4, protegidas por un freno de seguridad.</div>
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 3: ARQUITECTURA EN ROS 2 ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Integración ROS 2 Jazzy + PyTorch</div>
            <h2>Cómo lo Hemos Construido: De la Recolección al Control en Vivo</h2>
            <p class="subtitle">Pipeline modular separado en fase de enseñanza (offline) y conducción autónoma (online).</p>
          </div>
        </div>

        <div class="card arch-card">
          <div class="arch-svg-wrap">
            <svg viewBox="0 0 1120 420" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Arquitectura simplificada ROS 2 e Imitation Learning">
              <defs>
                <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
                </marker>
                <marker id="arr-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#0369a1"/>
                </marker>
                <marker id="arr-e" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#047857"/>
                </marker>
              </defs>

              <!-- FASE 1 -->
              <rect x="14" y="14" width="1092" height="170" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-dasharray="6 4" stroke-width="1.5"/>
              <text x="32" y="40" font-family="Inter, sans-serif" font-size="13" font-weight="700" fill="#0369a1">FASE 1 · ENSEÑANZA OFFLINE (GRABACIÓN Y ENTRENAMIENTO)</text>

              <rect x="34" y="60" width="215" height="102" rx="10" fill="#ffffff" stroke="#94a3b8" stroke-width="1.5"/>
              <text x="141" y="92" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">Control Experto</text>
              <text x="141" y="116" text-anchor="middle" font-size="13" fill="#475569">Nav2 / DWA Local en</text>
              <text x="141" y="136" text-anchor="middle" font-size="13" fill="#475569">Gazebo Harmonic + TB4</text>

              <line x1="249" y1="111" x2="298" y2="111" stroke="#475569" stroke-width="2" marker-end="url(#arr)"/>

              <rect x="302" y="60" width="230" height="102" rx="10" fill="#e0f2fe" stroke="#0369a1" stroke-width="1.5"/>
              <text x="417" y="92" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">Dataset Limpio</text>
              <text x="417" y="116" text-anchor="middle" font-size="13" fill="#334155">Recorridos sin choques</text>
              <text x="417" y="136" text-anchor="middle" font-size="13" fill="#334155">con simetría izq./der.</text>

              <line x1="532" y1="111" x2="582" y2="111" stroke="#0369a1" stroke-width="2" marker-end="url(#arr-b)"/>

              <rect x="586" y="60" width="255" height="102" rx="10" fill="#ffffff" stroke="#0369a1" stroke-width="1.5"/>
              <text x="713" y="92" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">Entrenamiento PyTorch</text>
              <text x="713" y="116" text-anchor="middle" font-size="13" fill="#334155">MLP, CNN 1D, GRU, Spatial y Gen 5</text>
              <text x="713" y="136" text-anchor="middle" font-size="13" fill="#334155">con DAgger on-policy</text>

              <line x1="841" y1="111" x2="892" y2="111" stroke="#0369a1" stroke-width="2" marker-end="url(#arr-b)"/>

              <rect x="896" y="60" width="190" height="102" rx="10" fill="#fef3c7" stroke="#b45309" stroke-width="1.5"/>
              <text x="991" y="96" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">Modelos Listos</text>
              <text x="991" y="122" text-anchor="middle" font-size="13" fill="#334155">Checkpoints entrenados</text>
              <text x="991" y="142" text-anchor="middle" font-size="13" fill="#334155">listos para inferencia</text>

              <path d="M 991 162 L 991 198 L 660 198 L 660 226" fill="none" stroke="#b45309" stroke-width="2" stroke-dasharray="5 3" marker-end="url(#arr)"/>

              <!-- FASE 2 -->
              <rect x="14" y="212" width="1092" height="192" rx="12" fill="#f0fdf4" stroke="#86efac" stroke-width="1.5"/>
              <text x="32" y="238" font-family="Inter, sans-serif" font-size="13" font-weight="700" fill="#047857">FASE 2 · CONDUCCIÓN AUTÓNOMA EN TIEMPO REAL (ROS 2 JAZZY · SIN NAV2)</text>

              <rect x="34" y="260" width="210" height="118" rx="10" fill="#ffffff" stroke="#047857" stroke-width="1.5"/>
              <text x="139" y="294" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">Sensores Robot</text>
              <text x="139" y="320" text-anchor="middle" font-size="13" fill="#334155">Láser LiDAR 360° (/scan)</text>
              <text x="139" y="340" text-anchor="middle" font-size="13" fill="#334155">Pose (/odom) y Meta (/goal)</text>

              <line x1="244" y1="319" x2="290" y2="319" stroke="#047857" stroke-width="2" marker-end="url(#arr-e)"/>

              <rect x="294" y="260" width="215" height="118" rx="10" fill="#ffffff" stroke="#047857" stroke-width="1.5"/>
              <text x="401" y="294" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">Preprocesado</text>
              <text x="401" y="320" text-anchor="middle" font-size="13" fill="#334155">Resumen en 36 direcciones</text>
              <text x="401" y="340" text-anchor="middle" font-size="13" fill="#334155">Meta relativa al robot</text>

              <line x1="509" y1="319" x2="554" y2="319" stroke="#047857" stroke-width="2" marker-end="url(#arr-e)"/>

              <rect x="558" y="260" width="220" height="118" rx="10" fill="#d1fae5" stroke="#047857" stroke-width="1.8"/>
              <text x="668" y="294" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">Política Neuronal</text>
              <text x="668" y="320" text-anchor="middle" font-size="13" fill="#0f172a">Predice avance y giro</text>
              <text x="668" y="340" text-anchor="middle" font-size="13" fill="#047857">en menos de 1 ms</text>

              <line x1="778" y1="319" x2="824" y2="319" stroke="#047857" stroke-width="2" marker-end="url(#arr-e)"/>

              <rect x="828" y="260" width="258" height="118" rx="10" fill="#ffe4e6" stroke="#be123c" stroke-width="1.8"/>
              <text x="957" y="292" text-anchor="middle" font-size="15" font-weight="700" fill="#881337">SafetyMonitor → /cmd_vel</text>
              <text x="957" y="318" text-anchor="middle" font-size="13" fill="#334155">Para al llegar a la meta</text>
              <text x="957" y="338" text-anchor="middle" font-size="13" font-weight="700" fill="#be123c">Frena ante peligro cercano</text>
            </svg>
          </div>
          <div class="qa-note">
            <span><strong>Implementación modular en ROS 2:</strong> nodos separados para recolección, entrenamiento, inferencia y evaluación, lanzables desde Docker.</span>
            <span>Control en bucle cerrado</span>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 4: DATOS Y ENTRENAMIENTO ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Aprendizaje Supervisado · Datos y Modelos</div>
            <h2>Cómo Entrenamos las Políticas (MLP vs CNN 1D)</h2>
          </div>
          <div class="tabs" id="s4-tabs">
            <button class="tab-btn active" data-fig="data">1. Datos Recogidos (Fig. 1)</button>
            <button class="tab-btn" data-fig="conv">2. Convergencia MLP vs CNN 1D (Fig. 2)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="fig-plate">
            <img id="s4-img" src="figures/fig1_dataset_analysis.png" alt="Datos y entrenamiento" />
          </div>
          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <h3 id="s4-h" style="font-size:18px;color:var(--blue);">Experiencias Limpias y Balanceadas</h3>
              <ul class="bullets" id="s4-bullets"></ul>
            </div>
            <button class="btn" id="s4-zoom" style="align-self:flex-start;">Ampliar Gráfica</button>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 5: DEMO NUESTRA RED NEURONAL ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Núcleo de la Práctica · Política Aprendida en Bucle Cerrado</div>
            <h2>Nuestra Red Neuronal Conduciendo Sin Nav2 ni Mapa</h2>
          </div>
          <div class="tabs" id="s5-tabs">
            <button class="tab-btn active" data-mode="video">Vídeo Red Neuronal (60 FPS)</button>
            <button class="tab-btn" data-mode="chart">Resultados en Entorno Nuevo (Fig. 3)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="vid-plate" id="s5-stage">
            <video id="s5-video" controls muted loop playsinline preload="metadata" src="figures/robot_il_closed_loop_demo.mp4#t=0.5"></video>
            <img id="s5-fig" src="figures/fig3_benchmark_comparison.png" alt="Comparativa en entorno nuevo" style="display:none;background:#fff;padding:12px;cursor:zoom-in;" data-zoom="Resultados en 20 objetivos aleatorios (Entorno Inédito, sin A*)" />
          </div>

          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <h3 style="font-size:18px;color:var(--blue);">Qué Demuestra Esta Prueba</h3>
              <ul class="bullets">
                <li>
                  <strong>Prueba justa en escenario nunca visto</strong>
                  <span id="s5-succ-txt">Evaluamos 20 objetivos aleatorios sin mapa global: <strong>Policy1DCNN</strong> logra <strong>100% de éxito con 0 colisiones</strong> (el experto local alcanza 90%).</span>
                </li>
                <li>
                  <strong>Seguridad en tiempo real</strong>
                  Cuando un obstáculo aparece de golpe, el <em>SafetyMonitor</em> evita el choque y frena el robot a tiempo.
                </li>
                <li>
                  <strong>Velocidad de ejecución</strong>
                  Predice comandos en menos de 1 ms, liberando la carga de construir mapas de coste.
                </li>
              </ul>
            </div>
            <div class="step-box" id="s5-detail-box" style="font-size:13.5px;background:var(--emerald-bg);border-color:#a7f3d0;color:#065f46;">
              <strong>Evolución Gen 1→Gen 5:</strong> de 65% inicial a <strong>100% (20/20) en CNN 1D</strong> (MLP/GRU 90%), y <strong>Gen 5 (Mapa Online + CNN)</strong> escapa ya de trampas en U sin mapa previo.
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 6: LÍMITES EN MUNDOS COMPLEJOS 3D ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Validación Completa en Gazebo Harmonic (4 Escenarios)</div>
            <h2>Frontera Práctica: Evasión Reactiva vs Planificador Global</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s6-mode" data-mode="video">Vídeo 4 Escenarios (60 FPS)</button>
            <button class="tab-btn s6-mode" data-mode="explorer">Inspección 2D + Gazebo 3D</button>
          </div>
        </div>

        <div class="media-layout" id="s6-video-view">
          <div class="vid-plate">
            <video id="s6-video" controls muted loop playsinline preload="metadata" poster="figures/robot_multi_scenarios_parallel.png" src="figures/robot_multi_scenarios_parallel.mp4#t=1.0"></video>
          </div>
          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <h3 style="font-size:18px;color:var(--blue);">Evolución en Laberintos y Trampas en U (Gen 1 → Gen 5)</h3>
              <ul class="bullets">
                <li>
                  <strong>Oráculo A* + DWA (Con Mapa Global)</strong>
                  Completa los 4 mapas difíciles (<strong>205.9 m</strong>, 0 colisiones) porque conoce todo el plano completo antes de arrancar.
                </li>
                <li>
                  <strong>Gen 1–4 End-to-End (MLP, CNN 1D, GRU, SpatialIL)</strong>
                  Dominan entornos locales (<strong>80–100%</strong> en 8×8), pero sin búsqueda espacial frenan o divergen en rutas ciegas de <strong>34–89 m</strong>.
                </li>
                <li>
                  <strong>Gen 5 CognitiveCNN (Sin Mapa Previo · Vídeo 2)</strong>
                  Arranca con <strong>0 celdas conocidas</strong>, mapea en vivo con `/scan` y delega el control en <strong>CNN 1D</strong>: completa <strong>4/4 complejos (31–85 m, 0 col.)</strong>.
                </li>
              </ul>
            </div>
          </div>
        </div>

        <!-- Optional interactive Gazebo 3D step explorer preserved for projector/demo -->
        <div class="s6-explorer" id="s6-explorer-view">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
            <div class="tabs" id="s6-world-tabs"></div>
            <div class="tabs">
              <button class="tab-btn active" id="s6-cam-chase">Chase Cam 3D</button>
              <button class="tab-btn" id="s6-cam-iso">Isométrica 3D</button>
            </div>
          </div>
          <div class="exp-cols">
            <div class="exp-box">
              <div class="exp-head"><span>Planta 2D y LiDAR 360° (Experto A*+DWA)</span><span class="mono" id="s6-exp-stat" style="color:var(--blue);font-size:12px;">-- m</span></div>
              <div class="exp-canvas"><canvas id="s6-canvas"></canvas></div>
            </div>
            <div class="exp-box">
              <div class="exp-head"><span>Simulador Real Gazebo Harmonic</span></div>
              <div class="exp-gz">
                <img id="s6-gz-img" src="../data/gazebo_frames/extreme_gauntlet/chase_000.png" alt="Gazebo 3D" />
                <div class="exp-cap mono" id="s6-gz-cap">t = 0.0 s</div>
              </div>
            </div>
          </div>
          <div class="scrubber">
            <button class="btn primary" id="s6-play">▶ Reproducir</button>
            <input type="range" id="s6-slider" min="0" max="89" value="0" />
            <span class="mono" id="s6-time" style="font-size:13px;min-width:110px;text-align:right;">0.0 / 188.0 s</span>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 7: HALLAZGO CAUSAL CONFUSION ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Descubrimiento durante el Desarrollo (Tema 5)</div>
            <h2>El Problema de <em>Causal Confusion</em> y Cómo lo Corregimos</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s7-media" data-m="vid">Vídeo Diagnóstico en Vivo (60 FPS)</button>
            <button class="tab-btn s7-media" data-m="fig">Resumen Gráfico (Fig. 6)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="vid-plate">
            <video id="s7-vid" controls muted loop playsinline preload="metadata" src="figures/robot_xai_neural_brain.mp4#t=1.0"></video>
            <img id="s7-fig" src="figures/fig6_xai_causal_confusion.png" alt="Diagnóstico XAI" style="display:none;cursor:zoom-in;" data-zoom="Análisis de qué mira la red neuronal al decidir cada giro" />
          </div>

          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <h3 style="font-size:18px;color:var(--crimson);">Por Qué No Bastaba Solo con Entrenar</h3>
              <ul class="bullets">
                <li>
                  <strong>Fallo silencioso inicial</strong>
                  Al principio el error de entrenamiento parecía muy bueno, pero al probar el robot en simulación real ignoraba obstáculos nuevos.
                </li>
                <li>
                  <strong>El atajo oculto (<em>Causal Confusion</em>)</strong>
                  Al incluir la velocidad previa como entrada, la red aprendió a copiar su propio movimiento anterior en lugar de fijarse en el LiDAR.
                </li>
                <li>
                  <strong>Cómo lo solucionamos</strong>
                  Limpiamos los datos, añadimos simetría izquierda-derecha y ocultamos aleatoriamente la velocidad previa durante el entrenamiento → ahora casi el <strong id="s7-sensor-pct">70%</strong> de la decisión depende realmente del <strong>LiDAR y la meta</strong>.
                </li>
              </ul>
            </div>
            <div class="step-box" style="background:var(--emerald-bg);border-color:#a7f3d0;color:#065f46;font-size:13.5px;">
              <strong>Lección práctica:</strong> en Behavioral Cloning hay que validar siempre en simulación cerrada, no solo con métricas de entrenamiento.
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 8: CONCLUSIONES ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Cierre · Resumen del Proyecto</div>
            <h2>Conclusiones y Mejoras Futuras</h2>
          </div>
          <button class="btn" id="open-qa-btn">Anexos Q&amp;A y Vídeos 60 FPS</button>
        </div>

        <div class="three-col">
          <div class="card">
            <div class="concl-num" style="color:var(--blue);">01 · Lo Conseguido</div>
            <div class="concl-h">Control Neuronal Funcional</div>
            <ul class="bullets">
              <li><strong>Sistema completo en ROS 2:</strong> recolección automatizada, entrenamiento PyTorch y nodo autónomo en tiempo real sin Nav2.</li>
              <li><strong>Navegación segura:</strong> <span id="s8-succ">100%</span> de éxito en escenarios nuevos con <strong>0 colisiones</strong> usando el freno direccional de seguridad.</li>
            </ul>
          </div>

          <div class="card">
            <div class="concl-num" style="color:var(--crimson);">02 · Qué Aprendimos</div>
            <div class="concl-h">Teoría Aplicada (Tema 5)</div>
            <ul class="bullets">
              <li><strong>Bucle cerrado manda:</strong> detectar a tiempo el atajo temporal (<em>Causal Confusion</em>) fue decisivo para que el robot esquive de verdad.</li>
              <li><strong>Topología + Control (Gen 5):</strong> desacoplar mapa online incremental (vacío en t=0) de <em>Policy1DCNN</em> supera trampas U sin mapa previo.</li>
            </ul>
          </div>

          <div class="card">
            <div class="concl-num" style="color:var(--emerald);">03 · Trabajo Futuro</div>
            <div class="concl-h">Cómo Seguir Mejorando</div>
            <ul class="bullets">
              <li><strong>Despliegue en TurtleBot 4 físico:</strong> validar <span class="mono">--cognitive-map</span> junto a SLAM real sobre plataforma hardware universitaria.</li>
            </ul>
          </div>
        </div>
      </section>
    </main>

    <footer class="deck-footer">
      <div>Teclas: <span class="mono">←</span> <span class="mono">→</span> o <span class="mono">1–8</span> · <span class="mono">P</span> guía tiempos (10 min) · <span class="mono">A</span> anexos Q&amp;A</div>
      <div class="presenter-bar mono" id="presenter-bar">Guía 10m</div>
      <div style="display:flex;gap:10px;">
        <button class="btn" id="btn-prev">← Anterior</button>
        <button class="btn primary" id="btn-next">Siguiente →</button>
      </div>
    </footer>
  </div>

  <!-- Q&A ANNEX MODAL (Todos los detalles técnicos, métricas y vídeos 60 FPS por si pregunta el tribunal) -->
  <div class="modal" id="qa-modal">
    <div class="modal-panel">
      <div class="modal-head">
        <strong>Anexo Técnico para Turno de Preguntas (Métricas Exactas, Vídeos 60 FPS y Código)</strong>
        <button class="btn" id="qa-close">Cerrar (Esc)</button>
      </div>
      <div class="modal-body">
        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;">Resumen Empírico Completo (Evaluación Real en Bucle Cerrado)</div>
        <table class="qa-table mono" id="qa-metrics-table">
          <thead>
            <tr><th>Controlador / Prueba</th><th>Éxito</th><th>Colisiones</th><th>Latencia CPU</th><th>Notas</th></tr>
          </thead>
          <tbody></tbody>
        </table>

        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;">Todos los Vídeos de Simulación (Verificados 60 FPS)</div>
        <div class="qa-grid" id="qa-videos"></div>

        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;">Figuras Científicas de Apoyo (300 DPI)</div>
        <div class="qa-grid" id="qa-figs"></div>

        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;margin-bottom:6px;">Estructura del Código (Por si nos pedís revisarlo)</div>
        <div class="step-box mono" style="font-size:12.5px;line-height:1.7;">
          • Recolección ROS 2 y Local DWA: src/collector/auto_recorder_node.py · lidar_processor.py · scripts/reporting/collect_fair_dwa_dataset.py<br/>
          • Modelos y Entrenamiento: src/training/models.py (PolicyMLP / Policy1DCNN / PolicyGRU) · train_with_dagger.py · train_recurrent_gru.py<br/>
          • Inferencia y Seguridad: src/inference/policy_navigator_node.py · safety_monitor.py · launch/policy_navigation.launch.py<br/>
          • Evaluación Física Real y XAI: src/benchmark/evaluator.py · closed_loop_sim.py · scripts/reporting/evaluate_xai_causality.py
        </div>
      </div>
    </div>
  </div>

  <!-- LIGHTBOX -->
  <div class="modal lb-dark" id="lightbox">
    <div class="modal-panel">
      <div class="modal-head">
        <strong id="lb-title">Visualización</strong>
        <button class="btn" id="lb-close" style="background:#1e293b;color:#fff;border-color:#334155;">Cerrar (Esc)</button>
      </div>
      <div class="modal-body" id="lb-body"></div>
    </div>
  </div>

  <script id="studio-payload" type="application/json">__STUDIO_DATA_JSON__</script>
  <script>
    (function () {
      const DATA = JSON.parse(document.getElementById("studio-payload").textContent);
      const SUMMARY = DATA.summary || {};
      const BENCH = DATA.benchmark || {};
      const CTRLS = BENCH.controllers || {};
      const TRN = DATA.training || {};
      const WORLDS = DATA.worlds || [];

      if (CTRLS.cnn) {
        document.getElementById("kpi-succ").textContent = `${Math.round(CTRLS.cnn.success_rate_pct)}% · ${CTRLS.cnn.collision_count} col.`;
        document.getElementById("s5-succ-txt").innerHTML =
          `Evaluamos ${BENCH.episodes || 20} objetivos aleatorios sin mapa global: la red logra un <strong>${Math.round(CTRLS.cnn.success_rate_pct)}% de éxito con ${CTRLS.cnn.collision_count} colisiones</strong> (el experto local alcanza el ${CTRLS.dwa_local ? Math.round(CTRLS.dwa_local.success_rate_pct) : 90}%).`;
        document.getElementById("s8-succ").textContent = `${Math.round(CTRLS.cnn.success_rate_pct)}%`;
      }
      if (SUMMARY.cnn && SUMMARY.cnn.id_grad_w_attr) {
        const sensorPct = SUMMARY.cnn.id_grad_w_attr.lidar_pct + SUMMARY.cnn.id_grad_w_attr.goal_pct;
        document.getElementById("s7-sensor-pct").textContent = `${Math.round(sensorPct)}%`;
      }

      const PRESENTER_GUIDE = [
        "Ponente 1 · 0:00–1:00 · Portada y enfoque Opción 2 (Imitación)",
        "Ponente 1 · 1:00–2:15 · Qué problema resolvemos y entrada/salida",
        "Ponente 2 · 2:15–3:30 · Flujo offline/online en ROS 2 y SafetyMonitor",
        "Ponente 2 · 3:30–4:45 · Cómo generamos los datos y MLP vs CNN 1D",
        "Ponente 3 · 4:45–6:15 · Vídeo red neuronal conduciendo sin Nav2",
        "Ponente 3 · 6:15–7:30 · Límites en laberintos complejos (Trampas U)",
        "Ponente 4 · 7:30–8:45 · Hallazgo Causal Confusion y cómo lo arreglamos",
        "Ponente 4 · 8:45–10:00 · Conclusiones, DAgger/Híbrido y preguntas"
      ];

      const slides = Array.from(document.querySelectorAll(".slide"));
      const dots = Array.from(document.querySelectorAll(".dot-btn"));
      let cur = 0;
      let s6Playing = false;

      function pauseVideosExcept(keep) {
        document.querySelectorAll("video").forEach(v => { if (v !== keep && !v.paused) v.pause(); });
      }

      function go(idx) {
        cur = Math.max(0, Math.min(slides.length - 1, idx));
        slides.forEach((s, i) => s.classList.toggle("active", i === cur));
        dots.forEach((d, i) => d.classList.toggle("active", i === cur));
        document.getElementById("slide-counter").textContent = `${cur + 1} / ${slides.length}`;
        document.getElementById("progress-fill").style.width = `${((cur + 1) / slides.length) * 100}%`;
        document.getElementById("presenter-bar").textContent = PRESENTER_GUIDE[cur];
        document.getElementById("btn-prev").disabled = cur === 0;
        document.getElementById("btn-next").textContent = cur === slides.length - 1 ? "Inicio ↺" : "Siguiente →";

        if (cur !== 5 && s6Playing) setS6Play(false);
        if (cur === 4 && s5Mode === "video") {
          pauseVideosExcept(document.getElementById("s5-video"));
        } else if (cur === 5) {
          pauseVideosExcept(document.getElementById("s6-video"));
          if (s6ViewMode === "explorer") requestAnimationFrame(() => renderS6Frame());
        } else if (cur === 6 && s7MediaMode === "vid") {
          pauseVideosExcept(document.getElementById("s7-vid"));
        } else {
          pauseVideosExcept(null);
        }
      }

      dots.forEach(d => d.addEventListener("click", () => go(parseInt(d.dataset.slide, 10))));
      document.getElementById("btn-prev").addEventListener("click", () => go(cur - 1));
      document.getElementById("btn-next").addEventListener("click", () => go(cur === slides.length - 1 ? 0 : cur + 1));

      // -------- SLIDE 4: DATOS Y MODELOS --------
      const trnCnn = TRN.cnn || {};
      const S4_CONTENT = {
        data: {
          src: "figures/fig1_dataset_analysis.png",
          title: "Experiencias Limpias y Balanceadas",
          bullets: [
            ["Recorridos sin choques", `Capturamos ${TRN.episodes || 206} trayectorias exitosas de un controlador experto en escenarios aleatorios.`],
            ["Simetría izquierda-derecha", "Duplicamos los ejemplos en espejo para que el robot esquive igual hacia ambos lados sin sesgos."],
            ["Sin fugas temporales", "La red solo observa el estado anterior real y ruido controlado para generalizar mejor."]
          ]
        },
        conv: {
          src: "figures/fig2_training_convergence.png",
          title: "Evolución de 5 Generaciones (MLP → Gen 5 CognitiveCNN)",
          bullets: [
            ["Gen 1–2 (MLP 90% → CNN 1D 100%)", "La convolución circular 360° alcanza 40/40 en campos 8×8 con 0 colisiones y 0.61 ms en CPU."],
            ["Gen 3–4 (GRU 90% / SpatialIL 80%)", "Exploran más de 30 m sin mapa global, pero la regresión directa diverge en laberintos de 85 m."],
            ["Gen 5 (CognitiveCNN · 100% + 4/4 Complejos)", `Mapa incremental vacío en t=0 sobre CNN 1D (${trnCnn.best_epoch || 30} ép.) resuelve trampas en U sin mapa previo.`]
          ]
        }
      };
      let s4Key = "data";
      function setS4(k) {
        s4Key = k;
        const c = S4_CONTENT[k];
        document.querySelectorAll("#s4-tabs .tab-btn").forEach(b => b.classList.toggle("active", b.dataset.fig === k));
        document.getElementById("s4-img").src = c.src;
        document.getElementById("s4-h").textContent = c.title;
        document.getElementById("s4-bullets").innerHTML = c.bullets.map(([t, d]) => `<li><strong>${t}</strong>${d}</li>`).join("");
      }
      document.querySelectorAll("#s4-tabs .tab-btn").forEach(b => b.addEventListener("click", () => setS4(b.dataset.fig)));
      setS4("data");

      // -------- SLIDE 5: DEMO RED NEURONAL --------
      let s5Mode = "video";
      document.querySelectorAll("#s5-tabs .tab-btn").forEach(b => b.addEventListener("click", () => {
        s5Mode = b.dataset.mode;
        document.querySelectorAll("#s5-tabs .tab-btn").forEach(el => el.classList.toggle("active", el === b));
        const v = document.getElementById("s5-video"), im = document.getElementById("s5-fig");
        if (s5Mode === "video") {
          im.style.display = "none"; v.style.display = "block";
        } else {
          v.pause(); v.style.display = "none"; im.style.display = "block";
        }
      }));

      // -------- SLIDE 6: 4 ESCENARIOS COMPLEJOS & EXPLORER --------
      let s6ViewMode = "video", s6World = 0, s6Frame = 0, s6Cam = "chase", s6Timer = null;
      const obsCache = WORLDS.map(w => {
        const [h, cols] = w.map_shape;
        const c = document.createElement("canvas");
        c.width = cols; c.height = h;
        const ctx = c.getContext("2d");
        ctx.fillStyle = "#475569";
        for (const [ry, xs, xe] of w.map_runs) ctx.fillRect(xs, h - 1 - ry, xe - xs + 1, 1);
        return c;
      });
      const LIDAR_ANG = Array.from({ length: 36 }, (_, b) => -Math.PI / 2 + (b + 0.5) * (2 * Math.PI / 36));
      const s6WTabs = document.getElementById("s6-world-tabs");
      WORLDS.forEach((w, idx) => {
        const b = document.createElement("button");
        b.className = "tab-btn" + (idx === 0 ? " active" : "");
        b.textContent = w.title.replace(/^\d+\.\s*/, "");
        b.addEventListener("click", () => {
          s6World = idx; s6Frame = 0;
          document.querySelectorAll("#s6-world-tabs .tab-btn").forEach((el, i) => el.classList.toggle("active", i === idx));
          document.getElementById("s6-slider").max = w.frames.length - 1;
          renderS6Frame();
        });
        s6WTabs.appendChild(b);
      });

      function renderS6Frame() {
        if (!WORLDS.length) return;
        const w = WORLDS[s6World], f = w.frames[s6Frame];
        const canvas = document.getElementById("s6-canvas");
        const rect = canvas.getBoundingClientRect();
        if (rect.width > 10 && rect.height > 10) {
          const dpr = window.devicePixelRatio || 1;
          canvas.width = Math.round(rect.width * dpr);
          canvas.height = Math.round(rect.height * dpr);
          const ctx = canvas.getContext("2d");
          ctx.scale(dpr, dpr);
          const W = rect.width, H = rect.height;
          ctx.fillStyle = "#0f172a"; ctx.fillRect(0, 0, W, H);
          const scale = Math.min((W - 24) / 18.4, (H - 24) / 14.4);
          const ox = (W - 18.4 * scale) / 2, oy = (H - 14.4 * scale) / 2;
          const wx = x => ox + (x + 9.2) * scale;
          const wy = y => oy + (7.2 - y) * scale;

          const oi = obsCache[s6World];
          ctx.imageSmoothingEnabled = false;
          ctx.drawImage(oi, wx(-9.0), wy(-7.0 + oi.height * 0.09), oi.width * 0.09 * scale, oi.height * 0.09 * scale);

          ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.4; ctx.beginPath();
          for (let k = 0; k <= s6Frame; k++) {
            const fk = w.frames[k];
            if (k === 0) ctx.moveTo(wx(fk.x), wy(fk.y)); else ctx.lineTo(wx(fk.x), wy(fk.y));
          }
          ctx.stroke();

          ctx.strokeStyle = "#10b981"; ctx.lineWidth = 2; ctx.beginPath();
          ctx.arc(wx(w.goal[0]), wy(w.goal[1]), 0.34 * scale, 0, Math.PI * 2); ctx.stroke();

          for (let b = 0; b < 36; b++) {
            const d = Math.min(3.5, f.lidar[b]), ang = f.th + LIDAR_ANG[b];
            ctx.strokeStyle = "rgba(56,189,248,0.28)"; ctx.lineWidth = 1.1; ctx.beginPath();
            ctx.moveTo(wx(f.x), wy(f.y)); ctx.lineTo(wx(f.x + d * Math.cos(ang)), wy(f.y + d * Math.sin(ang))); ctx.stroke();
          }
          ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.arc(wx(f.x), wy(f.y), Math.max(6, 0.175 * scale), 0, Math.PI * 2); ctx.fill();
        }
        document.getElementById("s6-gz-img").src = s6Cam === "chase" ? f.chase : f.iso;
        document.getElementById("s6-gz-cap").textContent = `t = ${f.t.toFixed(1)} s · Dist = ${f.dist.toFixed(1)} m`;
        document.getElementById("s6-exp-stat").textContent = `${w.meta.path_length_m.toFixed(1)} m`;
        document.getElementById("s6-time").textContent = `${f.t.toFixed(1)} / ${w.meta.duration_s.toFixed(1)} s`;
        document.getElementById("s6-slider").value = s6Frame;
      }

      document.querySelectorAll(".s6-mode").forEach(b => b.addEventListener("click", () => {
        s6ViewMode = b.dataset.mode;
        document.querySelectorAll(".s6-mode").forEach(el => el.classList.toggle("active", el === b));
        const vid = document.getElementById("s6-video");
        if (s6ViewMode === "video") {
          document.getElementById("s6-video-view").style.display = "grid";
          document.getElementById("s6-explorer-view").classList.remove("visible");
          setS6Play(false);
        } else {
          vid.pause();
          document.getElementById("s6-video-view").style.display = "none";
          document.getElementById("s6-explorer-view").classList.add("visible");
          requestAnimationFrame(() => renderS6Frame());
        }
      }));
      document.getElementById("s6-slider").addEventListener("input", e => { s6Frame = parseInt(e.target.value, 10); renderS6Frame(); });
      function setS6Play(on) {
        s6Playing = on;
        document.getElementById("s6-play").textContent = on ? "⏸ Pausar" : "▶ Reproducir";
        if (s6Timer) { clearInterval(s6Timer); s6Timer = null; }
        if (on) s6Timer = setInterval(() => { s6Frame = (s6Frame + 1) % WORLDS[s6World].frames.length; renderS6Frame(); }, 180);
      }
      document.getElementById("s6-play").addEventListener("click", () => setS6Play(!s6Playing));
      document.getElementById("s6-cam-chase").addEventListener("click", () => { s6Cam = "chase"; document.getElementById("s6-cam-chase").classList.add("active"); document.getElementById("s6-cam-iso").classList.remove("active"); renderS6Frame(); });
      document.getElementById("s6-cam-iso").addEventListener("click", () => { s6Cam = "iso"; document.getElementById("s6-cam-iso").classList.add("active"); document.getElementById("s6-cam-chase").classList.remove("active"); renderS6Frame(); });
      window.addEventListener("resize", () => { if (cur === 5 && s6ViewMode === "explorer") renderS6Frame(); });

      // -------- SLIDE 7: XAI --------
      let s7MediaMode = "vid";
      document.querySelectorAll(".s7-media").forEach(b => b.addEventListener("click", () => {
        s7MediaMode = b.dataset.m;
        document.querySelectorAll(".s7-media").forEach(el => el.classList.toggle("active", el === b));
        const im = document.getElementById("s7-fig"), vid = document.getElementById("s7-vid");
        if (s7MediaMode === "vid") {
          im.style.display = "none"; vid.style.display = "block";
        } else {
          vid.pause(); vid.style.display = "none"; im.style.display = "block";
        }
      }));

      // -------- Q&A MODAL & LIGHTBOX --------
      const tbody = document.querySelector("#qa-metrics-table tbody");
      const qaRows = [];
      if (CTRLS.dwa_local) qaRows.push(["DWA Local (Sin A*)", `${CTRLS.dwa_local.success_rate_pct.toFixed(1)}% (${CTRLS.dwa_local.success_count}/${CTRLS.dwa_local.episodes})`, CTRLS.dwa_local.collision_count, `${CTRLS.dwa_local.mean_latency_ms.toFixed(3)} ms`, "Experto reactivo local (0/4 complejos)"]);
      if (CTRLS.mlp) qaRows.push(["Gen 1 · PolicyMLP + Safety", `${CTRLS.mlp.success_rate_pct.toFixed(1)}% (${CTRLS.mlp.success_count}/${CTRLS.mlp.episodes})`, CTRLS.mlp.collision_count, `${CTRLS.mlp.mean_latency_ms.toFixed(3)} ms`, `Val Loss ${TRN.mlp ? TRN.mlp.min_val_loss.toFixed(5) : "--"} · 100% semillas extra`]);
      if (CTRLS.cnn) qaRows.push(["Gen 2 · Policy1DCNN + Safety", `${CTRLS.cnn.success_rate_pct.toFixed(1)}% (${CTRLS.cnn.success_count}/${CTRLS.cnn.episodes})`, CTRLS.cnn.collision_count, `${CTRLS.cnn.mean_latency_ms.toFixed(3)} ms`, `40/40 OOD (100%) · Val Loss ${trnCnn.min_val_loss ? trnCnn.min_val_loss.toFixed(5) : "--"}`]);
      if (CTRLS.gru) qaRows.push(["Gen 3 · PolicyGRU (2 capas)", `${CTRLS.gru.success_rate_pct.toFixed(1)}% (${CTRLS.gru.success_count}/${CTRLS.gru.episodes})`, CTRLS.gru.collision_count, `${CTRLS.gru.mean_latency_ms.toFixed(3)} ms`, "Memoria temporal · 95% semillas extra · explora U"]);
      if (CTRLS.spatial) qaRows.push(["Gen 4 · PolicySpatialMapIL", `${CTRLS.spatial.success_rate_pct.toFixed(1)}% (${CTRLS.spatial.success_count}/${CTRLS.spatial.episodes})`, CTRLS.spatial.collision_count, `${CTRLS.spatial.mean_latency_ms.toFixed(3)} ms`, "Mapa ego 4×32×32 end-to-end (4/8 val laberintos)"]);
      if (CTRLS.cognitive_cnn) qaRows.push(["Gen 5 · CognitiveCNN (Mapa Online)", `${CTRLS.cognitive_cnn.success_rate_pct.toFixed(1)}% (${CTRLS.cognitive_cnn.success_count}/${CTRLS.cognitive_cnn.episodes})`, CTRLS.cognitive_cnn.collision_count, `${CTRLS.cognitive_cnn.mean_latency_ms.toFixed(3)} ms`, "4/4 complejos 18×14 m SUCCESS (0 celdas en t=0)"]);
      tbody.innerHTML = qaRows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("");

      const lb = document.getElementById("lightbox"), lbBody = document.getElementById("lb-body");
      const qa = document.getElementById("qa-modal");
      function openLB(type, src, title) {
        pauseVideosExcept(null);
        document.getElementById("lb-title").textContent = title;
        lbBody.innerHTML = type === "vid" ? `<video controls autoplay loop playsinline src="${src}"></video>` : `<img src="${src}" alt="${title}" />`;
        lb.classList.add("open");
      }
      function closeModals() {
        lb.classList.remove("open"); lbBody.innerHTML = "";
        qa.classList.remove("open");
      }
      document.getElementById("lb-close").addEventListener("click", closeModals);
      document.getElementById("qa-close").addEventListener("click", closeModals);
      document.getElementById("open-qa-btn").addEventListener("click", () => qa.classList.add("open"));

      document.getElementById("s4-img").addEventListener("click", () => openLB("img", S4_CONTENT[s4Key].src, S4_CONTENT[s4Key].title));
      document.getElementById("s4-zoom").addEventListener("click", () => openLB("img", S4_CONTENT[s4Key].src, S4_CONTENT[s4Key].title));
      document.querySelectorAll("img[data-zoom]").forEach(im => im.addEventListener("click", () => openLB("img", im.getAttribute("src"), im.dataset.zoom)));

      const QA_VIDS = [
        ["figures/robot_il_closed_loop_demo.mp4", "Vídeo · Reactivo (Frena en U) vs Gen 5 Mapa Online (60 FPS)"],
        ["figures/robot_multi_scenarios_parallel.mp4", "Vídeo · Experto A*+DWA en 4 Mundos 3D (60 FPS)"],
        ["figures/robot_extreme_gauntlet.mp4", "Vídeo · Chicane Extrema 52.8 m Gazebo 3D (60 FPS)"],
        ["figures/robot_xai_neural_brain.mp4", "Vídeo · Diagnóstico XAI Causalidad En Vivo (60 FPS)"],
        ["figures/robot_navigation_warehouse.mp4", "Vídeo · Almacén Baseline Nav2 Ep. 11 (60 FPS)"]
      ];
      const QA_FIGS = [
        ["figures/fig1_dataset_analysis.png", "Fig. 1 · Dataset Limpio"],
        ["figures/fig2_training_convergence.png", "Fig. 2 · Entrenamiento MLP vs CNN"],
        ["figures/fig3_benchmark_comparison.png", "Fig. 3 · Benchmark Bucle Cerrado"],
        ["figures/fig4_trajectories_reconstruction.png", "Fig. 4 · Trayectorias y Holgura"],
        ["figures/fig5_system_architecture.png", "Fig. 5 · Bloques Red Neuronal"],
        ["figures/fig6_xai_causal_confusion.png", "Fig. 6 · Auditoría Causal Confusion"],
        ["figures/fig7_deep_analysis_robustness.png", "Fig. 7 · 100 Eps OOD + Ruido Sim-to-Real"],
        ["figures/robot_extreme_gauntlet_timelapse.png", "Lámina · Chicane Gazebo 3D"],
        ["figures/robot_multi_scenarios_parallel.png", "Lámina · Panel 4 Escenarios"]
      ];
      const qv = document.getElementById("qa-videos");
      QA_VIDS.forEach(([s, t]) => {
        const b = document.createElement("button"); b.className = "btn"; b.textContent = t;
        b.addEventListener("click", () => { qa.classList.remove("open"); openLB("vid", s, t); });
        qv.appendChild(b);
      });
      const qf = document.getElementById("qa-figs");
      QA_FIGS.forEach(([s, t]) => {
        const b = document.createElement("button"); b.className = "btn"; b.textContent = t;
        b.addEventListener("click", () => { qa.classList.remove("open"); openLB("img", s, t); });
        qf.appendChild(b);
      });

      window.addEventListener("keydown", e => {
        if (e.key === "Escape") { closeModals(); return; }
        if (lb.classList.contains("open") || qa.classList.contains("open")) return;
        if (e.key === "ArrowRight") go(cur + 1);
        else if (e.key === "ArrowLeft") go(cur - 1);
        else if (e.key >= "1" && e.key <= "8") go(parseInt(e.key, 10) - 1);
        else if (e.key.toLowerCase() === "p") document.getElementById("presenter-bar").classList.toggle("visible");
        else if (e.key.toLowerCase() === "a") qa.classList.toggle("open");
      });

      go(0);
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
    print(f"OK {OUT_HTML} generado ({OUT_HTML.stat().st_size / 1024:.1f} KB · Presentación Universitaria 10 min)")


if __name__ == "__main__":
    main()
