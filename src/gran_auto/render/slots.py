"""Resolucion de la plantilla de cumpleanos/bienvenidas correcta para un
tamano de grupo dado, usando deteccion automatica de slots (slot_detection.py)
en vez de un archivo de configuracion medido a mano."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .slot_detection import DetectedSlot, SlotDetectionError, detect_photo_slots


class SlotsConfigError(Exception):
    pass


class MissingSlotVariantError(SlotsConfigError):
    pass


@dataclass(frozen=True)
class ResolvedTemplate:
    path: Path
    slots: list[DetectedSlot]


def get_template_path(category_dir: Path, group_size: int) -> Path:
    """category_dir es p.ej. templates/bienvenidas o templates/cumpleanos_dia/enero,
    cada una con archivos n01.jpg .. n10.jpg (una plantilla por tamano de grupo)."""
    path = category_dir / f"n{group_size:02d}.jpg"
    if path.exists():
        return path

    available = sorted(
        int(p.stem[1:])
        for p in category_dir.glob("n*.jpg")
        if p.stem[1:].isdigit()
    )
    raise MissingSlotVariantError(
        f"Falta la plantilla para N={group_size} en {category_dir}. "
        f"Variantes disponibles: {available}"
    )


def resolve_template_for_group(category_dir: Path, group_size: int) -> ResolvedTemplate:
    """Resuelve la plantilla n{group_size}.jpg de `category_dir` y detecta sus
    slots de foto automaticamente. Lanza SlotsConfigError si el numero de
    slots detectados no coincide con lo que el nombre del archivo promete
    (senal de que la plantilla fue reemplazada por una version distinta)."""
    path = get_template_path(category_dir, group_size)

    try:
        slots = detect_photo_slots(Image.open(path).convert("RGB"))
    except SlotDetectionError as exc:
        raise SlotsConfigError(f"No se pudieron detectar los slots de foto en {path}: {exc}") from exc

    if len(slots) != group_size:
        raise SlotsConfigError(
            f"{path} deberia tener {group_size} slots segun su nombre, pero se "
            f"detectaron {len(slots)}. Revisa que la plantilla no se haya "
            f"reemplazado por una variante distinta."
        )
    return ResolvedTemplate(path=path, slots=slots)
