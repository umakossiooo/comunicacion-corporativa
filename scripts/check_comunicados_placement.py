"""Renderiza texto de muestra sobre las plantillas reales de comunicados,
usando coordinates/comunicados_coordinates.json, para verificar visualmente
que las cajas de texto realmente encajan bien en cada diseno real (hasta
ahora solo se habian probado contra lienzos sinteticos).

Uso:
    python scripts/check_comunicados_placement.py [--out var/preview/comunicados_check]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image, ImageDraw

from gran_auto.config import COMUNICADOS_COORDINATES_PATH, FONT_FILES, TEMPLATES_DIR
from gran_auto.render.coordinates import load_coordinates
from gran_auto.render.engine import render_text_box
from gran_auto.render.fonts import FontManager

BODY_TEXT = (
    "Titulo del comunicado de ejemplo\n\n"
    "Este es un parrafo introductorio de prueba con **una palabra clave en negritas** "
    "para validar que el word-wrap y el auto-shrink se comporten bien sobre la arte real.\n\n"
    "• Fecha: **15 de septiembre**\n"
    "• Horario: **10:00 a 13:00 hrs**\n"
    "• Lugar: **sede central**\n\n"
    "Gracias por su atencion."
)
TITULO_TEXT = "Titulo de Ejemplo"
ATENTAMENTE_TEXT = "Direccion de Recursos Humanos"

# fechas_especiales son tarjetas conmemorativas de una fecha puntual (ej. "Dia
# de la Independencia"): el mensaje real es breve, no un anuncio corporativo
# con vinetas -- usar el mismo BODY_TEXT largo aqui subestima el tamano de
# fuente que realmente se usaria en produccion.
FECHAS_ESPECIALES_TEXT = (
    "Feliz Dia de la Independencia\n\n"
    "Que este dia nos llene de **orgullo** y celebracion en equipo."
)

SAMPLE_TEXT_BY_FIELD = {
    "contenido": BODY_TEXT,
    "contenido_en_rojo": BODY_TEXT,
    "titulo": TITULO_TEXT,
    "titulo_grande": TITULO_TEXT,
    "atentamente": ATENTAMENTE_TEXT,
}

SAMPLE_TEXT_BY_CATEGORY = {
    "fechas_especiales": FECHAS_ESPECIALES_TEXT,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="var/preview/comunicados_check")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    font_manager = FontManager(FONT_FILES)

    total = 0
    overflowed_count = 0
    missing_files = []

    for category, entries in coordinates.items():
        for key, fields in entries.items():
            template_path = TEMPLATES_DIR / "comunicados" / category / f"{key}.jpg"
            if not template_path.exists():
                missing_files.append(template_path)
                continue

            canvas = Image.open(template_path).convert("RGB")
            draw = ImageDraw.Draw(canvas)

            for field_name, resolved_box in fields.items():
                sample_text = SAMPLE_TEXT_BY_CATEGORY.get(category) or SAMPLE_TEXT_BY_FIELD.get(field_name, BODY_TEXT)
                result = render_text_box(draw, sample_text, resolved_box.geometry, resolved_box.style, font_manager)
                total += 1
                flag = ""
                if result.overflowed:
                    overflowed_count += 1
                    flag = "  <-- OVERFLOW"
                print(
                    f"{category}/{key}/{field_name}: font_size={result.font_size_used} "
                    f"lines={result.lines_rendered} overflowed={result.overflowed}{flag}"
                )

            out_path = out_dir / f"{category}__{key}.png"
            canvas.save(out_path)

    print()
    print(f"Total cajas renderizadas: {total}")
    print(f"Overflow detectado en: {overflowed_count}")
    if missing_files:
        print(f"Archivos de plantilla faltantes ({len(missing_files)}):")
        for path in missing_files:
            print(f"  {path}")


if __name__ == "__main__":
    main()
