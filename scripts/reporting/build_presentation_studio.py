#!/usr/bin/env python3
"""
Generador de la Presentación Universitaria de Defensa Oral (docs/presentation_studio.html).
6 diapositivas equilibradas (< 10 minutos para 3 ponentes) con rigor técnico de Ingeniería en IA,
lenguaje claro y diseño compacto sin huecos vacíos.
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
  <title>Práctica 2 · Navegación Autónoma por Imitación (RI - 33683)</title>
  <style>
    :root {
      --bg: #f1f5f9;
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
      line-height: 1.48;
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
    .progress-fill { background: var(--blue); height: 100%; transition: width 200ms ease; width: 16.6%; }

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
    .nav-dots { display: flex; gap: 4px; align-items: center; overflow-x: auto; }
    .dot-btn {
      appearance: none; border: 1px solid transparent; background: transparent;
      color: var(--ink-mut); font-family: var(--font-sans); font-size: 12.2px; font-weight: 500;
      padding: 4px 10px; border-radius: 6px; cursor: pointer; white-space: nowrap;
    }
    .dot-btn:hover { background: var(--bg); color: var(--ink); }
    .dot-btn.active { background: var(--blue-bg); color: var(--blue); font-weight: 600; border-color: #bae6fd; }
    .slide-num { font-weight: 600; color: var(--ink-sec); white-space: nowrap; }

    /* Stage */
    .stage {
      display: flex;
      align-items: center;
      justify-content: center;
      padding: clamp(14px, 2.2vh, 26px) clamp(24px, 3.5vw, 52px);
      min-height: 0;
      min-width: 0;
      overflow: hidden;
    }
    .slide {
      display: none;
      width: 100%;
      max-width: 1340px;
      max-height: 100%;
      flex-direction: column;
      justify-content: center;
      gap: 16px;
      min-height: 0;
    }
    .slide.active { display: flex; }

    .slide-head {
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      border-bottom: 1px solid var(--line);
      padding-bottom: 10px;
      gap: 16px;
      flex-shrink: 0;
    }
    .kicker {
      font-size: 11.8px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.08em; color: var(--blue); margin-bottom: 2px;
    }
    h2 { font-size: clamp(22px, 2.3vw, 29px); font-weight: 700; letter-spacing: -0.02em; color: var(--ink); line-height: 1.15; }
    h3 { font-size: 17px; font-weight: 700; color: var(--ink); margin-bottom: 2px; }

    /* Buttons & Tabs */
    .tabs { display: inline-flex; background: var(--bg); border: 1px solid var(--line); border-radius: 8px; padding: 3px; gap: 3px; flex-shrink: 0; }
    .tab-btn {
      appearance: none; border: none; background: transparent; color: var(--ink-sec);
      font-family: var(--font-sans); font-size: 13px; font-weight: 600; padding: 6px 13px;
      border-radius: 6px; cursor: pointer;
    }
    .tab-btn.active { background: var(--paper); color: var(--blue); box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
    .btn {
      appearance: none; border: 1px solid var(--line); background: var(--paper); color: var(--ink-sec);
      font-family: var(--font-sans); font-size: 13.5px; font-weight: 600; padding: 7px 14px;
      border-radius: 8px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px;
    }
    .btn:hover:not(:disabled) { border-color: var(--blue); color: var(--blue); }
    .btn.primary { background: var(--blue); border-color: var(--blue); color: #fff; }
    .btn.primary:hover:not(:disabled) { background: #075985; }
    .btn:disabled { opacity: 0.35; cursor: default; }

    /* Cards & Grids */
    .card {
      background: var(--paper); border: 1px solid var(--line-soft); border-radius: var(--radius);
      padding: 18px 20px; box-shadow: var(--shadow); min-height: 0;
      display: flex; flex-direction: column; gap: 12px;
    }

    /* Slide 1: Cover */
    .cover-grid {
      display: grid; grid-template-columns: 1.05fr 1fr; gap: clamp(20px, 3vw, 40px);
      align-items: center; min-height: 0;
    }
    .cover-title {
      font-size: clamp(32px, 3.6vw, 46px); font-weight: 800; line-height: 1.08;
      letter-spacing: -0.03em; color: var(--ink); margin-bottom: 14px;
    }
    .cover-desc { font-size: clamp(15px, 1.35vw, 17.5px); color: var(--ink-sec); margin-bottom: 20px; max-width: 560px; }
    .cover-kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 18px; }
    .kpi-box { background: var(--paper); border: 1px solid var(--line-soft); border-radius: 10px; padding: 13px 15px; box-shadow: var(--shadow); }
    .kpi-box .big { font-size: 20px; font-weight: 800; color: var(--ink); line-height: 1.15; }
    .kpi-box .small { font-size: 12.2px; color: var(--ink-mut); margin-top: 4px; }
    .cover-img-box {
      background: var(--paper); border: 1px solid var(--line-soft);
      border-radius: 14px; padding: 10px; box-shadow: var(--shadow); display: flex; align-items: center; justify-content: center;
      max-height: 500px;
    }
    .cover-img-box img { width: 100%; height: 100%; max-height: 476px; object-fit: contain; border-radius: 8px; cursor: zoom-in; }

    /* Content Grids: Compact & Rhythmically Balanced (no tall stretched voids) */
    .two-col { display: grid; grid-template-columns: 1.02fr 1.08fr; gap: 18px; align-items: stretch; min-height: 0; }
    .media-layout {
      display: grid; grid-template-columns: 1.48fr 0.92fr; gap: 18px; align-items: stretch;
      height: clamp(390px, 64vh, 560px); min-height: 0;
    }
    .three-col { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; align-items: stretch; }

    .bullets { list-style: none; display: flex; flex-direction: column; gap: 10px; }
    .bullets li { padding-left: 13px; border-left: 3px solid var(--line); font-size: 14.1px; color: var(--ink-sec); line-height: 1.44; }
    .bullets li strong { color: var(--ink); font-weight: 700; }
    .bullets li > strong:first-child { display: block; margin-bottom: 2px; font-size: 14.6px; }

    .step-box { background: var(--bg); border: 1px solid var(--line-soft); border-radius: 10px; padding: 11px 14px; font-size: 13.8px; color: var(--ink-sec); }
    .step-box .label { font-size: 11.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: var(--blue); margin-bottom: 3px; }
    .pill-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
    .pill { font-size: 12px; font-weight: 600; padding: 3px 9px; border-radius: 999px; background: var(--bg); border: 1px solid var(--line-soft); color: var(--ink-sec); }

    .arch-svg-wrap { display: flex; align-items: center; justify-content: center; flex: 1; min-height: 0; }
    .arch-svg-wrap svg { width: 100%; height: auto; max-height: 300px; }

    .vid-plate {
      background: #0d1117; border: 1px solid var(--line); border-radius: var(--radius);
      overflow: hidden; display: flex; align-items: center; justify-content: center; min-height: 0; height: 100%;
    }
    .vid-plate video, .vid-plate img { width: 100%; height: 100%; object-fit: contain; }

    .note-banner {
      margin-top: auto; border-radius: 9px; padding: 10px 13px; font-size: 13.2px;
      border: 1px solid #a7f3d0; background: var(--emerald-bg); color: #065f46;
    }

    /* Compact generation cards on Slide 5 */
    .gen-row {
      display: flex; align-items: flex-start; gap: 10px; padding: 9px 11px;
      border-radius: 9px; border: 1px solid var(--line-soft); background: var(--bg); font-size: 13.5px; color: var(--ink-sec);
    }
    .gen-badge {
      font-size: 11.5px; font-weight: 700; padding: 2px 8px; border-radius: 6px; white-space: nowrap; flex-shrink: 0; margin-top: 2px;
    }

    /* Slide 6: Conclusions */
    .concl-num { font-size: 11.8px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; }
    .concl-h { font-size: 18px; font-weight: 700; color: var(--ink); margin-bottom: 2px; }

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
        <button class="dot-btn" data-slide="1">2. Formulación IA</button>
        <button class="dot-btn" data-slide="2">3. Causalidad</button>
        <button class="dot-btn" data-slide="3">4. Demo Bucle Cerrado</button>
        <button class="dot-btn" data-slide="4">5. Evolución Gen 1–5</button>
        <button class="dot-btn" data-slide="5">6. Conclusiones</button>
      </nav>
      <div class="mono slide-num" id="slide-counter">1 / 6</div>
    </header>

    <main class="stage">
      <!-- ==================== SLIDE 1: PORTADA ==================== -->
      <section class="slide active">
        <div class="cover-grid">
          <div>
            <h1 class="cover-title">Navegación Autónoma por Imitación</h1>
            <p class="cover-desc">
              Aprendizaje supervisado sobre trayectorias expertas para predecir control continuo <span class="mono">(v, ω)</span> desde sensores locales en tiempo real, sustituyendo la planificación clásica en ROS 2.
            </p>
            <div class="cover-kpis">
              <div class="kpi-box">
                <div class="big mono" style="color:var(--blue);">ℝ<sup>40</sup> → ℝ<sup>2</sup></div>
                <div class="small">36 sectores LiDAR + meta relativa + cinemática previa</div>
              </div>
              <div class="kpi-box">
                <div class="big mono" id="kpi-succ" style="color:var(--emerald);">100% · 0 col.</div>
                <div class="small">Éxito OOD en mundo inédito (sin mapa previo)</div>
              </div>
              <div class="kpi-box">
                <div class="big mono" style="color:var(--ink);">0.73 ms</div>
                <div class="small">Inferencia CPU directa frente a 35.9 ms en Nav2</div>
              </div>
            </div>
            <div style="font-size:14px;color:var(--ink-mut);line-height:1.6;">
              <div><strong>Equipo:</strong> Santiago Álvarez Geanta · Guillermo García Blázquez · Tarón Sargsyan</div>
              <div>Grado en Ingeniería en Inteligencia Artificial (4º Curso) · EPS Universidad de Alicante</div>
            </div>
          </div>

          <div class="cover-img-box">
            <img src="figures/robot_extreme_gauntlet_timelapse.png" alt="Simulación ROS 2 y Gazebo Harmonic" data-zoom="Simulación ROS 2 Jazzy + Gazebo Harmonic" />
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 2: FORMULACIÓN IA Y PIPELINE ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Formulación Behavioral Cloning &amp; Arquitectura Neuronal</div>
            <h2>Qué Recibe el Modelo, Cómo Aprende y Cómo Decide en Tiempo Real</h2>
          </div>
        </div>

        <div class="two-col">
          <div class="card">
            <h3>Diseño del Modelo de Inteligencia Artificial</h3>
            <div class="step-box">
              <div class="label">1. Vector de Entrada s<sub>t</sub> ∈ ℝ<sup>40</sup> (Marco Egocéntrico base_link)</div>
              <div>
                • <span class="mono">s[0..35]</span>: <strong>LiDAR 360°</strong> reducido a 36 sectores (mínimo cada 10°, normalizado en <span class="mono">[0, 1]</span> para <span class="mono">0.05–3.50 m</span>).<br/>
                • <span class="mono">s[36..37]</span>: <strong>Meta relativa</strong> <span class="mono">(d<sub>goal</sub>, Δθ<sub>goal</sub>)</span> normalizada frente a la orientación actual.<br/>
                • <span class="mono">s[38..39]</span>: <strong>Inercia previa</strong> <span class="mono">(v<sub>t-1</sub>, ω<sub>t-1</sub>)</span> del paso anterior (sin fuga de acción <span class="mono">a<sub>t</sub></span>).
              </div>
            </div>

            <div class="step-box" style="background:var(--blue-bg);border-color:#bae6fd;">
              <div class="label">2. Arquitectura Principal: Policy1DCNN (81,154 Parámetros)</div>
              <div>
                <strong>Conv1d Circular</strong> (<span class="mono">padding_mode="circular"</span> preserva continuidad <span class="mono">-180°/+180°</span>) + <span class="mono">AdaptiveAvgPool1d(9)</span> → fusión <span class="mono">(292 → 192 → 96)</span> → salida acotada <span class="mono">Sigmoid(v)∈[0, 0.31]</span>, <span class="mono">Tanh(ω)∈[-1, 1]</span>.
              </div>
            </div>

            <div class="step-box" style="background:var(--emerald-bg);border-color:#a7f3d0;">
              <div class="label">3. Entrenamiento Supervisado y Seguridad En Vivo</div>
              <div>
                Función de pérdida ponderada <span class="mono">L = MSE(v) + 1.5·MSE(ω)</span> + simetría espejo L/R + <strong>DAgger</strong> filtrado + freno direccional <span class="mono">SafetyMonitor (±72°)</span> sobre <span class="mono">/cmd_vel</span>.
              </div>
            </div>
          </div>

          <div class="card">
            <h3>Flujo Completo (Recolección Offline → Inferencia ROS 2)</h3>
            <div class="arch-svg-wrap">
              <svg viewBox="0 0 640 295" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Flujo entrenamiento y control ROS 2">
                <defs>
                  <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
                  </marker>
                </defs>
                <!-- Offline -->
                <rect x="10" y="10" width="620" height="118" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-dasharray="5 4" stroke-width="1.5"/>
                <text x="24" y="33" font-size="11.5" font-weight="700" fill="#0369a1">1 · ENTRENAMIENTO OFFLINE (34,855 + 77,923 MUESTRAS DAGGER)</text>
                <rect x="24" y="47" width="174" height="66" rx="8" fill="#fff" stroke="#94a3b8" stroke-width="1.5"/>
                <text x="111" y="76" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">Experto DWA / A*</text>
                <text x="111" y="96" text-anchor="middle" font-size="11.8" fill="#475569">Trayectorias limpias (t-1)</text>

                <line x1="198" y1="80" x2="232" y2="80" stroke="#475569" stroke-width="2" marker-end="url(#arr)"/>

                <rect x="236" y="47" width="174" height="66" rx="8" fill="#e0f2fe" stroke="#0369a1" stroke-width="1.5"/>
                <text x="323" y="76" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">Split por Episodios</text>
                <text x="323" y="96" text-anchor="middle" font-size="11.8" fill="#334155">Espejo L/R + Dropout 0.85</text>

                <line x1="410" y1="80" x2="444" y2="80" stroke="#475569" stroke-width="2" marker-end="url(#arr)"/>

                <rect x="448" y="47" width="166" height="66" rx="8" fill="#fef3c7" stroke="#b45309" stroke-width="1.5"/>
                <text x="531" y="76" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">Checkpoints .pth</text>
                <text x="531" y="96" text-anchor="middle" font-size="11.8" fill="#334155">MLP · CNN · GRU · Spatial</text>

                <path d="M 531 113 L 531 142 L 323 142 L 323 162" fill="none" stroke="#b45309" stroke-width="2" stroke-dasharray="4 3" marker-end="url(#arr)"/>

                <!-- Online -->
                <rect x="10" y="156" width="620" height="128" rx="10" fill="#f0fdf4" stroke="#86efac" stroke-width="1.5"/>
                <text x="24" y="180" font-size="11.5" font-weight="700" fill="#047857">2 · INFERENCIA EN BUCLE CERRADO (SIN NAV2 · 10–15 HZ)</text>
                <rect x="24" y="196" width="174" height="72" rx="8" fill="#fff" stroke="#047857" stroke-width="1.5"/>
                <text x="111" y="226" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">/scan + /odom + meta</text>
                <text x="111" y="247" text-anchor="middle" font-size="11.8" fill="#334155">Construye vector s_t ∈ ℝ⁴⁰</text>

                <line x1="198" y1="232" x2="232" y2="232" stroke="#047857" stroke-width="2" marker-end="url(#arr)"/>

                <rect x="236" y="196" width="174" height="72" rx="8" fill="#d1fae5" stroke="#047857" stroke-width="1.8"/>
                <text x="323" y="226" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">Policy1DCNN / Gen 5</text>
                <text x="323" y="247" text-anchor="middle" font-size="11.8" fill="#047857">Predice (v, ω) en &lt; 1 ms</text>

                <line x1="410" y1="232" x2="444" y2="232" stroke="#047857" stroke-width="2" marker-end="url(#arr)"/>

                <rect x="448" y="196" width="166" height="72" rx="8" fill="#ffe4e6" stroke="#be123c" stroke-width="1.8"/>
                <text x="531" y="226" text-anchor="middle" font-size="13.5" font-weight="700" fill="#881337">SafetyMonitor</text>
                <text x="531" y="247" text-anchor="middle" font-size="11.8" fill="#334155">Cono ±72° y tope v_cap</text>
              </svg>
            </div>
            <div class="pill-row">
              <span class="pill">AdamW + ReduceLROnPlateau</span>
              <span class="pill">Split por episodios (0 leakage)</span>
              <span class="pill">Ruido LiDAR σ=0.015</span>
              <span class="pill">Modo --cognitive-map</span>
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 3: FALLO SILENCIOSO Y SOLUCIÓN ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Diagnóstico XAI &amp; Causalidad · Iteraciones de Entrenamiento</div>
            <h2>El Atajo Oculto (<em>Causal Confusion</em>) y Cómo lo Corregimos</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s3-media" data-m="vid">Vídeo Diagnóstico (60 FPS)</button>
            <button class="tab-btn s3-media" data-m="fig">Auditoría Autograd (Fig. 6)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="vid-plate">
            <video id="s3-vid" controls muted loop playsinline preload="metadata" src="figures/robot_xai_neural_brain.mp4#t=1.0"></video>
            <img id="s3-fig" src="figures/fig6_xai_causal_confusion.png" alt="Auditoría de gradientes XAI" style="display:none;cursor:zoom-in;" data-zoom="Atribución exacta |∂ω/∂x| y prueba contrafactual" />
          </div>

          <div class="card">
            <h3>Por Qué Bajar el Loss Offline No Bastaba</h3>
            <ul class="bullets">
              <li>
                <strong>1. Covariate Shift y fallo en bucle cerrado</strong>
                Con pérdida de validación muy baja en dataset estático, en simulación física el robot ignoraba obstáculos nuevos al cometer pequeñas desviaciones.
              </li>
              <li>
                <strong>2. Qué reveló el análisis de gradientes</strong>
                Al incluir <span class="mono">(v<sub>t-1</sub>, ω<sub>t-1</sub>)</span> en <span class="mono">s<sub>t</sub></span>, la red aprendió a copiar su propia inercia previa (correlación temporal fácil) ignorando los sectores LiDAR.
              </li>
              <li>
                <strong>3. Corrección aplicada en datos y modelo</strong>
                Separamos <span class="mono">a<sub>t-1</sub></span> sin fuga, aplicamos <strong>State Dropout causal (<span class="mono">p=0.85</span>)</strong> sobre <span class="mono">s[38:40]</span> y recolectamos recuperaciones on-policy con <strong>DAgger</strong> → hoy el <strong id="s7-sensor-pct">93%</strong> de <span class="mono">|∂ω/∂x|</span> depende de <strong>LiDAR + meta</strong>.
              </li>
            </ul>
            <div class="note-banner">
              <strong>Clave en Imitation Learning:</strong> validar siempre la política desplegada en bucle cerrado, no solo el MSE offline.
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 4: DEMO CONDUCCIÓN SIN MAPA ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Evaluación Empírica en Entornos No Vistos</div>
            <h2>Conducción Sin Nav2 y Ruptura de Trampas Cóncavas en U</h2>
          </div>
          <div class="tabs" id="s4-tabs">
            <button class="tab-btn active" data-mode="video">Vídeo Demo Real (60 FPS)</button>
            <button class="tab-btn" data-mode="chart">Benchmark OOD (Fig. 3)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="vid-plate">
            <video id="s4-video" controls muted loop playsinline preload="metadata" src="figures/robot_il_closed_loop_demo.mp4#t=0.5"></video>
            <img id="s4-fig" src="figures/fig3_benchmark_comparison.png" alt="Comparativa en entorno nuevo" style="display:none;background:#fff;padding:12px;cursor:zoom-in;" data-zoom="Comparativa en escenario OOD sin mapa previo" />
          </div>

          <div class="card">
            <h3>Interpretación del Vídeo (Sin Mapa Previo)</h3>
            <ul class="bullets">
              <li>
                <strong>Panel Izquierdo · Escenario inédito (8×8 m)</strong>
                <span id="s4-succ-txt"><strong>Policy1DCNN</strong> completa el <strong>100% (20/20)</strong> de rutas aleatorias con <strong>0 colisiones</strong> a <strong>0.73 ms</strong>/ciclo.</span>
              </li>
              <li>
                <strong>Panel Derecho · Techo de políticas puramente reactivas</strong>
                En una trampa en <strong>U</strong> (<span class="mono">18×14 m</span>), una observación instantánea apunta <span class="mono">Δθ≈0</span> hacia la pared frontal y la red reactiva (naranja) queda oscilando o frenada dentro.
              </li>
              <li>
                <strong>Panel Derecho · Gen 5 (Cian) sin trampa</strong>
                Parte de <strong>0 celdas conocidas en <span class="mono">t=0</span></strong>, mapea solo impactos reales de <span class="mono">/scan (&lt;3.42 m)</span> y fija un subobjetivo optimista a <span class="mono">1.15 m</span> para que <strong>Policy1DCNN</strong> escape hasta la meta.
              </li>
            </ul>
            <div class="note-banner">
              <strong>Sin oráculo:</strong> Gen 5 nunca lee el plano SDF ni trayectorias A*; solo usa su propio LiDAR y odometría desde cero.
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 5: EVOLUCIÓN Y LABERINTOS ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Estudio Evolutivo Comparado · 100 Episodios OOD y Mundos 18×14 m</div>
            <h2>Evolución de las 5 Generaciones: De MLP a CognitiveCNN</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s5-mode" data-mode="video">4 Mundos Gazebo (60 FPS)</button>
            <button class="tab-btn s5-mode" data-mode="fig7">100 Eps y Ruido LiDAR (Fig. 7)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="vid-plate">
            <video id="s5-video" controls muted loop playsinline preload="metadata" poster="figures/robot_multi_scenarios_parallel.png" src="figures/robot_multi_scenarios_parallel.mp4#t=1.0"></video>
            <img id="s5-fig" src="figures/fig7_deep_analysis_robustness.png" alt="100 episodios OOD y curvas de ruido" style="display:none;background:#fff;padding:10px;cursor:zoom-in;" data-zoom="100 episodios OOD (IC 95%), ruido σ=0..6cm y descubrimiento 0→T" />
          </div>

          <div class="card">
            <h3>Comparativa de Generaciones (0 Colisiones en Todas)</h3>
            <div class="gen-row">
              <span class="gen-badge" style="background:var(--amber-bg);color:var(--amber);">Gen 1 · MLP</span>
              <div><strong>97%</strong> (100 eps) · <span class="mono">0.36 ms</span>. Rápido en abierto, sin invarianza angular en muros.</div>
            </div>
            <div class="gen-row">
              <span class="gen-badge" style="background:var(--emerald-bg);color:var(--emerald);">Gen 2 · CNN 1D</span>
              <div><strong>98%</strong> (100 eps) y <strong>100%</strong> con ruido <span class="mono">σ=6 cm</span>. Óptima evasión reactiva local, sin memoria para trampas U.</div>
            </div>
            <div class="gen-row">
              <span class="gen-badge" style="background:#f3e8fd;color:#6b21a8;">Gen 3 · GRU</span>
              <div><strong>98%</strong> (100 eps). Estado oculto <span class="mono">h_t</span> explora <span class="mono">33–70 m</span>, pero olvida pasillos tras <span class="mono">1000+</span> pasos.</div>
            </div>
            <div class="gen-row">
              <span class="gen-badge" style="background:var(--bg);color:var(--ink-sec);">Gen 4 · Spatial2D</span>
              <div><strong>85%</strong> (100 eps). Mapa ego <span class="mono">4×32×32</span> end-to-end; regresión directa píxel-a-acción diverge en <span class="mono">85 m</span>.</div>
            </div>
            <div class="gen-row" style="background:var(--blue-bg);border-color:#7dd3fc;">
              <span class="gen-badge" style="background:var(--blue);color:#fff;">Gen 5 · CogCNN</span>
              <div><strong>98%</strong> (100 eps), <strong>95%</strong> ruido <span class="mono">σ=6 cm</span> y <strong>4/4 complejos SUCCESS</strong> (<span class="mono">0.95×–1.11×</span> vs Oráculo A*).</div>
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 6: CONCLUSIONES ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Síntesis Final · Ingeniería en IA Aplicada</div>
            <h2>Conclusiones, Limitaciones Verificadas y Trabajo Futuro</h2>
          </div>
          <button class="btn" id="open-qa-btn">Anexos Q&amp;A, Tabla Completa y Gráficas</button>
        </div>

        <div class="three-col">
          <div class="card">
            <div class="concl-num" style="color:var(--blue);">01 · Resultados Medidos</div>
            <div class="concl-h">Control Seguro a &lt; 1 ms</div>
            <ul class="bullets">
              <li><strong>Pipeline completo ROS 2:</strong> recolección limpia, entrenamiento PyTorch, inferencia sub-milisegundo y suite de <strong>29 tests</strong> verificada.</li>
              <li><strong>Robustez cuantitativa:</strong> <span id="s6-succ">100%</span> en 20 rutas inéditas, <strong>98%</strong> en 100 episodios OOD (IC 95% Wilson) y <strong>0 colisiones</strong> en 600 ejecuciones.</li>
            </ul>
          </div>

          <div class="card">
            <div class="concl-num" style="color:var(--crimson);">02 · Análisis Crítico</div>
            <div class="concl-h">Por Qué Funcionó (y Sus Límites)</div>
            <ul class="bullets">
              <li><strong>Causal Confusion resuelta:</strong> <em>State Dropout</em> + DAgger llevan el foco al LiDAR; filtro multi-hit eleva Gen 5 bajo ruido <span class="mono">σ=6 cm</span> al <strong>95%</strong>.</li>
              <li><strong>Arquitectura híbrida Gen 5:</strong> desacoplar mapa incremental (vacío en <span class="mono">t=0</span>) del control neuronal resuelve los 4 laberintos complejos.</li>
            </ul>
          </div>

          <div class="card">
            <div class="concl-num" style="color:var(--emerald);">03 · Despliegue Físico</div>
            <div class="concl-h">Líneas Futuras</div>
            <ul class="bullets">
              <li><strong>Integración con SLAM real:</strong> en pruebas de estrés con deriva sintética en <span class="mono">/odom</span>, la rejilla aditiva pierde precisión al rotarse los muros acumulados.</li>
              <li><strong>Validación hardware:</strong> acoplar <span class="mono">--cognitive-map</span> a corrección de pose por <em>scan-matching</em> / SLAM Toolbox manteniendo la frecuencia de 15 Hz.</li>
            </ul>
          </div>
        </div>
      </section>
    </main>

    <footer class="deck-footer">
      <div>Teclas: <span class="mono">←</span> <span class="mono">→</span> o <span class="mono">1–6</span> · <span class="mono">P</span> guía tiempos (&lt; 10 min) · <span class="mono">A</span> anexos Q&amp;A</div>
      <div class="presenter-bar mono" id="presenter-bar">Guía</div>
      <div style="display:flex;gap:10px;">
        <button class="btn" id="btn-prev">← Anterior</button>
        <button class="btn primary" id="btn-next">Siguiente →</button>
      </div>
    </footer>
  </div>

  <!-- Q&A ANNEX MODAL -->
  <div class="modal" id="qa-modal">
    <div class="modal-panel">
      <div class="modal-head">
        <strong>Anexo Técnico para Preguntas (Métricas de Todos los Modelos, Figuras y Vídeos 60 FPS)</strong>
        <button class="btn" id="qa-close">Cerrar (Esc)</button>
      </div>
      <div class="modal-body">
        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;">Comparativa Completa en Bucle Cerrado (Evaluación OOD)</div>
        <table class="qa-table mono" id="qa-metrics-table">
          <thead>
            <tr><th>Controlador</th><th>Éxito (Unseen 20)</th><th>Colisiones</th><th>Latencia CPU</th><th>Notas / Complejos</th></tr>
          </thead>
          <tbody></tbody>
        </table>

        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;">Vídeos de Simulación (60 FPS)</div>
        <div class="qa-grid" id="qa-videos"></div>

        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;">Todas las Figuras de Apoyo (300 DPI)</div>
        <div class="qa-grid" id="qa-figs"></div>

        <div style="font-size:13px;font-weight:700;color:var(--blue);text-transform:uppercase;margin-bottom:6px;">Estructura del Código</div>
        <div class="step-box mono" style="font-size:12.5px;line-height:1.7;">
          • Recolección e Inspección: src/collector/auto_recorder_node.py · spatial_memory.py · inspect_dataset.py<br/>
          • Entrenamiento Gen 1..4: src/training/models.py · scripts/reporting/train_with_dagger.py · train_recurrent_gru.py · train_spatial_il.py<br/>
          • Control ROS 2 y Seguridad: src/inference/policy_navigator_node.py · safety_monitor.py · launch/policy_navigation.launch.py<br/>
          • Evaluación y Análisis: src/benchmark/evaluator.py · scripts/reporting/deep_analysis.py · evaluate_xai_causality.py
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

      if (CTRLS.cnn) {
        document.getElementById("kpi-succ").textContent = `${Math.round(CTRLS.cnn.success_rate_pct)}% · ${CTRLS.cnn.collision_count} col.`;
        document.getElementById("s4-succ-txt").innerHTML =
          `<strong>Policy1DCNN</strong> completa el <strong>${Math.round(CTRLS.cnn.success_rate_pct)}% (${CTRLS.cnn.success_count}/${CTRLS.cnn.episodes})</strong> de rutas aleatorias con <strong>${CTRLS.cnn.collision_count} colisiones</strong> a <strong>${CTRLS.cnn.mean_latency_ms.toFixed(2)} ms</strong>/ciclo.`;
        document.getElementById("s6-succ").textContent = `${Math.round(CTRLS.cnn.success_rate_pct)}%`;
      }
      if (SUMMARY.cnn && SUMMARY.cnn.id_grad_w_attr) {
        const sensorPct = SUMMARY.cnn.id_grad_w_attr.lidar_pct + SUMMARY.cnn.id_grad_w_attr.goal_pct;
        document.getElementById("s7-sensor-pct").textContent = `${Math.round(sensorPct)}%`;
      }

      const PRESENTER_GUIDE = [
        "Ponente 1 (Santiago) · 0:00–1:10 · Portada: objetivo, entrada ℝ⁴⁰→ℝ² y resultados clave",
        "Ponente 1 (Santiago) · 1:10–2:45 · Formulación IA: 36 sectores LiDAR, Conv1D circular y DAgger",
        "Ponente 2 (Guillermo) · 2:45–4:30 · Causal Confusion, State Dropout p=0.85 y gradientes XAI",
        "Ponente 2 (Guillermo) · 4:30–6:20 · Demo en directo: campo abierto vs escape de trampas en U",
        "Ponente 3 (Tarón) · 6:20–8:00 · Evolución Gen 1→5, 100 episodios y ruido LiDAR",
        "Ponente 3 (Tarón) · 8:00–9:20 · Conclusiones, límites de odometría y despliegue SLAM"
      ];

      const slides = Array.from(document.querySelectorAll(".slide"));
      const dots = Array.from(document.querySelectorAll(".dot-btn"));
      let cur = 0;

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

        if (cur === 2 && s3MediaMode === "vid") pauseVideosExcept(document.getElementById("s3-vid"));
        else if (cur === 3 && s4Mode === "video") pauseVideosExcept(document.getElementById("s4-video"));
        else if (cur === 4 && s5Mode === "video") pauseVideosExcept(document.getElementById("s5-video"));
        else pauseVideosExcept(null);
      }

      dots.forEach(d => d.addEventListener("click", () => go(parseInt(d.dataset.slide, 10))));
      document.getElementById("btn-prev").addEventListener("click", () => go(cur - 1));
      document.getElementById("btn-next").addEventListener("click", () => go(cur === slides.length - 1 ? 0 : cur + 1));

      // Slide 3 media toggle
      let s3MediaMode = "vid";
      document.querySelectorAll(".s3-media").forEach(b => b.addEventListener("click", () => {
        s3MediaMode = b.dataset.m;
        document.querySelectorAll(".s3-media").forEach(el => el.classList.toggle("active", el === b));
        const im = document.getElementById("s3-fig"), vid = document.getElementById("s3-vid");
        if (s3MediaMode === "vid") { im.style.display = "none"; vid.style.display = "block"; }
        else { vid.pause(); vid.style.display = "none"; im.style.display = "block"; }
      }));

      // Slide 4 media toggle
      let s4Mode = "video";
      document.querySelectorAll("#s4-tabs .tab-btn").forEach(b => b.addEventListener("click", () => {
        s4Mode = b.dataset.mode;
        document.querySelectorAll("#s4-tabs .tab-btn").forEach(el => el.classList.toggle("active", el === b));
        const v = document.getElementById("s4-video"), im = document.getElementById("s4-fig");
        if (s4Mode === "video") { im.style.display = "none"; v.style.display = "block"; }
        else { v.pause(); v.style.display = "none"; im.style.display = "block"; }
      }));

      // Slide 5 media toggle
      let s5Mode = "video";
      document.querySelectorAll(".s5-mode").forEach(b => b.addEventListener("click", () => {
        s5Mode = b.dataset.mode;
        document.querySelectorAll(".s5-mode").forEach(el => el.classList.toggle("active", el === b));
        const v = document.getElementById("s5-video"), im = document.getElementById("s5-fig");
        if (s5Mode === "video") { im.style.display = "none"; v.style.display = "block"; }
        else { v.pause(); v.style.display = "none"; im.style.display = "block"; }
      }));

      // Q&A Modal & Lightbox
      const trnCnn = TRN.cnn || {};
      const tbody = document.querySelector("#qa-metrics-table tbody");
      const qaRows = [];
      if (CTRLS.dwa_local) qaRows.push(["DWA Local (Sin A*)", `${CTRLS.dwa_local.success_rate_pct.toFixed(1)}% (${CTRLS.dwa_local.success_count}/${CTRLS.dwa_local.episodes})`, CTRLS.dwa_local.collision_count, `${CTRLS.dwa_local.mean_latency_ms.toFixed(3)} ms`, "Experto reactivo local (0/4 complejos)"]);
      if (CTRLS.mlp) qaRows.push(["Gen 1 · PolicyMLP + Safety", `${CTRLS.mlp.success_rate_pct.toFixed(1)}% (${CTRLS.mlp.success_count}/${CTRLS.mlp.episodes})`, CTRLS.mlp.collision_count, `${CTRLS.mlp.mean_latency_ms.toFixed(3)} ms`, `Val Loss ${TRN.mlp ? TRN.mlp.min_val_loss.toFixed(5) : "--"} · 100% semillas extra`]);
      if (CTRLS.cnn) qaRows.push(["Gen 2 · Policy1DCNN + Safety", `${CTRLS.cnn.success_rate_pct.toFixed(1)}% (${CTRLS.cnn.success_count}/${CTRLS.cnn.episodes})`, CTRLS.cnn.collision_count, `${CTRLS.cnn.mean_latency_ms.toFixed(3)} ms`, `40/40 OOD (100%) · Val Loss ${trnCnn.min_val_loss ? trnCnn.min_val_loss.toFixed(5) : "--"}`]);
      if (CTRLS.gru) qaRows.push(["Gen 3 · PolicyGRU (2 capas)", `${CTRLS.gru.success_rate_pct.toFixed(1)}% (${CTRLS.gru.success_count}/${CTRLS.gru.episodes})`, CTRLS.gru.collision_count, `${CTRLS.gru.mean_latency_ms.toFixed(3)} ms`, "Memoria temporal · 95% semillas extra"]);
      if (CTRLS.spatial) qaRows.push(["Gen 4 · PolicySpatialMapIL", `${CTRLS.spatial.success_rate_pct.toFixed(1)}% (${CTRLS.spatial.success_count}/${CTRLS.spatial.episodes})`, CTRLS.spatial.collision_count, `${CTRLS.spatial.mean_latency_ms.toFixed(3)} ms`, "Mapa ego 4×32×32 end-to-end"]);
      if (CTRLS.cognitive_cnn) qaRows.push(["Gen 5 · CognitiveCNN (Mapa Online)", `${CTRLS.cognitive_cnn.success_rate_pct.toFixed(1)}% (${CTRLS.cognitive_cnn.success_count}/${CTRLS.cognitive_cnn.episodes})`, CTRLS.cognitive_cnn.collision_count, `${CTRLS.cognitive_cnn.mean_latency_ms.toFixed(3)} ms`, "40/40 OOD + 4/4 complejos SUCCESS (0 celdas en t=0)"]);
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
        else if (e.key >= "1" && e.key <= "6") go(parseInt(e.key, 10) - 1);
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
    parsed.pop("worlds", None)
    safe_json = json.dumps(parsed, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    OUT_HTML.write_text(HTML_TEMPLATE.replace("__STUDIO_DATA_JSON__", safe_json), encoding="utf-8")
    print(f"OK {OUT_HTML} generado ({OUT_HTML.stat().st_size / 1024:.1f} KB · 6 Diapositivas < 10 min)")


if __name__ == "__main__":
    main()
