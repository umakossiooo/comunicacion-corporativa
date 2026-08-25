"""Compone la imagen final de un comunicado: abre la plantilla real de
`category/key` y dibuja cada campo de texto en su caja, segun
`comunicados_coordinates.json`. Extraido del loop que ya usaba
`scripts/check_comunicados_placement.py`, para que el bot de WhatsApp (y
cualquier otro caller) tenga una funcion pura que reusar en vez de reimplementar
el loop plantilla+coordenadas+render_text_box."""
from __future__ import annotations

from PIL import Image, ImageDraw

from ..config import TEMPLATES_DIR
from .coordinates import CoordinatesTable
from .engine import render_text_box
from .fonts import FontManager


class ComunicadoNotFoundError(Exception):
    pass


class MissingFieldTextError(Exception):
    pass


def compose_comunicado(
    category: str,
    key: str,
    field_texts: dict[str, str],
    coordinates: CoordinatesTable,
    font_manager: FontManager,
) -> Image.Image:
    """Devuelve el canvas final (RGB) con todos los campos de `category/key`
    ya dibujados. `field_texts` debe traer una entrada por cada nombre de
    campo que `coordinates[category][key]` define (ver esa misma clave para
    saber cuales campos pedir antes de llamar esta funcion)."""
    try:
        fields = coordinates[category][key]
    except KeyError as exc:
        raise ComunicadoNotFoundError(f"No existe coordenadas para categoria='{category}' clave='{key}'") from exc

    template_path = TEMPLATES_DIR / "comunicados" / category / f"{key}.jpg"
    if not template_path.exists():
        raise ComunicadoNotFoundError(f"No existe la plantilla {template_path}")

    canvas = Image.open(template_path).convert("RGB")
    draw = ImageDraw.Draw(canvas)

    for field_name, resolved_box in fields.items():
        if field_name not in field_texts:
            raise MissingFieldTextError(f"Falta el texto del campo '{field_name}' para {category}/{key}")
        render_text_box(draw, field_texts[field_name], resolved_box.geometry, resolved_box.style, font_manager)

    return canvas
