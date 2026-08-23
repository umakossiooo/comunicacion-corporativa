"""Vista previa del detector automatico de slots de foto (slot_detection.py).

Dibuja sobre una copia de la plantilla las cajas detectadas -- verde para la
foto, rojo para la tarjeta Polaroid completa -- para que el administrador
confirme visualmente que la deteccion quedo bien antes de usarla en produccion.
No mide nada a mano: si algo se ve mal, el problema esta en la plantilla
(revisar que el area de foto sea blanco puro #FFFFFF) o en los umbrales del
detector, no en datos de configuracion que haya que corregir.

Uso:
    python scripts/preview_detection.py templates/bienvenidas/n04.jpg
    python scripts/preview_detection.py templates/cumpleanos_dia/enero/n10.jpg --out var/preview
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image, ImageDraw

from gran_auto.render.slot_detection import SlotDetectionError, detect_photo_slots


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("template", help="Ruta a la plantilla de cumpleanos/bienvenidas")
    parser.add_argument("--out", default="var/preview", help="Carpeta de salida (default: var/preview)")
    args = parser.parse_args()

    template_path = Path(args.template)
    image = Image.open(template_path).convert("RGB")

    try:
        slots = detect_photo_slots(image)
    except SlotDetectionError as exc:
        raise SystemExit(f"Deteccion fallida: {exc}")

    draw = ImageDraw.Draw(image)
    for slot in slots:
        p, c = slot.photo_box, slot.card_box
        draw.rectangle((c.x, c.y, c.x + c.w, c.y + c.h), outline=(255, 0, 0), width=6)
        draw.rectangle((p.x, p.y, p.x + p.w, p.y + p.h), outline=(0, 180, 0), width=6)
        draw.text((p.x + 12, p.y + 12), str(slot.index), fill=(255, 0, 0))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{template_path.stem}_detected.png"
    image.save(out_path)

    print(f"{len(slots)} slots detectados en {template_path.name}")
    for slot in slots:
        print(f"  [{slot.index}] foto={slot.photo_box}  tarjeta={slot.card_box}")
    print(f"Vista previa guardada en: {out_path}")


if __name__ == "__main__":
    main()
