from types import SimpleNamespace
from unittest.mock import patch

import pytest
from PIL import Image, ImageDraw

from gran_auto.render.polaroid import (
    PhotoBox,
    PhotoFetchError,
    fetch_employee_photo,
    render_polaroid_card,
    smart_crop_center,
)


def test_smart_crop_center_produces_exact_target_size_from_wide_source():
    source = Image.new("RGB", (1000, 400), "blue")
    cropped = smart_crop_center(source, 300, 300)
    assert cropped.size == (300, 300)


def test_smart_crop_center_produces_exact_target_size_from_tall_source():
    source = Image.new("RGB", (400, 1000), "blue")
    cropped = smart_crop_center(source, 300, 300)
    assert cropped.size == (300, 300)


def test_smart_crop_center_matches_target_aspect_ratio_exactly():
    source = Image.new("RGB", (777, 333), "red")
    cropped = smart_crop_center(source, 200, 500)
    assert cropped.size == (200, 500)


def test_render_polaroid_card_pastes_photo_and_draws_name_role(font_manager):
    canvas = Image.new("RGB", (1000, 1000), "white")
    draw = ImageDraw.Draw(canvas)
    photo = Image.new("RGB", (600, 600), "green")
    photo_box = PhotoBox(x=50, y=50, w=400, h=400)

    result = render_polaroid_card(
        canvas, draw, photo_box, nombre="Ana Garcia", puesto="Analista de RRHH",
        photo=photo, font_manager=font_manager,
    )

    assert result.role_font_size == round(result.name_font_size * 0.8)
    assert not result.overflowed
    # La zona de la foto debe haber quedado pintada de verde.
    assert canvas.getpixel((photo_box.x + 10, photo_box.y + 10)) == (0, 128, 0)


def test_render_polaroid_card_shrinks_very_long_name(font_manager):
    canvas = Image.new("RGB", (1000, 1000), "white")
    draw = ImageDraw.Draw(canvas)
    photo = Image.new("RGB", (200, 200), "green")
    photo_box = PhotoBox(x=0, y=0, w=150, h=150)

    result = render_polaroid_card(
        canvas, draw, photo_box,
        nombre="Maria Fernanda de los Angeles Rodriguez Hernandez",
        puesto="Coordinadora", photo=photo, font_manager=font_manager,
        min_name_font_size=18, max_name_font_size=48,
    )
    assert result.name_font_size < 48


def test_render_polaroid_card_respects_card_box_bottom_bound(font_manager):
    canvas = Image.new("RGB", (1000, 1000), "white")
    draw = ImageDraw.Draw(canvas)
    photo = Image.new("RGB", (200, 200), "green")
    photo_box = PhotoBox(x=50, y=50, w=300, h=300)
    # tarjeta con muy poco margen inferior: fuerza un shrink adicional
    card_box = PhotoBox(x=40, y=40, w=320, h=360)

    result = render_polaroid_card(
        canvas, draw, photo_box, nombre="Ana Garcia", puesto="Analista de RRHH",
        photo=photo, font_manager=font_manager, card_box=card_box,
        max_name_font_size=48, min_name_font_size=18,
    )
    assert result.name_font_size < 48


def test_render_polaroid_card_draws_extra_line_when_given(font_manager):
    import numpy as np

    canvas = Image.new("RGB", (1000, 1000), "white")
    draw = ImageDraw.Draw(canvas)
    photo = Image.new("RGB", (600, 600), "green")
    photo_box = PhotoBox(x=50, y=50, w=400, h=400)

    render_polaroid_card(
        canvas, draw, photo_box, nombre="Ana Garcia", puesto="Analista de RRHH",
        photo=photo, font_manager=font_manager, extra_line="15 de marzo",
    )
    # algo (no blanco) se dibujo en la franja donde va la tercera linea
    below_role_only = canvas.crop((
        photo_box.x, photo_box.y + photo_box.h + 120,
        photo_box.x + photo_box.w, photo_box.y + photo_box.h + 220,
    ))
    arr = np.array(below_role_only.convert("L"))
    assert (arr < 250).any()


def test_render_polaroid_card_extra_line_respects_card_box_bound(font_manager):
    canvas = Image.new("RGB", (1000, 1000), "white")
    draw = ImageDraw.Draw(canvas)
    photo = Image.new("RGB", (200, 200), "green")
    photo_box = PhotoBox(x=50, y=50, w=300, h=300)
    # tarjeta apenas mas alta que la foto: forzosamente debe achicar todo
    # para que quepan nombre + puesto + dia sin salirse
    card_box = PhotoBox(x=40, y=40, w=320, h=400)

    without_extra = render_polaroid_card(
        canvas, draw, photo_box, nombre="Ana Garcia", puesto="Analista de RRHH",
        photo=photo, font_manager=font_manager, card_box=card_box,
        max_name_font_size=48, min_name_font_size=18,
    )
    with_extra = render_polaroid_card(
        canvas, draw, photo_box, nombre="Ana Garcia", puesto="Analista de RRHH",
        photo=photo, font_manager=font_manager, card_box=card_box, extra_line="15 de marzo",
        max_name_font_size=48, min_name_font_size=18,
    )
    # con una linea mas que acotar en el mismo espacio, el nombre nunca deberia
    # quedar mas grande que sin la linea extra
    assert with_extra.name_font_size <= without_extra.name_font_size


def test_render_polaroid_card_without_card_box_keeps_old_behavior(font_manager):
    canvas = Image.new("RGB", (1000, 1000), "white")
    draw = ImageDraw.Draw(canvas)
    photo = Image.new("RGB", (600, 600), "green")
    photo_box = PhotoBox(x=50, y=50, w=400, h=400)

    result = render_polaroid_card(
        canvas, draw, photo_box, nombre="Ana Garcia", puesto="Analista de RRHH",
        photo=photo, font_manager=font_manager, card_box=None,
    )
    assert result.name_font_size == 48  # max_name_font_size por defecto, sin acotar


def test_fetch_employee_photo_raises_on_non_image_content_type():
    fake_response = SimpleNamespace(
        headers={"Content-Type": "text/html"},
        content=b"<html></html>",
        raise_for_status=lambda: None,
    )
    with patch("gran_auto.render.polaroid.requests.get", return_value=fake_response):
        with pytest.raises(PhotoFetchError):
            fetch_employee_photo("https://example.com/foto.jpg")
