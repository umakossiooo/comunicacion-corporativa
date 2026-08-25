"""Wrapper delgado sobre la WhatsApp Cloud API (Graph API), usando los
esquemas confirmados en vivo con la documentacion vigente vía la integracion
MCP de Meta Developer: envio de texto, list messages, subida de media e
imagenes, y verificacion de firma de webhook."""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from io import BytesIO

import requests

from .config import BotSettings

GRAPH_BASE_URL = "https://graph.facebook.com"
_LIST_ROW_TITLE_MAX = 24
_LIST_ROW_DESCRIPTION_MAX = 72
_LIST_BUTTON_TEXT_MAX = 20


class WhatsAppAPIError(Exception):
    pass


@dataclass(frozen=True)
class ListRow:
    id: str
    title: str
    description: str = ""


class WhatsAppClient:
    def __init__(self, settings: BotSettings):
        self._settings = settings
        base = f"{GRAPH_BASE_URL}/{settings.graph_api_version}/{settings.phone_number_id}"
        self._messages_url = f"{base}/messages"
        self._media_url = f"{base}/media"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._settings.whatsapp_token}"}

    def _post_message(self, payload: dict) -> dict:
        response = requests.post(
            self._messages_url,
            headers={**self._headers(), "Content-Type": "application/json"},
            json=payload,
            timeout=15,
        )
        if not response.ok:
            raise WhatsAppAPIError(f"WhatsApp API error {response.status_code}: {response.text}")
        return response.json()

    def send_template(self, to: str, name: str, language_code: str) -> dict:
        return self._post_message({
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "template",
            "template": {"name": name, "language": {"code": language_code}},
        })

    def send_text(self, to: str, body: str) -> dict:
        return self._post_message({
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"body": body},
        })

    def send_list(
        self, to: str, body_text: str, button_text: str, rows: list[ListRow], section_title: str = "Opciones"
    ) -> dict:
        if not rows:
            raise ValueError("send_list necesita al menos una fila")
        if len(rows) > 10:
            raise ValueError("Un list message soporta maximo 10 filas en total")

        return self._post_message({
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {"text": body_text},
                "action": {
                    "button": button_text[:_LIST_BUTTON_TEXT_MAX],
                    "sections": [{
                        "title": section_title,
                        "rows": [
                            {
                                "id": row.id,
                                "title": row.title[:_LIST_ROW_TITLE_MAX],
                                "description": row.description[:_LIST_ROW_DESCRIPTION_MAX],
                            }
                            for row in rows
                        ],
                    }],
                },
            },
        })

    def upload_media(self, file_bytes: bytes, mime_type: str, filename: str = "comunicado.png") -> str:
        files = {"file": (filename, BytesIO(file_bytes), mime_type)}
        data = {"messaging_product": "whatsapp", "type": mime_type}
        response = requests.post(self._media_url, headers=self._headers(), files=files, data=data, timeout=30)
        if not response.ok:
            raise WhatsAppAPIError(f"Fallo el upload de media {response.status_code}: {response.text}")
        return response.json()["id"]

    def send_image(self, to: str, image_bytes: bytes, mime_type: str = "image/png", caption: str | None = None) -> dict:
        media_id = self.upload_media(image_bytes, mime_type)
        image_payload: dict[str, str] = {"id": media_id}
        if caption:
            image_payload["caption"] = caption
        return self._post_message({
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "image",
            "image": image_payload,
        })


def verify_signature(raw_body: bytes, signature_header: str | None, app_secret: str) -> bool:
    """Valida el header X-Hub-Signature-256 que Meta manda en cada POST al
    webhook, para confirmar que el request viene realmente de Meta y no de
    alguien mas pegandole al endpoint publico."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    received = signature_header.removeprefix("sha256=")
    return hmac.compare_digest(expected, received)
