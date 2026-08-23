"""Renderiza un roster completo (bienvenidas o cumpleanos_mes): resuelve la
plantilla correcta para el tamano del grupo (render/slots.py) y dibuja cada
tarjeta Polaroid (render/polaroid.py) en su slot detectado.

Un roster de mas de 10 personas debe partirse primero con
render/batching.py::balance_groups y llamar render_roster una vez por grupo
resultante -- esta funcion siempre asume que `people` ya cabe en una sola
plantilla.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

from .fonts import FontManager
from .polaroid import PhotoBox, PolaroidResult, render_polaroid_card
from .slots import resolve_template_for_group


@dataclass(frozen=True)
class RosterPerson:
    nombre: str
    puesto: str
    photo: Image.Image
    extra_line: str | None = None
    """Solo se usa en cumpleanos_mes (el dia de cumpleanos de esa persona);
    en bienvenidas se deja en None."""


@dataclass(frozen=True)
class RosterRenderResult:
    template_path: Path
    canvas: Image.Image
    per_person: list[PolaroidResult]


def render_roster(category_dir: Path, people: list[RosterPerson], font_manager: FontManager) -> RosterRenderResult:
    """Resuelve la plantilla n{len(people)}.jpg de `category_dir`, detecta
    sus slots y dibuja una tarjeta Polaroid por persona, en el mismo orden
    de lectura que devuelve la deteccion (fila por fila, izquierda a
    derecha) -- el orden de `people` determina que slot le toca a quien."""
    resolved = resolve_template_for_group(category_dir, len(people))
    canvas = Image.open(resolved.path).convert("RGB")
    draw = ImageDraw.Draw(canvas)

    results: list[PolaroidResult] = []
    for person, slot in zip(people, resolved.slots):
        photo_box = PhotoBox(slot.photo_box.x, slot.photo_box.y, slot.photo_box.w, slot.photo_box.h)
        card_box = PhotoBox(slot.card_box.x, slot.card_box.y, slot.card_box.w, slot.card_box.h)
        result = render_polaroid_card(
            canvas, draw, photo_box, nombre=person.nombre, puesto=person.puesto,
            photo=person.photo, font_manager=font_manager, card_box=card_box,
            extra_line=person.extra_line,
        )
        results.append(result)

    return RosterRenderResult(template_path=resolved.path, canvas=canvas, per_person=results)
