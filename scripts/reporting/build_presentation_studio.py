#!/usr/bin/env python3
"""
Generador de la Presentación Académica de Defensa Oral (docs/presentation_studio.html).
Diseñada específicamente para exposición de 10 minutos (4º Curso, Grado en Ingeniería en IA -
Robótica Inteligente 33683, EPS UA): estética editorial clara para proyector de aula,
rigor matemático alineado con Tema 5 (Imitation Learning, Behavioral Cloning, Covariate Shift,
Causal Confusion), diagrama conceptual ROS 2 sin código innecesario y anexos Q&A accesibles.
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

    /* Progress hairline */
    .progress-track { background: var(--line-soft); width: 100%; height: 4px; }
    .progress-fill { background: var(--blue); height: 100%; transition: width 200ms ease; width: 12.5%; }

    /* Quiet Header */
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
    .subtitle { font-size: 14.5px; color: var(--ink-mut); margin-top: 3px; }

    /* Clean Buttons & Tabs */
    .btn {
      appearance: none; border: 1px solid var(--line); background: var(--paper); color: var(--ink-sec);
      font-family: var(--font-sans); font-size: 13px; font-weight: 600;
      padding: 6px 14px; border-radius: 8px; cursor: pointer;
      display: inline-flex; align-items: center; gap: 6px; white-space: nowrap;
      transition: all 140ms ease;
    }
    .btn:hover { background: var(--bg); border-color: #94a3b8; color: var(--ink); }
    .btn.primary { background: var(--blue); color: #ffffff; border-color: var(--blue); }
    .btn.primary:hover { background: #0284c7; }
    .btn:disabled { opacity: 0.45; cursor: default; }

    .tabs {
      display: inline-flex; background: var(--bg); border: 1px solid var(--line-soft);
      padding: 3px; border-radius: 9px; gap: 3px; flex-shrink: 0;
    }
    .tab-btn {
      appearance: none; border: 0; background: transparent; color: var(--ink-mut);
      font-family: var(--font-sans); font-size: 12.5px; font-weight: 600;
      padding: 5px 12px; border-radius: 6px; cursor: pointer; white-space: nowrap;
    }
    .tab-btn:hover { color: var(--ink); }
    .tab-btn.active { background: var(--paper); color: var(--blue); box-shadow: 0 1px 3px rgba(15,23,42,0.08); }

    .card {
      background: var(--paper); border: 1px solid var(--line-soft);
      border-radius: var(--radius); box-shadow: var(--shadow);
      padding: 20px 24px; min-width: 0; min-height: 0;
    }

    /* Slide 1: Cover */
    .cover-grid {
      flex: 1; min-height: 0;
      display: grid; grid-template-columns: 1.05fr 1fr; gap: 36px; align-items: center;
    }
    .cover-meta { font-size: 13px; font-weight: 600; color: var(--blue); text-transform: uppercase; letter-spacing: 0.06em; }
    .cover-title { font-size: clamp(28px, 3vw, 42px); font-weight: 800; line-height: 1.1; letter-spacing: -0.025em; margin: 10px 0 14px; }
    .cover-desc { font-size: 16.5px; color: var(--ink-sec); margin-bottom: 22px; }
    .cover-authors {
      border-top: 1px solid var(--line-soft); padding-top: 14px;
      font-size: 13.5px; color: var(--ink-mut); display: grid; gap: 4px;
    }
    .cover-kpis {
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 20px;
    }
    .kpi-box { background: var(--paper); border: 1px solid var(--line-soft); border-radius: 10px; padding: 12px 14px; }
    .kpi-box .big { font-size: 22px; font-weight: 800; line-height: 1.15; }
    .kpi-box .small { font-size: 12px; color: var(--ink-mut); margin-top: 3px; }
    .cover-img-box {
      height: 100%; max-height: 520px; background: #0d1117; border-radius: var(--radius);
      border: 1px solid var(--line); overflow: hidden; display: flex; align-items: center; justify-content: center;
    }
    .cover-img-box img { width: 100%; height: 100%; object-fit: contain; padding: 8px; cursor: zoom-in; }

    /* Two-column editorial */
    .two-col {
      flex: 1; min-height: 0;
      display: grid; grid-template-columns: 1fr 1fr; gap: 22px; align-items: stretch;
    }
    .bullets { list-style: none; display: flex; flex-direction: column; gap: 14px; margin-top: 10px; }
    .bullets li { padding-left: 14px; border-left: 3px solid var(--line); font-size: 15px; color: var(--ink-sec); }
    .bullets li strong { color: var(--ink); display: block; margin-bottom: 2px; font-size: 15.5px; }

    .eq-box {
      background: var(--bg); border: 1px solid var(--line-soft); border-radius: 10px;
      padding: 13px 16px; margin-top: 10px; font-size: 14px; color: var(--ink-sec);
    }
    .eq-box .label { font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--blue); margin-bottom: 4px; }

    /* Slide 3: Vector Architecture Diagram */
    .arch-card {
      flex: 1; min-height: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 12px;
    }
    .arch-svg-wrap { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }
    .arch-svg-wrap svg { width: 100%; height: 100%; max-height: 450px; }
    .qa-note {
      font-size: 13px; color: var(--ink-mut); background: var(--bg);
      padding: 8px 14px; border-radius: 8px; border: 1px solid var(--line-soft);
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
    }

    /* Figure Stage (Slide 4 & Slide 6) */
    .fig-layout {
      flex: 1; min-height: 0;
      display: grid; grid-template-columns: 1.55fr 0.72fr; gap: 22px; align-items: stretch;
    }
    .fig-plate {
      background: var(--paper); border: 1px solid var(--line-soft); border-radius: var(--radius);
      box-shadow: var(--shadow); padding: 14px; display: flex; align-items: center; justify-content: center; min-height: 0;
    }
    .fig-plate img { width: 100%; height: 100%; object-fit: contain; cursor: zoom-in; }

    /* Slide 5: 4 Complex Worlds Video + Optional Explorer */
    .world-layout {
      flex: 1; min-height: 0;
      display: grid; grid-template-columns: 1.45fr 0.92fr; gap: 20px; align-items: stretch;
    }
    .vid-plate {
      background: #0d1117; border: 1px solid var(--line); border-radius: var(--radius);
      overflow: hidden; display: flex; align-items: center; justify-content: center; min-height: 0;
    }
    .vid-plate video { width: 100%; height: 100%; object-fit: contain; }
    .world-table { width: 100%; border-collapse: collapse; font-size: 12.2px; margin-top: 6px; }
    .world-table th, .world-table td { padding: 6px 4px; border-bottom: 1px solid var(--line-soft); text-align: left; }
    .world-table th:nth-child(n+2), .world-table td:nth-child(n+2) { white-space: nowrap; text-align: right; }
    .world-table th { font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--ink-mut); }

    .s5-explorer {
      flex: 1; min-height: 0; display: none; flex-direction: column; gap: 12px;
    }
    .s5-explorer.visible { display: flex; }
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

    /* Slide 7: Causal Confusion */
    .xai-grid {
      flex: 1; min-height: 0;
      display: grid; grid-template-columns: 0.92fr 1.45fr; gap: 22px; align-items: stretch;
    }
    .stat-hero {
      padding-bottom: 12px; border-bottom: 1px solid var(--line-soft); margin-bottom: 12px;
      display: flex; align-items: baseline; gap: 12px;
    }
    .stat-hero .num { font-size: 38px; font-weight: 800; color: var(--crimson); line-height: 1; }
    .bar-row { margin-bottom: 10px; }
    .bar-row .top { display: flex; justify-content: space-between; font-size: 13.5px; margin-bottom: 4px; }
    .bar-track { height: 10px; border-radius: 99px; background: var(--bg); border: 1px solid var(--line-soft); overflow: hidden; }
    .bar-fill { height: 100%; border-radius: 99px; transition: width 200ms ease; }
    .xai-plate {
      background: #0d1117; border: 1px solid var(--line); border-radius: var(--radius);
      overflow: hidden; display: flex; align-items: center; justify-content: center; min-height: 0;
    }
    .xai-plate img, .xai-plate video { width: 100%; height: 100%; object-fit: contain; }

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

    /* Q&A Annex Modal + Lightbox */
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
    .qa-grid { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px; margin-bottom: 16px; }

    .lb-dark .modal-panel { background: #0b111c; color: #f8fafc; max-width: 92vw; height: 88vh; }
    .lb-dark .modal-head { border-color: #1e293b; }
    .lb-dark .modal-body { display: flex; align-items: center; justify-content: center; background: #04070c; padding: 12px; }
    .lb-dark img, .lb-dark video { max-width: 100%; max-height: 100%; object-fit: contain; }

    .presenter-bar {
      display: none; font-size: 12.5px; color: var(--amber); background: var(--amber-bg);
      padding: 4px 12px; border-radius: 6px; font-weight: 600;
    }
    .presenter-bar.visible { display: inline-block; }
  </style>
</head>
<body>
  <div class="deck">
    <div class="progress-track"><div class="progress-fill" id="progress-fill"></div></div>

    <header class="deck-header">
      <div class="deck-brand">Robótica Inteligente (33683) · Práctica 2</div>
      <nav class="nav-dots" id="nav-dots" aria-label="Diapositivas">
        <button class="dot-btn active" data-slide="0">1. Portada</button>
        <button class="dot-btn" data-slide="1">2. Problema</button>
        <button class="dot-btn" data-slide="2">3. Arquitectura</button>
        <button class="dot-btn" data-slide="3">4. Entrenamiento</button>
        <button class="dot-btn" data-slide="4">5. Validación 4×4</button>
        <button class="dot-btn" data-slide="5">6. Resultados</button>
        <button class="dot-btn" data-slide="6">7. Hallazgo XAI</button>
        <button class="dot-btn" data-slide="7">8. Conclusiones</button>
      </nav>
      <div class="mono slide-num" id="slide-counter">1 / 8</div>
    </header>

    <main class="stage">
      <!-- ==================== SLIDE 1: PORTADA ==================== -->
      <section class="slide active">
        <div class="cover-grid">
          <div>
            <div class="cover-meta">Tema 5 · Opción 2: Aprendizaje por Imitación</div>
            <h1 class="cover-title">Navegación Autónoma Reactiva en TurtleBot 4 mediante Behavioral Cloning</h1>
            <p class="cover-desc">
              Sustitución del planificador local clásico de Nav2 por políticas neuronales ligeras en ROS 2 Jazzy, validada en 4 entornos complejos de Gazebo Harmonic y auditada con IA Explicable (XAI).
            </p>
            <div class="cover-kpis">
              <div class="kpi-box">
                <div class="big mono" style="color:var(--blue);" id="kpi-hz">-- Hz</div>
                <div class="small" id="kpi-lat-sub">Inferencia CPU (-- ms) vs 35.9 ms Nav2</div>
              </div>
              <div class="kpi-box">
                <div class="big mono" style="color:var(--emerald);" id="kpi-succ">--%</div>
                <div class="small" id="kpi-succ-sub">Éxito OOD real (Sin A*) · 0 colisiones</div>
              </div>
              <div class="kpi-box">
                <div class="big mono" style="color:var(--crimson);" id="kpi-ratio">--</div>
                <div class="small" id="kpi-ratio-sub">Ratio prev_w / Obstáculo tras mitigación</div>
              </div>
            </div>
            <div class="cover-authors">
              <div><strong>Equipo:</strong> Santiago Álvarez Geanta · Guillermo García Blázquez · David Martínez Gómez · Tarón Sargsyan</div>
              <div>Grado en Ingeniería en Inteligencia Artificial (4º Curso) · EPS Universidad de Alicante · Curso 2026/2027</div>
            </div>
          </div>

          <div class="cover-img-box">
            <img src="figures/robot_extreme_gauntlet_timelapse.png" alt="TurtleBot 4 en escenario Chicane Logística" data-zoom="Escenario Híbrido (Mapa 2D + Gazebo Harmonic 3D) · Chicane 52.75 m" />
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 2: PROBLEMA & TEMA 5 ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Motivación y Formulación (Tema 5 · Parte II)</div>
            <h2>¿Por qué Aprendizaje por Imitación en lugar de Nav2 clásico o RL?</h2>
          </div>
        </div>

        <div class="two-col">
          <div class="card">
            <h3 style="font-size:17px;color:var(--blue);margin-bottom:6px;">Contexto y Ventajas frente a Alternativas</h3>
            <ul class="bullets">
              <li>
                <strong>Coste de Planificación Clásica (Nav2 A* + DWA)</strong>
                Construye mapas de coste locales y evalúa ventanas dinámicas continuas (~<span class="mono">35.9 ms</span>/ciclo en CPU).
              </li>
              <li>
                <strong>Dificultad en Aprendizaje por Refuerzo (RL)</strong>
                Diseñar recompensas sin explotación es complejo y requiere millones de pasos en simulación.
              </li>
              <li>
                <strong>Behavioral Cloning (Nuestra Opción 2)</strong>
                Aprende directamente <span class="mono">π<sub>θ</sub>(s<sub>t</sub>) → a<sub>t</sub></span> imitando demostraciones válidas del experto Nav2 en tiempo real.
              </li>
              <li>
                <strong>Retos conocidos a controlar</strong>
                Riesgo de sobreajuste, <em>covariate shift</em> al desviarse de la ruta experta y fallos <em>out-of-distribution</em> (OOD).
              </li>
            </ul>
          </div>

          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <h3 style="font-size:17px;color:var(--ink);margin-bottom:6px;">Abstracción Sensorial y Espacio de Control</h3>
              <div class="eq-box">
                <div class="label">1. Estado Compacto <span style="text-transform:none;">s<sub>t</sub> &isin; &Ropf;<sup>40</sup></span> (en vez de RGB crudo)</div>
                <span class="mono">[LiDAR 360° (36)] + [Meta base_link (d, Δθ)] + [Inercia previa (v<sub>t-1</sub>, ω<sub>t-1</sub>)]</span>
                <div style="font-size:13px;color:var(--ink-mut);margin-top:4px;">Reduce drásticamente la dimensionalidad y minimiza la brecha <em>sim-to-real</em>.</div>
              </div>

              <div class="eq-box">
                <div class="label">2. Espacio de Acción Cinemáticamente Acotado</div>
                <span class="mono">v = 0.31 · σ(z<sub>v</sub>) ∈ [0, 0.31] m/s &nbsp;|&nbsp; ω = tanh(z<sub>w</sub>) ∈ [-1.0, 1.0] rad/s</span>
              </div>

              <div class="eq-box">
                <div class="label">3. Función de Pérdida Multitarea</div>
                <span class="mono">L = MSE(v, v*) + 1.5 · MSE(ω, ω*)</span>
                <div style="font-size:13px;color:var(--ink-mut);margin-top:4px;">Penaliza un 50% más el giro angular ω, crítico para esquivar esquinas sin rozar.</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 3: ARQUITECTURA CONCEPTUAL (SIN CÓDIGO) ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Diseño del Sistema ROS 2 + PyTorch</div>
            <h2>Arquitectura Conceptual: Entrenamiento Offline y Bucle Cerrado</h2>
            <p class="subtitle">Flujo sensorial y de decisión sin necesidad de Nav2 durante la inferencia en tiempo real.</p>
          </div>
        </div>

        <div class="card arch-card">
          <div class="arch-svg-wrap">
            <svg viewBox="0 0 1120 430" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Diagrama conceptual del sistema ROS 2 e Imitation Learning">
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

              <!-- FASE 1 OFFLINE CONTAINER -->
              <rect x="14" y="14" width="1092" height="175" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-dasharray="6 4" stroke-width="1.5"/>
              <text x="32" y="40" font-family="Inter, sans-serif" font-size="13" font-weight="700" fill="#0369a1">FASE 1 · RECOLECCIÓN Y ENTRENAMIENTO (OFFLINE)</text>

              <rect x="34" y="60" width="210" height="106" rx="10" fill="#ffffff" stroke="#94a3b8" stroke-width="1.5"/>
              <text x="139" y="88" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Simulación Experto</text>
              <text x="139" y="110" text-anchor="middle" font-size="12.5" fill="#475569">Gazebo Harmonic + TB4</text>
              <text x="139" y="130" text-anchor="middle" font-size="12.5" fill="#475569">Nav2 (Hybrid A* + DWA)</text>
              <text x="139" y="150" text-anchor="middle" font-size="11.5" font-weight="600" fill="#0369a1">/scan · /odom · /cmd_vel</text>

              <line x1="244" y1="113" x2="294" y2="113" stroke="#475569" stroke-width="2" marker-end="url(#arr)"/>

              <rect x="298" y="60" width="230" height="106" rx="10" fill="#e0f2fe" stroke="#0369a1" stroke-width="1.5"/>
              <text x="413" y="88" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Dataset Causal (.npz)</text>
              <text x="413" y="110" text-anchor="middle" font-size="12.5" fill="#334155">Sin fuga: prev(v,ω) en t−1</text>
              <text x="413" y="130" text-anchor="middle" font-size="12.5" fill="#334155">Espejo L/R + Dropout p=0.85</text>
              <text x="413" y="150" text-anchor="middle" font-size="11.5" fill="#0369a1">Split por episodio + ruido σ=0.015</text>

              <line x1="528" y1="113" x2="578" y2="113" stroke="#0369a1" stroke-width="2" marker-end="url(#arr-b)"/>

              <rect x="582" y="60" width="270" height="106" rx="10" fill="#ffffff" stroke="#0369a1" stroke-width="1.5"/>
              <text x="717" y="88" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Entrenamiento PyTorch</text>
              <text x="717" y="110" text-anchor="middle" font-size="12.5" fill="#334155">PolicyMLP (128-128-64 + LayerNorm)</text>
              <text x="717" y="130" text-anchor="middle" font-size="12.5" fill="#334155">Policy1DCNN (Conv1D 1→16→32 + Fusión)</text>
              <text x="717" y="150" text-anchor="middle" font-size="11.5" font-weight="600" fill="#0369a1">Pérdida v + 1.5·ω · AdamW</text>

              <line x1="852" y1="113" x2="902" y2="113" stroke="#0369a1" stroke-width="2" marker-end="url(#arr-b)"/>

              <rect x="906" y="60" width="180" height="106" rx="10" fill="#fef3c7" stroke="#b45309" stroke-width="1.5"/>
              <text x="996" y="92" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Checkpoints</text>
              <text x="996" y="116" text-anchor="middle" font-size="12.5" fill="#334155">best_policy_cnn.pth</text>
              <text x="996" y="136" text-anchor="middle" font-size="12.5" fill="#334155">best_policy_mlp.pth</text>

              <!-- Down arrow to Online -->
              <path d="M 996 166 L 996 205 L 660 205 L 660 232" fill="none" stroke="#b45309" stroke-width="2" stroke-dasharray="5 3" marker-end="url(#arr)"/>

              <!-- FASE 2 ONLINE CONTAINER -->
              <rect x="14" y="218" width="1092" height="196" rx="12" fill="#f0fdf4" stroke="#86efac" stroke-width="1.5"/>
              <text x="32" y="244" font-family="Inter, sans-serif" font-size="13" font-weight="700" fill="#047857">FASE 2 · INFERENCIA AUTÓNOMA EN TIEMPO REAL (ROS 2 JAZZY · SIN NAV2)</text>

              <rect x="34" y="264" width="205" height="120" rx="10" fill="#ffffff" stroke="#047857" stroke-width="1.5"/>
              <text x="136" y="294" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Sensores Robot (TB4)</text>
              <text x="136" y="318" text-anchor="middle" font-size="12.5" fill="#334155">/scan (LiDAR 360°)</text>
              <text x="136" y="338" text-anchor="middle" font-size="12.5" fill="#334155">/odom (Pose y v, ω)</text>
              <text x="136" y="358" text-anchor="middle" font-size="12.5" fill="#334155">/goal_pose (Objetivo)</text>

              <line x1="239" y1="324" x2="284" y2="324" stroke="#047857" stroke-width="2" marker-end="url(#arr-e)"/>

              <rect x="288" y="264" width="215" height="120" rx="10" fill="#ffffff" stroke="#047857" stroke-width="1.5"/>
              <text x="395" y="294" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Preprocesamiento</text>
              <text x="395" y="318" text-anchor="middle" font-size="12.5" fill="#334155">36 sectores LiDAR (0..1)</text>
              <text x="395" y="338" text-anchor="middle" font-size="12.5" fill="#334155">Transformación a base_link</text>
              <text x="395" y="358" text-anchor="middle" font-size="12.5" fill="#047857">Vector estado sₜ ∈ ℝ⁴⁰</text>

              <line x1="503" y1="324" x2="548" y2="324" stroke="#047857" stroke-width="2" marker-end="url(#arr-e)"/>

              <rect x="552" y="264" width="215" height="120" rx="10" fill="#d1fae5" stroke="#047857" stroke-width="1.8"/>
              <text x="659" y="294" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Política Neuronal</text>
              <text x="659" y="318" text-anchor="middle" font-size="12.5" fill="#0f172a">Policy1DCNN (Sub-ms CPU)</text>
              <text x="659" y="340" text-anchor="middle" font-size="12.5" fill="#334155">Predicción directa (v, ω)</text>
              <text x="659" y="362" text-anchor="middle" font-size="11.5" fill="#047857">Control local sin Costmap/A*</text>

              <line x1="767" y1="324" x2="812" y2="324" stroke="#047857" stroke-width="2" marker-end="url(#arr-e)"/>

              <rect x="816" y="264" width="270" height="120" rx="10" fill="#ffe4e6" stroke="#be123c" stroke-width="1.8"/>
              <text x="951" y="292" text-anchor="middle" font-size="14" font-weight="700" fill="#881337">SafetyMonitor → /cmd_vel</text>
              <text x="951" y="316" text-anchor="middle" font-size="12.5" fill="#334155">Parada meta (d ≤ 0.25 m)</text>
              <text x="951" y="336" text-anchor="middle" font-size="12.5" fill="#334155">Desaceleración (&lt; 0.30 m)</text>
              <text x="951" y="356" text-anchor="middle" font-size="12.5" font-weight="700" fill="#be123c">Freno emergencia (&lt; 0.16 m)</text>
            </svg>
          </div>
          <div class="qa-note">
            <span><strong>Nota modular:</strong> Paquetes independientes (<span class="mono">collector</span>, <span class="mono">training</span>, <span class="mono">inference</span>, <span class="mono">benchmark</span>) + lanzador <span class="mono">launch/policy_navigation.launch.py</span> listos si solicitáis revisar código.</span>
            <span>Bucle a <span class="mono">15 Hz</span> con latencia de red &lt; <span class="mono">0.2 ms</span></span>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 4: DATOS & ENTRENAMIENTO ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Fase 1 y 2 · Datos y Aprendizaje Supervisado</div>
            <h2>Dataset Experto (Nav2) y Selección de Arquitectura (MLP vs 1D-CNN)</h2>
          </div>
          <div class="tabs" id="s4-tabs">
            <button class="tab-btn active" data-fig="conv">2. Convergencia MLP vs 1D-CNN (Fig. 2)</button>
            <button class="tab-btn" data-fig="data">1. Anatomía Dataset Nav2 (Fig. 1)</button>
          </div>
        </div>

        <div class="fig-layout">
          <div class="fig-plate">
            <img id="s4-img" src="figures/fig2_training_convergence.png" alt="Figura de entrenamiento" />
          </div>
          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <h3 id="s4-h" style="font-size:17.5px;color:var(--blue);">Ventaja Espacial de Convoluciones 1D</h3>
              <ul class="bullets" id="s4-bullets"></ul>
            </div>
            <button class="btn" id="s4-zoom" style="align-self:flex-start;">Ampliar Gráfica</button>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 5: 4 TOPOLOGÍAS COMPLEJAS ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Oráculo Global (A*+DWA) vs Política Reactiva Sin Mapa</div>
            <h2>Frontera Topológica en 4 Escenarios Complejos (18×14&nbsp;m)</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s5-mode" data-mode="video">Vídeo Oráculo 60 FPS</button>
            <button class="tab-btn s5-mode" data-mode="explorer">Inspección Paso a Paso (2D + 3D)</button>
          </div>
        </div>

        <!-- View A: Clean Video + Compact 4-World Summary -->
        <div class="world-layout" id="s5-video-view">
          <div class="vid-plate">
            <video id="s5-video" controls muted loop playsinline preload="metadata" poster="figures/robot_multi_scenarios_parallel.png" src="figures/robot_multi_scenarios_parallel.mp4#t=1.0"></video>
          </div>
          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <h3 style="font-size:17px;color:var(--blue);margin-bottom:4px;">Oráculo A*+DWA vs BC Pura (Sin A*)</h3>
              <p style="font-size:13.2px;color:var(--ink-mut);margin-bottom:8px;">El vídeo muestra al experto <strong>Oráculo A*+DWA</strong> (0 colisiones). La tabla compara qué logra nuestra política neuronal reactiva sin mapa global.</p>
              <table class="world-table mono">
                <thead>
                  <tr><th>Escenario</th><th>A*+DWA</th><th>CNN Sin A*</th><th>Min Clr</th></tr>
                </thead>
                <tbody id="s5-complex-tbody">
                  <tr><td>1. Chicane Logística</td><td>52.8 m</td><td>--</td><td>0.28 m</td></tr>
                  <tr><td>2. Laberinto Espiral</td><td>85.0 m</td><td>--</td><td>0.42 m</td></tr>
                  <tr><td>3. Almacén Trampas U</td><td>32.7 m</td><td>--</td><td>0.33 m</td></tr>
                  <tr><td>4. Arrecife Asteroides</td><td>35.4 m</td><td>--</td><td>0.46 m</td></tr>
                </tbody>
              </table>
            </div>
            <div class="eq-box" style="margin-top:0;font-size:13px;">
              <strong>Diagnóstico Tema 5:</strong> A*+DWA supera trampas en U (<span class="mono">205.9 m</span>); una política reactiva <span class="mono">π(s<sub>t</sub>)</span> sin memoria es óptima localmente pero necesita planificador global en mínimos no convexos.
            </div>
          </div>
        </div>

        <!-- View B: Calm Step-by-Step 2D + Gazebo 3D Explorer -->
        <div class="s5-explorer" id="s5-explorer-view">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
            <div class="tabs" id="s5-world-tabs"></div>
            <div class="tabs">
              <button class="tab-btn active" id="s5-cam-chase">Chase Cam 3D</button>
              <button class="tab-btn" id="s5-cam-iso">Isométrica 3D</button>
            </div>
          </div>
          <div class="exp-cols">
            <div class="exp-box">
              <div class="exp-head"><span>Planta 2D y Barrido LiDAR 360°</span><span class="mono" id="s5-exp-stat" style="color:var(--blue);font-size:12px;">-- m</span></div>
              <div class="exp-canvas"><canvas id="s5-canvas"></canvas></div>
            </div>
            <div class="exp-box">
              <div class="exp-head"><span>Simulador Real Gazebo Harmonic</span></div>
              <div class="exp-gz">
                <img id="s5-gz-img" src="../data/gazebo_frames/extreme_gauntlet/chase_000.png" alt="Gazebo 3D" />
                <div class="exp-cap mono" id="s5-gz-cap">t = 0.0 s</div>
              </div>
            </div>
          </div>
          <div class="scrubber">
            <button class="btn primary" id="s5-play">▶ Reproducir</button>
            <input type="range" id="s5-slider" min="0" max="89" value="0" />
            <span class="mono" id="s5-time" style="font-size:13px;min-width:110px;text-align:right;">0.0 / 188.0 s</span>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 6: BENCHMARK Y TRAYECTORIAS ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Evaluación Cuantitativa</div>
            <h2>Benchmark Nav2 vs Política Neuronal y Reconstrucción Cinemática</h2>
          </div>
          <div class="tabs" id="s6-tabs">
            <button class="tab-btn active" data-fig="bench">Benchmark Comparativo (Fig. 3)</button>
            <button class="tab-btn" data-fig="traj">Trayectorias y Seguridad (Fig. 4)</button>
          </div>
        </div>

        <div class="fig-layout">
          <div class="fig-plate">
            <img id="s6-img" src="figures/fig3_benchmark_comparison.png" alt="Benchmark comparativo" />
          </div>
          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <h3 id="s6-h" style="font-size:17.5px;color:var(--blue);">Velocidad de Inferencia y Eficiencia</h3>
              <ul class="bullets" id="s6-bullets"></ul>
            </div>
            <div class="eq-box" id="s6-transparency" style="margin-top:10px;font-size:13px;">
              <strong>Medida empírica real en bucle cerrado:</strong> sin datos sintéticos ni A*. Cada episodio simula física cinemática 10 Hz + raycasting 360° exacto sobre <span class="mono">unseen_evaluation_world.sdf</span>.
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 7: HALLAZGO XAI CAUSAL CONFUSION ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Auditoría Profunda de IA (Explainable AI)</div>
            <h2>Descubrimiento Clave: <em>Causal Confusion</em> con Velocidad Previa</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s7-media" data-m="fig">Lámina Auditoría (Fig. 6)</button>
            <button class="tab-btn s7-media" data-m="vid">Vídeo Gradientes 60 FPS</button>
          </div>
        </div>

        <div class="xai-grid">
          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
            <div>
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;gap:8px;">
                <span style="font-size:11.5px;font-weight:700;color:var(--ink-mut);white-space:nowrap;">AUDITORÍA (|∂ω/∂x|)</span>
                <div class="tabs">
                  <button class="tab-btn active s7-probe" data-p="cnn_id">1D-CNN (ID)</button>
                  <button class="tab-btn s7-probe" data-p="mlp_id">MLP</button>
                  <button class="tab-btn s7-probe" data-p="cnn_ood">CNN (OOD)</button>
                </div>
              </div>

              <div class="stat-hero">
                <div class="num mono" id="s7-prev">--%</div>
                <div style="font-size:14px;color:var(--ink-sec);">del gradiente en giro <span class="mono">ω</span> mira a <strong id="s7-dom-lbl">(prev_v, prev_w)</strong> frente a <strong class="mono" style="color:var(--blue);" id="s7-lidar">--%</strong> al LiDAR (<strong class="mono" style="color:var(--emerald);" id="s7-goal">--%</strong> Meta).</div>
              </div>

              <div style="font-size:12px;font-weight:700;text-transform:uppercase;color:var(--ink-mut);margin-bottom:8px;">Test Contrafactual Directo</div>
              <div class="bar-row">
                <div class="top"><span>Invertir <span class="mono">prev_w → -prev_w</span></span><strong class="mono" style="color:var(--crimson);" id="s7-flip">0.814 rad/s</strong></div>
                <div class="bar-track"><div class="bar-fill" id="s7-bar-flip" style="background:var(--crimson);width:95%;"></div></div>
              </div>
              <div class="bar-row">
                <div class="top"><span>Inyectar obstáculo frontal (0.28 m)</span><strong class="mono" style="color:var(--blue);" id="s7-obs">0.005 rad/s</strong></div>
                <div class="bar-track"><div class="bar-fill" id="s7-bar-obs" style="background:var(--blue);width:3%;"></div></div>
              </div>
            </div>

            <div class="eq-box" id="s7-mitigation-box" style="background:var(--emerald-bg);border-color:#a7f3d0;color:#065f46;">
              <strong>Auditoría Causal Before → After:</strong> Corregida la fuga <span class="mono">cmd_vel(t)→obs</span> en recolección y aplicado <em>State Dropout</em> (<span class="mono">p=0.85</span>) + simetría L/R. Ratio actual <span class="mono">prev_w / Obstáculo</span> = <strong class="mono" id="s7-ratio">--</strong>.
            </div>
          </div>

          <div class="xai-plate">
            <img id="s7-fig" src="figures/fig6_xai_causal_confusion.png" alt="Figura 6 XAI Causal Confusion" style="cursor:zoom-in;" data-zoom="Auditoría XAI Autograd |∂ω/∂x| y Contrafactual Post-Mitigación" />
            <video id="s7-vid" controls muted loop playsinline preload="metadata" src="figures/robot_xai_neural_brain.mp4#t=1.0" style="display:none;"></video>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 8: CONCLUSIONES Y TRABAJO FUTURO ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Cierre · Debate y Trabajo Futuro</div>
            <h2>Conclusiones, Limitaciones Detectadas y Próximos Pasos</h2>
          </div>
          <button class="btn" id="open-qa-btn">Anexos Q&amp;A / Vídeos 60 FPS</button>
        </div>

        <div class="three-col">
          <div class="card">
            <div class="concl-num" style="color:var(--blue);">01 · Control Eficiente</div>
            <div class="concl-h">Política Reactiva Validada</div>
            <ul class="bullets">
              <li><strong>Aceleración real CPU:</strong> <span id="s8-lat">Sub-ms CPU</span> frente a <span class="mono">35.9 ms</span> de Nav2, validado en bucle cerrado OOD sin A*.</li>
              <li><strong>Seguridad en campo estocástico:</strong> <span id="s8-succ">--</span> con <span class="mono">0</span> colisiones bajo capa reflexiva <span class="mono">SafetyMonitor</span>.</li>
            </ul>
          </div>

          <div class="card">
            <div class="concl-num" style="color:var(--crimson);">02 · Rigor Científico IA</div>
            <div class="concl-h">Integridad Causal y Límites</div>
            <ul class="bullets">
              <li><strong>Auditoría de Fuga + Dropout:</strong> Detectar y corregir fuga <span class="mono">t=t</span> + atajo <span class="mono">prev_w</span> (<span id="s8-causal">--</span>) devolvió control causal al LiDAR/Meta.</li>
              <li><strong>Frontera de BC reactivo:</strong> Entornos con trampas en U o espirales largas requieren planificación global <span class="mono">A*</span> o memoria.</li>
            </ul>
          </div>

          <div class="card">
            <div class="concl-num" style="color:var(--emerald);">03 · Líneas Futuras (Tema 5)</div>
            <div class="concl-h">De BC a Políticas Híbridas</div>
            <ul class="bullets">
              <li><strong>DAgger interactivo:</strong> Re-etiquetar estados críticos fuera de distribución en bucle cerrado con el experto.</li>
              <li><strong>Submetas A* + CNN local:</strong> Combinar guía de waypoints globales con evasión neuronal sub-milisegundo.</li>
              <li><strong>Sim-to-Real:</strong> Despliegue sobre TurtleBot 4 físico validando ruido LiDAR real.</li>
            </ul>
          </div>
        </div>
      </section>
    </main>

    <footer class="deck-footer">
      <div>Navegación: <span class="mono">←</span> <span class="mono">→</span> o teclas <span class="mono">1–8</span> · <span class="mono">P</span> guía tiempos · <span class="mono">A</span> anexos Q&amp;A</div>
      <div class="presenter-bar mono" id="presenter-bar">Guía 10m</div>
      <div style="display:flex;gap:10px;">
        <button class="btn" id="btn-prev">← Anterior</button>
        <button class="btn primary" id="btn-next">Siguiente →</button>
      </div>
    </footer>
  </div>

  <!-- Q&A ANNEXES MODAL -->
  <div class="modal" id="qa-modal">
    <div class="modal-panel">
      <div class="modal-head">
        <strong>Material de Apoyo Q&amp;A (Vídeos 60 FPS, Figuras 300 DPI y Módulos ROS 2)</strong>
        <button class="btn" id="qa-close">Cerrar (Esc)</button>
      </div>
      <div class="modal-body">
        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;">Vídeos Full HD 60 FPS</div>
        <div class="qa-grid" id="qa-videos"></div>
        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;">Láminas y Figuras Científicas</div>
        <div class="qa-grid" id="qa-figs"></div>
        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;margin-bottom:6px;">Mapa Rápido de Código por si Pregunta el Tribunal</div>
        <div class="eq-box mono" style="margin-top:0;font-size:12.5px;line-height:1.7;">
          • Recolección Nav2 → src/collector/auto_recorder_node.py · lidar_processor.py · transforms.py<br/>
          • Modelos PyTorch → src/training/models.py (PolicyMLP / Policy1DCNN) · train.py · dataset.py<br/>
          • Inferencia ROS 2 → src/inference/policy_navigator_node.py · safety_monitor.py · launch/policy_navigation.launch.py<br/>
          • Mundos y Auditoría → src/benchmark/multi_complex_worlds.py · scripts/reporting/evaluate_xai_causality.py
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
      const SUMMARY = DATA.summary;
      const BENCH = DATA.benchmark || {};
      const CTRLS = BENCH.controllers || {};
      const TRN = DATA.training || {};
      const WORLDS = DATA.worlds;

      // Sync headline numbers from empirical JSON (100% live data)
      const cnnLat = SUMMARY.cnn.latency.mean_ms;
      document.getElementById("kpi-hz").textContent = `${Math.round(SUMMARY.cnn.latency.hz).toLocaleString("en-US")} Hz`;
      const stepMs = CTRLS.cnn ? CTRLS.cnn.mean_latency_ms : cnnLat;
      document.getElementById("kpi-lat-sub").textContent = `Tensor CPU ${cnnLat.toFixed(2)} ms (paso ${stepMs.toFixed(2)} ms) vs 35.9 ms`;
      if (CTRLS.cnn) {
        document.getElementById("kpi-succ").textContent = `${CTRLS.cnn.success_rate_pct.toFixed(1)}%`;
        document.getElementById("kpi-succ-sub").textContent = `Éxito OOD real (${CTRLS.cnn.success_count}/${CTRLS.cnn.episodes} sin A*) · ${CTRLS.cnn.collision_count} colisiones`;
      }
      const cfRatio = SUMMARY.cnn.counterfactual.causal_dominance_ratio;
      document.getElementById("kpi-ratio").textContent = `${cfRatio.toFixed(2)}×`;
      document.getElementById("kpi-ratio-sub").textContent = cfRatio < 1.0
        ? `Atajo prev_w eliminado (LiDAR domina ${(1 / Math.max(1e-4, cfRatio)).toFixed(1)}×)`
        : `Ratio atajo prev_w / Obstáculo en giro ω`;

      if (BENCH.complex_worlds_limits && BENCH.complex_worlds_limits.length) {
        const clrs = ["0.28 m", "0.42 m", "0.33 m", "0.46 m"];
        const dists = ["52.8 m", "85.0 m", "32.7 m", "35.4 m"];
        document.getElementById("s5-complex-tbody").innerHTML = BENCH.complex_worlds_limits.map((row, i) => {
          const ok = row.cnn_reactive === "SUCCESS";
          const tag = ok ? `<span style="color:var(--emerald);font-weight:700;">OK (${row.cnn_dist_m} m)</span>` : `<span style="color:var(--crimson);font-weight:700;">${row.cnn_reactive}</span>`;
          return `<tr><td>${row.title}</td><td>${dists[i] || "--"}</td><td>${tag}</td><td>${clrs[i] || "--"}</td></tr>`;
        }).join("");
      }

      if (CTRLS.cnn) {
        document.getElementById("s8-lat").innerHTML = `<span class="mono">${CTRLS.cnn.mean_latency_ms.toFixed(2)} ms</span> (${Math.round(35.9 / Math.max(1e-4, CTRLS.cnn.mean_latency_ms))}× vs Nav2)`;
        document.getElementById("s8-succ").innerHTML = `<strong class="mono">${CTRLS.cnn.success_rate_pct.toFixed(1)}%</strong> (${CTRLS.cnn.success_count}/${CTRLS.cnn.episodes})`;
      }
      document.getElementById("s8-causal").textContent = `prev_v/w=${SUMMARY.cnn.id_grad_w_attr.prev_total_pct.toFixed(1)}% · ratio ${cfRatio.toFixed(2)}×`;

      const PRESENTER_GUIDE = [
        "Ponente 1 · 0:00–0:45 · Portada y objetivo del proyecto",
        "Ponente 1 · 0:45–2:00 · Por qué BC y formulación 40D",
        "Ponente 2 · 2:00–3:15 · Arquitectura Offline/Online ROS 2",
        "Ponente 2 · 3:15–4:45 · Dataset Nav2 y MLP vs 1D-CNN",
        "Ponente 3 · 4:45–6:15 · 4 escenarios complejos (0 colisiones)",
        "Ponente 3 · 6:15–7:30 · Benchmark Nav2 vs CNN y trayectorias",
        "Ponente 4 · 7:30–9:00 · Hallazgo Causal Confusion (XAI)",
        "Ponente 4 · 9:00–10:00 · Conclusiones, DAgger y turno preguntas"
      ];

      const slides = Array.from(document.querySelectorAll(".slide"));
      const dots = Array.from(document.querySelectorAll(".dot-btn"));
      let cur = 0;
      let s5Playing = false;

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

        if (cur !== 4 && s5Playing) setS5Play(false);
        if (cur === 4) {
          pauseVideosExcept(document.getElementById("s5-video"));
          if (s5ViewMode === "explorer") requestAnimationFrame(() => renderS5Frame());
        } else if (cur === 6 && s7MediaMode === "vid") {
          pauseVideosExcept(document.getElementById("s7-vid"));
        } else {
          pauseVideosExcept(null);
        }
      }

      dots.forEach(d => d.addEventListener("click", () => go(parseInt(d.dataset.slide, 10))));
      document.getElementById("btn-prev").addEventListener("click", () => go(cur - 1));
      document.getElementById("btn-next").addEventListener("click", () => go(cur === slides.length - 1 ? 0 : cur + 1));

      // -------- SLIDE 4: DATASET & CONVERGENCE FIGURES --------
      const trnCnn = TRN.cnn || {};
      const trnMlp = TRN.mlp || {};
      const S4_CONTENT = {
        conv: {
          src: "figures/fig2_training_convergence.png",
          title: "Convergencia Real MLP vs 1D-CNN (Fig. 2)",
          bullets: [
            ["Correlación Espacial LiDAR", "Conv1D analiza vecindad angular entre sectores contiguos (1→16→32 canales), capturando bordes y pasillos sin perder invariancia local."],
            ["Métricas Reales Sin Fuga", `CNN: Val Loss ${trnCnn.min_val_loss ? trnCnn.min_val_loss.toFixed(5) : "--"} · MAE ω ${trnCnn.min_mae_w ? trnCnn.min_mae_w.toFixed(3) : "--"} rad/s · MAE v ${trnCnn.min_mae_v ? (trnCnn.min_mae_v*100).toFixed(2) : "--"} cm/s vs MLP (Val ${trnMlp.min_val_loss ? trnMlp.min_val_loss.toFixed(5) : "--"}).`],
            ["Regularización Causal", "State Dropout p=0.85 sobre (v_{t-1}, ω_{t-1}) + aumentación espejo L/R en split estricto por episodios completos."]
          ]
        },
        data: {
          src: "figures/fig1_dataset_analysis.png",
          title: "Anatomía Dataset Causal Limpio (Fig. 1)",
          bullets: [
            [`${TRN.episodes || "--"} Episodios DWA Local`, `${(TRN.samples || 0).toLocaleString("en-US")} pares limpios (sin A* ni fuga cmd_vel(t)→obs), usando semillas disjuntas de evaluación.`],
            ["Cobertura Balanceada", `Crucero medio v = ${TRN.mean_v_mps ? TRN.mean_v_mps.toFixed(3) : "--"} m/s, simetría exacta L/R y episodios de recuperación cerca de obstáculos.`],
            ["Robustez Anti-Covariate Shift", "Inyección de ruido gaussiano LiDAR (σ = 0.015) durante el entrenamiento para tolerar desviaciones en bucle cerrado."]
          ]
        }
      };
      let s4Key = "conv";
      function setS4(k) {
        s4Key = k;
        const c = S4_CONTENT[k];
        document.querySelectorAll("#s4-tabs .tab-btn").forEach(b => b.classList.toggle("active", b.dataset.fig === k));
        document.getElementById("s4-img").src = c.src;
        document.getElementById("s4-h").textContent = c.title;
        document.getElementById("s4-bullets").innerHTML = c.bullets.map(([t, d]) => `<li><strong>${t}</strong>${d}</li>`).join("");
      }
      document.querySelectorAll("#s4-tabs .tab-btn").forEach(b => b.addEventListener("click", () => setS4(b.dataset.fig)));
      setS4("conv");

      // -------- SLIDE 5: 4 COMPLEX WORLDS & OPTIONAL EXPLORER --------
      let s5ViewMode = "video", s5World = 0, s5Frame = 0, s5Cam = "chase", s5Timer = null;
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

      const s5WTabs = document.getElementById("s5-world-tabs");
      WORLDS.forEach((w, idx) => {
        const b = document.createElement("button");
        b.className = "tab-btn" + (idx === 0 ? " active" : "");
        b.textContent = w.title.replace(/^\d+\.\s*/, "");
        b.addEventListener("click", () => {
          s5World = idx; s5Frame = 0;
          document.querySelectorAll("#s5-world-tabs .tab-btn").forEach((el, i) => el.classList.toggle("active", i === idx));
          document.getElementById("s5-slider").max = w.frames.length - 1;
          renderS5Frame();
        });
        s5WTabs.appendChild(b);
      });

      function renderS5Frame() {
        const w = WORLDS[s5World], f = w.frames[s5Frame];
        const canvas = document.getElementById("s5-canvas");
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

          const oi = obsCache[s5World];
          ctx.imageSmoothingEnabled = false;
          ctx.drawImage(oi, wx(-9.0), wy(-7.0 + oi.height * 0.09), oi.width * 0.09 * scale, oi.height * 0.09 * scale);

          ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.4; ctx.beginPath();
          for (let k = 0; k <= s5Frame; k++) {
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
        document.getElementById("s5-gz-img").src = s5Cam === "chase" ? f.chase : f.iso;
        document.getElementById("s5-gz-cap").textContent = `t = ${f.t.toFixed(1)} s · Holgura = ${f.clr.toFixed(2)} m · ${f.dist.toFixed(1)} m`;
        document.getElementById("s5-exp-stat").textContent = `${w.meta.path_length_m.toFixed(1)} m totales`;
        document.getElementById("s5-time").textContent = `${f.t.toFixed(1)} / ${w.meta.duration_s.toFixed(1)} s`;
        document.getElementById("s5-slider").value = s5Frame;
      }

      document.querySelectorAll(".s5-mode").forEach(b => b.addEventListener("click", () => {
        s5ViewMode = b.dataset.mode;
        document.querySelectorAll(".s5-mode").forEach(el => el.classList.toggle("active", el === b));
        const vid = document.getElementById("s5-video");
        if (s5ViewMode === "video") {
          document.getElementById("s5-video-view").style.display = "grid";
          document.getElementById("s5-explorer-view").classList.remove("visible");
          setS5Play(false);
        } else {
          vid.pause();
          document.getElementById("s5-video-view").style.display = "none";
          document.getElementById("s5-explorer-view").classList.add("visible");
          requestAnimationFrame(() => renderS5Frame());
        }
      }));
      document.getElementById("s5-slider").addEventListener("input", e => { s5Frame = parseInt(e.target.value, 10); renderS5Frame(); });
      function setS5Play(on) {
        s5Playing = on;
        document.getElementById("s5-play").textContent = on ? "⏸ Pausar" : "▶ Reproducir";
        if (s5Timer) { clearInterval(s5Timer); s5Timer = null; }
        if (on) s5Timer = setInterval(() => { s5Frame = (s5Frame + 1) % WORLDS[s5World].frames.length; renderS5Frame(); }, 180);
      }
      document.getElementById("s5-play").addEventListener("click", () => setS5Play(!s5Playing));
      document.getElementById("s5-cam-chase").addEventListener("click", () => { s5Cam = "chase"; document.getElementById("s5-cam-chase").classList.add("active"); document.getElementById("s5-cam-iso").classList.remove("active"); renderS5Frame(); });
      document.getElementById("s5-cam-iso").addEventListener("click", () => { s5Cam = "iso"; document.getElementById("s5-cam-iso").classList.add("active"); document.getElementById("s5-cam-chase").classList.remove("active"); renderS5Frame(); });
      window.addEventListener("resize", () => { if (cur === 4 && s5ViewMode === "explorer") renderS5Frame(); });

      // -------- SLIDE 6: BENCHMARK & TRAJECTORIES --------
      const cCnn = CTRLS.cnn || {};
      const cMlp = CTRLS.mlp || {};
      const cDwa = CTRLS.dwa_local || {};
      if (cCnn.mean_latency_ms !== undefined) {
        document.getElementById("s6-transparency").innerHTML =
          `<strong>Medida empírica real en bucle cerrado (${BENCH.episodes || 20} episodios OOD, sin A*):</strong> ` +
          `DWA Local CPU = <span class="mono">${cDwa.mean_latency_ms.toFixed(2)} ms</span> | ` +
          `CNN 1D = <span class="mono">${cCnn.mean_latency_ms.toFixed(3)} ms</span> (<span class="mono">${Math.round(cCnn.control_hz)} Hz</span>) | ` +
          `MLP = <span class="mono">${cMlp.mean_latency_ms.toFixed(3)} ms</span> (Nav2 ref. <span class="mono">35.90 ms</span>).`;
      }
      const S6_CONTENT = {
        bench: {
          src: "figures/fig3_benchmark_comparison.png",
          title: "Comparativa Empírica Real en Mundo OOD (Fig. 3)",
          bullets: [
            ["Tasa de Éxito sin A*", `Policy1DCNN + Safety alcanza ${cCnn.success_rate_pct !== undefined ? cCnn.success_rate_pct.toFixed(1) : "--"}% (${cCnn.collision_count || 0} colisiones) frente a ${cMlp.success_rate_pct !== undefined ? cMlp.success_rate_pct.toFixed(1) : "--"}% de MLP y ${cDwa.success_rate_pct !== undefined ? cDwa.success_rate_pct.toFixed(1) : "--"}% de DWA Local.`],
            ["Eficiencia de Trayectoria", `Eficiencia geométrica media ${cCnn.mean_path_efficiency !== undefined ? cCnn.mean_path_efficiency.toFixed(3) : "--"} en CNN vs ${cDwa.mean_path_efficiency !== undefined ? cDwa.mean_path_efficiency.toFixed(3) : "--"} en DWA Local sobre rutas exitosas.`],
            ["Aceleración Real Medida", `Red neuronal opera en ${cCnn.mean_latency_ms !== undefined ? cCnn.mean_latency_ms.toFixed(3) : "--"} ms/paso (${cCnn.mean_latency_ms ? Math.round(35.9 / cCnn.mean_latency_ms) : "--"}× vs Nav2 costmaps + DWB).`]
          ]
        },
        traj: {
          src: "figures/fig4_trajectories_reconstruction.png",
          title: "Estabilidad Cinemática y Seguridad (Fig. 4)",
          bullets: [
            ["Odometría Continua sin Oscilaciones", "Trayectorias suaves convergentes hacia metas en todos los cuadrantes con simetría izquierda-derecha."],
            ["Perfil de Frenado Progresivo", "Desaceleración controlada al acercarse al objetivo respetando v ≤ 0.31 m/s."],
            ["Envolvente de Holgura Segura", "Distancia mínima media al obstáculo siempre por encima del umbral de freno de emergencia (0.16 m)."]
          ]
        }
      };
      let s6Key = "bench";
      function setS6(k) {
        s6Key = k;
        const c = S6_CONTENT[k];
        document.querySelectorAll("#s6-tabs .tab-btn").forEach(b => b.classList.toggle("active", b.dataset.fig === k));
        document.getElementById("s6-img").src = c.src;
        document.getElementById("s6-h").textContent = c.title;
        document.getElementById("s6-bullets").innerHTML = c.bullets.map(([t, d]) => `<li><strong>${t}</strong>${d}</li>`).join("");
      }
      document.querySelectorAll("#s6-tabs .tab-btn").forEach(b => b.addEventListener("click", () => setS6(b.dataset.fig)));
      setS6("bench");

      // -------- SLIDE 7: XAI CAUSAL CONFUSION --------
      let s7MediaMode = "fig";
      const PROBES = {
        cnn_id: { attr: SUMMARY.cnn.id_grad_w_attr, cf: SUMMARY.cnn.counterfactual },
        mlp_id: { attr: SUMMARY.mlp.id_grad_w_attr, cf: SUMMARY.mlp.counterfactual },
        cnn_ood: { attr: SUMMARY.cnn.ood_grad_w_attr, cf: SUMMARY.cnn.counterfactual },
      };
      function setS7Probe(k) {
        const p = PROBES[k];
        document.querySelectorAll(".s7-probe").forEach(b => b.classList.toggle("active", b.dataset.p === k));
        const prevPct = p.attr.prev_total_pct;
        const prevEl = document.getElementById("s7-prev");
        const domLbl = document.getElementById("s7-dom-lbl");
        prevEl.textContent = `${prevPct.toFixed(1)}%`;
        prevEl.style.color = prevPct > 45.0 ? "var(--crimson)" : "var(--emerald)";
        domLbl.textContent = prevPct > 45.0 ? "(prev_v, prev_w) [Atajo]" : "(prev_v, prev_w) [Controlado]";
        domLbl.style.color = prevPct > 45.0 ? "var(--crimson)" : "var(--emerald)";
        document.getElementById("s7-lidar").textContent = `${p.attr.lidar_pct.toFixed(1)}%`;
        document.getElementById("s7-goal").textContent = `${p.attr.goal_pct.toFixed(1)}%`;
        const dwF = p.cf.dw_on_prev_w_flip_rad_s, dwO = p.cf.dw_on_front_obstacle_rad_s;
        const maxDw = Math.max(0.5, dwF, dwO);
        document.getElementById("s7-flip").textContent = `${dwF.toFixed(3)} rad/s`;
        document.getElementById("s7-obs").textContent = `${dwO.toFixed(3)} rad/s`;
        document.getElementById("s7-bar-flip").style.width = `${Math.max(2, (dwF / maxDw) * 100)}%`;
        document.getElementById("s7-bar-obs").style.width = `${Math.max(2, (dwO / maxDw) * 100)}%`;
        document.getElementById("s7-ratio").textContent = `${p.cf.causal_dominance_ratio.toFixed(2)}×`;
      }
      document.querySelectorAll(".s7-probe").forEach(b => b.addEventListener("click", () => setS7Probe(b.dataset.p)));
      setS7Probe("cnn_id");

      document.querySelectorAll(".s7-media").forEach(b => b.addEventListener("click", () => {
        s7MediaMode = b.dataset.m;
        document.querySelectorAll(".s7-media").forEach(el => el.classList.toggle("active", el === b));
        const im = document.getElementById("s7-fig"), vid = document.getElementById("s7-vid");
        if (s7MediaMode === "fig") {
          vid.pause(); vid.style.display = "none"; im.style.display = "block";
        } else {
          im.style.display = "none"; vid.style.display = "block";
        }
      }));

      // -------- LIGHTBOX & Q&A MODAL --------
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
      document.getElementById("s6-img").addEventListener("click", () => openLB("img", S6_CONTENT[s6Key].src, S6_CONTENT[s6Key].title));
      document.querySelectorAll("img[data-zoom]").forEach(im => im.addEventListener("click", () => openLB("img", im.getAttribute("src"), im.dataset.zoom)));

      const QA_VIDS = [
        ["figures/robot_extreme_gauntlet.mp4", "Vídeo · Chicane Extrema (60 FPS)"],
        ["figures/robot_multi_scenarios_parallel.mp4", "Vídeo · 4 Mundos en Paralelo (60 FPS)"],
        ["figures/robot_xai_neural_brain.mp4", "Vídeo · Auditoría XAI En Vivo (60 FPS)"],
        ["figures/robot_navigation_warehouse.mp4", "Vídeo · Almacén Baseline Ep. 11 (60 FPS)"]
      ];
      const QA_FIGS = [
        ["figures/fig1_dataset_analysis.png", "Fig. 1 · Dataset Experto"],
        ["figures/fig2_training_convergence.png", "Fig. 2 · Entrenamiento MLP vs CNN"],
        ["figures/fig3_benchmark_comparison.png", "Fig. 3 · Benchmark Nav2 vs Política"],
        ["figures/fig4_trajectories_reconstruction.png", "Fig. 4 · Trayectorias y Holgura"],
        ["figures/fig5_system_architecture.png", "Fig. 5 · Bloques Red Neuronal"],
        ["figures/fig6_xai_causal_confusion.png", "Fig. 6 · Radiografía Causal Confusion"],
        ["figures/robot_extreme_gauntlet_timelapse.png", "Lámina · Chicane Extrema 52.75 m"],
        ["figures/robot_multi_scenarios_parallel.png", "Lámina · Panel 4 Topologías"],
        ["figures/robot_execution_timelapse.png", "Lámina · Almacén Ep. 11"]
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

      // Keyboard navigation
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
    print(f"OK {OUT_HTML} generado ({OUT_HTML.stat().st_size / 1024:.1f} KB · Presentación Académica 8 diapositivas)")


if __name__ == "__main__":
    main()
