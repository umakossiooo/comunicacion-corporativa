from PIL import Image

from gran_auto.render.slots import MissingSlotVariantError, get_template_path, resolve_template_for_group


def _make_slot_template(tmp_path, n_slots: int, canvas=(600, 600)):
    template_dir = tmp_path / "bienvenidas"
    template_dir.mkdir(exist_ok=True)

    img = Image.new("RGB", canvas, "#EFEFEF")
    slot_w, slot_h = 80, 80
    for i in range(n_slots):
        row, col = divmod(i, 5)
        x = 20 + col * (slot_w + 20)
        y = 20 + row * (slot_h + 40)
        for py in range(y, y + slot_h):
            for px in range(x, x + slot_w):
                img.putpixel((px, py), (255, 255, 255))

    path = template_dir / f"n{n_slots:02d}.jpg"
    img.save(path, quality=95)
    return template_dir


def test_get_template_path_returns_existing_file(tmp_path):
    template_dir = _make_slot_template(tmp_path, 4)
    path = get_template_path(template_dir, 4)
    assert path.name == "n04.jpg"


def test_get_template_path_missing_raises_with_available_list(tmp_path):
    template_dir = _make_slot_template(tmp_path, 4)
    try:
        get_template_path(template_dir, 7)
        assert False, "se esperaba MissingSlotVariantError"
    except MissingSlotVariantError as exc:
        assert "7" in str(exc) or "N=7" in str(exc)
        assert "[4]" in str(exc)


def test_resolve_template_for_group_detects_matching_slot_count(tmp_path):
    template_dir = _make_slot_template(tmp_path, 3)
    resolved = resolve_template_for_group(template_dir, 3)
    assert resolved.path.name == "n03.jpg"
    assert len(resolved.slots) == 3


def test_resolve_template_for_group_raises_on_mismatch(tmp_path):
    # crea n05.jpg pero con solo 2 bloques blancos reales -> mismatch
    template_dir = tmp_path / "bienvenidas"
    template_dir.mkdir(exist_ok=True)
    img = Image.new("RGB", (400, 300), "#EFEFEF")
    for py in range(20, 120):
        for px in range(20, 120):
            img.putpixel((px, py), (255, 255, 255))
    for py in range(20, 120):
        for px in range(200, 300):
            img.putpixel((px, py), (255, 255, 255))
    img.save(template_dir / "n05.jpg", quality=95)

    from gran_auto.render.slots import SlotsConfigError
    try:
        resolve_template_for_group(template_dir, 5)
        assert False, "se esperaba SlotsConfigError"
    except SlotsConfigError as exc:
        assert "5" in str(exc)
