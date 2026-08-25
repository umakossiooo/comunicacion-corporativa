import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from gran_auto.bot import app as app_module
from gran_auto.bot.config import BotSettings

APP_SECRET = "test-secret"


class FakeWhatsApp:
    def __init__(self, _settings=None):
        self.texts = []
        self.lists = []
        self.images = []

    def send_text(self, to, body):
        self.texts.append((to, body))
        return {}

    def send_list(self, to, body_text, button_text, rows, section_title="Opciones"):
        self.lists.append((to, [r.id for r in rows]))
        return {}

    def send_image(self, to, image_bytes, mime_type="image/png", caption=None):
        self.images.append((to, caption))
        return {}


class FakeOpenAI:
    def __init__(self, api_key=None):
        pass


@pytest.fixture
def fake_settings(tmp_path):
    return BotSettings(
        whatsapp_token="tok", phone_number_id="123", verify_token="verify-me",
        app_secret=APP_SECRET, openai_api_key="sk-test", graph_api_version="v24.0",
        conversation_db_path=tmp_path / "conversations.db", database_url=None,
    )


@pytest.fixture
def client(monkeypatch, fake_settings):
    monkeypatch.setattr(app_module, "load_settings", lambda: fake_settings)
    monkeypatch.setattr(app_module, "WhatsAppClient", FakeWhatsApp)
    monkeypatch.setattr(app_module, "OpenAI", FakeOpenAI)

    with TestClient(app_module.app) as test_client:
        yield test_client


def _signed_headers(body: bytes) -> dict:
    signature = "sha256=" + hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return {"X-Hub-Signature-256": signature, "Content-Type": "application/json"}


def test_build_store_uses_sqlite_when_no_database_url(fake_settings):
    from gran_auto.bot.conversation_store import ConversationStore

    store = app_module._build_store(fake_settings)
    assert isinstance(store, ConversationStore)


def test_build_store_uses_postgres_when_database_url_set(fake_settings, monkeypatch):
    import dataclasses

    from gran_auto.bot.conversation_store_postgres import PostgresConversationStore

    # No conectamos a una base real: solo probamos que _build_store elige la
    # clase correcta segun database_url.
    monkeypatch.setattr(PostgresConversationStore, "__init__", lambda self, url: setattr(self, "_database_url", url))

    settings_with_db = dataclasses.replace(fake_settings, database_url="postgresql://fake")
    store = app_module._build_store(settings_with_db)
    assert isinstance(store, PostgresConversationStore)


def test_webhook_verification_succeeds_with_correct_token(client):
    response = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "12345"})
    assert response.status_code == 200
    assert response.text == "12345"


def test_webhook_verification_fails_with_wrong_token(client):
    response = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "12345"})
    assert response.status_code == 403


def test_post_webhook_rejects_missing_signature(client):
    payload = {"object": "whatsapp_business_account", "entry": []}
    response = client.post("/webhook", content=json.dumps(payload))
    assert response.status_code == 403


def test_post_webhook_rejects_bad_signature(client):
    payload = {"object": "whatsapp_business_account", "entry": []}
    response = client.post("/webhook", content=json.dumps(payload), headers={"X-Hub-Signature-256": "sha256=deadbeef"})
    assert response.status_code == 403


def test_post_webhook_accepts_valid_signature_and_dispatches(client):
    payload = {
        "object": "whatsapp_business_account",
        "entry": [{"id": "1", "changes": [{"value": {"messages": [
            {"from": "16505551234", "id": "wamid.1", "timestamp": "1", "type": "button",
             "button": {"payload": "Sorteos y Rifas", "text": "Sorteos y Rifas"}},
        ]}, "field": "messages"}]}],
    }
    body = json.dumps(payload).encode()
    response = client.post("/webhook", content=body, headers=_signed_headers(body))

    assert response.status_code == 200
    whatsapp = client.app.state.flow_deps.whatsapp
    assert whatsapp.lists, "el background task deberia haber mandado la lista de claves de rifas"
    assert whatsapp.lists[0][1] == ["campana_informativa", "sorteo", "servicios_disponibles"]


def test_post_webhook_with_no_messages_still_returns_200(client):
    payload = {
        "object": "whatsapp_business_account",
        "entry": [{"id": "1", "changes": [{"value": {"statuses": [
            {"id": "wamid.x", "status": "delivered", "timestamp": "1", "recipient_id": "1"},
        ]}, "field": "messages"}]}],
    }
    body = json.dumps(payload).encode()
    response = client.post("/webhook", content=body, headers=_signed_headers(body))
    assert response.status_code == 200
