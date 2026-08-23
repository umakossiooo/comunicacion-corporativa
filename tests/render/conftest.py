import pytest

from gran_auto.config import FONT_FILES
from gran_auto.render.fonts import FontManager


@pytest.fixture(scope="session")
def font_manager() -> FontManager:
    return FontManager(FONT_FILES)
