from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from gran_auto.config import COORDINATES_DIR
from gran_auto.render.day_number import (
    DayNumberRenderError,
    DayNumberZone,
    draw_day_number,
    load_day_number_coordinates,
)

REAL_COORDINATES_PATH = COORDINATES_DIR / "coordenadas_numero_dia.json"


def _mock_zone() -> dict[str, DayNumberZone]:
    return {
        "marzo": DayNumberZone(hueco_x0=1761, hueco_x1=2045, y=470, h=120, mes_x0=2045, mes_x1=2600),
    }


def _ink_bbox(image: Image.Image) -> tuple[int, int, int, int]:
    arr = np.array(image.convert("L"))
    ys, xs = np.where(arr > 200)  # texto blanco sobre fondo oscuro
    return xs.min(), ys.min(), xs.max(), ys.max()


@pytest.mark.parametrize("day", [1, 9, 15, 30, 31])
def test_day_number_is_centered_in_the_hueco(day, font_manager):
    zone = _mock_zone()["marzo"]
    canvas = Image.new("RGB", (4138, 900), "#1A1D20")  # fondo oscuro, numero blanco
    draw = ImageDraw.Draw(canvas)

    draw_day_number(draw, "marzo", day, _mock_zone(), font_manager)

    crop = canvas.crop((zone.hueco_x0 - 50, 0, zone.hueco_x1 + 50, 900))
    x0, y0, x1, y1 = _ink_bbox(crop)
    ink_center_x = (x0 + x1) / 2 + (zone.hueco_x0 - 50)
    expected_center_x = (zone.hueco_x0 + zone.hueco_x1) / 2
    assert abs(ink_center_x - expected_center_x) < 4


def test_unknown_month_raises_clear_error(font_manager):
    draw = ImageDraw.Draw(Image.new("RGB", (100, 100)))
    with pytest.raises(DayNumberRenderError):
        draw_day_number(draw, "mesinventado", 15, _mock_zone(), font_manager)


@pytest.mark.parametrize("day", [0, -1, 32, 100])
def test_day_out_of_range_raises(day, font_manager):
    draw = ImageDraw.Draw(Image.new("RGB", (100, 100)))
    with pytest.raises(DayNumberRenderError):
        draw_day_number(draw, "marzo", day, _mock_zone(), font_manager)


def test_load_real_coordinates_file_has_all_twelve_months():
    if not REAL_COORDINATES_PATH.exists():
        pytest.skip("coordenadas_numero_dia.json no disponible en este entorno")
    coordinates = load_day_number_coordinates(REAL_COORDINATES_PATH)
    assert len(coordinates) == 12
    assert "marzo" in coordinates
    assert "septiembre" in coordinates
