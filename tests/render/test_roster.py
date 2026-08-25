import pytest
from PIL import Image

from gran_auto.render.roster import RosterPerson, render_roster
from gran_auto.render.slots import MissingSlotVariantError


def _make_slot_template(tmp_path, n_slots: int, canvas=(2400, 1800)):
    template_dir = tmp_path / "bienvenidas"
    template_dir.mkdir(exist_ok=True)

    img = Image.new("RGB", canvas, "#EFEFEF")
    slot_w, slot_h = 360, 360
    cols = min(n_slots, 5)
    for i in range(n_slots):
        row, col = divmod(i, cols)
        x = 80 + col * (slot_w + 80)
        y = 80 + row * (slot_h + 320)
        for py in range(y, y + slot_h):
            for px in range(x, x + slot_w):
                img.putpixel((px, py), (255, 255, 255))

    path = template_dir / f"n{n_slots:02d}.jpg"
    img.save(path, quality=95)
    return template_dir


def _people(n: int, with_extra_line: bool = False) -> list[RosterPerson]:
    photo = Image.new("RGB", (300, 300), "green")
    return [
        RosterPerson(
            nombre=f"Empleado {i+1}",
            puesto="Analista",
            photo=photo,
            extra_line=f"{i+1} de marzo" if with_extra_line else None,
        )
        for i in range(n)
    ]


def test_render_roster_resolves_matching_template_and_draws_all_people(tmp_path, font_manager):
    template_dir = _make_slot_template(tmp_path, 3)
    result = render_roster(template_dir, _people(3), font_manager=font_manager)
    assert result.template_path.name == "n03.jpg"
    assert len(result.per_person) == 3


def test_render_roster_missing_variant_raises(tmp_path, font_manager):
    template_dir = _make_slot_template(tmp_path, 3)
    with pytest.raises(MissingSlotVariantError):
        render_roster(template_dir, _people(5), font_manager=font_manager)


def test_render_roster_passes_extra_line_per_person(tmp_path, font_manager):
    template_dir = _make_slot_template(tmp_path, 2)
    result = render_roster(template_dir, _people(2, with_extra_line=True), font_manager=font_manager)
    assert len(result.per_person) == 2
    assert not any(p.overflowed for p in result.per_person)
