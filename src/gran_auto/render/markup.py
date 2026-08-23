from __future__ import annotations

import re
from dataclasses import dataclass

_BOLD_PATTERN = re.compile(r"\*\*(.+?)\*\*")


@dataclass(frozen=True)
class InlineRun:
    text: str
    bold: bool


def parse_inline_markup(raw: str) -> list[InlineRun]:
    """Separa un string con marcado **negrita** en tramos InlineRun.

    Un '**' sin cierre se conserva como texto literal (defensivo ante salidas
    imperfectas de un LLM) en vez de lanzar un error.
    """
    runs: list[InlineRun] = []
    cursor = 0
    for match in _BOLD_PATTERN.finditer(raw):
        if match.start() > cursor:
            runs.append(InlineRun(raw[cursor:match.start()], bold=False))
        runs.append(InlineRun(match.group(1), bold=True))
        cursor = match.end()
    if cursor < len(raw):
        runs.append(InlineRun(raw[cursor:], bold=False))
    return [run for run in runs if run.text != ""]
