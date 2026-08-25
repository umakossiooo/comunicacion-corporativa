"""Constantes de marca: colores, paddings y tamanos por defecto del motor de renderizado."""

BOX_PADDING_PX = 25

COLOR_TEXT_DEFAULT = "#1A1D20"
COLOR_POLAROID_NAME = "#1A1D20"
COLOR_POLAROID_ROLE = "#4A5568"

FONT_MAX_SIZE_DEFAULT = 110
FONT_MIN_SIZE_DEFAULT = 54
"""Piso de legibilidad: en lienzos de comunicados (~4500px de ancho), 54px es
~1.2% del ancho -- suficiente para leerse en celular incluso comprimido. Por
debajo de esto el auto-shrink prefiere truncar (on_overflow=clip_ellipsis) en
vez de seguir encogiendo la letra."""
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
POLAROID_NAME_MIN_FONT_SIZE = 28
"""Piso de legibilidad para nombre en tarjeta Polaroid; el puesto se deriva
de este (POLAROID_ROLE_SIZE_RATIO) asi que hereda el piso en cascada."""
POLAROID_CAPTION_BOTTOM_PADDING_PX = 15
