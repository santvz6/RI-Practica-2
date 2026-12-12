#!/usr/bin/env python3
"""Genera docs/guion_presentacion.pdf: guion oral corto y memorizable en 3 bloques (< 10 min)."""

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
      font-size: 10pt;
      line-height: 1.52;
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
    h1 { font-size: 16pt; font-weight: 800; letter-spacing: -0.02em; color: #0f172a; }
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
      padding: 10px 14px;
      margin-bottom: 11px;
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
      margin-bottom: 8px;
    }
    .slide-title { font-size: 10.3pt; font-weight: 700; color: #0f172a; }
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
      margin-bottom: 8px;
    }
    .speech p { margin-bottom: 6px; }
    .speech p:last-child { margin-bottom: 0; }
    .steps {
      list-style: none;
      margin: 6px 0;
      padding-left: 10px;
      border-left: 2.5px solid #bae6fd;
    }
    .steps li { margin-bottom: 4px; }
    .steps li:last-child { margin-bottom: 0; }
    .handoff {
      margin-top: 8px;
      padding-top: 6px;
      border-top: 1px dashed #cbd5e1;
      font-size: 9.4pt;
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
      <p>«Hola, somos Santiago, Guillermo y Tarón. Os presentamos nuestra práctica de navegación autónoma por imitación.</p>
      <p>Entrenamos una red neuronal en ROS 2 y Gazebo para conducir un robot imitando a un piloto experto.</p>
      <p>En resumen: nuestra red recibe 40 datos del láser y la meta, decide cómo moverse en menos de 1 milisegundo (frente a 36 milisegundos del sistema clásico) y consigue un 100% de éxito sin choques en sitios nuevos.»</p>
    </div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 2 · Objetivo e Imitación</span>
      <span class="slide-clock">0:45 – 1:55 (1 min 10 s)</span>
    </div>
    <div class="speech">
      <p>«Nuestro objetivo es evitar el navegador clásico, que necesita conocer el mapa antes y calcular rutas todo el rato. Queremos que el robot conduzca en mundos nuevos mirando solo su láser, rápido y sin chocar.</p>
      <p>Usamos aprendizaje por imitación. En vez de programar reglas a mano o aprender chocando, grabamos a un piloto experto y enseñamos a la red a copiar sus giros ante la misma vista.</p>
      <p>Lo hacemos en cuatro pasos:</p>
      <ul class="steps">
        <li><strong>1.</strong> Un experto recorre 206 rutas en Gazebo.</li>
        <li><strong>2.</strong> Quitamos choques y atascos, guardamos 34.855 instantes válidos y duplicamos las curvas en espejo izquierda-derecha.</li>
        <li><strong>3.</strong> Entrenamos la red y corregimos sus propios errores con DAgger.</li>
        <li><strong>4.</strong> La evaluamos conduciendo completamente sola.»</li>
      </ul>
    </div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 3 · Modelo de IA</span>
      <span class="slide-clock">1:55 – 3:05 (1 min 10 s)</span>
    </div>
    <div class="speech">
      <p>«¿Qué recibe la IA en cada instante? Exactamente 40 valores: 36 distancias del láser cada 10 grados alrededor, la distancia y el ángulo a la meta, y su velocidad del instante anterior.</p>
      <p>Usamos una red convolucional 1D circular de unos 81.000 parámetros. Es circular a propósito para no cortar los 360 grados por detrás del robot, sino conectar derecha e izquierda buscando pasillos libres. Con eso decide dos cosas: cuánto avanzar y cuánto girar.</p>
      <p>Al entrenar damos más peso al giro para trazar bien las curvas. Y en vivo añadimos un freno automático por si algo queda muy cerca delante.»</p>
    </div>
    <div class="handoff">«Pero al probar el primer modelo conduciendo solo pasó algo curioso. Os lo explica Guillermo.»</div>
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
    <div class="vid-cue">Vídeo automático en bucle · 17,5 s</div>
    <div class="speech">
      <p>«Gracias, Santiago. Al entrenar el primer modelo vimos algo raro: en los datos grabados el error era mínimo, pero al conducir solo, el robot ignoraba obstáculos nuevos.</p>
      <p>¿Por qué pasaba? Se llama confusión causal. Como la red también recibía su velocidad anterior, encontró un truco: en rectas casi siempre acierta copiando lo que ya hacía, y dejaba de mirar el láser.</p>
      <p>Para arreglarlo ocultamos esa velocidad previa el 85% de las veces al entrenar y grabamos rescates cerca de muros con DAgger.</p>
      <p>En el vídeo veis el resultado ya corregido: a la izquierda el robot esquiva obstáculos hasta la meta, y a la derecha veis que alrededor del 90% de cada giro sale del láser azul y la meta verde —llegando al 93% en el total de pruebas— frente a apenas un 10% de velocidad previa.»</p>
    </div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 5 · Demo En Vivo</span>
      <span class="slide-clock">4:40 – 6:10 (1 min 30 s)</span>
    </div>
    <div class="vid-cue">Vídeo automático en bucle · 12,0 s (2 pasadas = 24 s)</div>
    <div class="speech">
      <p>«Con ese fallo corregido, probamos la red en dos sitios que no había visto nunca.</p>
      <p>A la izquierda va por un campo de obstáculos nuevo. Completa cuatro metas seguidas con un 100% de éxito, 20 de 20, y cero choques en menos de 1 milisegundo.</p>
      <p>A la derecha aparece el límite de una red sin memoria en una trampa en U, cuando la meta queda detrás de una pared. La línea naranja es la red reactiva: solo ve el instante actual, no recuerda cómo salir y se frena.</p>
      <p>La línea azul es nuestra solución completa: arranca con el mapa en blanco, anota solo los muros que ve el láser al avanzar y marca puntos de rodeo para salir hacia la meta.»</p>
    </div>
    <div class="handoff">«Ahora Tarón os cuenta cómo evolucionamos cinco modelos hasta superar laberintos enteros.»</div>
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
    <div class="vid-cue">Vídeo automático en bucle · 25,5 s</div>
    <div class="speech">
      <p>«Gracias, Guillermo. En el vídeo veis el resultado final: cuatro laberintos largos en Gazebo 3D resueltos sin mapa previo y sin choques. Para llegar aquí probamos cinco modelos:</p>
      <ul class="steps">
        <li><strong>1. Red Densa:</strong> saca 97% en pruebas simples, pero no capta la forma continua alrededor del robot.</li>
        <li><strong>2. CNN Circular:</strong> sube al 98% y aguanta ruido fuerte en el láser, aunque sin memoria frena en las U.</li>
        <li><strong>3. Memoria GRU:</strong> recuerda giros recientes y sale más lejos, pero olvida pasillos largos.</li>
        <li><strong>4. Mapa Directo:</strong> intentó conducir mirando un mapa local dibujado y bajó al 85% por desvíos acumulados.</li>
        <li><strong>5. Mapa Vivo más CNN:</strong> separa mapa y control. El mapa recuerda muros para rodear y nuestra CNN rápida conduce. Así mantiene un 98% en 100 pruebas y supera los 4 laberintos de hasta 85 metros.»</li>
      </ul>
    </div>
  </div>

  <div class="slide-card">
    <div class="slide-bar">
      <span class="slide-title">Diapositiva 7 · Conclusiones</span>
      <span class="slide-clock">7:55 – 9:15 (1 min 20 s)</span>
    </div>
    <div class="speech">
      <p>«Para cerrar, tres conclusiones clave:</p>
      <ul class="steps">
        <li><strong>Resultados:</strong> todo corre en ROS 2 bajo 1 milisegundo, con 100% en 20 rutas nuevas, 98% en 100 escenarios y cero choques en 600 pruebas.</li>
        <li><strong>Aprendizajes:</strong> en imitación no basta medir el error en datos grabados, hay que probar en directo para evitar atajos; y separar mapa vivo y red rápida resuelve laberintos.</li>
        <li><strong>Futuro:</strong> si las ruedas patinan mucho sin corrección, el mapa en vivo se deforma con los metros. El siguiente paso para un robot físico real es conectarlo con SLAM por láser.</li>
      </ul>
      <p>Muchas gracias, quedamos atentos a vuestras preguntas.»</p>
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
