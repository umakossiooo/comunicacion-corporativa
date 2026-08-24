"""Calcula y ASIGNA el color de texto optimo para cada campo (contenido/
titulo/etc.) de cada plantilla real de comunicados, analizando cada archivo
INDIVIDUALMENTE -- dentro de una misma categoria los fondos pueden variar
mucho entre variantes, asi que nunca se usa un color por categoria.

Metodologia (medir, no adivinar a ojo):
  1. Muestrea el fondo real detras de la caja de texto (mediana de varios
     parches en una rejilla, no un solo pixel) y agrupa los parches por
     similitud de color -- si la caja cruza zonas de fondo distintas, se
     detectan por separado y se evalua el contraste contra el PEOR caso.
  2. Detecta 2-3 colores de acento presentes en esa imagen especifica
     (cuantizacion de color, filtrando fondos casi blancos/negros/grises).
  3. Evalua blanco, negro y cada acento contra el fondo (contraste WCAG).
  4. Elige el de mejor contraste, pero penaliza acentos cuyo tono (hue) es
     muy parecido al del fondo (texto de un color sobre fondo del MISMO
     color se ve forzado aunque el contraste numerico pase) -- en ese caso
     se prefiere un neutro (blanco/negro) aunque su contraste sea un poco
     menor.
  5. Si nada llega a contraste 3:1, se marca requiere_revision=true en vez
     de aplicar el "menos malo" en silencio.

Aplica el resultado directamente como color_override en
comunicados_coordinates.json (salvo los campos ya confirmados a mano por el
usuario, ver LOCKED_OVERRIDES) y ademas guarda el detalle del analisis en
coordinates/colores_plantillas.json para referencia.

Uso:
    python scripts/compute_text_colors.py                 # analiza, aplica y guarda
    python scripts/compute_text_colors.py --dry-run        # solo reporta
    python scripts/compute_text_colors.py --preview        # ademas genera PNGs de verificacion visual
"""
from __future__ import annotations

import argparse
import colorsys
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
from PIL import Image, ImageDraw

from gran_auto.config import COMUNICADOS_COORDINATES_PATH, COORDINATES_DIR, FONT_FILES, TEMPLATES_DIR
from gran_auto.render.coordinates import load_coordinates
from gran_auto.render.engine import TextBoxStyle, render_text_box
from gran_auto.render.fonts import FontManager

MIN_ACCEPTABLE_CONTRAST = 3.0
HUE_CLASH_DEGREES = 30.0
"""Si un acento cae a menos de esto (en grados de tono) del fondo, se
considera 'mismo color' y se penaliza frente a un neutro."""
HUE_CLASH_PENALTY = 2.5

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# Campos ya confirmados a mano por el usuario -- el analisis automatico
# nunca los pisa, sin importar lo que calcule.
LOCKED_OVERRIDES: dict[tuple[str, str, str], str] = {
    ("extras", "3", "titulo_grande"): "#FFFFFF",
    ("extras", "3", "contenido_en_rojo"): "#D32F2F",
}


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    def lin(c: float) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(rgb1: tuple[int, int, int], rgb2: tuple[int, int, int]) -> float:
    l1, l2 = relative_luminance(rgb1), relative_luminance(rgb2)
    l1, l2 = max(l1, l2), min(l1, l2)
    return (l1 + 0.05) / (l2 + 0.05)


def hue_distance_degrees(rgb1: tuple[int, int, int], rgb2: tuple[int, int, int]) -> float:
    h1 = colorsys.rgb_to_hsv(*(c / 255 for c in rgb1))[0]
    h2 = colorsys.rgb_to_hsv(*(c / 255 for c in rgb2))[0]
    d = abs(h1 - h2)
    return min(d, 1 - d) * 360


def saturation(rgb: tuple[int, int, int]) -> float:
    return colorsys.rgb_to_hsv(*(c / 255 for c in rgb))[1]


def sample_background_zones(arr: np.ndarray, x: int, y: int, w: int, h: int, grid: int = 5, window: int = 24) -> list[tuple[int, int, int]]:
    """Rejilla de grid x grid parches (mediana de una ventana window x window
    cada uno) dentro de la caja; agrupa por similitud de color y devuelve un
    color representativo por cada zona distinta detectada (>= 2 parches)."""
    patches = []
    for row in range(grid):
        for col in range(grid):
            cx = x + int((col + 0.5) / grid * w)
            cy = y + int((row + 0.5) / grid * h)
            x0, x1 = max(cx - window // 2, 0), min(cx + window // 2, arr.shape[1])
            y0, y1 = max(cy - window // 2, 0), min(cy + window // 2, arr.shape[0])
            region = arr[y0:y1, x0:x1].reshape(-1, 3)
            if region.size == 0:
                continue
            median = tuple(int(v) for v in np.median(region, axis=0))
            patches.append(median)

    clusters: list[list[tuple[int, int, int]]] = []
    for patch in patches:
        placed = False
        for cluster in clusters:
            rep = cluster[0]
            dist = sum((a - b) ** 2 for a, b in zip(patch, rep)) ** 0.5
            if dist < 45.0:
                cluster.append(patch)
                placed = True
                break
        if not placed:
            clusters.append([patch])

    clusters = [c for c in clusters if len(c) >= 2] or clusters
    clusters.sort(key=len, reverse=True)

    zones = []
    for cluster in clusters:
        arr_c = np.array(cluster)
        zones.append(tuple(int(v) for v in np.median(arr_c, axis=0)))
    return zones


def detect_accents(image: Image.Image, n: int = 3) -> list[tuple[int, int, int]]:
    small = image.convert("RGB").resize((150, 150))
    quantized = small.quantize(colors=16, method=Image.MEDIANCUT).convert("RGB")
    palette = quantized.getcolors(150 * 150) or []
    palette.sort(key=lambda item: -item[0])

    accents = []
    for _count, rgb in palette:
        r, g, b = rgb
        brightness = (r + g + b) / 3
        if saturation(rgb) < 0.15:
            continue
        if brightness > 245 or brightness < 15:
            continue
        accents.append(rgb)
        if len(accents) >= n:
            break
    return accents


def choose_color(background_zones: list[tuple[int, int, int]], accents: list[tuple[int, int, int]]) -> dict:
    """Prioriza colores de la paleta detectada (para que cada plantilla
    combine con su propio diseno) sobre negro/blanco generico, siempre que un
    acento alcance contraste WCAG AA (>=4.5) -- nunca se sacrifica
    legibilidad por combinar mejor. Penaliza acentos del mismo tono que el
    fondo (texto de un color sobre fondo del mismo color se ve forzado aunque
    el contraste numerico pase)."""
    def score(rgb: tuple[int, int, int], origin: str) -> dict:
        worst_contrast = min(contrast_ratio(rgb, bg) for bg in background_zones)
        effective = worst_contrast
        if origin == "acento de marca":
            for bg in background_zones:
                if saturation(bg) > 0.2 and hue_distance_degrees(rgb, bg) < HUE_CLASH_DEGREES:
                    effective -= HUE_CLASH_PENALTY
                    break
        return {"rgb": rgb, "origen": origin, "contraste": worst_contrast, "score": effective}

    accent_candidates = sorted(
        (score(rgb, "acento de marca") for rgb in accents),
        key=lambda item: -item["score"],
    )
    best_accent = next((c for c in accent_candidates if c["score"] >= 4.5), None)

    neutral_candidates = sorted(
        (score(rgb, "neutro") for rgb in (WHITE, BLACK)),
        key=lambda item: -item["score"],
    )
    best_neutral = neutral_candidates[0]

    # el acento gana si alcanza AA (>=4.5); si no, el neutro con mejor
    # contraste sirve de respaldo (nunca se sacrifica legibilidad).
    best = best_accent if best_accent is not None else best_neutral

    result = {
        "color": "#{:02X}{:02X}{:02X}".format(*best["rgb"]),
        "contraste": round(best["contraste"], 2),
        "origen": best["origen"],
        "requiere_revision": best["contraste"] < MIN_ACCEPTABLE_CONTRAST,
    }
    if len(background_zones) > 1:
        result["fondo_zonas"] = ["#{:02X}{:02X}{:02X}".format(*z) for z in background_zones]
    else:
        result["fondo_local"] = "#{:02X}{:02X}{:02X}".format(*background_zones[0])
    return result


def render_preview(template_path: Path, category: str, key: str, field_boxes: dict, colors: dict, font_manager: FontManager, out_dir: Path) -> None:
    canvas = Image.open(template_path).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    for field_name, resolved_box in field_boxes.items():
        if field_name not in colors:
            continue
        style = TextBoxStyle(
            align=resolved_box.style.align,
            vertical_align=resolved_box.style.vertical_align,
            font_weight=resolved_box.style.font_weight,
            color_override=colors[field_name]["color"],
            title_size_ratio=resolved_box.style.title_size_ratio,
            title_weight=resolved_box.style.title_weight,
            max_font_size=resolved_box.style.max_font_size,
            min_font_size=resolved_box.style.min_font_size,
        )
        render_text_box(draw, "Texto de ejemplo\n\nParrafo de prueba para verificar legibilidad y contraste.", resolved_box.geometry, style, font_manager)
    out_dir.mkdir(parents=True, exist_ok=True)
    canvas.save(out_dir / f"{category}__{key}_color_preview.png")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()

    coordinates = load_coordinates(COMUNICADOS_COORDINATES_PATH)
    raw_coordinates = json.loads(COMUNICADOS_COORDINATES_PATH.read_text(encoding="utf-8"))
    font_manager = FontManager(FONT_FILES) if args.preview else None

    analysis: dict[str, dict] = {}
    review_needed: list[str] = []
    applied = 0
    locked_skipped = 0

    for category, entries in coordinates.items():
        for key, fields in entries.items():
            template_path = TEMPLATES_DIR / "comunicados" / category / f"{key}.jpg"
            if not template_path.exists():
                continue
            image = Image.open(template_path).convert("RGB")
            arr = np.array(image)
            accents = detect_accents(image)

            rel_key = f"{category}/{key}"
            analysis[rel_key] = {"paleta_detectada": ["#{:02X}{:02X}{:02X}".format(*a) for a in accents]}

            for field_name, resolved_box in fields.items():
                g = resolved_box.geometry
                zones = sample_background_zones(arr, g.x, g.y, g.w, g.h)
                decision = choose_color(zones, accents)
                analysis[rel_key][field_name] = decision

                if decision["requiere_revision"]:
                    review_needed.append(f"{rel_key}/{field_name} (mejor contraste disponible: {decision['contraste']})")

                lock_key = (category, key, field_name)
                if lock_key in LOCKED_OVERRIDES:
                    locked_skipped += 1
                    continue

                raw_coordinates[category][key][field_name]["color_override"] = decision["color"]
                applied += 1

            if args.preview and font_manager is not None:
                render_preview(template_path, category, key, fields, analysis[rel_key], font_manager, Path("var/preview/color_analysis"))

    colores_path = COORDINATES_DIR / "colores_plantillas.json"
    colores_path.write_text(json.dumps(analysis, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Plantillas analizadas: {len(analysis)}")
    print(f"Campos con color asignado: {applied}")
    print(f"Campos ya confirmados a mano (no tocados): {locked_skipped}")
    print(f"Requieren revision (ningun candidato llego a 3:1): {len(review_needed)}")
    for line in review_needed:
        print(f"  ! {line}")
    print(f"\nDetalle guardado en: {colores_path}")

    if not args.dry_run:
        COMUNICADOS_COORDINATES_PATH.write_text(
            json.dumps(raw_coordinates, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"Aplicado en: {COMUNICADOS_COORDINATES_PATH}")
    else:
        print("(--dry-run: comunicados_coordinates.json no se modifico)")


if __name__ == "__main__":
    main()
