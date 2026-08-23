from gran_auto.config import COMUNICADOS_COORDINATES_PATH
from gran_auto.render.coordinates import get_box, load_coordinates


def test_load_coordinates_reads_master_json():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    assert "eventos_internos" in coordinates
    assert "01" in coordinates["eventos_internos"]


def test_get_box_returns_expected_geometry():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    box = get_box(coordinates, "eventos_internos", "01")
    assert box.geometry.x == 780
    assert box.geometry.y == 1027
    assert box.geometry.w == 2946
    assert box.geometry.h == 2552


def test_get_box_missing_key_raises_clear_error():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    try:
        get_box(coordinates, "eventos_internos", "99")
        assert False, "se esperaba KeyError"
    except KeyError as exc:
        assert "eventos_internos" in str(exc)
        assert "99" in str(exc)


def test_titulo_fields_default_to_centered_bold():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    titulo = get_box(coordinates, "extras", "1", field="titulo")
    assert titulo.style.align == "center"
    assert titulo.style.font_weight == "extrabold"


def test_contenido_fields_default_to_left_regular():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    contenido = get_box(coordinates, "eventos_internos", "01")
    assert contenido.style.align == "left"
    assert contenido.style.font_weight == "regular"


def test_explicit_color_override_is_preserved():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    box = get_box(coordinates, "extras", "3", field="contenido_en_rojo")
    assert box.style.color_override == "#D32F2F"


def test_atentamente_is_centered_and_bold_per_json():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    box = get_box(coordinates, "hoja_membretada", "01", field="atentamente")
    assert box.style.align == "center"
    assert box.style.font_weight == "bold"


def test_contenido_without_sibling_titulo_gets_embedded_title_styling():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    contenido = get_box(coordinates, "eventos_internos", "01")
    assert contenido.style.title_size_ratio > 1.0


def test_contenido_with_sibling_titulo_does_not_get_embedded_title_styling():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    contenido = get_box(coordinates, "extras", "1", field="contenido")
    assert contenido.style.title_size_ratio == 1.0


def test_contenido_en_rojo_with_sibling_titulo_grande_does_not_get_embedded_title_styling():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    contenido = get_box(coordinates, "extras", "3", field="contenido_en_rojo")
    assert contenido.style.title_size_ratio == 1.0


def test_standalone_titulo_field_does_not_get_embedded_title_styling():
    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    titulo = get_box(coordinates, "extras", "1", field="titulo")
    assert titulo.style.title_size_ratio == 1.0
