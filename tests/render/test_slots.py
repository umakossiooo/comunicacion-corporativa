import json

import pytest
from PIL import Image

from gran_auto.render.slots import MissingSlotVariantError, SlotsConfigError, get_variant_for_group_size, load_slots_config


def _write_variant_dir(tmp_path, n_slots: int, canvas=(400, 400), mismatch_canvas=False):
    template_dir = tmp_path / "bienvenidas"
    template_dir.mkdir(exist_ok=True)

    art_file = f"arte_n{n_slots}.png"
    real_canvas = (canvas[0] + 50, canvas[1]) if mismatch_canvas else canvas
    Image.new("RGB", real_canvas, "white").save(template_dir / art_file)

    slots = [
        {"index": i, "x_foto": i * 40, "y_foto": 10, "w_foto": 30, "h_foto": 30}
        for i in range(n_slots)
    ]
    config = {
        "variants": {
            str(n_slots): {
                "file": art_file,
                "canvas": {"w": canvas[0], "h": canvas[1]},
                "slots": slots,
            }
        }
    }
    (template_dir / "slots_config.json").write_text(json.dumps(config), encoding="utf-8")
    return template_dir


def test_load_slots_config_reads_valid_variant(tmp_path):
    template_dir = _write_variant_dir(tmp_path, n_slots=4)
    variants = load_slots_config(template_dir)
    assert 4 in variants
    assert len(variants[4].slots) == 4


def test_get_variant_for_group_size_returns_exact_match(tmp_path):
    template_dir = _write_variant_dir(tmp_path, n_slots=4)
    variants = load_slots_config(template_dir)
    variant = get_variant_for_group_size(variants, 4)
    assert variant.n_slots == 4


def test_get_variant_for_group_size_raises_when_missing(tmp_path):
    template_dir = _write_variant_dir(tmp_path, n_slots=4)
    variants = load_slots_config(template_dir)
    with pytest.raises(MissingSlotVariantError):
        get_variant_for_group_size(variants, 7)


def test_slot_count_mismatch_raises(tmp_path):
    template_dir = tmp_path / "bienvenidas"
    template_dir.mkdir()
    Image.new("RGB", (400, 400), "white").save(template_dir / "arte_n3.png")
    config = {
        "variants": {
            "3": {
                "file": "arte_n3.png",
                "canvas": {"w": 400, "h": 400},
                "slots": [{"index": 0, "x_foto": 0, "y_foto": 0, "w_foto": 10, "h_foto": 10}],
            }
        }
    }
    (template_dir / "slots_config.json").write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(SlotsConfigError):
        load_slots_config(template_dir)


def test_canvas_dimension_mismatch_raises(tmp_path):
    template_dir = _write_variant_dir(tmp_path, n_slots=2, mismatch_canvas=True)
    with pytest.raises(SlotsConfigError):
        load_slots_config(template_dir)
