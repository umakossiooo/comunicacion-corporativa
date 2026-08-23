"""Constantes de marca: colores, paddings y tamanos por defecto del motor de renderizado."""

BOX_PADDING_PX = 25

COLOR_TEXT_DEFAULT = "#2D3748"
"""Gris carbon corporativo para texto principal sobre fondos claros/blancos
(NUNCA negro puro #000000). Las plantillas de fondo oscuro (ej. extras/3)
fuerzan blanco (#FFFFFF) via color_override en coordinates.json -- esa
excepcion se define por caja, no aqui."""
COLOR_POLAROID_NAME = "#2D3748"
COLOR_POLAROID_ROLE = "#4A5568"

FONT_MAX_SIZE_DEFAULT = 110
FONT_MIN_SIZE_DEFAULT = 24
LINE_SPACING_DEFAULT = 1.35
PARAGRAPH_SPACING_PX_DEFAULT = 18
BULLET_INDENT_PX_DEFAULT = 40

TITLE_SIZE_RATIO_DEFAULT = 1.3
"""Cuanto mas grande se dibuja el titulo (primer bloque) respecto al cuerpo,
en las cajas 'contenido' que no tienen su propia caja 'titulo' separada."""
TITLE_WEIGHT_DEFAULT = "extrabold"

TITLE_FIELD_MAX_FONT_SIZE = 600
"""Tope de auto-shrink para cajas 'titulo'/'titulo_grande' STANDALONE (todo
el campo es titulo, ej. extras/1 y extras/3): mucho mas alto que
FONT_MAX_SIZE_DEFAULT para que el texto realmente llene la caja completa en
vez de quedarse chico por un tope pensado para parrafos de cuerpo."""

POLAROID_TEXT_GAP_PX = 10
POLAROID_ROLE_MARGIN_TOP_PX = 4
POLAROID_ROLE_SIZE_RATIO = 0.8
POLAROID_NAME_MAX_FONT_SIZE = 48
POLAROID_NAME_MIN_FONT_SIZE = 18
POLAROID_CAPTION_BOTTOM_PADDING_PX = 15
