from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import theme
from .engine import Align, BoxGeometry, FontWeight, TextBoxStyle

_CENTERED_KEYWORDS = ("titulo", "atentamente")
_CONTENT_FIELDS = ("contenido", "contenido_en_rojo")
_TITLE_FIELDS = ("titulo", "titulo_grande")


@dataclass(frozen=True)
class ResolvedBox:
    geometry: BoxGeometry
    style: TextBoxStyle


def _default_align(field_name: str) -> Align:
    lowered = field_name.lower()
    if any(keyword in lowered for keyword in _CENTERED_KEYWORDS):
        return "center"
    return "left"


def _default_font_weight(field_name: str) -> FontWeight:
    return "bold" if "titulo" in field_name.lower() else "regular"


def _default_max_font_size(field_name: str) -> int:
    if field_name in _TITLE_FIELDS:
        return theme.TITLE_FIELD_MAX_FONT_SIZE
    return theme.FONT_MAX_SIZE_DEFAULT


def resolve_box(field_name: str, raw_box: dict[str, Any], has_sibling_title: bool = False) -> ResolvedBox:
    """Convierte una entrada cruda del JSON de coordenadas en (BoxGeometry, TextBoxStyle),
    aplicando los defaults documentados cuando el campo no trae align/font_weight explicitos:
    alineacion centrada para campos titulo*/atentamente, izquierda para el resto;
    peso bold para titulo*, regular para el resto.

    Si `field_name` es un campo de contenido (contenido/contenido_en_rojo) y la
    clave NO tiene ademas su propia caja titulo/titulo_grande por separado
    (`has_sibling_title=False`), el primer bloque de texto de esa caja se
    trata como titulo embebido: mas grande y en title_weight, para
    distinguirse del resto del cuerpo (ver TextBoxStyle.title_size_ratio).

    Los campos titulo/titulo_grande STANDALONE (todo el campo es titulo, ej.
    extras/1 y extras/3) usan un max_font_size mucho mas alto que el resto
    (TITLE_FIELD_MAX_FONT_SIZE) para que el auto-shrink los deje llenar toda
    su caja en vez de topar en el limite pensado para parrafos de cuerpo.
    """
    is_content_field = field_name in _CONTENT_FIELDS
    title_size_ratio = theme.TITLE_SIZE_RATIO_DEFAULT if (is_content_field and not has_sibling_title) else 1.0

    geometry = BoxGeometry(x=raw_box["x"], y=raw_box["y"], w=raw_box["w"], h=raw_box["h"])
    style = TextBoxStyle(
        align=raw_box.get("align", _default_align(field_name)),
        vertical_align=raw_box.get("vertical_align", "middle"),
        font_weight=raw_box.get("font_weight", _default_font_weight(field_name)),
        color_override=raw_box.get("color_override"),
        max_font_size=raw_box.get("max_font_size", _default_max_font_size(field_name)),
        min_font_size=raw_box.get("min_font_size", theme.FONT_MIN_SIZE_DEFAULT),
        line_spacing=raw_box.get("line_spacing", theme.LINE_SPACING_DEFAULT),
        padding=raw_box.get("padding", theme.BOX_PADDING_PX),
        bullet_indent_px=raw_box.get("bullet_indent_px", theme.BULLET_INDENT_PX_DEFAULT),
        paragraph_spacing_px=raw_box.get("paragraph_spacing_px", theme.PARAGRAPH_SPACING_PX_DEFAULT),
        title_size_ratio=raw_box.get("title_size_ratio", title_size_ratio),
        title_weight=raw_box.get("title_weight", theme.TITLE_WEIGHT_DEFAULT),
    )
    return ResolvedBox(geometry=geometry, style=style)


CoordinatesTable = dict[str, dict[str, dict[str, ResolvedBox]]]


def load_coordinates(path: Path) -> CoordinatesTable:
    """Carga el JSON maestro de coordenadas (categoria -> clave -> campo -> caja)
    y resuelve cada caja a (BoxGeometry, TextBoxStyle)."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    resolved: CoordinatesTable = {}
    for category, entries in raw.items():
        resolved[category] = {}
        for key, fields in entries.items():
            has_sibling_title = any(f in fields for f in _TITLE_FIELDS)
            resolved[category][key] = {
                field_name: resolve_box(field_name, box, has_sibling_title)
                for field_name, box in fields.items()
            }
    return resolved


def get_box(coordinates: CoordinatesTable, category: str, key: str, field: str = "contenido") -> ResolvedBox:
    try:
        return coordinates[category][key][field]
    except KeyError as exc:
        raise KeyError(f"No existe la caja '{field}' para categoria='{category}' clave='{key}'") from exc
