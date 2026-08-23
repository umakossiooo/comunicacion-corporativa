from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

from PIL import ImageDraw

from .. import theme
from .fonts import FontManager, FontWeight
from .layout import LineBox, WordToken, measure_block_height, resolve_token_style, tokenize_blocks, wrap_tokens
from .textmodel import parse_rich_text

logger = logging.getLogger(__name__)

Align = Literal["left", "center", "right"]
VerticalAlign = Literal["top", "middle", "bottom"]
OverflowStrategy = Literal["clip_ellipsis", "force_min"]


@dataclass(frozen=True)
class BoxGeometry:
    x: int
    y: int
    w: int
    h: int


@dataclass
class TextBoxStyle:
    align: Align = "left"
    vertical_align: VerticalAlign = "middle"
    font_weight: FontWeight = "regular"
    color: str = theme.COLOR_TEXT_DEFAULT
    color_override: str | None = None
    line_spacing: float = 1.35
    padding: int = 25
    bullet_indent_px: int = 40
    paragraph_spacing_px: int = 18
    max_font_size: int = 90
    min_font_size: int = 24
    on_overflow: OverflowStrategy = "clip_ellipsis"
    title_size_ratio: float = 1.0
    """Cuando es > 1.0, el primer bloque (la primera linea/parrafo antes de la
    primera linea en blanco) se trata como titulo: se renderiza en
    title_weight a font_size*title_size_ratio en vez del tamano/peso base."""
    title_weight: FontWeight = "extrabold"


@dataclass
class RenderResult:
    font_size_used: int
    overflowed: bool
    lines_rendered: int


def _has_title(style: TextBoxStyle) -> bool:
    return style.title_size_ratio > 1.0


def fit_font_size(
    raw_text: str,
    box: BoxGeometry,
    style: TextBoxStyle,
    font_manager: FontManager,
) -> tuple[int, list[LineBox], bool]:
    """Busqueda binaria del mayor tamano de fuente que quepa en la caja.

    Retorna (tamano_de_fuente, lineas_envueltas, overflowed). `overflowed` es
    True solo cuando ni siquiera min_font_size cabe en box.h. El tamano
    encontrado es el de la fuente BASE (cuerpo); si style.title_size_ratio
    aplica, el primer bloque se dibuja mas grande en proporcion a ese tamano.
    """
    blocks = parse_rich_text(raw_text)
    title_block_id = 0 if _has_title(style) else None
    tokens = tokenize_blocks(blocks, title_block_id=title_block_id)
    max_width = max(box.w - 2 * style.padding, 1)
    max_height = max(box.h - 2 * style.padding, 1)

    if not tokens:
        return style.min_font_size, [], False

    def fits(size: int) -> tuple[bool, list[LineBox]]:
        lines = wrap_tokens(
            tokens, font_manager, style.font_weight, size, max_width, style.bullet_indent_px,
            style.title_weight, style.title_size_ratio,
        )
        height = measure_block_height(
            lines, font_manager, style.font_weight, size, style.line_spacing, style.paragraph_spacing_px,
            style.title_weight, style.title_size_ratio,
        )
        return height <= max_height, lines

    lo, hi = style.min_font_size, style.max_font_size
    best: tuple[int, list[LineBox]] | None = None
    while lo <= hi:
        mid = (lo + hi) // 2
        ok, lines = fits(mid)
        if ok:
            best = (mid, lines)
            lo = mid + 1
        else:
            hi = mid - 1

    if best is None:
        _, lines = fits(style.min_font_size)
        return style.min_font_size, lines, True

    # Validacion local +/- 2px: el wrap greedy puede, en casos raros, no ser
    # estrictamente monotono (un salto de linea que cambia por 1px de ancho).
    best_size, best_lines = best
    for candidate in range(best_size + 1, min(best_size + 3, style.max_font_size) + 1):
        ok, lines = fits(candidate)
        if ok:
            best_size, best_lines = candidate, lines

    return best_size, best_lines, False


def fit_single_line_font_size(
    text: str,
    font_manager: FontManager,
    weight: FontWeight,
    max_width_px: int,
    max_size: int,
    min_size: int,
) -> int:
    """Variante ligera (sin wrap/bloques) para captions de una sola linea:
    nombre/puesto de una tarjeta Polaroid o el numero del dia de cumpleanos.
    """
    def fits(size: int) -> bool:
        return font_manager.get(weight, size).getlength(text) <= max_width_px

    lo, hi = min_size, max_size
    best = min_size
    while lo <= hi:
        mid = (lo + hi) // 2
        if fits(mid):
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def truncate_single_line(text: str, font, max_width_px: int) -> str:
    """Recorta `text` y anexa '…' hasta que quepa en max_width_px con `font`.

    Complementa a fit_single_line_font_size: si ni siquiera min_size hace caber
    el texto completo, esto garantiza que el resultado nunca desborde la caja
    (regla de la spec: ningun texto puede tocar los bordes de su caja)."""
    if font.getlength(text) <= max_width_px:
        return text

    ellipsis = "…"
    truncated = text
    while truncated and font.getlength(truncated + ellipsis) > max_width_px:
        truncated = truncated[:-1].rstrip()
    return (truncated + ellipsis) if truncated else ellipsis


def _truncate_to_fit(
    lines: list[LineBox],
    font_manager: FontManager,
    style: TextBoxStyle,
    font_size: int,
    max_height: int,
) -> list[LineBox]:
    """Recorta lineas finales hasta que quepan en max_height, anexando '...' a
    la ultima linea conservada."""
    kept = list(lines)
    while len(kept) > 1:
        height = measure_block_height(
            kept, font_manager, style.font_weight, font_size, style.line_spacing, style.paragraph_spacing_px,
            style.title_weight, style.title_size_ratio,
        )
        if height <= max_height:
            break
        kept.pop()

    if kept and kept != lines:
        last = kept[-1]
        block_kind: Literal["paragraph", "bullet"] = "bullet" if last.is_bullet_line else "paragraph"
        is_title = last.tokens[0].is_title if last.tokens else False
        ellipsis_token = WordToken(text="…", bold=False, block_kind=block_kind, block_id=last.block_id, is_title=is_title)
        kept[-1] = LineBox(
            tokens=[*last.tokens, ellipsis_token],
            is_bullet_line=last.is_bullet_line,
            is_first_line_of_block=last.is_first_line_of_block,
            block_id=last.block_id,
        )
    return kept


def _line_width(line: LineBox, font_manager: FontManager, style: TextBoxStyle, font_size: int) -> float:
    total = 0.0
    for index, token in enumerate(line.tokens):
        weight, size = resolve_token_style(token, style.font_weight, font_size, style.title_weight, style.title_size_ratio)
        font = font_manager.get(weight, size)
        total += font.getlength(token.text)
        if index < len(line.tokens) - 1:
            total += font.getlength(" ")
    return total


def _line_metrics(line: LineBox, font_manager: FontManager, style: TextBoxStyle, font_size: int) -> tuple[int, int]:
    if not line.tokens:
        return font_manager.get(style.font_weight, font_size).getmetrics()
    weight, size = resolve_token_style(line.tokens[0], style.font_weight, font_size, style.title_weight, style.title_size_ratio)
    return font_manager.get(weight, size).getmetrics()


def render_text_box(
    draw: ImageDraw.ImageDraw,
    raw_text: str,
    box: BoxGeometry,
    style: TextBoxStyle,
    font_manager: FontManager,
) -> RenderResult:
    font_size, lines, overflowed = fit_font_size(raw_text, box, style, font_manager)
    max_width = max(box.w - 2 * style.padding, 1)
    max_height = max(box.h - 2 * style.padding, 1)

    if overflowed:
        if style.on_overflow == "clip_ellipsis":
            lines = _truncate_to_fit(lines, font_manager, style, font_size, max_height)
        logger.warning(
            "El texto no cabe en la caja (%dx%d) incluso al tamano minimo %dpx; se aplico on_overflow=%s",
            box.w, box.h, style.min_font_size, style.on_overflow,
        )

    total_height = measure_block_height(
        lines, font_manager, style.font_weight, font_size, style.line_spacing, style.paragraph_spacing_px,
        style.title_weight, style.title_size_ratio,
    )
    base_font = font_manager.get(style.font_weight, font_size)

    if style.vertical_align == "top":
        cursor_y = box.y + style.padding
    elif style.vertical_align == "bottom":
        cursor_y = box.y + box.h - style.padding - total_height
    else:
        cursor_y = box.y + style.padding + (max_height - total_height) / 2

    fill = style.color_override or style.color
    last_block_id: int | None = None

    for line in lines:
        if last_block_id is not None and line.block_id != last_block_id:
            cursor_y += style.paragraph_spacing_px
        last_block_id = line.block_id

        ascent, descent = _line_metrics(line, font_manager, style, font_size)
        line_height = (ascent + descent) * style.line_spacing

        indent = style.bullet_indent_px if line.is_bullet_line else 0
        line_width = _line_width(line, font_manager, style, font_size)

        if style.align == "center":
            x_start = box.x + style.padding + indent + (max_width - indent - line_width) / 2
        elif style.align == "right":
            x_start = box.x + box.w - style.padding - line_width
        else:
            x_start = box.x + style.padding + indent

        if line.is_bullet_line and line.is_first_line_of_block:
            draw.text((box.x + style.padding, cursor_y), "•", font=base_font, fill=fill)

        cursor_x = x_start
        for token in line.tokens:
            weight, size = resolve_token_style(token, style.font_weight, font_size, style.title_weight, style.title_size_ratio)
            token_font = font_manager.get(weight, size)
            draw.text((cursor_x, cursor_y), token.text, font=token_font, fill=fill)
            cursor_x += token_font.getlength(token.text) + token_font.getlength(" ")

        cursor_y += line_height

    return RenderResult(font_size_used=font_size, overflowed=overflowed, lines_rendered=len(lines))
