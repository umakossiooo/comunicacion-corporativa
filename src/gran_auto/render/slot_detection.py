"""Deteccion automatica de slots de foto en plantillas de cumpleanos/bienvenidas.

Reemplaza la calibracion manual: las plantillas de Gran Auto dejan el area de
cada foto en blanco puro (#FFFFFF) dentro de una tarjeta "Polaroid" de un gris
neutro consistente (~#EFEFEF). Este modulo analiza bloques de color para
encontrar automaticamente:

  1. La caja de la foto (el bloque blanco solido) -> donde se pega el retrato
     recortado del empleado.
  2. La caja de la tarjeta Polaroid completa (blanco + marco gris que la
     rodea) -> de donde se derivan los margenes reales para acotar
     verticalmente el nombre/puesto sin que se salgan de la tarjeta.

No depende de valores de color fijos para el marco: mide un color de
referencia justo afuera de la foto y camina hacia afuera hasta detectar un
cambio de color significativo (el borde real de la tarjeta), asi que se
adapta a variaciones de compresion JPEG o de tema de color por mes.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage

WHITE_THRESHOLD = 250
"""Un pixel con los 3 canales >= este valor se considera parte del area de foto."""

MIN_SLOT_AREA_RATIO = 0.01
"""Un bloque blanco debe cubrir al menos este % del area de la imagen para
contar como slot de foto (descarta texto/iconos blancos pequenos)."""

MIN_FILL_RATIO = 0.85
"""Proporcion minima de pixels blancos dentro de su propio bounding box: un
slot real es un rectangulo solido, no una silueta dispersa (texto)."""

MAX_ASPECT_RATIO = 3.0
"""Rechaza blobs demasiado alargados (lineas de texto, no fotos)."""

CARD_SEARCH_MAX_RATIO = 0.6
"""No busca el borde de la tarjeta mas alla de este % del tamano de la foto."""

CARD_EDGE_DELTA = 25.0
"""Distancia de color (euclidiana en RGB) que se considera 'salir de la tarjeta'."""

CARD_MIN_MARGIN_RATIO = 0.03
"""Margen minimo aceptado; por debajo se considera ruido de deteccion."""


class SlotDetectionError(Exception):
    pass


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    w: int
    h: int


@dataclass(frozen=True)
class DetectedSlot:
    index: int
    photo_box: Box
    card_box: Box


def detect_photo_slots(image: Image.Image) -> list[DetectedSlot]:
    """Detecta, en orden de lectura (fila por fila, izquierda a derecha), cada
    slot de foto de una plantilla de cumpleanos/bienvenidas."""
    arr = np.array(image.convert("RGB"))
    img_h, img_w = arr.shape[:2]

    mask = np.all(arr >= WHITE_THRESHOLD, axis=2)
    labeled, num_labels = ndimage.label(mask, structure=np.ones((3, 3)))
    if num_labels == 0:
        raise SlotDetectionError("No se detecto ningun area blanca en la plantilla")

    min_area = MIN_SLOT_AREA_RATIO * img_w * img_h
    photo_boxes: list[tuple[int, int, int, int]] = []

    for label_id, region in enumerate(ndimage.find_objects(labeled), start=1):
        if region is None:
            continue
        y_slice, x_slice = region
        bw = x_slice.stop - x_slice.start
        bh = y_slice.stop - y_slice.start
        area = bw * bh
        if area < min_area:
            continue

        blob_pixels = int((labeled[region] == label_id).sum())
        if blob_pixels / area < MIN_FILL_RATIO:
            continue

        aspect = max(bw, bh) / max(min(bw, bh), 1)
        if aspect > MAX_ASPECT_RATIO:
            continue

        photo_boxes.append((x_slice.start, y_slice.start, bw, bh))

    if not photo_boxes:
        raise SlotDetectionError(
            "No se detectaron cajas de foto validas (ningun bloque blanco solido "
            "y suficientemente grande). Revisa que la plantilla use bloques "
            "blancos puros (#FFFFFF) como marcador de foto."
        )

    ordered = _sort_reading_order(photo_boxes)

    slots = []
    for index, (x, y, bw, bh) in enumerate(ordered):
        photo_box = Box(x, y, bw, bh)
        card_box = _detect_card_box(arr, photo_box)
        slots.append(DetectedSlot(index=index, photo_box=photo_box, card_box=card_box))
    return slots


def _sort_reading_order(
    boxes: list[tuple[int, int, int, int]],
) -> list[tuple[int, int, int, int]]:
    """Agrupa cajas en filas por proximidad vertical de su centro, y ordena
    cada fila de izquierda a derecha; las filas se ordenan de arriba a abajo."""
    if not boxes:
        return []

    avg_height = sum(b[3] for b in boxes) / len(boxes)
    row_tolerance = avg_height * 0.5

    rows: list[list[tuple[int, int, int, int]]] = []
    for box in sorted(boxes, key=lambda b: b[1]):
        center_y = box[1] + box[3] / 2
        for row in rows:
            row_center_y = sum(b[1] + b[3] / 2 for b in row) / len(row)
            if abs(center_y - row_center_y) <= row_tolerance:
                row.append(box)
                break
        else:
            rows.append([box])

    rows.sort(key=lambda row: sum(b[1] for b in row) / len(row))
    return [box for row in rows for box in sorted(row, key=lambda b: b[0])]


def _region_mean_color(arr: np.ndarray, x0: int, x1: int, y0: int, y1: int) -> np.ndarray:
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, arr.shape[1]), min(y1, arr.shape[0])
    if x1 <= x0 or y1 <= y0:
        return np.array([255.0, 255.0, 255.0])
    return arr[y0:y1, x0:x1].reshape(-1, 3).mean(axis=0)


def _scan_card_margin(arr: np.ndarray, photo: Box, direction: str) -> int:
    """Camina hacia afuera desde el borde `direction` de la foto y devuelve la
    distancia en px hasta el primer cambio de color significativo (el borde
    real de la tarjeta), acotado a CARD_SEARCH_MAX_RATIO del tamano de la foto."""
    img_h, img_w = arr.shape[:2]
    max_search = max(int(max(photo.w, photo.h) * CARD_SEARCH_MAX_RATIO), 1)
    step = 3
    reference_offset = 8

    if direction in ("top", "bottom"):
        strip_x0 = photo.x + int(photo.w * 0.2)
        strip_x1 = photo.x + int(photo.w * 0.8)
    else:
        strip_y0 = photo.y + int(photo.h * 0.2)
        strip_y1 = photo.y + int(photo.h * 0.8)

    def sample_at(distance: int) -> np.ndarray:
        if direction == "bottom":
            y0 = photo.y + photo.h + distance
            return _region_mean_color(arr, strip_x0, strip_x1, y0, y0 + step)
        if direction == "top":
            y1 = photo.y - distance
            return _region_mean_color(arr, strip_x0, strip_x1, y1 - step, y1)
        if direction == "right":
            x0 = photo.x + photo.w + distance
            return _region_mean_color(arr, x0, x0 + step, strip_y0, strip_y1)
        x1 = photo.x - distance
        return _region_mean_color(arr, x1 - step, x1, strip_y0, strip_y1)

    reference = sample_at(reference_offset)

    for distance in range(reference_offset, max_search, step):
        sample = sample_at(distance)
        if np.linalg.norm(sample - reference) > CARD_EDGE_DELTA:
            return distance

    return max_search


def _detect_card_box(arr: np.ndarray, photo: Box) -> Box:
    img_h, img_w = arr.shape[:2]
    min_margin = int(max(photo.w, photo.h) * CARD_MIN_MARGIN_RATIO)

    margin_top = max(_scan_card_margin(arr, photo, "top"), min_margin)
    margin_bottom = max(_scan_card_margin(arr, photo, "bottom"), min_margin)
    margin_left = max(_scan_card_margin(arr, photo, "left"), min_margin)
    margin_right = max(_scan_card_margin(arr, photo, "right"), min_margin)

    card_x = max(photo.x - margin_left, 0)
    card_y = max(photo.y - margin_top, 0)
    card_right = min(photo.x + photo.w + margin_right, img_w)
    card_bottom = min(photo.y + photo.h + margin_bottom, img_h)
    return Box(card_x, card_y, card_right - card_x, card_bottom - card_y)
