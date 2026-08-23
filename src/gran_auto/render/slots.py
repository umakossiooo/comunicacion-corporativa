from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .engine import BoxGeometry


class SlotsConfigError(Exception):
    pass


class MissingSlotVariantError(SlotsConfigError):
    pass


@dataclass(frozen=True)
class PhotoSlot:
    index: int
    x_foto: int
    y_foto: int
    w_foto: int
    h_foto: int


@dataclass(frozen=True)
class SlotVariant:
    n_slots: int
    file: Path
    canvas_w: int
    canvas_h: int
    slots: list[PhotoSlot]
    posicion_numero_dia: BoxGeometry | None = None


def load_slots_config(template_dir: Path, validate_canvas: bool = True) -> dict[int, SlotVariant]:
    """Lee slots_config.json de `template_dir` (una entrada por variante de N
    slots, N=1..10) y la valida: el numero de slots declarado debe coincidir
    con la clave, y (si validate_canvas) las dimensiones del PNG real deben
    coincidir con el canvas declarado, para detectar coordenadas desalineadas
    en el momento de cargar en vez de al renderizar.
    """
    config_path = template_dir / "slots_config.json"
    if not config_path.exists():
        raise SlotsConfigError(f"No existe {config_path}")

    raw = json.loads(config_path.read_text(encoding="utf-8"))
    variants: dict[int, SlotVariant] = {}

    for key, entry in raw.get("variants", {}).items():
        n_slots = int(key)
        slots = [
            PhotoSlot(index=s["index"], x_foto=s["x_foto"], y_foto=s["y_foto"], w_foto=s["w_foto"], h_foto=s["h_foto"])
            for s in entry["slots"]
        ]
        if len(slots) != n_slots:
            raise SlotsConfigError(f"La variante '{key}' declara {len(slots)} slots pero la clave indica {n_slots}")

        file_path = template_dir / entry["file"]
        canvas = entry["canvas"]

        if validate_canvas:
            if not file_path.exists():
                raise SlotsConfigError(f"No existe el archivo de arte '{file_path}' para la variante '{key}'")
            with Image.open(file_path) as img:
                actual_size = img.size
            expected_size = (canvas["w"], canvas["h"])
            if actual_size != expected_size:
                raise SlotsConfigError(
                    f"Dimensiones de '{file_path}' {actual_size} no coinciden con el canvas "
                    f"declarado en slots_config.json {expected_size} para la variante '{key}'"
                )

        posicion_raw = entry.get("posicion_numero_dia")
        posicion_box = BoxGeometry(**posicion_raw) if posicion_raw else None

        variants[n_slots] = SlotVariant(
            n_slots=n_slots,
            file=file_path,
            canvas_w=canvas["w"],
            canvas_h=canvas["h"],
            slots=slots,
            posicion_numero_dia=posicion_box,
        )

    return variants


def get_variant_for_group_size(variants: dict[int, SlotVariant], group_size: int) -> SlotVariant:
    variant = variants.get(group_size)
    if variant is not None:
        return variant

    available = sorted(variants.keys())
    raise MissingSlotVariantError(
        f"Falta configurar slots_config para N={group_size}. Variantes disponibles: {available}"
    )
