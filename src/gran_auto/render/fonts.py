from __future__ import annotations

from pathlib import Path
from typing import Literal

from PIL import ImageFont

FontWeight = Literal["regular", "bold", "extrabold"]


class FontManager:
    """Carga y cachea instancias de ImageFont.FreeTypeFont por (peso, tamano)."""

    def __init__(self, font_files: dict[FontWeight, Path]):
        self._font_files = font_files
        self._cache: dict[tuple[FontWeight, int], ImageFont.FreeTypeFont] = {}

    def get(self, weight: FontWeight, size: int) -> ImageFont.FreeTypeFont:
        key = (weight, size)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        path = self._font_files.get(weight)
        if path is None:
            raise KeyError(f"No hay archivo de fuente configurado para el peso '{weight}'")

        font = ImageFont.truetype(str(path), size)
        self._cache[key] = font
        return font
