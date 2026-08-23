"""Genera PNGs de ejemplo para inspeccionar visualmente el motor de renderizado
sin depender de las artes reales de Gran Auto (que aun no existen). Util para
validar a ojo el word-wrap, auto-shrink, negritas inline, vinetas y la
geometria de tarjetas Polaroid.

Uso:
    python scripts/smoke_test.py

Los PNG resultantes se guardan en var/smoke_test/ (ignorado por git).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image, ImageDraw

from gran_auto.config import FONT_FILES
from gran_auto.render.engine import BoxGeometry, TextBoxStyle, render_text_box
from gran_auto.render.fonts import FontManager
from gran_auto.render.polaroid import PhotoBox, render_polaroid_card

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "var" / "smoke_test"

COMUNICADO_TEXT = (
    "Nueva campana de salud ocupacional\n\n"
    "Les recordamos que a partir del **1 de septiembre** arranca la campana anual de "
    "chequeos medicos preventivos en todas las sucursales de Gran Auto.\n\n"
    "• Fecha: **1 al 12 de septiembre**\n"
    "• Horario: **9:00 a 14:00 hrs**\n"
    "• Lugar: **enfermeria de cada sucursal**\n"
    "• Requisito: **acudir en ayunas**\n\n"
    "Su participacion es muy importante para nosotros. Cualquier duda, contacten a "
    "Recursos Humanos."
)


def render_comunicado_sample(font_manager: FontManager) -> Image.Image:
    canvas = Image.new("RGB", (1400, 1100), "#F4F1EC")
    draw = ImageDraw.Draw(canvas)

    box = BoxGeometry(x=80, y=80, w=1240, h=940)
    draw.rectangle((box.x, box.y, box.x + box.w, box.y + box.h), outline="#CCCCCC", width=2)

    style = TextBoxStyle(align="left", vertical_align="middle", font_weight="regular", max_font_size=70, min_font_size=22)
    result = render_text_box(draw, COMUNICADO_TEXT, box, style, font_manager)
    print(f"[comunicado] font_size_used={result.font_size_used} lines={result.lines_rendered} overflowed={result.overflowed}")
    return canvas


def render_polaroid_sample(font_manager: FontManager) -> Image.Image:
    canvas = Image.new("RGB", (700, 550), "#FFFFFF")
    draw = ImageDraw.Draw(canvas)

    photo_box = PhotoBox(x=200, y=60, w=300, h=300)
    placeholder_photo = Image.new("RGB", (600, 400), "#8895A7")

    result = render_polaroid_card(
        canvas, draw, photo_box,
        nombre="Maria Fernanda Rodriguez Hernandez",
        puesto="Coordinadora de Recursos Humanos",
        photo=placeholder_photo,
        font_manager=font_manager,
    )
    print(f"[polaroid] name_font_size={result.name_font_size} role_font_size={result.role_font_size} overflowed={result.overflowed}")
    return canvas


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    font_manager = FontManager(FONT_FILES)

    comunicado_path = OUTPUT_DIR / "comunicado_sample.png"
    render_comunicado_sample(font_manager).save(comunicado_path)
    print(f"Guardado: {comunicado_path}")

    polaroid_path = OUTPUT_DIR / "polaroid_sample.png"
    render_polaroid_sample(font_manager).save(polaroid_path)
    print(f"Guardado: {polaroid_path}")


if __name__ == "__main__":
    main()
