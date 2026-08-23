from pathlib import Path

import pytest
from PIL import Image

from gran_auto.render.slot_detection import SlotDetectionError, detect_photo_slots

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"

pytestmark = pytest.mark.skipif(
    not TEMPLATES_DIR.exists() or not any(TEMPLATES_DIR.rglob("n*.jpg")),
    reason="plantillas reales no disponibles en este entorno",
)


@pytest.mark.parametrize(
    "relative_path,expected_count",
    [
        ("bienvenidas/n01.jpg", 1),
        ("bienvenidas/n04.jpg", 4),
        ("bienvenidas/n07.jpg", 7),
        ("bienvenidas/n10.jpg", 10),
        ("cumpleanos_dia/enero/n01.jpg", 1),
        ("cumpleanos_dia/enero/n10.jpg", 10),
        ("cumpleanos_dia/septiembre/n01.jpg", 1),
        ("cumpleanos_dia/octubre/n01.jpg", 1),
        ("cumpleanos_dia/diciembre/n10.jpg", 10),
        ("cumpleanos_mes/marzo/n05.jpg", 5),
    ],
)
def test_detects_expected_slot_count_on_real_templates(relative_path, expected_count):
    path = TEMPLATES_DIR / relative_path
    if not path.exists():
        pytest.skip(f"no existe {path}")
    slots = detect_photo_slots(Image.open(path))
    assert len(slots) == expected_count


def test_slots_are_ordered_left_to_right_within_a_row():
    path = TEMPLATES_DIR / "bienvenidas" / "n04.jpg"
    if not path.exists():
        pytest.skip("plantilla no disponible")
    slots = detect_photo_slots(Image.open(path))
    xs = [s.photo_box.x for s in slots]
    assert xs == sorted(xs)


def test_slots_are_ordered_top_to_bottom_by_row():
    path = TEMPLATES_DIR / "bienvenidas" / "n10.jpg"
    if not path.exists():
        pytest.skip("plantilla no disponible")
    slots = detect_photo_slots(Image.open(path))
    # primeros 5 deben ser la fila de arriba, siguientes 5 la de abajo
    top_row_y = [s.photo_box.y for s in slots[:5]]
    bottom_row_y = [s.photo_box.y for s in slots[5:]]
    assert max(top_row_y) < min(bottom_row_y)


def test_card_box_fully_contains_photo_box():
    path = TEMPLATES_DIR / "cumpleanos_dia" / "enero" / "n04.jpg"
    if not path.exists():
        pytest.skip("plantilla no disponible")
    slots = detect_photo_slots(Image.open(path))
    for slot in slots:
        p, c = slot.photo_box, slot.card_box
        assert c.x <= p.x
        assert c.y <= p.y
        assert c.x + c.w >= p.x + p.w
        assert c.y + c.h >= p.y + p.h


def test_card_box_leaves_room_below_photo_for_caption():
    path = TEMPLATES_DIR / "bienvenidas" / "n04.jpg"
    if not path.exists():
        pytest.skip("plantilla no disponible")
    slots = detect_photo_slots(Image.open(path))
    for slot in slots:
        p, c = slot.photo_box, slot.card_box
        bottom_margin = (c.y + c.h) - (p.y + p.h)
        assert bottom_margin > 30


def test_synthetic_image_with_no_white_blocks_raises():
    img = Image.new("RGB", (200, 200), "#3355AA")
    with pytest.raises(SlotDetectionError):
        detect_photo_slots(img)
