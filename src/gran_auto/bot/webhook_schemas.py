"""Normaliza el payload crudo del webhook de WhatsApp (confirmado en vivo con
la documentacion vigente, ver el plan) a un tipo simple que `flow.py` puede
consumir sin conocer la forma exacta de cada variante del JSON de Meta."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

logger = logging.getLogger(__name__)

MessageKind = Literal["button", "list_reply", "text", "unsupported"]


@dataclass(frozen=True)
class IncomingMessage:
    wa_id: str
    kind: MessageKind
    text: str | None = None
    """Solo para kind='text'."""
    button_payload: str | None = None
    """Solo para kind='button': el payload/label del boton tocado (tanto de
    un quick-reply de template como de un interactive button_reply -- para
    efectos de este bot ambos se tratan igual, ver _parse_single_message)."""
    list_reply_id: str | None = None
    """Solo para kind='list_reply': el id de la fila elegida."""
    list_reply_title: str | None = None


def parse_webhook_payload(payload: dict) -> list[IncomingMessage]:
    """Extrae los mensajes ENTRANTES de un payload de webhook (ignora
    payloads de `statuses`, que son confirmaciones de entrega/lectura de
    mensajes salientes, no mensajes de un usuario)."""
    messages: list[IncomingMessage] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for raw_message in value.get("messages", []):
                parsed = _parse_single_message(raw_message)
                if parsed is not None:
                    messages.append(parsed)
    return messages


def _parse_single_message(raw: dict) -> IncomingMessage | None:
    wa_id = raw.get("from")
    if not wa_id:
        return None

    msg_type = raw.get("type")

    if msg_type == "button":
        button = raw.get("button") or {}
        return IncomingMessage(wa_id=wa_id, kind="button", button_payload=button.get("payload"))

    if msg_type == "text":
        text_obj = raw.get("text") or {}
        return IncomingMessage(wa_id=wa_id, kind="text", text=text_obj.get("body"))

    if msg_type == "interactive":
        interactive = raw.get("interactive") or {}
        interactive_type = interactive.get("type")
        if interactive_type == "list_reply":
            list_reply = interactive.get("list_reply") or {}
            return IncomingMessage(
                wa_id=wa_id, kind="list_reply",
                list_reply_id=list_reply.get("id"), list_reply_title=list_reply.get("title"),
            )
        if interactive_type == "button_reply":
            button_reply = interactive.get("button_reply") or {}
            return IncomingMessage(wa_id=wa_id, kind="button", button_payload=button_reply.get("title"))

    logger.warning("Mensaje entrante no reconocido, no encaja en ningun tipo manejado: %r", raw)
    return IncomingMessage(wa_id=wa_id, kind="unsupported")
