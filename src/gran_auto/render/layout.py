from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .fonts import FontManager, FontWeight
from .textmodel import Block


@dataclass(frozen=True)
class WordToken:
    text: str
    bold: bool
    block_kind: Literal["paragraph", "bullet"]
    block_id: int
    is_title: bool = False


def tokenize_blocks(blocks: list[Block], title_block_id: int | None = None) -> list[WordToken]:
    """title_block_id, cuando se da, marca ese bloque (tipicamente el 0, el
    primer parrafo) como titulo -- se renderiza en un peso/tamano distinto
    del resto del contenido (ver TextBoxStyle.title_size_ratio)."""
    tokens: list[WordToken] = []
    for block_id, block in enumerate(blocks):
        is_title = block_id == title_block_id
        for run in block.runs:
            for word in run.text.split():
                tokens.append(WordToken(text=word, bold=run.bold, block_kind=block.kind, block_id=block_id, is_title=is_title))
    return tokens


@dataclass
class LineBox:
    tokens: list[WordToken]
    is_bullet_line: bool
    is_first_line_of_block: bool
    block_id: int


def resolve_token_style(
    token: WordToken,
    base_weight: FontWeight,
    font_size: int,
    title_weight: FontWeight = "extrabold",
    title_size_ratio: float = 1.0,
) -> tuple[FontWeight, int]:
    """Resuelve (peso, tamano) efectivos de un token: el titulo (is_title)
    siempre usa title_weight a font_size*title_size_ratio, sin importar
    negritas inline; el resto usa bold/base_weight al tamano base normal."""
    if token.is_title:
        return title_weight, max(round(font_size * title_size_ratio), 1)
    weight: FontWeight = "bold" if token.bold else base_weight
    return weight, font_size


def _word_width(
    token: WordToken,
    font_manager: FontManager,
    base_weight: FontWeight,
    font_size: int,
    title_weight: FontWeight = "extrabold",
    title_size_ratio: float = 1.0,
) -> float:
    weight, size = resolve_token_style(token, base_weight, font_size, title_weight, title_size_ratio)
    return font_manager.get(weight, size).getlength(token.text)


def wrap_tokens(
    tokens: list[WordToken],
    font_manager: FontManager,
    base_weight: FontWeight,
    font_size: int,
    max_width_px: int,
    bullet_indent_px: int = 40,
    title_weight: FontWeight = "extrabold",
    title_size_ratio: float = 1.0,
) -> list[LineBox]:
    """Word-wrap greedy que nunca rompe un token a la mitad.

    Cada bloque nuevo (block_id distinto) fuerza un salto de linea. Las lineas
    de un item de vineta reservan `bullet_indent_px` tanto en la primera linea
    (donde va el glifo bullet) como en las de continuacion, para lograr un
    hanging indent real. Los tokens marcados is_title miden su ancho al
    tamano/peso de titulo (ver resolve_token_style).
    """
    space_width = font_manager.get(base_weight, font_size).getlength(" ")
    lines: list[LineBox] = []
    current: list[WordToken] = []
    current_width = 0.0
    current_block_id: int | None = None
    is_first_line_of_current_block = True

    def effective_max_width(block_kind: str) -> float:
        return max_width_px - (bullet_indent_px if block_kind == "bullet" else 0)

    def flush_line() -> None:
        nonlocal current, current_width, is_first_line_of_current_block
        if not current:
            return
        lines.append(LineBox(
            tokens=current,
            is_bullet_line=current[0].block_kind == "bullet",
            is_first_line_of_block=is_first_line_of_current_block,
            block_id=current[0].block_id,
        ))
        is_first_line_of_current_block = False
        current = []
        current_width = 0.0

    for token in tokens:
        if current_block_id is not None and token.block_id != current_block_id:
            flush_line()
            is_first_line_of_current_block = True
        current_block_id = token.block_id

        word_width = _word_width(token, font_manager, base_weight, font_size, title_weight, title_size_ratio)
        space_w = space_width
        if token.is_title:
            _, title_size = resolve_token_style(token, base_weight, font_size, title_weight, title_size_ratio)
            space_w = font_manager.get(title_weight, title_size).getlength(" ")
        limit = effective_max_width(token.block_kind)
        additional = word_width if not current else space_w + word_width

        if current and current_width + additional > limit:
            flush_line()
            additional = word_width

        current.append(token)
        current_width += additional

    flush_line()
    return lines


def _line_font_metrics(
    line: LineBox,
    font_manager: FontManager,
    base_weight: FontWeight,
    font_size: int,
    title_weight: FontWeight,
    title_size_ratio: float,
) -> tuple[int, int]:
    """Metricas (ascent, descent) de la linea, usando el tamano de titulo si
    la linea es de titulo (todos sus tokens comparten is_title)."""
    is_title_line = line.tokens[0].is_title if line.tokens else False
    weight, size = resolve_token_style(line.tokens[0], base_weight, font_size, title_weight, title_size_ratio) if is_title_line else (base_weight, font_size)
    return font_manager.get(weight, size).getmetrics()


def measure_block_height(
    lines: list[LineBox],
    font_manager: FontManager,
    base_weight: FontWeight,
    font_size: int,
    line_spacing_mult: float,
    paragraph_spacing_px: int,
    title_weight: FontWeight = "extrabold",
    title_size_ratio: float = 1.0,
) -> int:
    if not lines:
        return 0

    total = 0.0
    last_block_id: int | None = None
    for line in lines:
        if last_block_id is not None and line.block_id != last_block_id:
            total += paragraph_spacing_px
        ascent, descent = _line_font_metrics(line, font_manager, base_weight, font_size, title_weight, title_size_ratio)
        total += (ascent + descent) * line_spacing_mult
        last_block_id = line.block_id

    return round(total)
