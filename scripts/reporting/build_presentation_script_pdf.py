#!/usr/bin/env python3
"""Genera docs/guion_presentacion.pdf: guion puro cronometrado en 3 bloques iguales (< 10 min)."""

import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_PDF = PROJECT_ROOT / "docs" / "guion_presentacion.pdf"
TMP_HTML = PROJECT_ROOT / "docs" / "_tmp_guion.html"


HTML_SCRIPT = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <title>Guion — Navegación Autónoma por Imitación</title>
  <style>
    @page {
      size: A4;
      margin: 13mm 15mm;
      @bottom-right {
        content: "Página " counter(page) " de " counter(pages);
        font-family: "Inter", "Segoe UI", Arial, sans-serif;
        font-size: 8.5pt;
        color: #64748b;
      }
      @bottom-left {
        content: "Robótica Inteligente (33683) · Guion (9 min 15 s)";
        font-family: "Inter", "Segoe UI", Arial, sans-serif;
        font-size: 8.5pt;
        color: #64748b;
      }
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: "Inter", "Segoe UI", Arial, sans-serif;
      color: #0f172a;
      font-size: 9.8pt;
      line-height: 1.5;
      background: #fff;
    }
    .doc-head {
      border-bottom: 2px solid #0369a1;
      padding-bottom: 8px;
      margin-bottom: 12px;
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      gap: 12px;
    }
    h1 { font-size: 16.5pt; font-weight: 800; letter-spacing: -0.02em; color: #0f172a; }
    .doc-meta { font-size: 8.8pt; color: #475569; margin-top: 2px; }
    .total-pill {
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 8.8pt;
      font-weight: 700;
      color: #0369a1;
      background: #e0f2fe;
      padding: 4px 10px;
      border-radius: 6px;
      white-space: nowrap;
    }

    .page-break { page-break-before: always; break-before: page; }

    .speaker-head {
      border-radius: 8px;
      padding: 8px 13px;
      margin-bottom: 10px;
      border: 1.5px solid;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .sp-s { background: #f0f9ff; border-color: #7dd3fc; }
    .sp-g { background: #fffbeb; border-color: #fcd34d; }
    .sp-t { background: #ecfdf5; border-color: #6ee7b7; }
    .sp-name { font-size: 12pt; font-weight: 800; color: #0f172a; }
    .sp-time { font-family: "JetBrains Mono", "Consolas", monospace; font-size: 8.8pt; font-weight: 700; color: #334155; }

    .slide-card {
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      padding: 10px 13px;
      margin-bottom: 10px;
      break-inside: avoid;
      page-break-inside: avoid;
    }
    .slide-bar {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 10px;
      border-bottom: 1px solid #e2e8f0;
      padding-bottom: 4px;
      margin-bottom: 7px;
    }
    .slide-title { font-size: 10.2pt; font-weight: 700; color: #0f172a; }
    .slide-clock {
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 8.4pt;
      font-weight: 700;
      color: #0369a1;
      white-space: nowrap;
    }
    .vid-cue {
      display: inline-block;
      background: #fff1f2;
      color: #be123c;
      border: 1px solid #fecdd3;
      border-radius: 5px;
      padding: 2px 8px;
      font-size: 8.3pt;
      font-weight: 700;
      margin-bottom: 7px;
    }
    .speech p { margin-bottom: 6px; }
    .speech p:last-child { margin-bottom: 0; }
    .handoff {
      margin-top: 7px;
      padding-top: 6px;
      border-top: 1px dashed #cbd5e1;
      font-size: 9.2pt;
      font-style: italic;
      color: #0369a1;
      font-weight: 600;
    }
  </style>
</head>
<body>

  <!-- ==================== PÁGINA 1: SANTIAGO ==================== -->
  <div class="doc-head">
    <div>
      <h1>Guion de Presentación — Navegación Autónoma por Imitación</h1>
      <div class="doc-meta">3 partes iguales de 3 min 05 s · Santiago (0:00–3:05) · Guillermo (3:05–6:10) · Tarón (6:10–9:15)</div>
    </div>
    <div class="total-pill">Total: 9 min 15 s (&lt; 10:00)</div>
  </div>

  <div class="speaker-head sp-s">
    <div class="sp-name">1 · SANTIAGO</div>
    <div class="sp-time">0:00 – 3:05 (3 min 05 s) · Diapositivas 1, 2 y 3</div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 1 · Portada</span>
      <span class="slide-clock">0:00 – 0:45 (45 s)</span>
    </div>
    <div class="speech">
      <p>«Buenos días. Somos Santiago, Guillermo y Tarón, y os vamos a presentar nuestra práctica de Robótica Inteligente sobre navegación autónoma mediante aprendizaje por imitación.</p>
      <p>En este proyecto hemos entrenado una red neuronal en ROS 2 y Gazebo capaz de conducir un robot y esquivar obstáculos imitando recorridos de un piloto experto. En resumen, nuestra red recibe únicamente 40 valores del láser y la meta, decide el avance y el giro en menos de un milisegundo —frente a los 36 milisegundos del sistema clásico— y logra un 100% de éxito sin colisiones en escenarios nuevos sin mapa.»</p>
    </div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 2 · Objetivo e Imitación</span>
      <span class="slide-clock">0:45 – 1:55 (1 min 10 s)</span>
    </div>
    <div class="speech">
      <p>«Nuestro objetivo era sustituir la navegación clásica —que depende de un mapa previo y de planificar rutas globales paso a paso— por un sistema capaz de moverse en entornos nuevos solo mirando su láser en directo, en menos de un milisegundo y sin chocar.</p>
      <p>Para lograrlo usamos aprendizaje por imitación: en lugar de programar reglas a mano o hacer que el robot aprenda a golpes por prueba y error, grabamos a un controlador experto resolviendo rutas y enseñamos a la red a copiar sus decisiones ante la misma lectura del láser.</p>
      <p>El proceso sigue cuatro pasos: primero, el piloto experto recorre 206 rutas reales en Gazebo. Segundo, limpiamos paradas y choques para quedarnos con 34.855 instantes válidos, dividimos por rutas completas y duplicamos las curvas en espejo izquierda-derecha. Tercero, entrenamos la red corrigiendo sus propios errores con DAgger. Y cuarto, evaluamos el robot conduciendo completamente solo.»</p>
    </div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 3 · Modelo de IA</span>
      <span class="slide-clock">1:55 – 3:05 (1 min 10 s)</span>
    </div>
    <div class="speech">
      <p>«Si miramos dentro del modelo, en cada ciclo recibe 40 valores: 36 distancias del láser repartidas cada 10 grados alrededor del robot, la distancia y el ángulo hacia la meta, y las velocidades de avance y giro del instante anterior.</p>
      <p>Procesamos estas entradas con una red convolucional 1D circular de 81.154 parámetros. La hicimos circular para analizar los 360 grados sin cortar por detrás del robot entre derecha e izquierda, detectando huecos libres y uniéndolos con la meta para sacar dos órdenes: avance y giro.</p>
      <p>Al entrenar damos más peso al error de giro para trazar bien las curvas y, ya en ejecución real, añadimos un freno automático de seguridad frente a obstáculos frontales.»</p>
    </div>
    <div class="handoff">«Sin embargo, al probar nuestro primer modelo conduciendo solo surgió un fallo muy curioso; os lo explica Guillermo.»</div>
  </div>

  <!-- ==================== PÁGINA 2: GUILLERMO ==================== -->
  <div class="page-break"></div>

  <div class="speaker-head sp-g">
    <div class="sp-name">2 · GUILLERMO</div>
    <div class="sp-time">3:05 – 6:10 (3 min 05 s) · Diapositivas 4 y 5 (con vídeos)</div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 4 · Causalidad</span>
      <span class="slide-clock">3:05 – 4:40 (1 min 35 s)</span>
    </div>
    <div class="vid-cue">▶ Play vídeo al entrar (dura 17,5 s en bucle)</div>
    <div class="speech">
      <p>«Gracias, Santiago. Cuando entrenamos el primer modelo ocurrió algo inesperado: el error sobre los datos grabados era muy bajo, pero al poner el robot en simulación conduciendo solo, se desviaba un poco e ignoraba obstáculos nuevos.</p>
      <p>Lo que veis en el vídeo de diagnóstico es un problema conocido como <em>Causal Confusion</em> o confusión causal. Como la red también recibía su propia velocidad anterior, encontró un atajo: en la mayor parte de una trayectoria recta basta con repetir lo que ya estaba haciendo, así que dejó de prestar atención al láser.</p>
      <p>Para forzarla a mirar el entorno hicimos dos cambios: ocultar esa velocidad previa el 85% de las veces durante el entrenamiento y grabar maniobras de recuperación con DAgger cuando la propia red se acercaba a las paredes. Como muestran las barras del vídeo, hoy el 93% de su decisión sale directamente del láser y la meta.»</p>
    </div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 5 · Demo En Vivo</span>
      <span class="slide-clock">4:40 – 6:10 (1 min 30 s)</span>
    </div>
    <div class="vid-cue">▶ Play vídeo al entrar (dura 12,0 s · dejar 2 pasadas = 24 s)</div>
    <div class="speech">
      <p>«Con ese problema corregido, probamos la red en escenarios totalmente inéditos, que es lo que veis ahora en el vídeo.</p>
      <p>A la izquierda tenéis un campo de obstáculos nuevo: la red convolucional encadena metas aleatorias y alcanza un 100%, 20 de 20 rutas exitosas con cero colisiones en menos de un milisegundo.</p>
      <p>A la derecha aparece el límite de una red puramente reactiva frente a un callejón cerrado en forma de U, donde la meta queda justo detrás del muro frontal. La línea naranja es la red sin memoria: al ver solo el instante actual, no recuerda cómo rodear y acaba frenándose frente a la pared.</p>
      <p>La línea azul cian es nuestra solución completa: el robot arranca con el mapa en blanco, va anotando únicamente los muros que detecta su láser y marca puntos de rodeo para guiar a la red neuronal hasta escapar hacia la meta.»</p>
    </div>
    <div class="handoff">«Os dejo ahora con Tarón, que os mostrará la evolución completa de nuestras arquitecturas hasta superar laberintos.»</div>
  </div>

  <!-- ==================== PÁGINA 3: TARÓN ==================== -->
  <div class="page-break"></div>

  <div class="speaker-head sp-t">
    <div class="sp-name">3 · TARÓN</div>
    <div class="sp-time">6:10 – 9:15 (3 min 05 s) · Diapositivas 6 y 7 (con vídeo)</div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 6 · Evolución</span>
      <span class="slide-clock">6:10 – 7:55 (1 min 45 s)</span>
    </div>
    <div class="vid-cue">▶ Play vídeo al entrar (dura 25,5 s completos)</div>
    <div class="speech">
      <p>«Gracias, Guillermo. Aquí resumimos las cinco generaciones que desarrollamos hasta lograr lo que estáis viendo en el vídeo de la izquierda: completar cuatro laberintos largos en Gazebo 3D sin mapa previo y con cero colisiones.</p>
      <p>Empezamos con una Red Densa básica, que logra un 97% en 100 pruebas abiertas pero no capta la forma circular del entorno.</p>
      <p>Con la CNN Circular subimos al 98% —y al 100% incluso con ruido fuerte en el láser— aunque sin memoria sigue frenando en trampas en U.</p>
      <p>Probamos entonces una memoria recurrente GRU, que sale más lejos de las U pero olvida pasillos tras cientos de pasos; y un modelo de Mapa Directo, que bajó al 85% por acumular desvíos en rutas largas.</p>
      <p>Finalmente, Mapa Vivo más CNN separa las tareas: anota los muros descubiertos para planificar el rodeo y deja el control fino a la CNN rápida. Así mantiene un 98% en 100 pruebas y completa los 4 laberintos de hasta 85 metros.»</p>
    </div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 7 · Conclusiones</span>
      <span class="slide-clock">7:55 – 9:15 (1 min 20 s)</span>
    </div>
    <div class="speech">
      <p>«Para terminar, resumimos tres ideas principales.</p>
      <p>En resultados, hemos completado todo el sistema en ROS 2 bajo el milisegundo por ciclo, con 100% en 20 rutas nuevas, 98% en 100 escenarios inéditos y cero colisiones en las 600 pruebas acumuladas.</p>
      <p>En aprendizajes, comprobamos que medir solo el error sobre datos grabados engaña por culpa de la confusión causal —hay que validar siempre conduciendo en directo— y que separar memoria espacial viva y control neuronal rápido resuelve laberintos complejos.</p>
      <p>Por último, en nuestras pruebas de estrés detectamos que, si las ruedas patinan mucho sin corrección, el mapa en vivo se deforma al cabo de muchos metros; por eso el siguiente paso para llevarlo al robot físico real será integrarlo con localización SLAM continua por láser. Muchas gracias, quedamos a vuestra disposición para cualquier pregunta.»</p>
    </div>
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
