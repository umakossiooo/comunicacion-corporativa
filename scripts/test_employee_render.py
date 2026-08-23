"""Prueba end-to-end: pega una foto de empleado real en una plantilla de
cumpleanos, dibuja nombre/puesto (acotados por la tarjeta detectada via
deteccion automatica de slots) y el numero del dia (via coordenadas offline
precalculadas en coordinates/coordenadas_numero_dia.json).

Uso:
    python scripts/test_employee_render.py <foto> [--template PATH] [--mes MES] [--dia N]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image, ImageDraw

from gran_auto.config import COORDINATES_DIR, FONT_FILES
from gran_auto.render.day_number import draw_day_number, load_day_number_coordinates
from gran_auto.render.fonts import FontManager
from gran_auto.render.polaroid import PhotoBox, render_polaroid_card
from gran_auto.render.slot_detection import detect_photo_slots

DEFAULT_TEMPLATE = Path("templates/cumpleanos_dia/marzo/n01.jpg")
DEFAULT_TEMPLATE_MULTI = Path("templates/cumpleanos_dia/marzo/n04.jpg")
DEFAULT_TEMPLATE_MONTHLY = Path("templates/cumpleanos_mes/marzo/n04.jpg")
DAY_NUMBER_COORDINATES_PATH = COORDINATES_DIR / "coordenadas_numero_dia.json"


def render_single(template_path: Path, photo_path: Path, nombre: str, puesto: str, month: str, day: int, font_manager: FontManager) -> Image.Image:
    canvas = Image.open(template_path).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    slots = detect_photo_slots(canvas)
    slot = slots[0]

    photo = Image.open(photo_path).convert("RGB")
    photo_box = PhotoBox(slot.photo_box.x, slot.photo_box.y, slot.photo_box.w, slot.photo_box.h)
    card_box = PhotoBox(slot.card_box.x, slot.card_box.y, slot.card_box.w, slot.card_box.h)

    result = render_polaroid_card(
        canvas, draw, photo_box, nombre=nombre, puesto=puesto,
        photo=photo, font_manager=font_manager, card_box=card_box,
    )
    print(f"nombre/puesto -> name_size={result.name_font_size} role_size={result.role_font_size} overflowed={result.overflowed}")

    day_coordinates = load_day_number_coordinates(DAY_NUMBER_COORDINATES_PATH)
    draw_day_number(draw, month, day, day_coordinates, font_manager)
    return canvas


def render_multi(template_path: Path, photo_path: Path, nombre: str, puesto: str, font_manager: FontManager) -> Image.Image:
    canvas = Image.open(template_path).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    slots = detect_photo_slots(canvas)
    photo = Image.open(photo_path).convert("RGB")

    for i, slot in enumerate(slots):
        photo_box = PhotoBox(slot.photo_box.x, slot.photo_box.y, slot.photo_box.w, slot.photo_box.h)
        card_box = PhotoBox(slot.card_box.x, slot.card_box.y, slot.card_box.w, slot.card_box.h)
        render_polaroid_card(
            canvas, draw, photo_box, nombre=f"{nombre} {i+1}", puesto=puesto,
            photo=photo, font_manager=font_manager, card_box=card_box,
        )
    return canvas


def render_monthly_roster(template_path: Path, photo_path: Path, nombre: str, puesto: str, month: str, font_manager: FontManager) -> Image.Image:
    """Roster de cumpleanos_mes: cada tarjeta agrega el dia de esa persona
    debajo del puesto (extra_line), a diferencia de cumpleanos_dia/bienvenidas."""
    canvas = Image.open(template_path).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    slots = detect_photo_slots(canvas)
    photo = Image.open(photo_path).convert("RGB")

    sample_days = [3, 12, 21, 28, 7, 16, 25, 30, 9, 18]
    for i, slot in enumerate(slots):
        photo_box = PhotoBox(slot.photo_box.x, slot.photo_box.y, slot.photo_box.w, slot.photo_box.h)
        card_box = PhotoBox(slot.card_box.x, slot.card_box.y, slot.card_box.w, slot.card_box.h)
        day = sample_days[i % len(sample_days)]
        render_polaroid_card(
            canvas, draw, photo_box, nombre=f"{nombre} {i+1}", puesto=puesto,
            photo=photo, font_manager=font_manager, card_box=card_box,
            extra_line=f"{day} de {month}",
        )
    return canvas


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("photo")
    parser.add_argument("--template", default=str(DEFAULT_TEMPLATE))
    parser.add_argument("--mes", default="marzo")
    parser.add_argument("--dia", type=int, default=15)
    parser.add_argument("--nombre", default="Ana Garcia Hernandez")
    parser.add_argument("--puesto", default="Analista de Recursos Humanos")
    parser.add_argument("--out", default="var/preview")
    args = parser.parse_args()

    font_manager = FontManager(FONT_FILES)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    single = render_single(Path(args.template), Path(args.photo), args.nombre, args.puesto, args.mes, args.dia, font_manager)
    single_path = out_dir / "employee_test_single.png"
    single.save(single_path)
    print("guardado:", single_path)

    multi = render_multi(DEFAULT_TEMPLATE_MULTI, Path(args.photo), "Empleado", args.puesto, font_manager)
    multi_path = out_dir / "employee_test_multi.png"
    multi.save(multi_path)
    print("guardado:", multi_path)

    monthly = render_monthly_roster(DEFAULT_TEMPLATE_MONTHLY, Path(args.photo), "Empleado", args.puesto, args.mes, font_manager)
    monthly_path = out_dir / "employee_test_monthly.png"
    monthly.save(monthly_path)
    print("guardado:", monthly_path)


if __name__ == "__main__":
    main()
