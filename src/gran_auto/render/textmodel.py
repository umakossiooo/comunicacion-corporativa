from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .markup import InlineRun, parse_inline_markup

BlockKind = Literal["paragraph", "bullet"]

_BULLET_PREFIXES = ("• ", "- ", "* ")


@dataclass(frozen=True)
class Block:
    kind: BlockKind
    runs: list[InlineRun]


def parse_rich_text(raw: str) -> list[Block]:
    """Convierte texto crudo en una lista de Block.

    Lineas en blanco separan parrafos; una linea que empieza con el prefijo de
    vineta ('bullet ' o '- '/'* ' como fallback defensivo) se convierte en su
    propio Block de tipo 'bullet'. Cada Block ya viene tokenizado en InlineRun
    via parse_inline_markup.
    """
    blocks: list[Block] = []
    paragraph_lines: list[str] = []

    def flush_paragraph() -> None:
        if not paragraph_lines:
            return
        text = " ".join(line.strip() for line in paragraph_lines if line.strip())
        if text:
            blocks.append(Block(kind="paragraph", runs=parse_inline_markup(text)))
        paragraph_lines.clear()

    for raw_line in raw.splitlines():
        line = raw_line.strip()
        if not line:
            flush_paragraph()
            continue
        if line.startswith(_BULLET_PREFIXES):
            flush_paragraph()
            content = line[2:].strip()
            blocks.append(Block(kind="bullet", runs=parse_inline_markup(content)))
            continue
        paragraph_lines.append(line)

    flush_paragraph()
    return blocks
