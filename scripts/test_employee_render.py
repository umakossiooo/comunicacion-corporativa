"""Prueba end-to-end: pega una foto de empleado real en plantillas reales de
cumpleanos y bienvenidas, usando deteccion automatica de slots + el motor de
roster compartido (render/roster.py).

Uso:
    python scripts/test_employee_render.py <foto> [--mes MES] [--dia N]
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
from gran_auto.render.roster import RosterPerson, render_roster
from gran_auto.render.slot_detection import detect_photo_slots

DEFAULT_TEMPLATE = Path("templates/cumpleanos_dia/marzo/n01.jpg")
CUMPLEANOS_MES_DIR = Path("templates/cumpleanos_mes/marzo")
BIENVENIDAS_DIR = Path("templates/bienvenidas")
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
    photo = Image.open(args.photo).convert("RGB")

    single = render_single(Path(args.template), Path(args.photo), args.nombre, args.puesto, args.mes, args.dia, font_manager)
    single_path = out_dir / "employee_test_single.png"
    single.save(single_path)
    print("guardado:", single_path)

    multi_people = [RosterPerson(nombre=f"Empleado {i+1}", puesto=args.puesto, photo=photo) for i in range(4)]
    multi = render_roster(Path("templates/cumpleanos_dia") / args.mes, multi_people, font_manager)
    multi_path = out_dir / "employee_test_multi.png"
    multi.canvas.save(multi_path)
    print("guardado:", multi_path)

    sample_days = [3, 12, 21, 28]
    monthly_people = [
        RosterPerson(nombre=f"Empleado {i+1}", puesto=args.puesto, photo=photo, extra_line=f"{sample_days[i]} de {args.mes}")
        for i in range(4)
    ]
    monthly = render_roster(CUMPLEANOS_MES_DIR, monthly_people, font_manager)
    monthly_path = out_dir / "employee_test_monthly.png"
    monthly.canvas.save(monthly_path)
    print("guardado:", monthly_path)

    bienvenidas_people = [
        RosterPerson(nombre=nombre, puesto=puesto, photo=photo)
        for nombre, puesto in [
            ("Carla Mendoza", "Ejecutiva de Ventas"),
            ("Luis Fernando Ortiz", "Tecnico de Servicio"),
            ("Paola Jimenez", "Coordinadora de Marketing"),
        ]
    ]
    bienvenidas = render_roster(BIENVENIDAS_DIR, bienvenidas_people, font_manager)
    bienvenidas_path = out_dir / "employee_test_bienvenidas.png"
    bienvenidas.canvas.save(bienvenidas_path)
    print("guardado:", bienvenidas_path)


if __name__ == "__main__":
    main()
