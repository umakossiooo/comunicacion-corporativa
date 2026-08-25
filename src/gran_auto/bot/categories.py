"""Mapeo entre las opciones que ve el usuario en WhatsApp (botones del
template ya aprobado, y las listas de desambiguacion/clave que manda el bot)
y las categorias/claves internas de `comunicados_coordinates.json`.

Los campos a pedir por clave NO se hardcodean aqui -- salen de
`coordinates[category][key].keys()` (ver `fields_for_key`), para que agregar
una plantilla nueva al JSON no requiera tocar este archivo."""
from __future__ import annotations

from ..render.coordinates import CoordinatesTable

WHATSAPP_CATEGORY_MENU: dict[str, list[str]] = {
    "Campañas de Salud": ["campanas_salud"],
    "Reclutamiento Interno": ["reclutamiento_interno"],
    "Eventos Internos": ["eventos_internos"],
    "Sorteos y Rifas": ["rifas"],
    "Especiales / Extras": ["fechas_especiales", "extras", "hoja_membretada"],
}

CATEGORY_DISPLAY_NAMES: dict[str, str] = {
    "campanas_salud": "Campañas de Salud",
    "reclutamiento_interno": "Reclutamiento Interno",
    "eventos_internos": "Eventos Internos",
    "rifas": "Sorteos y Rifas",
    "fechas_especiales": "Fechas Especiales",
    "extras": "Extras",
    "hoja_membretada": "Hoja Membretada",
}

RECLUTAMIENTO_INTERNO_BRANDS: dict[str, str] = {
    "12-01": "Nissan",
    "12-02": "Infiniti",
    "12-03": "Mitsubishi",
    "12-04": "Sicrea",
    "12-05": "Gran Auto Seminuevos",
    "12-06": "RAM",
    "12-07": "Peugeot",
    "12-08": "Jetour",
    "12-09": "AutoClínica",
    "12-10": "Dodge",
    "12-11": "Jeep",
    "12-12": "Fiat",
}
"""Cada clave de reclutamiento_interno es una marca distinta del grupo
(verificado abriendo las 12 plantillas) -- a diferencia de otras categorias,
aqui la eleccion SI le importa a la persona, asi que se muestra el nombre
real en vez del codigo interno."""

_DEFAULT_FIELD_PROMPT = "Escribe el texto para el campo '{field}'."

FIELD_PROMPTS: dict[str, str] = {
    "titulo": "¿Cuál es el título del comunicado?",
    "titulo_grande": "¿Cuál es el título del comunicado?",
    "contenido": "Cuéntame el contenido del comunicado (puedes incluir fecha, horario y lugar).",
    "contenido_en_rojo": "Cuéntame el contenido del comunicado (puedes incluir fecha, horario y lugar).",
    "atentamente": "¿Quién firma el comunicado? (ej. 'Dirección de Recursos Humanos')",
}


def resolve_category_payload(payload: str) -> list[str] | None:
    """Dado el texto de un boton/fila que toco el usuario, regresa la(s)
    categoria(s) internas que representa, o None si no coincide con ninguna
    opcion conocida."""
    return WHATSAPP_CATEGORY_MENU.get(payload)


def needs_disambiguation(payload: str) -> bool:
    categories = WHATSAPP_CATEGORY_MENU.get(payload)
    return categories is not None and len(categories) > 1


def field_prompt(field_name: str) -> str:
    return FIELD_PROMPTS.get(field_name, _DEFAULT_FIELD_PROMPT.format(field=field_name))


def keys_for_category(category: str, coordinates: CoordinatesTable) -> list[str]:
    """Claves disponibles para `category`, en el orden en que aparecen en el
    JSON de coordenadas."""
    return list(coordinates.get(category, {}).keys())


def fields_for_key(category: str, key: str, coordinates: CoordinatesTable) -> list[str]:
    return list(coordinates[category][key].keys())


def key_display_label(category: str, key: str) -> str:
    """Titulo legible para mostrar `key` en una lista de WhatsApp -- para la
    mayoria de categorias el codigo interno ya es lo unico que hay, pero
    reclutamiento_interno tiene nombres de marca reales."""
    if category == "reclutamiento_interno":
        return RECLUTAMIENTO_INTERNO_BRANDS.get(key, key)
    return key
