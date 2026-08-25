import pytest
from PIL import Image

from gran_auto.config import COMUNICADOS_COORDINATES_PATH, TEMPLATES_DIR
from gran_auto.render.comunicado import ComunicadoNotFoundError, MissingFieldTextError, compose_comunicado
from gran_auto.render.coordinates import load_coordinates

COORDINATES = load_coordinates(COMUNICADOS_COORDINATES_PATH)


def test_compose_comunicado_renders_all_fields(font_manager):
    canvas = compose_comunicado(
        "hoja_membretada", "02", {"contenido": "Texto de prueba para hoja membretada."}, COORDINATES, font_manager
    )
    expected_size = Image.open(TEMPLATES_DIR / "comunicados" / "hoja_membretada" / "02.jpg").size
    assert canvas.size == expected_size
    assert canvas.mode == "RGB"


def test_compose_comunicado_multiple_fields(font_manager):
    canvas = compose_comunicado(
        "hoja_membretada",
        "01",
        {"contenido": "Cuerpo de prueba.", "atentamente": "Direccion de Recursos Humanos"},
        COORDINATES,
        font_manager,
    )
    expected_size = Image.open(TEMPLATES_DIR / "comunicados" / "hoja_membretada" / "01.jpg").size
    assert canvas.size == expected_size


def test_compose_comunicado_missing_field_text_raises(font_manager):
    with pytest.raises(MissingFieldTextError):
        compose_comunicado("hoja_membretada", "01", {"contenido": "Solo el cuerpo."}, COORDINATES, font_manager)


def test_compose_comunicado_unknown_key_raises(font_manager):
    with pytest.raises(ComunicadoNotFoundError):
        compose_comunicado("hoja_membretada", "99", {"contenido": "x"}, COORDINATES, font_manager)


def test_compose_comunicado_unknown_category_raises(font_manager):
    with pytest.raises(ComunicadoNotFoundError):
        compose_comunicado("categoria_inexistente", "01", {"contenido": "x"}, COORDINATES, font_manager)
