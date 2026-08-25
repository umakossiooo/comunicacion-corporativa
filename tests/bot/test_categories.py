from gran_auto.bot.categories import (
    fields_for_key,
    keys_for_category,
    needs_disambiguation,
    resolve_category_payload,
)
from gran_auto.config import COMUNICADOS_COORDINATES_PATH
from gran_auto.render.coordinates import load_coordinates

COORDINATES = load_coordinates(COMUNICADOS_COORDINATES_PATH)


def test_resolve_category_payload_known_single():
    assert resolve_category_payload("Campañas de Salud") == ["campanas_salud"]


def test_resolve_category_payload_unknown_returns_none():
    assert resolve_category_payload("Botón inventado") is None


def test_especiales_extras_needs_disambiguation():
    assert needs_disambiguation("Especiales / Extras") is True


def test_single_category_does_not_need_disambiguation():
    assert needs_disambiguation("Campañas de Salud") is False


def test_keys_for_category_matches_json():
    keys = keys_for_category("reclutamiento_interno", COORDINATES)
    assert keys == [f"12-{i:02d}" for i in range(1, 13)]


def test_fields_for_key_matches_json():
    fields = fields_for_key("hoja_membretada", "01", COORDINATES)
    assert fields == ["contenido", "atentamente"]
