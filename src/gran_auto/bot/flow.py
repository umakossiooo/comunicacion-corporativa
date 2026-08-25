"""Maquina de estados que orquesta los dos caminos hibridos descritos por el
usuario: chat libre (texto -> NLU -> categoria/campos) y flujo por botones
(template -> categoria -> clave -> campos uno por uno). Ambos convergen en el
mismo mecanismo de "preguntar el campo que falta" y en el mismo formato final
(`collected: dict[nombre_de_campo, texto]`) que alimenta `compose_comunicado`.

No toca nada de cumpleanos/bienvenidas (fuera de alcance, esas categorias
las maneja la automatizacion externa por cron+Excel)."""
from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from io import BytesIO

from ..render.comunicado import compose_comunicado
from ..render.coordinates import CoordinatesTable
from ..render.fonts import FontManager
from .categories import (
    CATEGORY_DISPLAY_NAMES,
    WHATSAPP_CATEGORY_MENU,
    field_prompt,
    fields_for_key,
    key_display_label,
    keys_for_category,
    resolve_category_payload,
)
from .conversation_store import ConversationState, ConversationStore
from .nlu import ExtractedComunicado, NLUExtractor
from .webhook_schemas import IncomingMessage
from .whatsapp_client import ListRow, WhatsAppClient

logger = logging.getLogger(__name__)

_UNRECOGNIZED_TEXT_HELP = (
    "No entendí esa opción. Elige una de la lista, o escríbeme directamente qué tipo de "
    "comunicado necesitas y con gusto te ayudo a redactarlo."
)

_MENU_TEMPLATE_NAME = "menu"
_MENU_TEMPLATE_LANGUAGE = "es_MX"
"""Reenviamos el template real (no un mensaje interactivo propio) porque ya
esta aprobado por Meta, ya explica ambas formas de usar el bot (chat libre y
por categorias), y sus botones ya vienen resueltos por
resolve_category_payload -- no hace falta reimplementar ese texto."""

_RANDOM_SELECT_CATEGORIES = {"campanas_salud", "eventos_internos", "extras"}
"""Categorias donde las claves son solo variantes visuales sin ninguna
diferencia de contenido -- ahi elegir una de una lista de codigos no le
aporta nada a la persona, asi que el bot elige al azar en vez de preguntar.
Alcance a proposito: solo estas por ahora, el resto (hoja_membretada,
fechas_especiales, rifas) se queda con la lista hasta que el usuario indique
su propia logica para esas."""

_RESET_KEYWORDS = {"menu", "menú", "hola", "inicio", "reiniciar", "cancelar", "empezar"}
"""Escotilla de escape: si el usuario queda atorado en un paso de lista
(awaiting_disambiguation/awaiting_key) y no tiene como salir con texto libre
-- una de estas palabras, en CUALQUIER estado, reinicia la conversacion y
muestra el menu de categorias, en vez de repetir _UNRECOGNIZED_TEXT_HELP
indefinidamente."""


@dataclass(frozen=True)
class FlowDependencies:
    store: ConversationStore
    whatsapp: WhatsAppClient
    nlu: NLUExtractor
    coordinates: CoordinatesTable
    font_manager: FontManager


def handle_message(wa_id: str, message: IncomingMessage, deps: FlowDependencies) -> None:
    state = deps.store.get(wa_id)

    if message.kind == "unsupported":
        deps.whatsapp.send_text(wa_id, _UNRECOGNIZED_TEXT_HELP)
        return

    if message.kind == "text" and (message.text or "").strip().lower() in _RESET_KEYWORDS:
        _present_top_level_menu(wa_id, deps)
        return

    if state.step == "idle":
        _handle_idle(wa_id, message, deps)
    elif state.step == "awaiting_disambiguation":
        _handle_disambiguation(wa_id, message, deps, state)
    elif state.step == "awaiting_key":
        _handle_key_choice(wa_id, message, deps, state)
    elif state.step == "awaiting_field":
        _handle_field_answer(wa_id, message, deps, state)


def _handle_idle(wa_id: str, message: IncomingMessage, deps: FlowDependencies) -> None:
    if message.kind == "button":
        categories = resolve_category_payload(message.button_payload or "")
        if categories is None:
            logger.warning("Boton no reconocido, payload=%r (categorias validas: %r) -- se ignora",
                            message.button_payload, list(WHATSAPP_CATEGORY_MENU.keys()))
            return  # boton de otro flujo/template ajeno a este bot -- se ignora
        _resolve_categories(wa_id, categories, deps, pending_extraction=None)
        return

    if message.kind == "text":
        extracted = deps.nlu.extract(message.text or "")
        category = extracted.categoria_valida
        if category is None:
            _present_top_level_menu(wa_id, deps)
            return
        _resolve_categories(wa_id, [category], deps, pending_extraction=_extraction_to_dict(extracted))
        return

    deps.whatsapp.send_text(wa_id, _UNRECOGNIZED_TEXT_HELP)


def _handle_disambiguation(wa_id: str, message: IncomingMessage, deps: FlowDependencies, state: ConversationState) -> None:
    # Solo la sub-lista de desambiguacion (filas = nombre de categoria interna
    # ya resuelto, ver _resolve_categories) llega aqui -- el menu de nivel
    # superior ahora reenvia el template real, cuyos botones vuelven como
    # kind="button" mientras el estado es idle (ver _present_top_level_menu).
    if message.kind != "list_reply" or message.list_reply_id not in CATEGORY_DISPLAY_NAMES:
        deps.whatsapp.send_text(wa_id, _UNRECOGNIZED_TEXT_HELP)
        return

    _resolve_categories(wa_id, [message.list_reply_id], deps, pending_extraction=state.pending_extraction)


def _handle_key_choice(wa_id: str, message: IncomingMessage, deps: FlowDependencies, state: ConversationState) -> None:
    if message.kind != "list_reply" or not state.category:
        deps.whatsapp.send_text(wa_id, _UNRECOGNIZED_TEXT_HELP)
        return

    valid_keys = keys_for_category(state.category, deps.coordinates)
    key = message.list_reply_id
    if key not in valid_keys:
        deps.whatsapp.send_text(wa_id, _UNRECOGNIZED_TEXT_HELP)
        return

    pre_filled = _build_field_texts_from_extraction(
        state.pending_extraction, fields_for_key(state.category, key, deps.coordinates)
    )
    _start_field_collection(wa_id, state.category, key, pre_filled, deps)


def _handle_field_answer(wa_id: str, message: IncomingMessage, deps: FlowDependencies, state: ConversationState) -> None:
    if message.kind != "text" or not message.text or not state.category or not state.key or not state.pending_field:
        deps.whatsapp.send_text(wa_id, "Por favor responde con texto.")
        return

    collected = dict(state.collected)
    collected[state.pending_field] = message.text
    _continue_field_collection(wa_id, state.category, state.key, collected, state.remaining_fields, deps)


def _resolve_categories(
    wa_id: str, categories: list[str], deps: FlowDependencies, pending_extraction: dict[str, str | None] | None
) -> None:
    if len(categories) > 1:
        rows = [ListRow(id=cat, title=CATEGORY_DISPLAY_NAMES.get(cat, cat)) for cat in categories]
        deps.whatsapp.send_list(wa_id, "¿Cuál de estas opciones necesitas?", "Ver opciones", rows)
        deps.store.save(wa_id, ConversationState(step="awaiting_disambiguation", pending_extraction=pending_extraction))
        return

    _enter_category(wa_id, categories[0], deps, pending_extraction)


def _enter_category(
    wa_id: str, category: str, deps: FlowDependencies, pending_extraction: dict[str, str | None] | None
) -> None:
    keys = keys_for_category(category, deps.coordinates)
    if not keys:
        deps.whatsapp.send_text(wa_id, "Esa categoría todavía no está disponible, por favor contacta al equipo.")
        deps.store.clear(wa_id)
        return

    if len(keys) == 1 or category in _RANDOM_SELECT_CATEGORIES:
        key = keys[0] if len(keys) == 1 else random.choice(keys)
        pre_filled = _build_field_texts_from_extraction(pending_extraction, fields_for_key(category, key, deps.coordinates))
        _start_field_collection(wa_id, category, key, pre_filled, deps)
        return

    rows = [ListRow(id=key, title=key_display_label(category, key)) for key in keys]
    deps.whatsapp.send_list(wa_id, "¿Qué diseño quieres usar?", "Ver diseños", rows)
    deps.store.save(
        wa_id, ConversationState(step="awaiting_key", category=category, pending_extraction=pending_extraction)
    )


def _start_field_collection(
    wa_id: str, category: str, key: str, pre_filled: dict[str, str], deps: FlowDependencies
) -> None:
    fields = fields_for_key(category, key, deps.coordinates)
    collected = {name: text for name, text in pre_filled.items() if name in fields}
    remaining = [f for f in fields if f not in collected]
    _continue_field_collection(wa_id, category, key, collected, remaining, deps)


def _continue_field_collection(
    wa_id: str, category: str, key: str, collected: dict[str, str], remaining: list[str], deps: FlowDependencies
) -> None:
    if not remaining:
        _finish(wa_id, category, key, collected, deps)
        return

    pending_field, rest = remaining[0], remaining[1:]
    deps.whatsapp.send_text(wa_id, field_prompt(pending_field))
    deps.store.save(wa_id, ConversationState(
        step="awaiting_field", category=category, key=key,
        pending_field=pending_field, remaining_fields=rest, collected=collected,
    ))


def _finish(wa_id: str, category: str, key: str, collected: dict[str, str], deps: FlowDependencies) -> None:
    canvas = compose_comunicado(category, key, collected, deps.coordinates, deps.font_manager)
    buffer = BytesIO()
    canvas.save(buffer, format="PNG")
    deps.whatsapp.send_image(wa_id, buffer.getvalue(), "image/png", caption=CATEGORY_DISPLAY_NAMES.get(category, category))
    deps.store.clear(wa_id)


def _present_top_level_menu(wa_id: str, deps: FlowDependencies) -> None:
    # Reenvia el template real (sus botones vuelven como kind="button", igual
    # que la primera vez que el usuario lo toco) -- por eso el estado se
    # limpia a idle en vez de "awaiting_disambiguation" (eso era para el list
    # message propio que este reemplaza).
    deps.whatsapp.send_template(wa_id, _MENU_TEMPLATE_NAME, _MENU_TEMPLATE_LANGUAGE)
    deps.store.clear(wa_id)


def _extraction_to_dict(extracted: ExtractedComunicado) -> dict[str, str | None]:
    return {"titulo": extracted.titulo, "contenido": extracted.contenido, "fecha": extracted.fecha, "hora": extracted.hora}


def _build_field_texts_from_extraction(
    extraction: dict[str, str | None] | None, fields: list[str]
) -> dict[str, str]:
    if not extraction:
        return {}

    has_separate_title = any(f in ("titulo", "titulo_grande") for f in fields)
    result: dict[str, str] = {}

    for field_name in fields:
        if field_name in ("titulo", "titulo_grande"):
            if extraction.get("titulo"):
                result[field_name] = extraction["titulo"]
        elif field_name in ("contenido", "contenido_en_rojo"):
            body = _build_body_text(
                titulo=extraction.get("titulo"), contenido=extraction.get("contenido"),
                fecha=extraction.get("fecha"), hora=extraction.get("hora"),
                include_title=not has_separate_title,
            )
            if body:
                result[field_name] = body

    return result


def _build_body_text(titulo: str | None, contenido: str | None, fecha: str | None, hora: str | None, include_title: bool) -> str:
    parts = []
    if include_title and titulo:
        parts.append(titulo)
    if contenido:
        parts.append(contenido)
    body = "\n\n".join(parts)

    bullets = []
    if fecha:
        bullets.append(f"• Fecha: **{fecha}**")
    if hora:
        bullets.append(f"• Hora: **{hora}**")
    if bullets:
        body = (body + "\n\n" if body else "") + "\n".join(bullets)

    return body
