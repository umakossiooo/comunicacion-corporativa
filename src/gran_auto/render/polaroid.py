from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageDraw

from .. import theme
from .engine import fit_single_line_font_size, truncate_single_line
from .fonts import FontManager


class PhotoFetchError(Exception):
    pass


@dataclass(frozen=True)
class PhotoBox:
    x: int
    y: int
    w: int
    h: int


def fetch_employee_photo(url: str, timeout: int = 10) -> Image.Image:
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise PhotoFetchError(f"No se pudo descargar la foto desde {url}: {exc}") from exc

    content_type = response.headers.get("Content-Type", "")
    if "image" not in content_type:
        raise PhotoFetchError(f"La URL no devolvio una imagen (Content-Type={content_type!r}): {url}")

    try:
        return Image.open(BytesIO(response.content)).convert("RGB")
    except OSError as exc:
        raise PhotoFetchError(f"El contenido descargado de {url} no es una imagen valida: {exc}") from exc


def load_placeholder_photo(placeholder_path: Path) -> Image.Image:
    return Image.open(placeholder_path).convert("RGB")


def smart_crop_center(image: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Cover-crop centrado sin distorsion: escala por el eje que sobra y
    recorta centrado el otro, para llenar exactamente target_w x target_h."""
    src_w, src_h = image.size
    src_ratio = src_w / src_h
    target_ratio = target_w / target_h

    if src_ratio > target_ratio:
        new_h = target_h
        new_w = round(src_w * (target_h / src_h))
    else:
        new_w = target_w
        new_h = round(src_h * (target_w / src_w))

    resized = image.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


@dataclass
class PolaroidResult:
    name_font_size: int
    role_font_size: int
    overflowed: bool


def _caption_block_height(
    name_size: int, font_manager: FontManager, role_margin_top_px: int, has_extra_line: bool
) -> tuple[int, int]:
    """Retorna (alto_total_bloque, alto_linea_nombre) para un name_size dado,
    con role_size derivado como POLAROID_ROLE_SIZE_RATIO del nombre. Si
    has_extra_line, suma una tercera linea del mismo tamano que el puesto
    (ej. el dia de cumpleanos en el roster mensual)."""
    name_font = font_manager.get("bold", name_size)
    name_ascent, name_descent = name_font.getmetrics()
    name_line_height = name_ascent + name_descent

    role_size = max(round(name_size * theme.POLAROID_ROLE_SIZE_RATIO), 1)
    role_font = font_manager.get("regular", role_size)
    role_ascent, role_descent = role_font.getmetrics()
    role_line_height = role_ascent + role_descent

    total = name_line_height + role_margin_top_px + role_line_height
    if has_extra_line:
        total += role_margin_top_px + role_line_height
    return total, name_line_height


def render_polaroid_card(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    photo_box: PhotoBox,
    nombre: str,
    puesto: str,
    photo: Image.Image,
    font_manager: FontManager,
    card_box: PhotoBox | None = None,
    extra_line: str | None = None,
    name_color: str = theme.COLOR_POLAROID_NAME,
    role_color: str = theme.COLOR_POLAROID_ROLE,
    text_gap_px: int = theme.POLAROID_TEXT_GAP_PX,
    role_margin_top_px: int = theme.POLAROID_ROLE_MARGIN_TOP_PX,
    max_name_font_size: int = theme.POLAROID_NAME_MAX_FONT_SIZE,
    min_name_font_size: int = theme.POLAROID_NAME_MIN_FONT_SIZE,
    caption_bottom_padding_px: int = theme.POLAROID_CAPTION_BOTTOM_PADDING_PX,
) -> PolaroidResult:
    """Pega la foto (ya recortada) en photo_box y dibuja nombre/puesto debajo,
    siguiendo las formulas de la seccion 4.2 de la spec:
      X_texto = X_foto, W_texto = W_foto, Y_texto = Y_foto + H_foto + 10px
      nombre: Bold, centrado, auto-shrink a una sola linea
      puesto: Regular, centrado, 80% del tamano del nombre, margin-top 4px
    `photo` debe ser la foto real del empleado o un placeholder ya resuelto por
    el caller (el manejo de URL_Foto vacia/rota vive en la capa de datos, no aqui).

    Si se pasa `card_box` (la tarjeta Polaroid completa, tipicamente obtenida
    de slot_detection.detect_photo_slots), el nombre/puesto se acotan
    verticalmente para no rebasar el borde inferior real de la tarjeta:
    ademas del auto-shrink por ancho, se reduce el tamano si el bloque
    nombre+puesto no cabe entre el fondo de la foto y el fondo de la tarjeta.

    `extra_line` agrega una tercera linea centrada debajo del puesto, mismo
    estilo (Regular, color de puesto) y tamano que este. Se usa solo en el
    roster de cumpleanos del mes (el dia de cumpleanos de cada persona) --
    en cumpleanos_dia y bienvenidas simplemente no se pasa.
    """
    cropped = smart_crop_center(photo, photo_box.w, photo_box.h)
    canvas.paste(cropped, (photo_box.x, photo_box.y))

    x_texto = photo_box.x
    w_texto = photo_box.w
    y_texto = photo_box.y + photo_box.h + text_gap_px

    name_size = fit_single_line_font_size(nombre, font_manager, "bold", w_texto, max_name_font_size, min_name_font_size)

    has_extra_line = extra_line is not None
    if card_box is not None:
        available_height = (card_box.y + card_box.h - caption_bottom_padding_px) - y_texto
        while name_size > min_name_font_size:
            block_height, _ = _caption_block_height(name_size, font_manager, role_margin_top_px, has_extra_line)
            if block_height <= available_height:
                break
            name_size -= 1

    name_font = font_manager.get("bold", name_size)
    display_name = truncate_single_line(nombre, name_font, w_texto)
    name_width = name_font.getlength(display_name)
    name_x = x_texto + (w_texto - name_width) / 2
    draw.text((name_x, y_texto), display_name, font=name_font, fill=name_color)

    ascent, descent = name_font.getmetrics()
    name_line_height = ascent + descent

    role_size = max(round(name_size * theme.POLAROID_ROLE_SIZE_RATIO), 1)
    role_font = font_manager.get("regular", role_size)
    display_role = truncate_single_line(puesto, role_font, w_texto)
    role_width = role_font.getlength(display_role)
    role_x = x_texto + (w_texto - role_width) / 2
    role_y = y_texto + name_line_height + role_margin_top_px
    draw.text((role_x, role_y), display_role, font=role_font, fill=role_color)

    role_ascent, role_descent = role_font.getmetrics()
    role_line_height = role_ascent + role_descent
    caption_bottom = role_y + role_line_height

    display_extra_line = extra_line
    if has_extra_line:
        display_extra_line = truncate_single_line(extra_line, role_font, w_texto)
        extra_width = role_font.getlength(display_extra_line)
        extra_x = x_texto + (w_texto - extra_width) / 2
        extra_y = role_y + role_line_height + role_margin_top_px
        draw.text((extra_x, extra_y), display_extra_line, font=role_font, fill=role_color)
        caption_bottom = extra_y + role_line_height

    overflowed = display_name != nombre or display_role != puesto
    overflowed = overflowed or (has_extra_line and display_extra_line != extra_line)
    if card_box is not None:
        overflowed = overflowed or caption_bottom > (card_box.y + card_box.h)
    return PolaroidResult(name_font_size=name_size, role_font_size=role_size, overflowed=overflowed)
