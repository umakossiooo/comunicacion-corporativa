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


def render_polaroid_card(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    photo_box: PhotoBox,
    nombre: str,
    puesto: str,
    photo: Image.Image,
    font_manager: FontManager,
    name_color: str = theme.COLOR_POLAROID_NAME,
    role_color: str = theme.COLOR_POLAROID_ROLE,
    text_gap_px: int = theme.POLAROID_TEXT_GAP_PX,
    role_margin_top_px: int = theme.POLAROID_ROLE_MARGIN_TOP_PX,
    max_name_font_size: int = theme.POLAROID_NAME_MAX_FONT_SIZE,
    min_name_font_size: int = theme.POLAROID_NAME_MIN_FONT_SIZE,
) -> PolaroidResult:
    """Pega la foto (ya recortada) en photo_box y dibuja nombre/puesto debajo,
    siguiendo las formulas de la seccion 4.2 de la spec:
      X_texto = X_foto, W_texto = W_foto, Y_texto = Y_foto + H_foto + 10px
      nombre: Bold, centrado, auto-shrink a una sola linea
      puesto: Regular, centrado, 80% del tamano del nombre, margin-top 4px
    `photo` debe ser la foto real del empleado o un placeholder ya resuelto por
    el caller (el manejo de URL_Foto vacia/rota vive en la capa de datos, no aqui).
    """
    cropped = smart_crop_center(photo, photo_box.w, photo_box.h)
    canvas.paste(cropped, (photo_box.x, photo_box.y))

    x_texto = photo_box.x
    w_texto = photo_box.w
    y_texto = photo_box.y + photo_box.h + text_gap_px

    name_size = fit_single_line_font_size(nombre, font_manager, "bold", w_texto, max_name_font_size, min_name_font_size)
    name_font = font_manager.get("bold", name_size)
    display_name = truncate_single_line(nombre, name_font, w_texto)
    name_width = name_font.getlength(display_name)
    name_x = x_texto + (w_texto - name_width) / 2
    draw.text((name_x, y_texto), display_name, font=name_font, fill=name_color)

    ascent, descent = name_font.getmetrics()
    name_line_height = ascent + descent

    role_size = round(name_size * theme.POLAROID_ROLE_SIZE_RATIO)
    role_font = font_manager.get("regular", role_size)
    display_role = truncate_single_line(puesto, role_font, w_texto)
    role_width = role_font.getlength(display_role)
    role_x = x_texto + (w_texto - role_width) / 2
    role_y = y_texto + name_line_height + role_margin_top_px
    draw.text((role_x, role_y), display_role, font=role_font, fill=role_color)

    overflowed = display_name != nombre or display_role != puesto
    return PolaroidResult(name_font_size=name_size, role_font_size=role_size, overflowed=overflowed)
