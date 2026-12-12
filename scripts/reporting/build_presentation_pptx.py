#!/usr/bin/env python3
"""
Genera docs/presentacion_tablet.pptx (16:9 widescreen) replicando todas las funcionalidades
de presentation_studio.html para tablets (PowerPoint iPad/Android, Keynote, Google Slides):
  - 7 diapositivas principales idénticas en diseño, textos y datos reales de studio_data.json
  - Barra superior interactiva (1..7) y botones Anterior / Siguiente con hipervínculos internos
  - Vídeos MP4 embebidos con reproducción automática y bucle infinito (OOXML delay=0, repeatCount=indefinite)
  - Botón "Anexos Q&A" -> Tabla comparativa OOD completa + 9 figuras + 2 vídeos extra (Slides 8..13)
  - Notas del orador con guion cronometrado exacto (< 10 min) para Santiago, Guillermo y Taron
"""

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lxml import etree
from PIL import Image
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
STUDIO_JSON = PROJECT_ROOT / "data" / "analysis" / "studio_data.json"
HTML_STUDIO = PROJECT_ROOT / "docs" / "presentation_studio.html"
FIGURES_DIR = PROJECT_ROOT / "docs" / "figures"
OUT_PPTX = PROJECT_ROOT / "docs" / "presentacion_tablet.pptx"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
FONT = "Arial"

# Paleta idéntica a presentation_studio.html
C_BG = RGBColor(0xF4, 0xF7, 0xFA)
C_PAPER = RGBColor(0xFF, 0xFF, 0xFF)
C_INK = RGBColor(0x0F, 0x17, 0x2A)
C_SEC = RGBColor(0x33, 0x41, 0x55)
C_MUT = RGBColor(0x64, 0x74, 0x8B)
C_LINE = RGBColor(0xCB, 0xD5, 0xE1)
C_LINE_SOFT = RGBColor(0xE2, 0xE8, 0xF0)

C_BLUE = RGBColor(0x03, 0x69, 0xA1)
C_BLUE_BG = RGBColor(0xE0, 0xF2, 0xFE)
C_BLUE_BD = RGBColor(0x7D, 0xD3, 0xFC)

C_EMERALD = RGBColor(0x04, 0x78, 0x57)
C_EMERALD_BG = RGBColor(0xD1, 0xFA, 0xE5)
C_EMERALD_BD = RGBColor(0x6E, 0xE7, 0xB7)

C_AMBER = RGBColor(0xB4, 0x53, 0x09)
C_AMBER_BG = RGBColor(0xFE, 0xF3, 0xC7)

C_CRIMSON = RGBColor(0xBE, 0x12, 0x3C)
C_PURPLE = RGBColor(0x6B, 0x21, 0xA8)
C_PURPLE_BG = RGBColor(0xF3, 0xE8, 0xFD)
C_DARK = RGBColor(0x0D, 0x11, 0x17)

NAV_LABELS = [
    "1. Portada",
    "2. Objetivo e Imitación",
    "3. Modelo de IA",
    "4. Causalidad",
    "5. Demo En Vivo",
    "6. Evolución",
    "7. Conclusiones",
]

SPEAKER_NOTES = [
    (
        "PONENTE 1: SANTIAGO (0:00 – 0:45 · 45 s)\n\n"
        "«Hola, somos Santiago, Guillermo y Taron. Os presentamos nuestra práctica de navegación autónoma por imitación.\n"
        "Entrenamos una red neuronal en ROS 2 y Gazebo para conducir un robot imitando a un piloto experto.\n"
        "En resumen: nuestra red recibe 40 datos del láser y la meta, decide cómo moverse en menos de 1 milisegundo "
        "(frente a 36 milisegundos del sistema clásico) y consigue un 100% de éxito sin choques en sitios nuevos.»"
    ),
    (
        "PONENTE 1: SANTIAGO (0:45 – 1:55 · 1 min 10 s)\n\n"
        "«Nuestro objetivo es evitar el navegador clásico, que necesita conocer el mapa antes y calcular rutas todo el rato. "
        "Queremos que el robot conduzca en mundos nuevos mirando solo su láser, rápido y sin chocar.\n"
        "Usamos aprendizaje por imitación. En vez de programar reglas a mano o aprender chocando, grabamos a un piloto "
        "experto y enseñamos a la red a copiar sus giros ante la misma vista.\n"
        "Lo hacemos en cuatro pasos:\n"
        "1. Un experto recorre 206 rutas en Gazebo.\n"
        "2. Quitamos choques y atascos, guardamos 34.855 instantes válidos y duplicamos las curvas en espejo izquierda-derecha.\n"
        "3. Entrenamos la red y corregimos sus propios errores con DAgger.\n"
        "4. La evaluamos conduciendo completamente sola.»"
    ),
    (
        "PONENTE 1: SANTIAGO (1:55 – 3:05 · 1 min 10 s)\n\n"
        "«¿Qué recibe la IA en cada instante? Exactamente 40 valores: 36 distancias del láser cada 10 grados alrededor, "
        "la distancia y el ángulo a la meta, y su velocidad del instante anterior.\n"
        "Usamos una red convolucional 1D circular de unos 81.000 parámetros. Es circular a propósito para no cortar los "
        "360 grados por detrás del robot, sino conectar derecha e izquierda buscando pasillos libres. Con eso decide dos "
        "cosas: cuánto avanzar y cuánto girar.\n"
        "Al entrenar damos más peso al giro para trazar bien las curvas. Y en vivo añadimos un freno automático por si algo queda muy cerca delante.»\n\n"
        "Paso a Guillermo: «Pero al probar el primer modelo conduciendo solo pasó algo curioso. Os lo explica Guillermo.»"
    ),
    (
        "PONENTE 2: GUILLERMO (3:05 – 4:40 · 1 min 35 s · Vídeo automático 17,5 s)\n\n"
        "«Gracias, Santiago. Al entrenar el primer modelo vimos algo raro: en los datos grabados el error era mínimo, "
        "pero al conducir solo, el robot ignoraba obstáculos nuevos.\n"
        "¿Por qué pasaba? Se llama confusión causal. Como la red también recibía su velocidad anterior, encontró un truco: "
        "en rectas casi siempre acierta copiando lo que ya hacía, y dejaba de mirar el láser.\n"
        "Para arreglarlo ocultamos esa velocidad previa el 85% de las veces al entrenar y grabamos rescates cerca de muros con DAgger.\n"
        "En el vídeo veis el resultado ya corregido: a la izquierda el robot esquiva obstáculos hasta la meta, y a la derecha "
        "veis que alrededor del 90% de cada giro sale del láser azul y la meta verde —llegando al 93% en el total de pruebas— "
        "frente a apenas un 10% de velocidad previa.»"
    ),
    (
        "PONENTE 2: GUILLERMO (4:40 – 6:10 · 1 min 30 s · Vídeo automático 12,0 s × 2)\n\n"
        "«Con ese fallo corregido, probamos la red en dos sitios que no había visto nunca.\n"
        "A la izquierda va por un campo de obstáculos nuevo. Completa cuatro metas seguidas con un 100% de éxito, 20 de 20, "
        "y cero choques en menos de 1 milisegundo.\n"
        "A la derecha aparece el límite de una red sin memoria en una trampa en U, cuando la meta queda detrás de una pared. "
        "La línea naranja es la red reactiva: solo ve el instante actual, no recuerda cómo salir y se frena.\n"
        "La línea azul es nuestra solución completa: arranca con el mapa en blanco, anota solo los muros que ve el láser al "
        "avanzar y marca puntos de rodeo para salir hacia la meta.»\n\n"
        "Paso a Taron: «Ahora Taron os cuenta cómo evolucionamos cinco modelos hasta superar laberintos enteros.»"
    ),
    (
        "PONENTE 3: TARON (6:10 – 7:55 · 1 min 45 s · Vídeo automático 25,5 s)\n\n"
        "«Gracias, Guillermo. En el vídeo veis el resultado final: cuatro laberintos largos en Gazebo 3D resueltos sin mapa "
        "previo y sin choques. Para llegar aquí probamos cinco modelos:\n"
        "1. Red Densa: saca 97% en pruebas simples, pero no capta la forma continua alrededor del robot.\n"
        "2. CNN Circular: sube al 98% y aguanta ruido fuerte en el láser, aunque sin memoria frena en las U.\n"
        "3. Memoria GRU: recuerda giros recientes y sale más lejos, pero olvida pasillos largos.\n"
        "4. Mapa Directo: intentó conducir mirando un mapa local dibujado y bajó al 85% por desvíos acumulados.\n"
        "5. Mapa Vivo más CNN: separa mapa y control. El mapa recuerda muros para rodear y nuestra CNN rápida conduce. "
        "Así mantiene un 98% en 100 pruebas y supera los 4 laberintos de hasta 85 metros.»"
    ),
    (
        "PONENTE 3: TARON (7:55 – 9:15 · 1 min 20 s)\n\n"
        "«Para cerrar, tres conclusiones clave:\n"
        "Resultados: todo corre en ROS 2 bajo 1 milisegundo, con 100% en 20 rutas nuevas, 98% en 100 escenarios y cero choques en 600 pruebas.\n"
        "Aprendizajes: en imitación no basta medir el error en datos grabados, hay que probar en directo para evitar atajos; "
        "y separar mapa vivo y red rápida resuelve laberintos.\n"
        "Futuro: si las ruedas patinan mucho sin corrección, el mapa en vivo se deforma con los metros. El siguiente paso para "
        "un robot físico real es conectarlo con SLAM por láser.\n"
        "Muchas gracias, quedamos atentos a vuestras preguntas.»"
    ),
]


def _render_svgs_and_posters(tmp_dir: Path) -> Dict[str, Path]:
    """Extrae los 2 SVG del HTML a PNG nítidos y genera pósters para vídeos sin portada PNG."""
    html_txt = HTML_STUDIO.read_text(encoding="utf-8")
    svgs = re.findall(r"<svg\b[^>]*>.*?</svg>", html_txt, flags=re.DOTALL)
    if len(svgs) < 2:
        raise RuntimeError(f"Esperaba al menos 2 SVGs en {HTML_STUDIO}, encontrados {len(svgs)}")

    svg2_png = tmp_dir / "svg_slide2.png"
    svg3_png = tmp_dir / "svg_slide3.png"

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        page = b.new_page(viewport={"width": 1280, "height": 590}, device_scale_factor=2)
        for svg_markup, out_png in [(svgs[0], svg2_png), (svgs[1], svg3_png)]:
            page.set_content(
                f"<html><body style='margin:0;background:transparent;display:flex;align-items:center;justify-content:center;'>"
                f"<div style='width:1280px;height:590px;'>{svg_markup.replace('<svg ', '<svg style=\"width:100%;height:100%;\" ', 1)}</div>"
                f"</body></html>"
            )
            page.locator("svg").screenshot(path=str(out_png), omit_background=True)
        b.close()

    posters = {"svg2": svg2_png, "svg3": svg3_png}
    for key, vid_name, sec in [
        ("p_xai", "robot_xai_neural_brain.mp4", "2.0"),
        ("p_il", "robot_il_closed_loop_demo.mp4", "2.0"),
        ("p_gaunt", "robot_extreme_gauntlet.mp4", "4.0"),
        ("p_wh", "robot_navigation_warehouse.mp4", "2.0"),
    ]:
        out_p = tmp_dir / f"{key}.png"
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", sec,
                "-i", str(FIGURES_DIR / vid_name),
                "-frames:v", "1", str(out_p),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        posters[key] = out_p
    return posters


def _set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(slide, left, top, width, height, fill_rgb: Optional[RGBColor] = None,
              line_rgb: Optional[RGBColor] = None, line_pt: float = 1.0, radius: bool = False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, left, top, width, height)
    if radius and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.04
    if fill_rgb is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_rgb
    else:
        shp.fill.background()
    if line_rgb is not None:
        shp.line.color.rgb = line_rgb
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    return shp


def _add_textbox(slide, left, top, width, height, text: str = "", font_size: float = 12,
                 color: RGBColor = C_INK, bold: bool = False, align=PP_ALIGN.LEFT,
                 valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = text
        r.font.name = FONT
        r.font.size = Pt(font_size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def _add_btn(slide, left, top, width, height, text: str, fill_rgb: RGBColor, text_rgb: RGBColor,
             line_rgb: Optional[RGBColor] = None, font_size: float = 10.5, bold: bool = True,
             target_slide=None):
    shp = _add_rect(slide, left, top, width, height, fill_rgb=fill_rgb, line_rgb=line_rgb, line_pt=1.0, radius=True)
    if len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.16
    tf = shp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = text_rgb
    if target_slide is not None:
        shp.click_action.target_slide = target_slide
    return shp


def _add_picture_fit(slide, img_path: Path, box_l, box_t, box_w, box_h) -> None:
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / max(1, ih)
    box_ratio = box_w / max(1, box_h)
    if ratio > box_ratio:
        w = box_w
        h = int(box_w / ratio)
    else:
        h = box_h
        w = int(box_h * ratio)
    l = box_l + (box_w - w) // 2
    t = box_t + (box_h - h) // 2
    slide.shapes.add_picture(str(img_path), l, t, width=w, height=h)


def _add_autoplay_loop_movie(slide, vid_path: Path, poster_path: Path, box_l, box_t, box_w, box_h) -> None:
    """Embebe vídeo MP4 con tamaño 16:9 ajustado y configura autoplay + bucle OOXML."""
    # Contenedor oscuro
    _add_rect(slide, box_l, box_t, box_w, box_h, fill_rgb=C_DARK, line_rgb=C_LINE, line_pt=1.0, radius=True)
    pad = Inches(0.06)
    avail_w = box_w - 2 * pad
    avail_h = box_h - 2 * pad
    ratio = 16.0 / 9.0
    if avail_w / max(1, avail_h) > ratio:
        vh = avail_h
        vw = int(avail_h * ratio)
    else:
        vw = avail_w
        vh = int(avail_w / ratio)
    vl = box_l + (box_w - vw) // 2
    vt = box_t + (box_h - vh) // 2

    slide.shapes.add_movie(
        str(vid_path), vl, vt, vw, vh,
        poster_frame_image=str(poster_path),
        mime_type="video/mp4",
    )

    # Parchear OOXML <p:timing> para arranque automático al abrir diapositiva + bucle infinito silenciado
    p_ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
    for media_node in slide._element.findall(f".//{{{p_ns}}}cMediaNode"):
        media_node.set("mute", "1")
        ctn = media_node.find(f"{{{p_ns}}}cTn")
        if ctn is not None:
            ctn.set("repeatCount", "indefinite")
            for cond in ctn.findall(f".//{{{p_ns}}}cond"):
                if cond.get("delay") == "indefinite":
                    cond.set("delay", "0")


def _add_deck_chrome(slide, active_idx: int, main_slides: List, is_annex: bool = False,
                     annex_home=None, conclusions_slide=None) -> None:
    """Añade cabecera interactiva (7 pestañas navegables) y pie de navegación inferior."""
    # Barra superior blanca
    _add_rect(slide, 0, Inches(0.04), SLIDE_W, Inches(0.46), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, line_pt=0.75)
    # Track y progreso arriba
    _add_rect(slide, 0, 0, SLIDE_W, Inches(0.045), fill_rgb=C_LINE_SOFT)
    prog_frac = 1.0 if is_annex else (active_idx + 1) / len(main_slides)
    _add_rect(slide, 0, 0, int(SLIDE_W * prog_frac), Inches(0.045), fill_rgb=C_BLUE)

    _add_textbox(slide, Inches(0.32), Inches(0.09), Inches(3.25), Inches(0.34),
                 "Robótica Inteligente (33683) · Práctica 2", font_size=10.5, color=C_SEC, bold=True, valign=MSO_ANCHOR.MIDDLE)

    # 7 botones de pestañas navegables centrados
    tab_x = Inches(3.62)
    tab_widths = [Inches(0.95), Inches(1.62), Inches(1.18), Inches(1.12), Inches(1.24), Inches(1.05), Inches(1.26)]
    for i, (lbl, tw) in enumerate(zip(NAV_LABELS, tab_widths)):
        is_act = (not is_annex) and (i == active_idx)
        _add_btn(
            slide, tab_x, Inches(0.11), tw, Inches(0.31), lbl,
            fill_rgb=C_BLUE_BG if is_act else C_PAPER,
            text_rgb=C_BLUE if is_act else C_MUT,
            line_rgb=C_BLUE_BD if is_act else None,
            font_size=9.2, bold=is_act, target_slide=main_slides[i],
        )
        tab_x += tw + Inches(0.06)

    counter_txt = "Q&A" if is_annex else f"{active_idx + 1} / {len(main_slides)}"
    _add_textbox(slide, Inches(12.42), Inches(0.09), Inches(0.65), Inches(0.34),
                 counter_txt, font_size=9.8, color=C_SEC, bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

    # Pie de página blanco con botones de navegación
    _add_rect(slide, 0, Inches(6.98), SLIDE_W, Inches(0.52), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, line_pt=0.75)
    if is_annex:
        if conclusions_slide is not None:
            _add_btn(slide, Inches(0.35), Inches(7.06), Inches(2.35), Inches(0.36),
                     "← Volver a Conclusiones", C_PAPER, C_SEC, line_rgb=C_LINE, font_size=10.5, target_slide=conclusions_slide)
        if annex_home is not None and slide != annex_home:
            _add_btn(slide, Inches(10.85), Inches(7.06), Inches(2.10), Inches(0.36),
                     "Índice Anexos Q&A", C_BLUE, C_PAPER, font_size=10.5, target_slide=annex_home)
    else:
        if active_idx > 0:
            _add_btn(slide, Inches(10.30), Inches(7.06), Inches(1.25), Inches(0.36),
                     "← Anterior", C_PAPER, C_SEC, line_rgb=C_LINE, font_size=10.5, target_slide=main_slides[active_idx - 1])
        else:
            _add_btn(slide, Inches(10.30), Inches(7.06), Inches(1.25), Inches(0.36),
                     "← Anterior", C_BG, C_LINE, line_rgb=C_LINE_SOFT, font_size=10.5, bold=False)

        if active_idx < len(main_slides) - 1:
            _add_btn(slide, Inches(11.68), Inches(7.06), Inches(1.30), Inches(0.36),
                     "Siguiente →", C_BLUE, C_PAPER, font_size=10.5, target_slide=main_slides[active_idx + 1])
        else:
            _add_btn(slide, Inches(11.68), Inches(7.06), Inches(1.30), Inches(0.36),
                     "Inicio ↺", C_BLUE, C_PAPER, font_size=10.5, target_slide=main_slides[0])


def _add_slide_header(slide, kicker: str, title: str, right_btn: Optional[Tuple[str, object]] = None) -> None:
    _add_textbox(slide, Inches(0.45), Inches(0.66), Inches(9.5), Inches(0.24),
                 kicker.upper(), font_size=9.5, color=C_BLUE, bold=True)
    title_w = Inches(9.3) if right_btn is not None else Inches(12.43)
    _add_textbox(slide, Inches(0.45), Inches(0.88), title_w, Inches(0.44),
                 title, font_size=20.5, color=C_INK, bold=True)
    if right_btn is not None:
        lbl, target = right_btn
        _add_btn(slide, Inches(9.85), Inches(0.86), Inches(3.03), Inches(0.38),
                 lbl, C_PAPER, C_SEC, line_rgb=C_LINE, font_size=10.0, target_slide=target)
    _add_rect(slide, Inches(0.45), Inches(1.36), Inches(12.43), Inches(0.015), fill_rgb=C_LINE)


def _add_step_box(slide, left, top, width, height, label: str, segments: List[Tuple[str, bool]],
                  fill_rgb: RGBColor = C_BG, line_rgb: RGBColor = C_LINE_SOFT, label_rgb: RGBColor = C_BLUE) -> None:
    _add_rect(slide, left, top, width, height, fill_rgb=fill_rgb, line_rgb=line_rgb, line_pt=1.0, radius=True)
    tb = slide.shapes.add_textbox(left + Inches(0.14), top + Inches(0.08), width - Inches(0.28), height - Inches(0.16))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(3)
    r0 = p0.add_run()
    r0.text = label.upper()
    r0.font.name = FONT
    r0.font.size = Pt(9.0)
    r0.font.bold = True
    r0.font.color.rgb = label_rgb

    p1 = tf.add_paragraph()
    p1.line_spacing = 1.18
    for txt, is_bold in segments:
        r = p1.add_run()
        r.text = txt
        r.font.name = FONT
        r.font.size = Pt(11.0)
        r.font.bold = is_bold
        r.font.color.rgb = C_INK if is_bold else C_SEC


def _add_bullet_item(slide, left, top, width, height, heading: str, body_segments: List[Tuple[str, bool]],
                     bar_color: RGBColor = C_LINE) -> None:
    _add_rect(slide, left, top + Inches(0.04), Inches(0.045), height - Inches(0.08), fill_rgb=bar_color)
    tb = slide.shapes.add_textbox(left + Inches(0.14), top, width - Inches(0.14), height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(2)
    r0 = p0.add_run()
    r0.text = heading
    r0.font.name = FONT
    r0.font.size = Pt(12.0)
    r0.font.bold = True
    r0.font.color.rgb = C_INK

    p1 = tf.add_paragraph()
    p1.line_spacing = 1.18
    for txt, is_bold in body_segments:
        r = p1.add_run()
        r.text = txt
        r.font.name = FONT
        r.font.size = Pt(11.0)
        r.font.bold = is_bold
        r.font.color.rgb = C_INK if is_bold else C_SEC


def _add_pills_row(slide, left, top, max_w, pills: List[str]) -> None:
    x = left
    y = top
    for p_txt in pills:
        pw = Inches(0.28 + len(p_txt) * 0.088)
        if x + pw > left + max_w:
            x = left
            y += Inches(0.36)
        _add_btn(slide, x, y, pw, Inches(0.28), p_txt, C_BG, C_SEC, line_rgb=C_LINE_SOFT, font_size=9.2, bold=True)
        x += pw + Inches(0.09)


def main() -> None:
    if not STUDIO_JSON.exists():
        raise FileNotFoundError(f"Falta {STUDIO_JSON}")
    data = json.loads(STUDIO_JSON.read_text(encoding="utf-8"))
    ctrls = data.get("benchmark", {}).get("controllers", {})
    summary = data.get("summary", {})
    training = data.get("training", {})

    cnn_succ = round(ctrls["cnn"]["success_rate_pct"]) if "cnn" in ctrls else 100
    cnn_n = ctrls["cnn"]["episodes"] if "cnn" in ctrls else 20
    cnn_ok = ctrls["cnn"]["success_count"] if "cnn" in ctrls else 20
    cnn_col = ctrls["cnn"]["collision_count"] if "cnn" in ctrls else 0
    sensor_pct = round(summary["cnn"]["id_grad_w_attr"]["lidar_pct"] + summary["cnn"]["id_grad_w_attr"]["goal_pct"]) if "cnn" in summary else 93

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank_layout = prs.slide_layouts[6]

    # Crear las 7 principales + 6 anexos Q&A para enlazar target_slide directamente
    main_slides = [prs.slides.add_slide(blank_layout) for _ in range(7)]
    annex_slides = [prs.slides.add_slide(blank_layout) for _ in range(6)]
    for s in main_slides + annex_slides:
        _set_bg(s, C_BG)

    with tempfile.TemporaryDirectory() as td:
        assets = _render_svgs_and_posters(Path(td))

        # Chrome y notas en las 7 diapositivas principales
        for idx, s in enumerate(main_slides):
            _add_deck_chrome(s, idx, main_slides, is_annex=False)
            s.notes_slide.notes_text_frame.text = SPEAKER_NOTES[idx]

        # ==================== SLIDE 1: PORTADA ====================
        s1 = main_slides[0]
        _add_textbox(s1, Inches(0.55), Inches(1.25), Inches(5.9), Inches(1.35),
                     "Navegación Autónoma por Imitación", font_size=34, color=C_INK, bold=True)
        _add_textbox(s1, Inches(0.55), Inches(2.58), Inches(5.85), Inches(1.05),
                     "Entrenamos una red neuronal para conducir y esquivar obstáculos imitando recorridos expertos en ROS 2 y Gazebo, sustituyendo el planificador clásico por decisiones en directo desde el láser.",
                     font_size=13.5, color=C_SEC)

        kpis = [
            ("40 Entradas → 2", "Láser 360° y rumbo a meta → avance y giro", C_BLUE),
            (f"{cnn_succ}% · {cnn_col} col.", "Éxito sin choques en escenario nuevo sin mapa", C_EMERALD),
            ("Menos de 1 ms", "Predicción directa frente a 36 ms del sistema clásico", C_INK),
        ]
        for ki, (big_t, small_t, col) in enumerate(kpis):
            kx = Inches(0.55) + ki * Inches(2.02)
            _add_rect(s1, kx, Inches(3.82), Inches(1.90), Inches(1.18), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
            _add_textbox(s1, kx + Inches(0.08), Inches(3.94), Inches(1.74), Inches(0.34), big_t, font_size=13.2, color=col, bold=True)
            _add_textbox(s1, kx + Inches(0.08), Inches(4.36), Inches(1.74), Inches(0.58), small_t, font_size=10.0, color=C_MUT)

        _add_textbox(s1, Inches(0.55), Inches(5.26), Inches(6.0), Inches(0.56),
                     "Equipo: Santiago Álvarez Geanta · Guillermo García Blázquez · Taron Sargsyan\nGrado en Ingeniería en Inteligencia Artificial (4º Curso) · EPS Universidad de Alicante",
                     font_size=11.0, color=C_MUT)

        _add_rect(s1, Inches(6.75), Inches(1.12), Inches(6.08), Inches(5.15), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_picture_fit(s1, FIGURES_DIR / "robot_extreme_gauntlet_timelapse.png", Inches(6.85), Inches(1.22), Inches(5.88), Inches(4.95))

        # ==================== SLIDE 2: OBJETIVO E IMITACIÓN ====================
        s2 = main_slides[1]
        _add_slide_header(s2, "El Problema Que Resolvemos y Nuestra Metodología", "Objetivo del Proyecto y Aprendizaje por Imitación")

        _add_rect(s2, Inches(0.45), Inches(1.52), Inches(6.05), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_textbox(s2, Inches(0.66), Inches(1.66), Inches(5.6), Inches(0.35), "Qué Queremos Conseguir y Cómo Funciona", font_size=14.5, color=C_INK, bold=True)
        _add_step_box(s2, Inches(0.66), Inches(2.12), Inches(5.63), Inches(1.36), "1. Objetivo del Proyecto", [
            ("Sustituir el sistema de navegación clásico (que requiere un mapa previo y tarda unos 36 ms por ciclo) por una IA capaz de conducir en escenarios nuevos ", False),
            ("solo mirando su láser", True), (", en ", False), ("menos de 1 ms", True), (" y sin chocar.", False),
        ])
        _add_step_box(s2, Inches(0.66), Inches(3.60), Inches(5.63), Inches(1.36), "2. ¿Qué Es el Aprendizaje por Imitación?", [
            ("En lugar de programar reglas a mano o aprender a base de golpes por prueba y error, grabamos a un ", False),
            ("conductor experto", True), (" y entrenamos a la red para que ", False), ("imite sus maniobras", True), (" cuando ve la misma escena en el láser.", False),
        ], fill_rgb=C_BLUE_BG, line_rgb=C_BLUE_BD)
        _add_step_box(s2, Inches(0.66), Inches(5.08), Inches(5.63), Inches(1.48), "3. Cómo Lo Realizamos Paso a Paso", [
            ("Un piloto experto resuelve ", False), ("206 rutas reales", True), (" en Gazebo, limpiamos colisiones o bloqueos hasta quedarnos con ", False),
            ("34.855 instantes válidos", True), (", duplicamos curvas en espejo, reforzamos los fallos con ", False),
            ("DAgger", True), (" y probamos la red conduciendo sola.", False),
        ], fill_rgb=C_EMERALD_BG, line_rgb=C_EMERALD_BD, label_rgb=C_EMERALD)

        _add_rect(s2, Inches(6.70), Inches(1.52), Inches(6.18), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_textbox(s2, Inches(6.91), Inches(1.66), Inches(5.7), Inches(0.35), "Cómo Aplicamos la Imitación en ROS 2 y Gazebo", font_size=14.5, color=C_INK, bold=True)
        _add_picture_fit(s2, assets["svg2"], Inches(6.90), Inches(2.22), Inches(5.78), Inches(3.10))
        _add_pills_row(s2, Inches(6.91), Inches(5.66), Inches(5.78), [
            "Sin mapa previo al arrancar", "Sin aprender chocando", "Separación por rutas completas", "Validación conduciendo sola"
        ])

        # ==================== SLIDE 3: MODELO DE IA ====================
        s3 = main_slides[2]
        _add_slide_header(s3, "Dentro de Nuestro Navegador Neuronal", "Qué Recibe Nuestra IA, Cómo Procesa y Cómo Conduce")

        _add_rect(s3, Inches(0.45), Inches(1.52), Inches(6.05), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_textbox(s3, Inches(0.66), Inches(1.66), Inches(5.6), Inches(0.35), "Cómo Toma Decisiones En Cada Instante", font_size=14.5, color=C_INK, bold=True)
        _add_step_box(s3, Inches(0.66), Inches(2.10), Inches(5.63), Inches(1.64), "1. Qué Datos Recibe en Cada Instante (40 Valores)", [
            ("• Entorno cercano: ", True), ("36 distancias del láser alrededor del robot (una cada 10°, normalizadas de 0 a 1).\n", False),
            ("• Destino: ", True), ("a qué distancia y hacia qué ángulo queda la meta respecto al frente del robot.\n", False),
            ("• Movimiento previo: ", True), ("qué velocidad de avance y giro llevaba justo en el instante anterior.", False),
        ])
        _add_step_box(s3, Inches(0.66), Inches(3.86), Inches(5.63), Inches(1.36), "2. Qué Red Usamos: Convolucional 1D Circular (81.154 Parámetros)", [
            ("Analiza los 36 sectores del láser en círculo (sin cortar detrás del robot entre derecha e izquierda), busca pasillos libres, los une con la meta y decide ", False),
            ("dos salidas", True), (": cuánto avanzar y cuánto girar.", False),
        ], fill_rgb=C_BLUE_BG, line_rgb=C_BLUE_BD)
        _add_step_box(s3, Inches(0.66), Inches(5.34), Inches(5.63), Inches(1.24), "3. Cómo La Entrenamos y Protegemos En Vivo", [
            ("Damos más importancia a los fallos de giro para trazar bien las curvas, regulamos la velocidad en giros cerrados y añadimos un freno automático si algún obstáculo queda demasiado cerca delante.", False),
        ], fill_rgb=C_EMERALD_BG, line_rgb=C_EMERALD_BD, label_rgb=C_EMERALD)

        _add_rect(s3, Inches(6.70), Inches(1.52), Inches(6.18), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_textbox(s3, Inches(6.91), Inches(1.66), Inches(5.7), Inches(0.35), "De los Sensores a las Ruedas en Menos de 1 ms", font_size=14.5, color=C_INK, bold=True)
        _add_picture_fit(s3, assets["svg3"], Inches(6.90), Inches(2.22), Inches(5.78), Inches(3.10))
        _add_pills_row(s3, Inches(6.91), Inches(5.66), Inches(5.78), [
            "Convolución sin corte atrás", "Más peso al error de giro", "Ruido realista en el láser", "Mapa en vivo opcional"
        ])

        # ==================== SLIDE 4: CAUSALIDAD ====================
        s4 = main_slides[3]
        _add_slide_header(s4, "Qué Pasó Al Probar El Primer Modelo", "El Atajo Oculto (Causal Confusion) y Cómo lo Corregimos")
        _add_autoplay_loop_movie(s4, FIGURES_DIR / "robot_xai_neural_brain.mp4", assets["p_xai"], Inches(0.45), Inches(1.52), Inches(7.55), Inches(5.24))

        _add_rect(s4, Inches(8.18), Inches(1.52), Inches(4.70), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_textbox(s4, Inches(8.38), Inches(1.66), Inches(4.30), Inches(0.34), "Por Qué Un Buen Error En Datos No Bastaba", font_size=13.5, color=C_INK, bold=True)
        _add_bullet_item(s4, Inches(8.38), Inches(2.12), Inches(4.30), Inches(1.15), "1. El fallo en movimiento real", [
            ("Al entrenar con datos grabados el error era muy bajo, pero al poner el robot en movimiento real ignoraba obstáculos nuevos cuando se desviaba un poco.", False),
        ])
        _add_bullet_item(s4, Inches(8.38), Inches(3.34), Inches(4.30), Inches(1.15), "2. El atajo que encontró la red", [
            ("Como también recibía su velocidad anterior, descubrió que copiar lo que ya estaba haciendo acertaba casi siempre en tramos rectos, dejando de mirar el láser.", False),
        ])
        _add_bullet_item(s4, Inches(8.38), Inches(4.56), Inches(4.30), Inches(1.20), "3. Cómo obligamos a mirar al láser", [
            ("Limpiamos esa pista ocultándola el 85% de las veces al entrenar y grabamos maniobras de recuperación con ", False),
            ("DAgger", True), (" → hoy el ", False), (f"{sensor_pct}%", True), (" de su decisión sale del ", False), ("láser y la meta", True), (".", False),
        ])
        _add_step_box(s4, Inches(8.38), Inches(5.86), Inches(4.30), Inches(0.74), "Aprendizaje clave", [
            ("En imitación siempre hay que probar la red conduciendo sola; medir solo el error en datos grabados engaña.", False),
        ], fill_rgb=C_EMERALD_BG, line_rgb=C_EMERALD_BD, label_rgb=C_EMERALD)

        # ==================== SLIDE 5: DEMO EN VIVO ====================
        s5 = main_slides[4]
        _add_slide_header(s5, "Pruebas En Entornos Nuevos Nunca Vistos", "Conducción Sin Mapa y Cómo Escapa de Trampas en U")
        _add_autoplay_loop_movie(s5, FIGURES_DIR / "robot_il_closed_loop_demo.mp4", assets["p_il"], Inches(0.45), Inches(1.52), Inches(7.55), Inches(5.24))

        _add_rect(s5, Inches(8.18), Inches(1.52), Inches(4.70), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_textbox(s5, Inches(8.38), Inches(1.66), Inches(4.30), Inches(0.34), "Qué Muestra Esta Simulación", font_size=13.5, color=C_INK, bold=True)
        _add_bullet_item(s5, Inches(8.38), Inches(2.10), Inches(4.30), Inches(1.00), "Izquierda · Campo de obstáculos nuevo", [
            ("La red convolucional completa el ", False), (f"{cnn_succ}% ({cnn_ok} de {cnn_n})", True), (" de destinos aleatorios con ", False),
            (f"{cnn_col} colisiones", True), (" en menos de 1 milisegundo.", False),
        ])
        _add_bullet_item(s5, Inches(8.38), Inches(3.16), Inches(4.30), Inches(1.30), "Derecha · Por qué se frena una red sin memoria (naranja)", [
            ("Al entrar en un callejón cerrado con forma de ", False), ("U", True), (", la meta queda justo detrás de la pared frontal: al mirar solo el instante actual, la red no recuerda cómo salir y se frena.", False),
        ])
        _add_bullet_item(s5, Inches(8.38), Inches(4.52), Inches(4.30), Inches(1.24), "Derecha · Nuestra solución (azul cian)", [
            ("Empieza con el mapa completamente en blanco, anota solo los muros que detecta el láser al avanzar y marca puntos de rodeo para que la red neuronal escape hasta la meta.", False),
        ])
        _add_step_box(s5, Inches(8.38), Inches(5.86), Inches(4.30), Inches(0.74), "Sin trampa ni mapa previo", [
            ("El robot nunca conoce el plano del mapa; construye su recuerdo únicamente con lo que ve al moverse.", False),
        ], fill_rgb=C_EMERALD_BG, line_rgb=C_EMERALD_BD, label_rgb=C_EMERALD)

        # ==================== SLIDE 6: EVOLUCIÓN ====================
        s6 = main_slides[5]
        _add_slide_header(s6, "Del Modelo Básico Al Navegador Cognitivo", "Evolución de Nuestras 5 Arquitecturas Hasta Superar Laberintos")
        _add_autoplay_loop_movie(s6, FIGURES_DIR / "robot_multi_scenarios_parallel.mp4", FIGURES_DIR / "robot_multi_scenarios_parallel.png", Inches(0.45), Inches(1.52), Inches(7.55), Inches(5.24))

        _add_rect(s6, Inches(8.18), Inches(1.52), Inches(4.70), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_textbox(s6, Inches(8.38), Inches(1.64), Inches(4.30), Inches(0.32), "Evolución Paso a Paso (0 Choques en Todas)", font_size=13.5, color=C_INK, bold=True)

        gens = [
            ("1 · Red Densa", C_AMBER_BG, C_AMBER, C_BG, C_LINE_SOFT, [
                ("97%", True), (" en 100 pruebas nuevas. Muy rápida, pero no capta la forma continua del entorno alrededor.", False),
            ]),
            ("2 · CNN Circular", C_EMERALD_BG, C_EMERALD, C_BG, C_LINE_SOFT, [
                ("98%", True), (" en 100 pruebas y ", False), ("100%", True), (" incluso con mucho ruido en el láser; sin memoria, frena en trampas en U.", False),
            ]),
            ("3 · Memoria GRU", C_PURPLE_BG, C_PURPLE, C_BG, C_LINE_SOFT, [
                ("98%", True), (" en campo abierto. Recuerda giros recientes y sale más lejos de las U, pero olvida pasillos tras cientos de pasos.", False),
            ]),
            ("4 · Mapa Directo", C_LINE_SOFT, C_SEC, C_BG, C_LINE_SOFT, [
                ("85%", True), (" de éxito. Intenta conducir directamente mirando un pequeño mapa local dibujado, pero acumula desvíos en rutas largas.", False),
            ]),
            ("5 · Mapa Vivo + CNN", C_BLUE, C_PAPER, C_BLUE_BG, C_BLUE_BD, [
                ("98%", True), (" en 100 pruebas y ", False), ("resuelve los 4 laberintos completos", True), (" (hasta 85 m) con un recorrido casi igual al experto que sí conoce el mapa.", False),
            ]),
        ]
        gy = Inches(2.00)
        for badge_t, b_bg, b_fg, r_bg, r_bd, segs in gens:
            rh = Inches(0.94) if "5 ·" in badge_t else Inches(0.83)
            _add_rect(s6, Inches(8.36), gy, Inches(4.34), rh, fill_rgb=r_bg, line_rgb=r_bd, line_pt=1.0, radius=True)
            _add_btn(s6, Inches(8.46), gy + Inches(0.09), Inches(1.26), Inches(0.25), badge_t, b_bg, b_fg, font_size=8.6)
            tb = s6.shapes.add_textbox(Inches(9.80), gy + Inches(0.05), Inches(2.82), rh - Inches(0.10))
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            p = tf.paragraphs[0]
            p.line_spacing = 1.12
            for txt, is_b in segs:
                rn = p.add_run()
                rn.text = txt
                rn.font.name = FONT
                rn.font.size = Pt(9.5)
                rn.font.bold = is_b
                rn.font.color.rgb = C_INK if is_b else C_SEC
            gy += rh + Inches(0.07)

        # ==================== SLIDE 7: CONCLUSIONES ====================
        s7 = main_slides[6]
        _add_slide_header(s7, "Cierre y Valoración Crítica", "Conclusiones, Límites Detectados y Próximos Pasos",
                          right_btn=("Anexos Q&A, Tabla Completa y Gráficas", annex_slides[0]))

        cols = [
            ("01 · RESULTADOS", C_BLUE, "Conducción Segura En Tiempo Real", [
                ("Sistema completo en ROS 2:", [
                    ("desde la grabación limpia y el entrenamiento hasta la conducción real en menos de 1 milisegundo por ciclo.", False),
                ]),
                ("Fiabilidad probada:", [
                    (f"{cnn_succ}% en 20 rutas nuevas, ", False), ("98%", True), (" en 100 escenarios inéditos y ", False), ("0 colisiones", True), (" en las 600 pruebas acumuladas.", False),
                ]),
            ]),
            ("02 · APRENDIZAJES", C_CRIMSON, "Por Qué Funcionó", [
                ("Evitar atajos falsos:", [
                    ("ocultar la velocidad previa y reforzar situaciones difíciles con DAgger hizo que la red mire de verdad al láser.", False),
                ]),
                ("Separar mapa y control:", [
                    ("usar memoria espacial construida desde cero para buscar rodeos y nuestra red rápida para conducir resolvió los 4 laberintos.", False),
                ]),
            ]),
            ("03 · FUTURO", C_EMERALD, "Salto Al Robot Físico", [
                ("Sensibilidad a errores de posición:", [
                    ("en nuestras pruebas de estrés, si las ruedas patinan sin corrección el mapa en vivo se deforma al cabo de muchos metros.", False),
                ]),
                ("Integración con SLAM real:", [
                    ("conectar nuestro navegador con localización continua por láser para mantener el mapa alineado en el robot físico real.", False),
                ]),
            ]),
        ]
        for ci, (c_num, c_col, c_h, items) in enumerate(cols):
            cx = Inches(0.45) + ci * Inches(4.21)
            _add_rect(s7, cx, Inches(1.88), Inches(4.01), Inches(4.18), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
            _add_textbox(s7, cx + Inches(0.24), Inches(2.12), Inches(3.5), Inches(0.26), c_num, font_size=10.0, color=c_col, bold=True)
            _add_textbox(s7, cx + Inches(0.24), Inches(2.40), Inches(3.5), Inches(0.38), c_h, font_size=15.0, color=C_INK, bold=True)
            for bi, (bh, bsegs) in enumerate(items):
                _add_bullet_item(s7, cx + Inches(0.24), Inches(2.96) + bi * Inches(1.42), Inches(3.52), Inches(1.30), bh, bsegs)

        # ==================== ANEXOS Q&A (SLIDES 8..13) ====================
        for ax_s in annex_slides:
            _add_deck_chrome(ax_s, 0, main_slides, is_annex=True, annex_home=annex_slides[0], conclusions_slide=main_slides[6])

        # Slide 8: Tabla comparativa completa + Índice de anexos
        sa0 = annex_slides[0]
        _add_slide_header(sa0, "Anexo Técnico Q&A", "Comparativa Completa en Bucle Cerrado y Acceso a Figuras / Vídeos")

        rows_data = [
            ["Controlador", "Éxito (Unseen 20)", "Colisiones", "Latencia CPU", "Notas / Mundos Complejos"],
        ]
        for key, label, notes in [
            ("dwa_local", "DWA Local (Sin A*)", "Experto reactivo local (0/4 complejos)"),
            ("mlp", "Gen 1 · PolicyMLP + Safety", f"Val Loss {training.get('mlp', {}).get('min_val_loss', 0):.5f} · 100% semillas extra"),
            ("cnn", "Gen 2 · Policy1DCNN + Safety", f"40/40 OOD (100%) · Val Loss {training.get('cnn', {}).get('min_val_loss', 0):.5f}"),
            ("gru", "Gen 3 · PolicyGRU (2 capas)", "Memoria temporal · 95% semillas extra"),
            ("spatial", "Gen 4 · PolicySpatialMapIL", "Mapa ego 4×32×32 end-to-end"),
            ("cognitive_cnn", "Gen 5 · CognitiveCNN (Mapa Online)", "40/40 OOD + 4/4 complejos SUCCESS (0 celdas en t=0)"),
        ]:
            if key in ctrls:
                c = ctrls[key]
                rows_data.append([
                    label,
                    f"{c['success_rate_pct']:.1f}% ({c['success_count']}/{c['episodes']})",
                    str(c["collision_count"]),
                    f"{c['mean_latency_ms']:.3f} ms",
                    notes,
                ])

        tbl_shape = sa0.shapes.add_table(len(rows_data), 5, Inches(0.45), Inches(1.52), Inches(12.43), Inches(2.90))
        tbl = tbl_shape.table
        col_ws = [Inches(2.85), Inches(1.75), Inches(1.15), Inches(1.35), Inches(5.33)]
        for ci, cw in enumerate(col_ws):
            tbl.columns[ci].width = cw
        for ri, row in enumerate(rows_data):
            for ci, val in enumerate(row):
                cell = tbl.cell(ri, ci)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.fill.solid()
                cell.fill.fore_color.rgb = C_BLUE_BG if ri == 0 else (C_PAPER if ri % 2 == 1 else C_BG)
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT
                r = p.add_run()
                r.text = val
                r.font.name = FONT
                r.font.size = Pt(9.8 if ri == 0 else 9.5)
                r.font.bold = (ri == 0 or "Gen 5" in row[0])
                r.font.color.rgb = C_BLUE if ri == 0 else C_INK

        _add_rect(sa0, Inches(0.45), Inches(4.56), Inches(12.43), Inches(2.22), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
        _add_textbox(sa0, Inches(0.66), Inches(4.68), Inches(11.5), Inches(0.30),
                     "Acceso Directo a Figuras (300 DPI) y Vídeos Extra (toca para abrir):", font_size=12.0, color=C_BLUE, bold=True)
        annex_btns = [
            ("Fig. 1–2 · Dataset y Entrenamiento", annex_slides[1]),
            ("Fig. 3–4 · Benchmark y Trayectorias", annex_slides[2]),
            ("Fig. 5–6 · Arquitectura y Causalidad", annex_slides[3]),
            ("Fig. 7 + Lámina · 100 Eps OOD y Gazebo", annex_slides[4]),
            ("Vídeos Extra · Chicane 52.8m y Almacén", annex_slides[5]),
        ]
        bx = Inches(0.66)
        by = Inches(5.06)
        for bi, (bt, bs) in enumerate(annex_btns):
            bw = Inches(3.85)
            if bi == 3:
                bx = Inches(0.66)
                by = Inches(5.54)
            _add_btn(sa0, bx, by, bw, Inches(0.38), bt, C_BLUE_BG, C_BLUE, line_rgb=C_BLUE_BD, font_size=10.2, target_slide=bs)
            bx += bw + Inches(0.18)

        _add_textbox(sa0, Inches(0.66), Inches(6.04), Inches(12.0), Inches(0.64),
                     "Estructura del Código:  src/collector/ (auto_recorder_node.py · spatial_memory.py · inspect_dataset.py)  |  "
                     "src/training/ (models.py · train.py)  |  src/inference/ (policy_navigator_node.py · safety_monitor.py)  |  "
                     "scripts/reporting/ (train_with_dagger.py · deep_analysis.py · evaluate_xai_causality.py)",
                     font_size=9.5, color=C_MUT)

        # Slides 9..12: Pares de figuras 300 DPI
        fig_pairs = [
            (annex_slides[1], "Fig. 1 · Dataset Limpio (206 Rutas)", "fig1_dataset_analysis.png",
                              "Fig. 2 · Convergencia MLP vs CNN", "fig2_training_convergence.png"),
            (annex_slides[2], "Fig. 3 · Benchmark en Bucle Cerrado", "fig3_benchmark_comparison.png",
                              "Fig. 4 · Trayectorias y Holgura", "fig4_trajectories_reconstruction.png"),
            (annex_slides[3], "Fig. 5 · Bloques Red Neuronal", "fig5_system_architecture.png",
                              "Fig. 6 · Auditoría Causal Confusion", "fig6_xai_causal_confusion.png"),
            (annex_slides[4], "Fig. 7 · 100 Eps OOD + Ruido Sim-to-Real", "fig7_deep_analysis_robustness.png",
                              "Lámina · Panel 4 Escenarios Complejos", "robot_multi_scenarios_parallel.png"),
        ]
        for s_fig, t_l, img_l, t_r, img_r in fig_pairs:
            _add_slide_header(s_fig, "Anexo Técnico Q&A", f"{t_l}   |   {t_r}")
            _add_rect(s_fig, Inches(0.45), Inches(1.52), Inches(6.08), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
            _add_textbox(s_fig, Inches(0.62), Inches(1.62), Inches(5.74), Inches(0.30), t_l, font_size=11.5, color=C_BLUE, bold=True)
            _add_picture_fit(s_fig, FIGURES_DIR / img_l, Inches(0.55), Inches(1.96), Inches(5.88), Inches(4.68))

            _add_rect(s_fig, Inches(6.80), Inches(1.52), Inches(6.08), Inches(5.24), fill_rgb=C_PAPER, line_rgb=C_LINE_SOFT, radius=True)
            _add_textbox(s_fig, Inches(6.97), Inches(1.62), Inches(5.74), Inches(0.30), t_r, font_size=11.5, color=C_BLUE, bold=True)
            _add_picture_fit(s_fig, FIGURES_DIR / img_r, Inches(6.90), Inches(1.96), Inches(5.88), Inches(4.68))

        # Slide 13: Vídeos extra Q&A (60 FPS embebidos)
        sa5 = annex_slides[5]
        _add_slide_header(sa5, "Anexo Técnico Q&A", "Vídeos Extra de Simulación (60 FPS)")
        _add_textbox(sa5, Inches(0.45), Inches(1.52), Inches(6.08), Inches(0.30), "Chicane Extrema 52.8 m Gazebo 3D (60 FPS)", font_size=12.0, color=C_BLUE, bold=True)
        _add_autoplay_loop_movie(sa5, FIGURES_DIR / "robot_extreme_gauntlet.mp4", assets["p_gaunt"], Inches(0.45), Inches(1.86), Inches(6.08), Inches(4.85))
        _add_textbox(sa5, Inches(6.80), Inches(1.52), Inches(6.08), Inches(0.30), "Almacén Baseline Nav2 Ep. 11 (60 FPS)", font_size=12.0, color=C_BLUE, bold=True)
        _add_autoplay_loop_movie(sa5, FIGURES_DIR / "robot_navigation_warehouse.mp4", assets["p_wh"], Inches(6.80), Inches(1.86), Inches(6.08), Inches(4.85))

    prs.save(str(OUT_PPTX))
    print(f"OK {OUT_PPTX} generado ({OUT_PPTX.stat().st_size / (1024*1024):.2f} MB · {len(prs.slides)} diapositivas)")


if __name__ == "__main__":
    main()
