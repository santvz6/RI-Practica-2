#!/usr/bin/env python3
"""Genera docs/guion_presentacion.pdf con el guion cronometrado en 3 bloques iguales (< 10 min)."""

import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_PDF = PROJECT_ROOT / "docs" / "guion_presentacion.pdf"
TMP_HTML = PROJECT_ROOT / "docs" / "_tmp_guion.html"


HTML_SCRIPT = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <title>Guion de Exposición — Robótica Inteligente P2</title>
  <style>
    @page {
      size: A4;
      margin: 11mm 14mm 12mm 14mm;
      @bottom-right {
        content: "Página " counter(page) " de " counter(pages);
        font-family: "Inter", "Segoe UI", Arial, sans-serif;
        font-size: 8.5pt;
        color: #64748b;
      }
      @bottom-left {
        content: "Robótica Inteligente (33683) · Práctica 2 · Guion cronometrado (< 10 min)";
        font-family: "Inter", "Segoe UI", Arial, sans-serif;
        font-size: 8.5pt;
        color: #64748b;
      }
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: "Inter", "Segoe UI", Arial, sans-serif;
      color: #0f172a;
      font-size: 10pt;
      line-height: 1.48;
      background: #fff;
    }
    .header-box {
      border-bottom: 2.5px solid #0369a1;
      padding-bottom: 8px;
      margin-bottom: 10px;
    }
    .kicker {
      font-size: 8.2pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #0369a1;
      margin-bottom: 2px;
    }
    h1 {
      font-size: 17.5pt;
      font-weight: 800;
      letter-spacing: -0.02em;
      color: #0f172a;
      margin-bottom: 3px;
    }
    .subtitle {
      font-size: 9.4pt;
      color: #475569;
    }
    .summary-strip {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-bottom: 10px;
    }
    .stat-card {
      border: 1px solid #cbd5e1;
      border-radius: 7px;
      padding: 6px 9px;
      background: #f8fafc;
    }
    .stat-card .val { font-size: 11.5pt; font-weight: 800; color: #0369a1; }
    .stat-card .lbl { font-size: 7.8pt; color: #475569; margin-top: 1px; }

    h2 {
      font-size: 11pt;
      font-weight: 700;
      color: #0f172a;
      margin: 9px 0 5px;
      border-left: 4px solid #0369a1;
      padding-left: 8px;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 8.5pt;
      margin-bottom: 9px;
    }
    th, td {
      border: 1px solid #cbd5e1;
      padding: 4px 6.5px;
      text-align: left;
      vertical-align: middle;
    }
    th {
      background: #f1f5f9;
      color: #334155;
      font-weight: 700;
      font-size: 8.2pt;
      text-transform: uppercase;
    }
    .mono { font-family: "JetBrains Mono", "Consolas", monospace; font-size: 8.5pt; }
    .tag {
      display: inline-block;
      padding: 1.5px 6px;
      border-radius: 4px;
      font-size: 8pt;
      font-weight: 700;
    }
    .tag-s { background: #e0f2fe; color: #0369a1; }
    .tag-g { background: #fef3c7; color: #b45309; }
    .tag-t { background: #d1fae5; color: #047857; }
    .tag-v { background: #ffe4e6; color: #be123c; }

    .tips-box {
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-radius: 7px;
      padding: 9px 12px;
      font-size: 9pt;
      color: #334155;
    }
    .tips-box strong { color: #0f172a; }

    .page-break { page-break-before: always; break-before: page; }

    .speaker-banner {
      border-radius: 8px;
      padding: 8px 13px;
      margin-bottom: 9px;
      border: 1.5px solid;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
    }
    .sp-s { background: #f0f9ff; border-color: #7dd3fc; }
    .sp-g { background: #fffbeb; border-color: #fcd34d; }
    .sp-t { background: #ecfdf5; border-color: #6ee7b7; }
    .sp-title { font-size: 12.2pt; font-weight: 800; color: #0f172a; }
    .sp-meta { font-size: 8.6pt; font-weight: 700; color: #334155; white-space: nowrap; }

    .slide-block {
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      padding: 8px 12px;
      margin-bottom: 8px;
      break-inside: avoid;
      page-break-inside: avoid;
    }
    .slide-top {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      border-bottom: 1px solid #e2e8f0;
      padding-bottom: 4px;
      margin-bottom: 5px;
    }
    .slide-name { font-size: 10pt; font-weight: 700; color: #0f172a; }
    .slide-time { font-size: 8.3pt; font-weight: 700; color: #0369a1; white-space: nowrap; flex-shrink: 0; }

    .cue {
      background: #fff1f2;
      border-left: 3.5px solid #e11d48;
      padding: 4px 8px;
      margin: 4px 0 6px;
      font-size: 8.4pt;
      color: #881337;
      border-radius: 0 5px 5px 0;
    }
    .cue-screen {
      background: #f1f5f9;
      border-left: 3.5px solid #475569;
      padding: 4px 8px;
      margin: 4px 0 6px;
      font-size: 8.4pt;
      color: #334155;
      border-radius: 0 5px 5px 0;
    }
    .speech {
      font-size: 9.2pt;
      color: #0f172a;
      line-height: 1.43;
      text-align: left;
    }
    .speech p { margin-bottom: 4.5px; }
    .speech p:last-child { margin-bottom: 0; }
    .handoff {
      margin-top: 6px;
      padding-top: 5px;
      border-top: 1px dashed #cbd5e1;
      font-size: 8.8pt;
      font-style: italic;
      color: #0369a1;
      font-weight: 600;
    }

    .qa-box {
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      padding: 8px 12px;
      margin-top: 6px;
      background: #f8fafc;
      break-inside: avoid;
      page-break-inside: avoid;
    }
    .qa-box ul { padding-left: 15px; font-size: 8.4pt; color: #334155; line-height: 1.4; }
    .qa-box li { margin-bottom: 3px; }
  </style>
</head>
<body>

  <!-- ==================== PÁGINA 1: RESUMEN Y CRONOGRAMA ==================== -->
  <div class="header-box">
    <div class="kicker">Universidad de Alicante · Grado en Ingeniería en Inteligencia Artificial · Robótica Inteligente (33683)</div>
    <h1>Guion de Presentación: Navegación Autónoma por Imitación</h1>
    <div class="subtitle">Reparto equitativo en 3 partes iguales (3 min 05 s por integrante) · Incluye tiempos reales de los 3 vídeos · Duración total: 9 min 15 s (&lt; 10:00)</div>
  </div>

  <div class="summary-strip">
    <div class="stat-card">
      <div class="val">9 min 15 s</div>
      <div class="lbl">Duración total (45 s de margen)</div>
    </div>
    <div class="stat-card">
      <div class="val">3 min 05 s</div>
      <div class="lbl">Exactos por ponente (33,3%)</div>
    </div>
    <div class="stat-card">
      <div class="val">55,0 s vídeo</div>
      <div class="lbl">17,5 s + 12,0 s (×2) + 25,5 s</div>
    </div>
    <div class="stat-card">
      <div class="val">7 Diapositivas</div>
      <div class="lbl">Archivo: presentation_studio.html</div>
    </div>
  </div>

  <h2>1. Cronograma Exacto (Habla + Vídeos Medidos por Duración Real)</h2>
  <table>
    <thead>
      <tr>
        <th>Diap.</th>
        <th>Título en Pantalla</th>
        <th>Ponente</th>
        <th>Tramo</th>
        <th>Duración</th>
        <th>Vídeo Integrado y Reparto de Tiempo</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class="mono">1</td>
        <td>Portada</td>
        <td><span class="tag tag-s">Santiago (1)</span></td>
        <td class="mono">0:00 – 0:45</td>
        <td class="mono"><strong>0:45</strong></td>
        <td>Solo habla (~105 palabras). Apertura e impacto inicial.</td>
      </tr>
      <tr>
        <td class="mono">2</td>
        <td>Objetivo e Imitación</td>
        <td><span class="tag tag-s">Santiago (1)</span></td>
        <td class="mono">0:45 – 1:55</td>
        <td class="mono"><strong>1:10</strong></td>
        <td>Solo habla (~165 palabras). Qué resolvemos y 4 pasos de imitación.</td>
      </tr>
      <tr>
        <td class="mono">3</td>
        <td>Modelo de IA</td>
        <td><span class="tag tag-s">Santiago (1)</span></td>
        <td class="mono">1:55 – 3:05</td>
        <td class="mono"><strong>1:10</strong></td>
        <td>Solo habla (~165 palabras). 40 entradas, CNN 1D Circular y freno.</td>
      </tr>
      <tr>
        <td class="mono">4</td>
        <td>Causalidad</td>
        <td><span class="tag tag-g">Guillermo (2)</span></td>
        <td class="mono">3:05 – 4:40</td>
        <td class="mono"><strong>1:35</strong></td>
        <td><span class="tag tag-v">Vídeo 17,5 s</span> <code>robot_xai_neural_brain.mp4</code> corriendo en bucle mientras explica fallo y arreglo (~170 pal).</td>
      </tr>
      <tr>
        <td class="mono">5</td>
        <td>Demo En Vivo</td>
        <td><span class="tag tag-g">Guillermo (2)</span></td>
        <td class="mono">4:40 – 6:10</td>
        <td class="mono"><strong>1:30</strong></td>
        <td><span class="tag tag-v">Vídeo 12,0 s × 2</span> <code>robot_il_closed_loop_demo.mp4</code> (~24 s viendo 2 pasadas mientras comenta izq/der, ~160 pal).</td>
      </tr>
      <tr>
        <td class="mono">6</td>
        <td>Evolución</td>
        <td><span class="tag tag-t">Tarón (3)</span></td>
        <td class="mono">6:10 – 7:55</td>
        <td class="mono"><strong>1:45</strong></td>
        <td><span class="tag tag-v">Vídeo 25,5 s</span> <code>robot_multi_scenarios_parallel.mp4</code> entero mientras detalla las 5 arquitecturas (~200 pal).</td>
      </tr>
      <tr>
        <td class="mono">7</td>
        <td>Conclusiones</td>
        <td><span class="tag tag-t">Tarón (3)</span></td>
        <td class="mono">7:55 – 9:15</td>
        <td class="mono"><strong>1:20</strong></td>
        <td>Solo habla (~175 palabras). Resultados finales, límite odometría y SLAM.</td>
      </tr>
    </tbody>
  </table>

  <h2>2. Reparto Igualitario y Reglas de Control en Clase</h2>
  <table>
    <thead>
      <tr>
        <th>Integrante</th>
        <th>Rol y Diapositivas</th>
        <th>Tiempo Exacto</th>
        <th>Carga Oral + Vídeos</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Santiago Álvarez Geanta</strong> (Apertura)</td>
        <td>Presentación inicial · Diapositivas 1, 2 y 3</td>
        <td class="mono"><strong>3 min 05 s</strong></td>
        <td>435 palabras a ritmo natural (~140 pal/min) · 0 vídeos</td>
      </tr>
      <tr>
        <td><strong>Guillermo García Blázquez</strong></td>
        <td>Diagnóstico y Demo · Diapositivas 4 y 5</td>
        <td class="mono"><strong>3 min 05 s</strong></td>
        <td>330 palabras + pausa visual sobre vídeos de 17,5 s y 12,0 s (×2)</td>
      </tr>
      <tr>
        <td><strong>Tarón Sargsyan</strong> (Cierre)</td>
        <td>Evolución y Cierre · Diapositivas 6 y 7</td>
        <td class="mono"><strong>3 min 05 s</strong></td>
        <td>375 palabras + pausa visual sobre vídeo paralelo de 25,5 s</td>
      </tr>
    </tbody>
  </table>

  <div class="tips-box">
    <strong>Controles rápidos en <code>presentation_studio.html</code>:</strong>
    Usa flechas <span class="mono">←</span> / <span class="mono">→</span> o teclas <span class="mono">1–7</span> para cambiar de diapositiva.
    Pulsa <span class="mono">P</span> para mostrar arriba la barra privada con los tiempos de este guion.
    <strong>Importante con los vídeos:</strong> en Diapositivas 4, 5 y 6, pulsa <em>Play</em> nada más entrar en la diapositiva: los vídeos están en bucle continuo (<em>loop</em>) sin audio, así que hablas encima mientras el tribunal los ve en directo y se pausan automáticamente al pasar a la siguiente diapositiva. Si preguntan métricas exactas al final, pulsa <span class="mono">A</span> para abrir el anexo Q&amp;A.
  </div>

  <!-- ==================== PÁGINA 2: PARTE 1 — SANTIAGO ==================== -->
  <div class="page-break"></div>

  <div class="speaker-banner sp-s">
    <div>
      <div class="kicker" style="margin-bottom:1px;">Bloque 1 de 3 · Apertura (33,3%)</div>
      <div class="sp-title">SANTIAGO ÁLVAREZ GEANTA</div>
    </div>
    <div class="sp-meta mono">0:00 – 3:05 · 3 min 05 s · Diap. 1, 2 y 3</div>
  </div>

  <div class="slide-block">
    <div class="slide-top">
      <span class="slide-name">Diapositiva 1 · Portada: Navegación Autónoma por Imitación</span>
      <span class="slide-time mono">0:00 – 0:45 (45 s)</span>
    </div>
    <div class="cue-screen"><strong>En pantalla:</strong> Portada con los 3 indicadores clave y captura 3D de Gazebo Harmonic a la derecha.</div>
    <div class="speech">
      <p>«Buenos días. Somos Santiago, Guillermo y Tarón, y os vamos a presentar nuestra práctica de Robótica Inteligente sobre navegación autónoma mediante aprendizaje por imitación.</p>
      <p>En este proyecto hemos entrenado una red neuronal en ROS 2 y Gazebo capaz de conducir un robot y esquivar obstáculos imitando recorridos de un piloto experto. Como resumen de lo que hemos conseguido, nuestra red recibe únicamente 40 valores del sensor láser y la meta, y decide la velocidad de avance y giro en menos de un milisegundo —frente a los 36 milisegundos del sistema clásico— logrando un 100% de éxito y cero colisiones en escenarios nuevos sin conocer el mapa.»</p>
    </div>
  </div>

  <div class="slide-block">
    <div class="slide-top">
      <span class="slide-name">Diapositiva 2 · Objetivo del Proyecto y Aprendizaje por Imitación</span>
      <span class="slide-time mono">0:45 – 1:55 (1 min 10 s)</span>
    </div>
    <div class="cue-screen"><strong>En pantalla:</strong> 3 bloques explicativos a la izquierda y diagrama horario de 4 pasos a la derecha.</div>
    <div class="speech">
      <p>«Empezamos dejando claro nuestro objetivo. Un navegador clásico como Nav2 necesita un mapa previo y planificar rutas globales paso a paso. Nosotros buscábamos que el robot pudiera desplazarse en mundos nuevos solo mirando su láser en directo, en menos de un milisegundo y sin chocar.</p>
      <p>¿Por qué usar aprendizaje por imitación? Porque en vez de programar decenas de reglas manuales o hacer que el robot aprenda a base de chocarse por prueba y error, grabamos a un controlador experto resolviendo rutas y enseñamos a la red a imitar su decisión ante la misma lectura del láser.</p>
      <p>Tal como veis en los cuatro pasos de la derecha: primero, el piloto experto recorre 206 rutas reales en Gazebo. Segundo, limpiamos paradas y choques para quedarnos con 34.855 instantes válidos a diez muestras por segundo, dividimos por rutas completas para no hacer trampas y duplicamos las curvas en espejo izquierda-derecha. Tercero, entrenamos la red y la reforzamos corrigiendo sus propios desvíos con DAgger. Y cuarto, evaluamos el robot conduciendo completamente solo.»</p>
    </div>
  </div>

  <div class="slide-block">
    <div class="slide-top">
      <span class="slide-name">Diapositiva 3 · Qué Recibe Nuestra IA, Cómo Procesa y Cómo Conduce</span>
      <span class="slide-time mono">1:55 – 3:05 (1 min 10 s)</span>
    </div>
    <div class="cue-screen"><strong>En pantalla:</strong> Izquierda = entradas, CNN 1D Circular y entrenamiento; Derecha = flujo sensores → ruedas (&lt; 1 ms).</div>
    <div class="speech">
      <p>«Si abrimos el modelo para ver qué hay dentro, en cada ciclo recibe exactamente 40 valores: 36 distancias del láser repartidas cada 10 grados alrededor del robot, la distancia y el ángulo hasta la meta, y las velocidades de avance y giro que llevaba justo en el instante anterior.</p>
      <p>Para procesarlos usamos una red convolucional 1D circular de unos 81.000 parámetros. Elegimos convolución circular a propósito para analizar los 360 grados sin cortar artificialmente por detrás del robot entre el lado derecho y el izquierdo, detectando así pasillos libres y uniéndolos con la meta para sacar dos órdenes: cuánto avanzar y cuánto girar.</p>
      <p>Al entrenar damos más peso al error de giro para trazar bien las curvas y, en ejecución real en ROS 2, añadimos un freno automático de seguridad por si un obstáculo aparece demasiado cerca de frente.»</p>
    </div>
    <div class="handoff">Paso a Guillermo: «Sin embargo, cuando probamos nuestro primer modelo conduciendo solo surgió un fallo muy curioso; os lo explica Guillermo.»</div>
  </div>

  <!-- ==================== PÁGINA 3: PARTE 2 — GUILLERMO ==================== -->
  <div class="page-break"></div>

  <div class="speaker-banner sp-g">
    <div>
      <div class="kicker" style="margin-bottom:1px;">Bloque 2 de 3 · Diagnóstico y Demo (33,3%)</div>
      <div class="sp-title">GUILLERMO GARCÍA BLÁZQUEZ</div>
    </div>
    <div class="sp-meta mono">3:05 – 6:10 · 3 min 05 s · Diap. 4 y 5 (con 2 vídeos)</div>
  </div>

  <div class="slide-block">
    <div class="slide-top">
      <span class="slide-name">Diapositiva 4 · El Atajo Oculto (Causal Confusion) y Cómo lo Corregimos</span>
      <span class="slide-time mono">3:05 – 4:40 (1 min 35 s · Vídeo 17,5 s)</span>
    </div>
    <div class="cue"><strong>▶ ACCIÓN AL ENTRAR (3:05):</strong> Pulsa <strong>Play</strong> en <code>robot_xai_neural_brain.mp4</code> (dura <strong>17,5 s</strong> en bucle). Habla mientras corre y deja 3–4 s al final del primer ciclo para señalar las barras de atribución abajo al centro.</div>
    <div class="speech">
      <p>«Gracias, Santiago. Al entrenar el primer modelo vimos algo desconcertante: el error sobre los datos grabados era bajísimo, pero al poner el robot en simulación conduciendo solo, se desviaba un poco e ignoraba obstáculos nuevos.</p>
      <p>¿Qué estaba pasando? Lo que veis en este vídeo de diagnóstico en directo es un problema clásico llamado <em>Causal Confusion</em> o confusión causal. Como la red también recibía su propia velocidad del instante anterior, descubrió un atajo fácil: en el 90% de una ruta recta, copiar lo que ya estaba haciendo acierta casi siempre, así que la red aprendió a ignorar el sensor láser.</p>
      <p>Para obligarla a mirar el entorno hicimos dos cosas: primero, ocultar esa velocidad previa el 85% de las veces durante el entrenamiento; y segundo, grabar maniobras reales de recuperación con DAgger cuando la propia red se acercaba a las paredes. Como muestran las barras del diagnóstico, conseguimos que hoy el 93% de cada decisión salga directamente del láser y de la meta.»</p>
    </div>
  </div>

  <div class="slide-block">
    <div class="slide-top">
      <span class="slide-name">Diapositiva 5 · Conducción Sin Mapa y Cómo Escapa de Trampas en U</span>
      <span class="slide-time mono">4:40 – 6:10 (1 min 30 s · Vídeo 12,0 s × 2 ciclos)</span>
    </div>
    <div class="cue"><strong>▶ ACCIÓN AL ENTRAR (4:40):</strong> Pulsa <strong>Play</strong> en <code>robot_il_closed_loop_demo.mp4</code> (dura <strong>12,0 s</strong>). Deja correr <strong>2 bucles completos (24 s)</strong> mientras señalas primero el mapa izquierdo (0–12 s) y luego la trampa en U derecha (12–24 s).</div>
    <div class="speech">
      <p>«Con la causalidad ya corregida, pusimos el sistema a prueba en dos escenarios que no había visto nunca en entrenamiento, que es lo que estáis viendo ahora mismo en el vídeo en bucle cerrado.</p>
      <p>En el lado izquierdo tenéis un campo de obstáculos nuevo: nuestra red convolucional enlaza cuatro objetivos aleatorios seguidos y alcanza el 100%, 20 de 20 rutas exitosas con cero colisiones en menos de un milisegundo.</p>
      <p>Ahora bien, fijaos en el lado derecho, porque ahí aparece el límite de cualquier red puramente reactiva. Es un callejón cerrado con forma de U donde la meta queda justo detrás del muro frontal. La línea naranja representa la red sin memoria: al ver solo la fotografía actual del láser, intenta avanzar hacia la meta, choca visualmente con el muro y acaba frenándose atrapada.</p>
      <p>La línea azul cian es nuestra solución final: el robot arranca siempre con el mapa en blanco, va anotando únicamente los muros que ve su láser al moverse y marca puntos de rodeo para guiar a la red neuronal hasta salir de la trampa.»</p>
    </div>
    <div class="handoff">Paso a Tarón: «Os dejo ahora con Tarón, que explicará las cinco versiones que fuimos probando hasta resolver laberintos completos.»</div>
  </div>

  <!-- ==================== PÁGINA 4: PARTE 3 — TARÓN + BACKUP Q&A ==================== -->
  <div class="page-break"></div>

  <div class="speaker-banner sp-t">
    <div>
      <div class="kicker" style="margin-bottom:1px;">Bloque 3 de 3 · Evolución y Cierre (33,3%)</div>
      <div class="sp-title">TARÓN SARGSYAN</div>
    </div>
    <div class="sp-meta mono">6:10 – 9:15 · 3 min 05 s · Diap. 6 y 7 (con vídeo 25,5 s)</div>
  </div>

  <div class="slide-block">
    <div class="slide-top">
      <span class="slide-name">Diapositiva 6 · Evolución de Nuestras 5 Arquitecturas Hasta Superar Laberintos</span>
      <span class="slide-time mono">6:10 – 7:55 (1 min 45 s · Vídeo 25,5 s completo)</span>
    </div>
    <div class="cue"><strong>▶ ACCIÓN AL ENTRAR (6:10):</strong> Pulsa <strong>Play</strong> inmediatamente en <code>robot_multi_scenarios_parallel.mp4</code> (dura <strong>25,5 s</strong>). Mientras avanzan los 4 mundos en 2D y Gazebo 3D, señala una a una las 5 tarjetas de la derecha de arriba a abajo.</div>
    <div class="speech">
      <p>«Gracias, Guillermo. En esta diapositiva resumimos cómo evolucionó nuestra arquitectura en cinco generaciones hasta lograr lo que veis arriba a la izquierda en el vídeo: completar cuatro laberintos largos en Gazebo 3D sin conocerlos de antemano.</p>
      <p>Empezamos con la primera generación, una Red Densa básica: alcanza un 97% en 100 pruebas abiertas, pero al tratar los rayos del láser como números sueltos no capta la forma continua del entorno.</p>
      <p>En la segunda generación introdujimos la CNN Circular: sube al 98% en 100 escenarios y mantiene un 100% incluso metiendo ruido fuerte en el láser, pero sin memoria frena en trampas en U.</p>
      <p>Para dar memoria probamos una tercera versión con red recurrente GRU: recuerda giros recientes y sale más lejos de las U, pero olvida pasillos completos tras cientos de pasos. Y en la cuarta, Mapa Directo, la red intentaba conducir mirando un mapa local dibujado, bajando al 85% al acumular desvíos en rutas largas.</p>
      <p>Finalmente, la quinta generación —Mapa Vivo más CNN— separa las tareas: construye memoria espacial sobre un mapa en blanco para buscar rodeos y deja el control fino a nuestra CNN rápida. Así logra 98% en 100 pruebas y resuelve los 4 laberintos completos de hasta 85 metros con cero colisiones.»</p>
    </div>
  </div>

  <div class="slide-block">
    <div class="slide-top">
      <span class="slide-name">Diapositiva 7 · Conclusiones, Límites Detectados y Próximos Pasos</span>
      <span class="slide-time mono">7:55 – 9:15 (1 min 20 s)</span>
    </div>
    <div class="cue-screen"><strong>En pantalla:</strong> 3 tarjetas finales (01 Resultados · 02 Aprendizajes · 03 Futuro). No pulsar Q&amp;A salvo si el tribunal pregunta después.</div>
    <div class="speech">
      <p>«Para cerrar, tres conclusiones principales de la práctica.</p>
      <p>En resultados, hemos montado el flujo completo en ROS 2 desde la recolección limpia hasta la inferencia en directo en menos de un milisegundo, con un 100% de éxito en 20 rutas inéditas, un 98% en 100 escenarios aleatorios y cero colisiones en las 600 pruebas acumuladas.</p>
      <p>En aprendizajes, nos quedamos con dos lecciones clave: en imitación no basta mirar el error sobre datos grabados por culpa de atajos como la confusión causal, hay que validar siempre en bucle cerrado; y combinar memoria espacial viva con una política neuronal reactiva resuelve laberintos donde un modelo sin memoria falla.</p>
      <p>Por último, como límite honesto detectado en nuestras pruebas de estrés, si las ruedas del robot patinan mucho sin corrección de posición, el mapa construido en vivo se va deformando tras decenas de metros. Por eso el siguiente paso natural para llevarlo al robot físico real sería integrarlo con SLAM continuo por láser. Muchas gracias, y quedamos a vuestra disposición para cualquier pregunta.»</p>
    </div>
  </div>

  <div class="qa-box">
    <strong style="font-size:9.5pt;color:#0369a1;display:block;margin-bottom:4px;">CHULETA RÁPIDA DE PREGUNTAS DEL TRIBUNAL (PULSAR TECLA «A» EN LA PRESENTACIÓN)</strong>
    <ul>
      <li><strong>¿Cómo se grabaron las 206 rutas?</strong> 60 mundos aleatorios (8×8 m, semillas 200–259 disjuntas de test) × 6 intentos = 360 trayectorias de un controlador local experto a <strong>10 Hz</strong> (1 instante cada 0,1 s). Descartamos choques/timeouts y quedaron <strong>206 rutas = 34.855 instantes</strong>.</li>
      <li><strong>¿Qué hace exactamente el aumento en espejo?</strong> Con 50% de probabilidad al entrenar se reflejan los 36 rayos LiDAR izq↔der y se invierte el signo del ángulo a meta, del giro previo y del giro objetivo, eliminando sesgos laterales sin duplicar archivos en disco.</li>
      <li><strong>¿Qué añade DAgger y cuánto crece?</strong> Suelta la red ya entrenada a conducir en mundos nuevos (semillas 300–394) para que entre en sus propios apuros reales mientras el experto etiqueta qué giro correcto haría desde ahí; se agrega al dataset y se reentrena, subiendo de 206 a <strong>463 rutas (77.923 instantes)</strong>.</li>
      <li><strong>¿Hay trampa o data leakage?</strong> Cero: partición por rutas enteras (no por frames sueltos), velocidades previas estrictas de <code>t-1</code> y evaluación OOD en mundos con semillas completamente distintas.</li>
    </ul>
  </div>

</body>
</html>
"""


def main() -> None:
    TMP_HTML.write_text(HTML_SCRIPT, encoding="utf-8")
    try:
        subprocess.run(
            [
                "/usr/bin/google-chrome",
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--print-to-pdf={OUT_PDF}",
                f"file://{TMP_HTML.resolve()}",
            ],
            check=True,
        )
    finally:
        if TMP_HTML.exists():
            TMP_HTML.unlink()

    print(f"OK {OUT_PDF} generado ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
