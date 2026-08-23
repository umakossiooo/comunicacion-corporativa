"""Renderizado del numero del dia de cumpleanos, usando coordenadas
precalculadas offline (no deteccion en tiempo real) por plantilla de mes.

Las coordenadas viven en un JSON externo (ver
coordinates/coordenadas_numero_dia.json) con una entrada por mes: el hueco
horizontal disponible entre el icono del pastel y la palabra del mes
(hueco_x0/hueco_x1), la altura a la que debe renderizarse el numero para
igualar la cap-height de la palabra del mes (h), y la coordenada Y donde
arranca (arriba) esa palabra (y). El codigo nunca hardcodea estos valores:
siempre los lee del JSON, para que un rediseno de plantilla solo requiera
actualizar el archivo, no el codigo.
"""
from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from PIL import ImageDraw

from .fonts import FontManager, FontWeight

MONTHS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


class DayNumberCoordinatesError(Exception):
    pass


class DayNumberRenderError(Exception):
    pass


@dataclass(frozen=True)
class DayNumberZone:
    hueco_x0: int
    hueco_x1: int
    y: int
    h: int
    mes_x0: int
    mes_x1: int


def _normalize_month(month: str) -> str:
    decomposed = unicodedata.normalize("NFKD", month.strip().lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def load_day_number_coordinates(path: Path) -> dict[str, DayNumberZone]:
    """Carga y valida coordenadas_numero_dia.json. Lanza
    DayNumberCoordinatesError de inmediato si falta algun mes, en vez de
    fallar despues al intentar usarlo."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))

    missing = [month for month in MONTHS if month not in raw]
    if missing:
        raise DayNumberCoordinatesError(
            f"Faltan meses en {path}: {missing}. Se esperaban las 12 claves: {list(MONTHS)}"
        )

    zones: dict[str, DayNumberZone] = {}
    for month in MONTHS:
        entry = raw[month]
        try:
            zones[month] = DayNumberZone(
                hueco_x0=entry["hueco_x0"],
                hueco_x1=entry["hueco_x1"],
                y=entry["y"],
                h=entry["h"],
                mes_x0=entry["mes_x0"],
                mes_x1=entry["mes_x1"],
            )
        except KeyError as exc:
            raise DayNumberCoordinatesError(f"Entrada de '{month}' incompleta en {path}: falta {exc}") from exc

    return zones


def _font_size_for_cap_height(
    font_manager: FontManager,
    weight: FontWeight,
    target_height: int,
    reference_glyph: str = "3",
) -> int:
    """Encuentra el tamano de fuente cuya altura de tinta real (bounding box
    del glifo `reference_glyph`, no el tamano nominal usado como proxy)
    iguala target_height. La altura de tinta escala ~linealmente con el
    tamano nominal, asi que se estima por proporcion desde una muestra y se
    afina con una busqueda local corta."""
    probe_size = 100
    probe_font = font_manager.get(weight, probe_size)
    _, top, _, bottom = probe_font.getbbox(reference_glyph)
    probe_height = bottom - top
    if probe_height <= 0:
        raise DayNumberRenderError(f"No se pudo medir la altura del glifo '{reference_glyph}'")

    estimated = max(round(probe_size * (target_height / probe_height)), 1)

    best_size = estimated
    best_diff: int | None = None
    for size in range(max(estimated - 3, 1), estimated + 4):
        font = font_manager.get(weight, size)
        _, t, _, b = font.getbbox(reference_glyph)
        diff = abs((b - t) - target_height)
        if best_diff is None or diff < best_diff:
            best_diff = diff
            best_size = size
    return best_size


def draw_day_number(
    draw: ImageDraw.ImageDraw,
    month: str,
    day: int,
    coordinates: dict[str, DayNumberZone],
    font_manager: FontManager,
    color: str = "#FFFFFF",
    weight: FontWeight = "bold",
) -> None:
    """Dibuja `day` centrado en el hueco entre el icono del pastel y la
    palabra del mes, a la cap-height de esa palabra (zone.h), alineado
    arriba con zone.y. Sin badge ni fondo: solo el texto plano, como el
    resto del titulo."""
    if not 1 <= day <= 31:
        raise DayNumberRenderError(f"day fuera de rango (1-31): {day}")

    normalized_month = _normalize_month(month)
    zone = coordinates.get(normalized_month)
    if zone is None:
        raise DayNumberRenderError(
            f"No hay coordenadas para el mes '{month}' (normalizado: '{normalized_month}'). "
            f"Meses disponibles: {sorted(coordinates)}"
        )

    font_size = _font_size_for_cap_height(font_manager, weight, zone.h)
    font = font_manager.get(weight, font_size)

    text = str(day)
    left, top, right, bottom = font.getbbox(text)
    text_width = right - left

    hueco_width = zone.hueco_x1 - zone.hueco_x0
    x = zone.hueco_x0 + (hueco_width - text_width) / 2 - left
    y = zone.y - top

    draw.text((x, y), text, font=font, fill=color)
