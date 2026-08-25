"""Modo 'chat libre': usa la Responses API de OpenAI (Structured Outputs) para
extraer {categoria, titulo, contenido, fecha, hora} de un mensaje de texto
libre. Interfaz confirmada contra el SDK realmente instalado (openai>=3.x
usa `client.responses.create(..., text={"format": {...}})` en vez del
`chat.completions.create(..., response_format=...)` de versiones viejas del
SDK) -- no se traga nada por defecto: si el modelo no esta seguro de un
campo, regresa null y `flow.py` pregunta puntualmente por ese dato."""
from __future__ import annotations

import json
from dataclasses import dataclass

from .categories import CATEGORY_DISPLAY_NAMES

_KNOWN_CATEGORIES = list(CATEGORY_DISPLAY_NAMES.keys())

_INSTRUCTIONS = (
    "Eres el asistente que redacta comunicados internos para Grupo Gran Auto a partir "
    "de un mensaje de WhatsApp en lenguaje natural. Extrae la categoria, el titulo, el "
    "contenido, y la fecha/hora del evento si aplica. Categorias validas: "
    f"{', '.join(_KNOWN_CATEGORIES)}. Si el mensaje no deja claro un campo, regresa null "
    "para ese campo en vez de inventar informacion. 'categoria' debe ser exactamente uno "
    "de los valores validos (en minusculas, con guion bajo) o null si no es claro."
)

_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "categoria": {"type": ["string", "null"], "enum": [*_KNOWN_CATEGORIES, None]},
        "titulo": {"type": ["string", "null"]},
        "contenido": {"type": ["string", "null"]},
        "fecha": {"type": ["string", "null"]},
        "hora": {"type": ["string", "null"]},
    },
    "required": ["categoria", "titulo", "contenido", "fecha", "hora"],
    "additionalProperties": False,
}

DEFAULT_MODEL = "gpt-4o-mini"
"""Modelo por defecto: rapido y economico para una extraccion JSON simple.
Facil de cambiar via el parametro `model` de NLUExtractor sin tocar el resto
del codigo."""


@dataclass(frozen=True)
class ExtractedComunicado:
    categoria: str | None
    titulo: str | None
    contenido: str | None
    fecha: str | None
    hora: str | None

    @property
    def categoria_valida(self) -> str | None:
        return self.categoria if self.categoria in _KNOWN_CATEGORIES else None


class NLUExtractor:
    """`client` ya debe venir instanciado (ej. `OpenAI(api_key=...)`) -- se
    inyecta en vez de construirse aqui adentro para que se pueda probar con un
    doble de prueba sin llamar a la API real."""

    def __init__(self, client, model: str = DEFAULT_MODEL):
        self._client = client
        self._model = model

    def extract(self, message: str) -> ExtractedComunicado:
        response = self._client.responses.create(
            model=self._model,
            instructions=_INSTRUCTIONS,
            input=message,
            text={
                "format": {
                    "type": "json_schema",
                    "name": "comunicado_extraido",
                    "schema": _RESPONSE_SCHEMA,
                    "strict": True,
                }
            },
        )
        data = json.loads(response.output_text)
        return ExtractedComunicado(**data)
