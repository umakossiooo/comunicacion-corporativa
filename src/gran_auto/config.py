from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
FONTS_DIR = BASE_DIR / "fonts"
TEMPLATES_DIR = BASE_DIR / "templates"
COORDINATES_DIR = BASE_DIR / "coordinates"

FONT_FILES = {
    "regular": FONTS_DIR / "Poppins-Regular.ttf",
    "bold": FONTS_DIR / "Poppins-Bold.ttf",
    "extrabold": FONTS_DIR / "Poppins-ExtraBold.ttf",
}

COMUNICADOS_COORDINATES_PATH = COORDINATES_DIR / "comunicados_coordinates.json"
