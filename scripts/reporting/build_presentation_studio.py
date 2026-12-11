#!/usr/bin/env python3
"""
Generador de la Presentación Universitaria de Defensa Oral (docs/presentation_studio.html).
6 diapositivas (< 10 minutos, 3 ponentes): explicación completa de la IA y de todas las versiones,
redactada en lenguaje claro y humano sin sobrecarga de símbolos ni código.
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
      padding: 18px 22px; box-shadow: var(--shadow); min-height: 0;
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
    .kpi-box .big { font-size: 19px; font-weight: 800; color: var(--ink); line-height: 1.18; }
    .kpi-box .small { font-size: 12.4px; color: var(--ink-mut); margin-top: 4px; }
    .cover-img-box {
      background: var(--paper); border: 1px solid var(--line-soft);
      border-radius: 14px; padding: 10px; box-shadow: var(--shadow); display: flex; align-items: center; justify-content: center;
      max-height: 500px;
    }
    .cover-img-box img { width: 100%; height: 100%; max-height: 476px; object-fit: contain; border-radius: 8px; cursor: zoom-in; }

    /* Content Grids */
    .two-col { display: grid; grid-template-columns: 1.04fr 1.06fr; gap: 18px; align-items: stretch; min-height: 0; }
    .media-layout {
      display: grid; grid-template-columns: 1.48fr 0.92fr; gap: 18px; align-items: stretch;
      height: clamp(420px, 68vh, 595px); min-height: 0;
    }
    .three-col { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; align-items: stretch; }
    .three-col .card { padding: 24px 26px; gap: 16px; }
    .three-col .bullets { gap: 16px; }
    .three-col .bullets li { font-size: 14.8px; line-height: 1.54; }

    .bullets { list-style: none; display: flex; flex-direction: column; gap: 11px; }
    .bullets li { padding-left: 13px; border-left: 3px solid var(--line); font-size: 14.3px; color: var(--ink-sec); line-height: 1.46; }
    .bullets li strong { color: var(--ink); font-weight: 700; }
    .bullets li > strong:first-child { display: block; margin-bottom: 2px; font-size: 14.8px; }

    .step-box { background: var(--bg); border: 1px solid var(--line-soft); border-radius: 10px; padding: 12px 15px; font-size: 14.1px; color: var(--ink-sec); line-height: 1.48; }
    .step-box .label { font-size: 11.8px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--blue); margin-bottom: 4px; }
    .pill-row { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 2px; }
    .pill { font-size: 12.2px; font-weight: 600; padding: 4px 10px; border-radius: 999px; background: var(--bg); border: 1px solid var(--line-soft); color: var(--ink-sec); }

    .arch-svg-wrap { display: flex; align-items: center; justify-content: center; flex: 1; min-height: 0; }
    .arch-svg-wrap svg { width: 100%; height: auto; max-height: 295px; }

    .vid-plate {
      background: #0d1117; border: 1px solid var(--line); border-radius: var(--radius);
      overflow: hidden; display: flex; align-items: center; justify-content: center; min-height: 0; height: 100%;
    }
    .vid-plate video, .vid-plate img { width: 100%; height: 100%; object-fit: contain; }

    .note-banner {
      margin-top: auto; border-radius: 9px; padding: 10px 13px; font-size: 13.4px;
      border: 1px solid #a7f3d0; background: var(--emerald-bg); color: #065f46; line-height: 1.42;
    }

    /* Slide 5 evolution rows */
    .evo-card { padding: 16px 20px; gap: 9px; justify-content: space-between; }
    .gen-row {
      display: flex; align-items: flex-start; gap: 10px; padding: 8px 11px;
      border-radius: 9px; border: 1px solid var(--line-soft); background: var(--bg); font-size: 13.4px; color: var(--ink-sec); line-height: 1.38;
    }
    .gen-badge {
      font-size: 11.8px; font-weight: 700; padding: 2px 9px; border-radius: 6px; white-space: nowrap; flex-shrink: 0; margin-top: 2px;
    }

    /* Slide 6 */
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
        <button class="dot-btn" data-slide="1">2. Objetivo e Imitación</button>
        <button class="dot-btn" data-slide="2">3. Modelo de IA</button>
        <button class="dot-btn" data-slide="3">4. Causalidad</button>
        <button class="dot-btn" data-slide="4">5. Demo En Vivo</button>
        <button class="dot-btn" data-slide="5">6. Evolución</button>
        <button class="dot-btn" data-slide="6">7. Conclusiones</button>
      </nav>
      <div class="mono slide-num" id="slide-counter">1 / 7</div>
    </header>

    <main class="stage">
      <!-- ==================== SLIDE 1: PORTADA ==================== -->
      <section class="slide active">
        <div class="cover-grid">
          <div>
            <h1 class="cover-title">Navegación Autónoma por Imitación</h1>
            <p class="cover-desc">
              Entrenamos una red neuronal para conducir y esquivar obstáculos imitando recorridos expertos en ROS 2 y Gazebo, sustituyendo el planificador clásico por decisiones en directo desde el láser.
            </p>
            <div class="cover-kpis">
              <div class="kpi-box">
                <div class="big" style="color:var(--blue);">40 Entradas → 2</div>
                <div class="small">Láser 360° y rumbo a meta → avance y giro</div>
              </div>
              <div class="kpi-box">
                <div class="big" id="kpi-succ" style="color:var(--emerald);">100% · 0 col.</div>
                <div class="small">Éxito sin choques en escenario nuevo sin mapa</div>
              </div>
              <div class="kpi-box">
                <div class="big" style="color:var(--ink);">Menos de 1 ms</div>
                <div class="small">Predicción directa frente a 36 ms del sistema clásico</div>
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

      <!-- ==================== SLIDE 2: OBJETIVO Y APRENDIZAJE POR IMITACIÓN ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">El Problema Que Resolvemos y Nuestra Metodología</div>
            <h2>Objetivo del Proyecto y Aprendizaje por Imitación</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s2-mode" data-mode="diagram">Ciclo de Imitación</button>
            <button class="tab-btn s2-mode" data-mode="fig1">Datos Reales (Fig. 1)</button>
          </div>
        </div>

        <div class="two-col">
          <div class="card">
            <h3>Qué Queremos Conseguir y Cómo Funciona</h3>
            <div class="step-box">
              <div class="label">1. Objetivo del Proyecto</div>
              <div>
                Sustituir el sistema de navegación clásico (que requiere un mapa previo y tarda unos 36 ms por ciclo) por una IA capaz de conducir en escenarios nuevos <strong>solo mirando su láser</strong>, en <strong>menos de 1 ms</strong> y sin chocar.
              </div>
            </div>

            <div class="step-box" style="background:var(--blue-bg);border-color:#bae6fd;">
              <div class="label">2. ¿Qué Es el Aprendizaje por Imitación?</div>
              <div>
                En lugar de programar reglas a mano o aprender a base de golpes por prueba y error, grabamos a un <strong>conductor experto</strong> y entrenamos a la red para que <strong>imite sus maniobras</strong> cuando ve la misma escena en el láser.
              </div>
            </div>

            <div class="step-box" style="background:var(--emerald-bg);border-color:#a7f3d0;">
              <div class="label">3. Cómo Lo Realizamos Paso a Paso</div>
              <div>
                Un piloto experto resuelve <strong>206 rutas reales</strong> en Gazebo, limpiamos colisiones o bloqueos hasta quedarnos con <strong>34.855 instantes válidos</strong>, duplicamos curvas en espejo, reforzamos los fallos con <strong>DAgger</strong> y probamos la red conduciendo sola.
              </div>
            </div>
          </div>

          <div class="card">
            <h3>Cómo Aplicamos la Imitación en ROS 2 y Gazebo</h3>
            <div class="arch-svg-wrap" id="s2-diagram" style="flex-direction:column;gap:12px;">
              <svg viewBox="0 0 640 295" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Ciclo de Aprendizaje por Imitación en 4 pasos">
                <defs>
                  <marker id="arr2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
                  </marker>
                </defs>
                <!-- Paso 1 y Paso 2 arriba -->
                <rect x="14" y="14" width="288" height="114" rx="12" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.6"/>
                <text x="30" y="42" font-size="11.5" font-weight="700" fill="#0369a1">PASO 1 · DEMOSTRACIÓN EXPERTA</text>
                <text x="30" y="68" font-size="14.2" font-weight="700" fill="#0f172a">Controlador Experto en Gazebo</text>
                <text x="30" y="90" font-size="12" fill="#334155">Recorre 206 rutas evitando obstáculos</text>
                <text x="30" y="108" font-size="12" fill="#334155">y guardando qué ve y hacia dónde gira.</text>

                <line x1="302" y1="71" x2="334" y2="71" stroke="#475569" stroke-width="2" marker-end="url(#arr2)"/>

                <rect x="338" y="14" width="288" height="114" rx="12" fill="#e0f2fe" stroke="#0369a1" stroke-width="1.6"/>
                <text x="354" y="42" font-size="11.5" font-weight="700" fill="#0369a1">PASO 2 · DATOS LIMPIOS Y ESPEJO</text>
                <text x="354" y="68" font-size="14.2" font-weight="700" fill="#0f172a">34.855 Instantes Válidos</text>
                <text x="354" y="90" font-size="12" fill="#334155">Quitamos atascos, dividimos por</text>
                <text x="354" y="108" font-size="12" fill="#334155">rutas y duplicamos en espejo izq./der.</text>

                <!-- Flecha bajada -->
                <path d="M 482 128 L 482 160" fill="none" stroke="#475569" stroke-width="2" marker-end="url(#arr2)"/>

                <!-- Paso 3 derecha abajo, Paso 4 izquierda abajo -->
                <rect x="338" y="164" width="288" height="116" rx="12" fill="#fef3c7" stroke="#b45309" stroke-width="1.6"/>
                <text x="354" y="192" font-size="11.5" font-weight="700" fill="#b45309">PASO 3 · APRENDER + DAGGER</text>
                <text x="354" y="218" font-size="14.2" font-weight="700" fill="#0f172a">Imitación y Corrección en Vivo</text>
                <text x="354" y="240" font-size="12" fill="#334155">La red imita al experto; conduce sola</text>
                <text x="354" y="258" font-size="12" fill="#334155">y el experto corrige justo sus errores.</text>

                <line x1="338" y1="222" x2="306" y2="222" stroke="#047857" stroke-width="2" marker-end="url(#arr2)"/>

                <rect x="14" y="164" width="288" height="116" rx="12" fill="#d1fae5" stroke="#047857" stroke-width="1.8"/>
                <text x="30" y="192" font-size="11.5" font-weight="700" fill="#047857">PASO 4 · ROBOT AUTÓNOMO</text>
                <text x="30" y="218" font-size="14.2" font-weight="700" fill="#0f172a">Conducción Sin Mapa Previo</text>
                <text x="30" y="240" font-size="12" fill="#065f46">Evaluamos en mundos nunca vistos,</text>
                <text x="30" y="258" font-size="12" fill="#065f46">desde campo abierto hasta laberintos.</text>
              </svg>
            </div>
            <img id="s2-fig" src="figures/fig1_dataset_analysis.png" alt="Análisis del dataset de 206 rutas" style="display:none;width:100%;max-height:295px;object-fit:contain;border-radius:8px;cursor:zoom-in;" data-zoom="Dataset limpio: 206 rutas reales y 34.855 instantes" />
            <div class="pill-row">
              <span class="pill">Sin mapa previo al arrancar</span>
              <span class="pill">Sin aprender chocando</span>
              <span class="pill">Separación por rutas completas</span>
              <span class="pill">Validación conduciendo sola</span>
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 3: QUÉ RECIBE Y CÓMO DECIDE LA IA ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Dentro de Nuestro Navegador Neuronal</div>
            <h2>Qué Recibe Nuestra IA, Cómo Procesa y Cómo Conduce</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s3-arch-mode" data-mode="diagram">Flujo En Directo</button>
            <button class="tab-btn s3-arch-mode" data-mode="fig5">Arquitectura (Fig. 5)</button>
          </div>
        </div>

        <div class="two-col">
          <div class="card">
            <h3>Cómo Toma Decisiones En Cada Instante</h3>
            <div class="step-box">
              <div class="label">1. Qué Datos Recibe en Cada Instante (40 Valores)</div>
              <div>
                <strong>• Entorno cercano:</strong> 36 distancias del láser alrededor del robot (una cada 10°, normalizadas de 0 a 1).<br/>
                <strong>• Destino:</strong> a qué distancia y hacia qué ángulo queda la meta respecto al frente del robot.<br/>
                <strong>• Movimiento previo:</strong> qué velocidad de avance y giro llevaba justo en el instante anterior.
              </div>
            </div>

            <div class="step-box" style="background:var(--blue-bg);border-color:#bae6fd;">
              <div class="label">2. Qué Red Usamos: Convolucional 1D Circular (81.154 Parámetros)</div>
              <div>
                Analiza los 36 sectores del láser en círculo (sin cortar detrás del robot entre derecha e izquierda), busca pasillos libres, los une con la meta y decide <strong>dos salidas</strong>: cuánto avanzar y cuánto girar.
              </div>
            </div>

            <div class="step-box" style="background:var(--emerald-bg);border-color:#a7f3d0;">
              <div class="label">3. Cómo La Entrenamos y Protegemos En Vivo</div>
              <div>
                Damos más importancia a los fallos de giro para trazar bien las curvas, regulamos la velocidad en giros cerrados y añadimos un freno automático si algún obstáculo queda demasiado cerca delante.
              </div>
            </div>
          </div>

          <div class="card">
            <h3>De los Sensores a las Ruedas en Menos de 1 ms</h3>
            <div class="arch-svg-wrap" id="s3-arch-diagram">
              <svg viewBox="0 0 640 295" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Flujo de decisión en tiempo real de la IA">
                <defs>
                  <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
                  </marker>
                </defs>
                <!-- Arriba: Entradas -->
                <rect x="14" y="14" width="612" height="108" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
                <text x="28" y="37" font-size="11.5" font-weight="700" fill="#0369a1">1 · QUÉ VE EL ROBOT EN CADA CICLO (40 DATOS · 15 VECES POR SEGUNDO)</text>
                <rect x="28" y="50" width="214" height="58" rx="8" fill="#fff" stroke="#0369a1" stroke-width="1.5"/>
                <text x="135" y="75" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">36 Rayos del Láser</text>
                <text x="135" y="94" text-anchor="middle" font-size="11.5" fill="#475569">Anillo completo de 360°</text>

                <rect x="256" y="50" width="174" height="58" rx="8" fill="#fff" stroke="#94a3b8" stroke-width="1.5"/>
                <text x="343" y="75" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">Rumbo a Meta</text>
                <text x="343" y="94" text-anchor="middle" font-size="11.5" fill="#475569">Distancia y ángulo</text>

                <rect x="444" y="50" width="168" height="58" rx="8" fill="#fff" stroke="#94a3b8" stroke-width="1.5"/>
                <text x="528" y="75" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">Inercia Previa</text>
                <text x="528" y="94" text-anchor="middle" font-size="11.5" fill="#475569">Avance y giro anterior</text>

                <!-- Flechas hacia red -->
                <line x1="135" y1="122" x2="135" y2="152" stroke="#475569" stroke-width="2" marker-end="url(#arr)"/>
                <line x1="343" y1="122" x2="343" y2="152" stroke="#475569" stroke-width="2" marker-end="url(#arr)"/>
                <line x1="528" y1="122" x2="528" y2="152" stroke="#475569" stroke-width="2" marker-end="url(#arr)"/>

                <!-- Abajo: Red -> Salidas -> Freno -->
                <rect x="14" y="156" width="612" height="126" rx="10" fill="#f0fdf4" stroke="#86efac" stroke-width="1.5"/>
                <text x="28" y="179" font-size="11.5" font-weight="700" fill="#047857">2 · CEREBRO NEURONAL Y PROTECCIÓN SOBRE EL ROBOT REAL / GAZEBO</text>

                <rect x="28" y="194" width="194" height="72" rx="8" fill="#e0f2fe" stroke="#0369a1" stroke-width="1.8"/>
                <text x="125" y="222" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">CNN 1D Circular</text>
                <text x="125" y="242" text-anchor="middle" font-size="11.5" fill="#0369a1">Detecta huecos libres</text>

                <line x1="222" y1="230" x2="250" y2="230" stroke="#047857" stroke-width="2" marker-end="url(#arr)"/>

                <rect x="254" y="194" width="174" height="72" rx="8" fill="#d1fae5" stroke="#047857" stroke-width="1.8"/>
                <text x="341" y="222" text-anchor="middle" font-size="13.5" font-weight="700" fill="#0f172a">2 Órdenes (&lt; 1 ms)</text>
                <text x="341" y="242" text-anchor="middle" font-size="11.5" fill="#047857">Avance suave + giro</text>

                <line x1="428" y1="230" x2="456" y2="230" stroke="#047857" stroke-width="2" marker-end="url(#arr)"/>

                <rect x="460" y="194" width="152" height="72" rx="8" fill="#ffe4e6" stroke="#be123c" stroke-width="1.8"/>
                <text x="536" y="222" text-anchor="middle" font-size="13.5" font-weight="700" fill="#881337">Freno Seguridad</text>
                <text x="536" y="242" text-anchor="middle" font-size="11.5" fill="#334155">Evita choques frontales</text>
              </svg>
            </div>
            <img id="s3-arch-fig" src="figures/fig5_system_architecture.png" alt="Arquitectura detallada del navegador" style="display:none;width:100%;max-height:295px;object-fit:contain;border-radius:8px;cursor:zoom-in;" data-zoom="Bloques internos de la red convolucional y control en ROS 2" />
            <div class="pill-row">
              <span class="pill">Convolución sin corte atrás</span>
              <span class="pill">Más peso al error de giro</span>
              <span class="pill">Ruido realista en el láser</span>
              <span class="pill">Mapa en vivo opcional</span>
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 4: FALLO SILENCIOSO Y SOLUCIÓN ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Qué Pasó Al Probar El Primer Modelo</div>
            <h2>El Atajo Oculto (<em>Causal Confusion</em>) y Cómo lo Corregimos</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s3-media" data-m="vid">Vídeo Diagnóstico (60 FPS)</button>
            <button class="tab-btn s3-media" data-m="fig">Gráfica de Atención (Fig. 6)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="vid-plate">
            <video id="s3-vid" controls muted loop playsinline preload="metadata" src="figures/robot_xai_neural_brain.mp4#t=1.0"></video>
            <img id="s3-fig" src="figures/fig6_xai_causal_confusion.png" alt="Diagnóstico de atención neuronal" style="display:none;cursor:zoom-in;" data-zoom="Qué mira la red al decidir cada giro" />
          </div>

          <div class="card">
            <h3>Por Qué Un Buen Error En Datos No Bastaba</h3>
            <ul class="bullets">
              <li>
                <strong>1. El fallo en movimiento real</strong>
                Al entrenar con datos grabados el error era muy bajo, pero al poner el robot en movimiento real ignoraba obstáculos nuevos cuando se desviaba un poco.
              </li>
              <li>
                <strong>2. El atajo que encontró la red</strong>
                Como también recibía su velocidad anterior, descubrió que copiar lo que ya estaba haciendo acertaba casi siempre en tramos rectos, dejando de mirar el láser.
              </li>
              <li>
                <strong>3. Cómo obligamos a mirar al láser</strong>
                Limpiamos esa pista ocultándola el 85% de las veces al entrenar y grabamos maniobras de recuperación con <strong>DAgger</strong> → hoy el <strong id="s7-sensor-pct">93%</strong> de su decisión sale del <strong>láser y la meta</strong>.
              </li>
            </ul>
            <div class="note-banner">
              <strong>Aprendizaje clave:</strong> en imitación siempre hay que probar la red conduciendo sola; medir solo el error en datos grabados engaña.
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 5: DEMO CONDUCCIÓN SIN MAPA ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Pruebas En Entornos Nuevos Nunca Vistos</div>
            <h2>Conducción Sin Mapa y Cómo Escapa de Trampas en U</h2>
          </div>
          <div class="tabs" id="s4-tabs">
            <button class="tab-btn active" data-mode="video">Vídeo Demo Real (60 FPS)</button>
            <button class="tab-btn" data-mode="chart">Resultados Gráficos (Fig. 3)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="vid-plate">
            <video id="s4-video" controls muted loop playsinline preload="metadata" src="figures/robot_il_closed_loop_demo.mp4#t=0.5"></video>
            <img id="s4-fig" src="figures/fig3_benchmark_comparison.png" alt="Comparativa en entorno nuevo" style="display:none;background:#fff;padding:12px;cursor:zoom-in;" data-zoom="Comparativa en escenario nuevo sin mapa previo" />
          </div>

          <div class="card">
            <h3>Qué Muestra Esta Simulación</h3>
            <ul class="bullets">
              <li>
                <strong>Izquierda · Campo de obstáculos nuevo</strong>
                <span id="s4-succ-txt">La red convolucional completa el <strong>100% (20 de 20)</strong> de destinos aleatorios con <strong>0 colisiones</strong> en menos de 1 milisegundo.</span>
              </li>
              <li>
                <strong>Derecha · Por qué se frena una red sin memoria (naranja)</strong>
                Al entrar en un callejón cerrado con forma de <strong>U</strong>, la meta queda justo detrás de la pared frontal: al mirar solo el instante actual, la red no recuerda cómo salir y se frena.
              </li>
              <li>
                <strong>Derecha · Nuestra solución (azul cian)</strong>
                Empieza con el mapa completamente en blanco, anota solo los muros que detecta el láser al avanzar y marca puntos de rodeo para que la red neuronal escape hasta la meta.
              </li>
            </ul>
            <div class="note-banner">
              <strong>Sin trampa ni mapa previo:</strong> el robot nunca conoce el plano del mapa; construye su recuerdo únicamente con lo que ve al moverse.
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 6: EVOLUCIÓN DE 5 MODELOS ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Del Modelo Básico Al Navegador Cognitivo</div>
            <h2>Evolución de Nuestras 5 Arquitecturas Hasta Superar Laberintos</h2>
          </div>
          <div class="tabs">
            <button class="tab-btn active s5-mode" data-mode="video">Vídeo 4 Laberintos (60 FPS)</button>
            <button class="tab-btn s5-mode" data-mode="fig7">100 Pruebas y Ruido (Fig. 7)</button>
          </div>
        </div>

        <div class="media-layout">
          <div class="vid-plate">
            <video id="s5-video" controls muted loop playsinline preload="metadata" poster="figures/robot_multi_scenarios_parallel.png" src="figures/robot_multi_scenarios_parallel.mp4#t=1.0"></video>
            <img id="s5-fig" src="figures/fig7_deep_analysis_robustness.png" alt="100 pruebas y ruido en el láser" style="display:none;background:#fff;padding:10px;cursor:zoom-in;" data-zoom="100 escenarios nuevos, ruido en el sensor y descubrimiento del mapa" />
          </div>

          <div class="card evo-card">
            <h3>Evolución Paso a Paso (0 Choques en Todas)</h3>
            <div class="gen-row">
              <span class="gen-badge" style="background:var(--amber-bg);color:var(--amber);">1 · Red Densa</span>
              <div><strong>97%</strong> en 100 pruebas nuevas. Muy rápida, pero no capta la forma continua del entorno alrededor.</div>
            </div>
            <div class="gen-row">
              <span class="gen-badge" style="background:var(--emerald-bg);color:var(--emerald);">2 · CNN Circular</span>
              <div><strong>98%</strong> en 100 pruebas y <strong>100%</strong> incluso con mucho ruido en el láser; sin memoria, frena en trampas en U.</div>
            </div>
            <div class="gen-row">
              <span class="gen-badge" style="background:#f3e8fd;color:#6b21a8;">3 · Memoria GRU</span>
              <div><strong>98%</strong> en campo abierto. Recuerda giros recientes y sale más lejos de las U, pero olvida pasillos tras cientos de pasos.</div>
            </div>
            <div class="gen-row">
              <span class="gen-badge" style="background:var(--bg);color:var(--ink-sec);">4 · Mapa Directo</span>
              <div><strong>85%</strong> de éxito. Intenta conducir directamente mirando un pequeño mapa local dibujado, pero acumula desvíos en rutas largas.</div>
            </div>
            <div class="gen-row" style="background:var(--blue-bg);border-color:#7dd3fc;">
              <span class="gen-badge" style="background:var(--blue);color:#fff;">5 · Mapa Vivo + CNN</span>
              <div><strong>98%</strong> en 100 pruebas y <strong>resuelve los 4 laberintos completos</strong> (hasta 85 m) con un recorrido casi igual al experto que sí conoce el mapa.</div>
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== SLIDE 7: CONCLUSIONES ==================== -->
      <section class="slide">
        <div class="slide-head">
          <div>
            <div class="kicker">Cierre y Valoración Crítica</div>
            <h2>Conclusiones, Límites Detectados y Próximos Pasos</h2>
          </div>
          <button class="btn" id="open-qa-btn">Anexos Q&amp;A, Tabla Completa y Gráficas</button>
        </div>

        <div class="three-col">
          <div class="card">
            <div class="concl-num" style="color:var(--blue);">01 · Resultados</div>
            <div class="concl-h">Conducción Segura En Tiempo Real</div>
            <ul class="bullets">
              <li><strong>Sistema completo en ROS 2:</strong> desde la grabación limpia y el entrenamiento hasta la conducción real en menos de 1 milisegundo por ciclo.</li>
              <li><strong>Fiabilidad probada:</strong> <span id="s6-succ">100%</span> en 20 rutas nuevas, <strong>98%</strong> en 100 escenarios inéditos y <strong>0 colisiones</strong> en las 600 pruebas acumuladas.</li>
            </ul>
          </div>

          <div class="card">
            <div class="concl-num" style="color:var(--crimson);">02 · Aprendizajes</div>
            <div class="concl-h">Por Qué Funcionó</div>
            <ul class="bullets">
              <li><strong>Evitar atajos falsos:</strong> ocultar la velocidad previa y reforzar situaciones difíciles con DAgger hizo que la red mire de verdad al láser.</li>
              <li><strong>Separar mapa y control:</strong> usar memoria espacial construida desde cero para buscar rodeos y nuestra red rápida para conducir resolvió los 4 laberintos.</li>
            </ul>
          </div>

          <div class="card">
            <div class="concl-num" style="color:var(--emerald);">03 · Futuro</div>
            <div class="concl-h">Salto Al Robot Físico</div>
            <ul class="bullets">
              <li><strong>Sensibilidad a errores de posición:</strong> en nuestras pruebas de estrés, si las ruedas patinan sin corrección el mapa en vivo se deforma al cabo de muchos metros.</li>
              <li><strong>Integración con SLAM real:</strong> conectar nuestro navegador con localización continua por láser para mantener el mapa alineado en el robot físico real.</li>
            </ul>
          </div>
        </div>
      </section>
    </main>

    <footer class="deck-footer">
      <div>Teclas: <span class="mono">←</span> <span class="mono">→</span> o <span class="mono">1–7</span> · <span class="mono">P</span> guía tiempos (&lt; 10 min) · <span class="mono">A</span> anexos técnicos Q&amp;A</div>
      <div class="presenter-bar mono" id="presenter-bar">Guía</div>
      <div style="display:flex;gap:10px;">
        <button class="btn" id="btn-prev">← Anterior</button>
        <button class="btn primary" id="btn-next">Siguiente →</button>
      </div>
    </footer>
  </div>

  <!-- Q&A ANNEX MODAL (Todo el detalle técnico por si pregunta el tribunal) -->
  <div class="modal" id="qa-modal">
    <div class="modal-panel">
      <div class="modal-head">
        <strong>Anexo Técnico para Preguntas (Métricas Exactas, Figuras y Vídeos 60 FPS)</strong>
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
          `La red convolucional completa el <strong>${Math.round(CTRLS.cnn.success_rate_pct)}% (${CTRLS.cnn.success_count} de ${CTRLS.cnn.episodes})</strong> de destinos aleatorios con <strong>${CTRLS.cnn.collision_count} colisiones</strong> en menos de 1 milisegundo.`;
        document.getElementById("s6-succ").textContent = `${Math.round(CTRLS.cnn.success_rate_pct)}%`;
      }
      if (SUMMARY.cnn && SUMMARY.cnn.id_grad_w_attr) {
        const sensorPct = SUMMARY.cnn.id_grad_w_attr.lidar_pct + SUMMARY.cnn.id_grad_w_attr.goal_pct;
        document.getElementById("s7-sensor-pct").textContent = `${Math.round(sensorPct)}%`;
      }

      const PRESENTER_GUIDE = [
        "Ponente 1 (Santiago) · 0:00–0:50 · Portada: presentación del proyecto y resultados clave",
        "Ponente 1 (Santiago) · 0:50–2:15 · Objetivo del proyecto y cómo funciona el Aprendizaje por Imitación",
        "Ponente 1 (Santiago) · 2:15–3:45 · Qué recibe nuestra IA (40 valores), red Conv1D y freno de seguridad",
        "Ponente 2 (Guillermo) · 3:45–5:10 · El atajo Causal Confusion y cómo lo corregimos",
        "Ponente 2 (Guillermo) · 5:10–6:35 · Demo en vivo: rutas nuevas y salida de trampas en U",
        "Ponente 3 (Tarón) · 6:35–8:00 · Evolución de las 5 versiones hasta superar laberintos",
        "Ponente 3 (Tarón) · 8:00–9:15 · Conclusiones, límites detectados y trabajo futuro"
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

        if (cur === 3 && s3MediaMode === "vid") pauseVideosExcept(document.getElementById("s3-vid"));
        else if (cur === 4 && s4Mode === "video") pauseVideosExcept(document.getElementById("s4-video"));
        else if (cur === 5 && s5Mode === "video") pauseVideosExcept(document.getElementById("s5-video"));
        else pauseVideosExcept(null);
      }

      dots.forEach(d => d.addEventListener("click", () => go(parseInt(d.dataset.slide, 10))));
      document.getElementById("btn-prev").addEventListener("click", () => go(cur - 1));
      document.getElementById("btn-next").addEventListener("click", () => go(cur === slides.length - 1 ? 0 : cur + 1));

      document.querySelectorAll(".s2-mode").forEach(b => b.addEventListener("click", () => {
        const mode = b.dataset.mode;
        document.querySelectorAll(".s2-mode").forEach(el => el.classList.toggle("active", el === b));
        document.getElementById("s2-diagram").style.display = mode === "diagram" ? "flex" : "none";
        document.getElementById("s2-fig").style.display = mode === "fig1" ? "block" : "none";
      }));

      document.querySelectorAll(".s3-arch-mode").forEach(b => b.addEventListener("click", () => {
        const mode = b.dataset.mode;
        document.querySelectorAll(".s3-arch-mode").forEach(el => el.classList.toggle("active", el === b));
        document.getElementById("s3-arch-diagram").style.display = mode === "diagram" ? "flex" : "none";
        document.getElementById("s3-arch-fig").style.display = mode === "fig5" ? "block" : "none";
      }));

      let s3MediaMode = "vid";
      document.querySelectorAll(".s3-media").forEach(b => b.addEventListener("click", () => {
        s3MediaMode = b.dataset.m;
        document.querySelectorAll(".s3-media").forEach(el => el.classList.toggle("active", el === b));
        const im = document.getElementById("s3-fig"), vid = document.getElementById("s3-vid");
        if (s3MediaMode === "vid") { im.style.display = "none"; vid.style.display = "block"; }
        else { vid.pause(); vid.style.display = "none"; im.style.display = "block"; }
      }));

      let s4Mode = "video";
      document.querySelectorAll("#s4-tabs .tab-btn").forEach(b => b.addEventListener("click", () => {
        s4Mode = b.dataset.mode;
        document.querySelectorAll("#s4-tabs .tab-btn").forEach(el => el.classList.toggle("active", el === b));
        const v = document.getElementById("s4-video"), im = document.getElementById("s4-fig");
        if (s4Mode === "video") { im.style.display = "none"; v.style.display = "block"; }
        else { v.pause(); v.style.display = "none"; im.style.display = "block"; }
      }));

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
        else if (e.key >= "1" && e.key <= String(slides.length)) go(parseInt(e.key, 10) - 1);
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
    print(f"OK {OUT_HTML} generado ({OUT_HTML.stat().st_size / 1024:.1f} KB · 7 Diapositivas claras < 10 min)")


if __name__ == "__main__":
    main()
