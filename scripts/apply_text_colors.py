"""Aplica coordinates/colores_plantillas.json (colores medidos por plantilla,
con nombres de archivo de ANTES de la reorganizacion) a
coordinates/comunicados_coordinates.json (color_override por campo, con la
estructura categoria/clave actual).

No inventa nada: si un color propuesto contradice una decision ya confirmada
por el usuario, lo omite y lo reporta en vez de aplicarlo. Si una categoria/
clave existente no tiene entrada en colores_plantillas.json, se deja tal cual
(no se le pone color_override) y se reporta como pendiente.

Uso:
    python scripts/apply_text_colors.py            # aplica y reescribe el JSON
    python scripts/apply_text_colors.py --dry-run   # solo reporta, no escribe
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gran_auto.config import COMUNICADOS_COORDINATES_PATH, COORDINATES_DIR

COLORES_PATH = COORDINATES_DIR / "colores_plantillas.json"

# nombre de archivo ANTES de la reorganizacion -> (categoria, clave) AHORA
FILENAME_TO_KEY = {
    "Reclutamiento interno 12-01.jpg": ("reclutamiento_interno", "12-01"),
    "Eventos internos-01.jpg": ("eventos_internos", "01"),
    "Eventos internos-02.jpg": ("eventos_internos", "02"),
    "Eventos internos-03.jpg": ("eventos_internos", "03"),
    "Eventos internos-04.jpg": ("eventos_internos", "04"),
    "Rifa_CAMPAÑA INFORMATIVA.jpg": ("rifas", "campana_informativa"),
    "Sorteo.jpg": ("rifas", "sorteo"),
    "Rifa_SERVICIOS DISPONIBLES.jpg": ("rifas", "servicios_disponibles"),
    "Campañas de salud-02.jpg": ("campanas_salud", "02"),
    "Campañas de salud-03.jpg": ("campanas_salud", "03"),
    "Campañas de salud-04.jpg": ("campanas_salud", "04"),
    "Campañas de salud-05.jpg": ("campanas_salud", "05"),
    "Fechas especiales-01.jpg": ("fechas_especiales", "01"),
    "Fechas especiales-02.jpg": ("fechas_especiales", "02"),
    "Fechas especiales-03.jpg": ("fechas_especiales", "03"),
    "Fechas especiales-04.jpg": ("fechas_especiales", "04"),
    "Fechas especiales-05.jpg": ("fechas_especiales", "05"),
    "Fechas especiales-06.jpg": ("fechas_especiales", "06"),
    "Fechas especiales-07.jpg": ("fechas_especiales", "07"),
    "Fechas especiales-08.jpg": ("fechas_especiales", "08"),
    "Hoja membretada 02.jpg": ("hoja_membretada", "02"),
    "Hoja membretada-01.jpg": ("hoja_membretada", "01"),
    "extras .jpg": ("extras", "base"),
    "Extras(1).jpg": ("extras", "1"),
    "Extras(2).jpg": ("extras", "2"),
    "extras(3).jpg": ("extras", "3"),
    "Extras(4).jpg": ("extras", "4"),
    "Extras(5).jpg": ("extras", "5"),
    "Extras.jpg": ("extras", "general"),
}

# (categoria, clave, campo) -> color ya confirmado explicitamente por el
# usuario en un mensaje anterior; nunca se pisa con un valor de
# colores_plantillas.json, sin importar lo que diga.
LOCKED_OVERRIDES = {
    ("extras", "3", "contenido_en_rojo"): "#D32F2F",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    colores = json.loads(COLORES_PATH.read_text(encoding="utf-8"))
    coordinates = json.loads(COMUNICADOS_COORDINATES_PATH.read_text(encoding="utf-8"))

    applied: list[str] = []
    applied_keys: set[tuple[str, str, str]] = set()
    skipped_locked: list[str] = []
    unmapped_filenames: list[str] = []

    for old_filename, fields in colores.items():
        if old_filename not in FILENAME_TO_KEY:
            unmapped_filenames.append(old_filename)
            continue
        category, key = FILENAME_TO_KEY[old_filename]
        if category not in coordinates or key not in coordinates[category]:
            unmapped_filenames.append(f"{old_filename} -> {category}/{key} (no existe en comunicados_coordinates.json)")
            continue

        for field_name, decision in fields.items():
            if field_name == "paleta_detectada":
                continue
            if field_name not in coordinates[category][key]:
                continue

            color = decision["color"]
            locked = LOCKED_OVERRIDES.get((category, key, field_name))
            if locked is not None and locked != color:
                skipped_locked.append(
                    f"{category}/{key}/{field_name}: propuesto {color} (contraste {decision.get('contraste')}) "
                    f"OMITIDO -- ya confirmado como {locked} por el usuario"
                )
                continue

            coordinates[category][key][field_name]["color_override"] = color
            applied_keys.add((category, key, field_name))
            applied.append(f"{category}/{key}/{field_name} -> {color} (origen: {decision.get('origen')}, contraste: {decision.get('contraste')})")

    # reporta claves existentes que no recibieron ningun color (quedan en el
    # default del motor, #2D3748)
    pending: list[str] = []
    for category, entries in coordinates.items():
        for key, fields in entries.items():
            for field_name in fields:
                is_locked = (category, key, field_name) in LOCKED_OVERRIDES
                if (category, key, field_name) not in applied_keys and not is_locked:
                    pending.append(f"{category}/{key}/{field_name}")

    print(f"Aplicados: {len(applied)}")
    for line in applied:
        print(f"  + {line}")

    print(f"\nOmitidos (contradicen un color ya confirmado): {len(skipped_locked)}")
    for line in skipped_locked:
        print(f"  ! {line}")

    if unmapped_filenames:
        print(f"\nNombres de colores_plantillas.json sin mapeo o sin caja correspondiente: {len(unmapped_filenames)}")
        for line in unmapped_filenames:
            print(f"  ? {line}")

    print(f"\nSin dato de color (quedan en el default #2D3748 del motor): {len(pending)}")
    for line in pending:
        print(f"  - {line}")

    if not args.dry_run:
        COMUNICADOS_COORDINATES_PATH.write_text(
            json.dumps(coordinates, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"\nEscrito: {COMUNICADOS_COORDINATES_PATH}")
    else:
        print("\n(--dry-run: no se escribio nada)")


if __name__ == "__main__":
    main()
