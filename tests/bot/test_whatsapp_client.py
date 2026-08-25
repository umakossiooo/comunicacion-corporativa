import pytest

from gran_auto.bot.config import BotSettings
from gran_auto.bot.whatsapp_client import ListRow, WhatsAppAPIError, WhatsAppClient, verify_signature


class FakeResponse:
    def __init__(self, status_code=200, json_body=None, text=""):
        self.status_code = status_code
        self.ok = status_code < 400
        self._json_body = json_body or {}
        self.text = text

    def json(self):
        return self._json_body


@pytest.fixture
def settings():
    return BotSettings(
        whatsapp_token="test-token",
        phone_number_id="123456",
        verify_token="verify-me",
        app_secret="s3cr3t",
        openai_api_key="sk-test",
        graph_api_version="v24.0",
        conversation_db_path=None,
        database_url=None,
    )


@pytest.fixture
def client(settings):
    return WhatsAppClient(settings)


def test_send_text_posts_expected_payload(client, monkeypatch):
    captured = {}

    def fake_post(url, headers=None, json=None, timeout=None, **kwargs):
        captured["url"] = url
        captured["json"] = json
        return FakeResponse(200, {"messages": [{"id": "wamid.1"}]})

    monkeypatch.setattr("gran_auto.bot.whatsapp_client.requests.post", fake_post)
    result = client.send_text("16505551234", "hola")

    assert captured["url"] == "https://graph.facebook.com/v24.0/123456/messages"
    assert captured["json"]["type"] == "text"
    assert captured["json"]["text"]["body"] == "hola"
    assert captured["json"]["to"] == "16505551234"
    assert result["messages"][0]["id"] == "wamid.1"


def test_send_text_raises_on_error_response(client, monkeypatch):
    monkeypatch.setattr(
        "gran_auto.bot.whatsapp_client.requests.post",
        lambda *a, **k: FakeResponse(400, text="bad request"),
    )
    with pytest.raises(WhatsAppAPIError):
        client.send_text("16505551234", "hola")


def test_send_list_builds_sections_and_truncates(client, monkeypatch):
    captured = {}

    def fake_post(url, headers=None, json=None, timeout=None, **kwargs):
        captured["json"] = json
        return FakeResponse(200, {"messages": [{"id": "wamid.2"}]})

    monkeypatch.setattr("gran_auto.bot.whatsapp_client.requests.post", fake_post)
    long_title = "x" * 40
    client.send_list(
        "1", "Elige una opcion", "Ver opciones",
        [ListRow(id="a", title=long_title, description="y" * 100)],
    )

    row = captured["json"]["interactive"]["action"]["sections"][0]["rows"][0]
    assert len(row["title"]) == 24
    assert len(row["description"]) == 72


def test_send_list_rejects_too_many_rows(client):
    rows = [ListRow(id=str(i), title=str(i)) for i in range(11)]
    with pytest.raises(ValueError):
        client.send_list("1", "body", "button", rows)


def test_send_list_rejects_empty_rows(client):
    with pytest.raises(ValueError):
        client.send_list("1", "body", "button", [])


def test_send_image_uploads_then_sends(client, monkeypatch):
    calls = []

    def fake_post(url, headers=None, json=None, files=None, data=None, timeout=None, **kwargs):
        calls.append({"url": url, "json": json, "files": files, "data": data})
        if files is not None:
            return FakeResponse(200, {"id": "media-123"})
        return FakeResponse(200, {"messages": [{"id": "wamid.3"}]})

    monkeypatch.setattr("gran_auto.bot.whatsapp_client.requests.post", fake_post)
    result = client.send_image("1", b"fake-png-bytes", "image/png", caption="Comunicado")

    assert calls[0]["url"].endswith("/media")
    assert calls[1]["json"]["type"] == "image"
    assert calls[1]["json"]["image"] == {"id": "media-123", "caption": "Comunicado"}
    assert result["messages"][0]["id"] == "wamid.3"


def test_upload_media_raises_on_error(client, monkeypatch):
    monkeypatch.setattr(
        "gran_auto.bot.whatsapp_client.requests.post",
        lambda *a, **k: FakeResponse(500, text="server error"),
    )
    with pytest.raises(WhatsAppAPIError):
        client.upload_media(b"bytes", "image/png")


def test_verify_signature_accepts_matching_signature():
    import hashlib
    import hmac

    secret = "s3cr3t"
    body = b'{"hello":"world"}'
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_signature(body, signature, secret) is True


def test_verify_signature_rejects_wrong_signature():
    assert verify_signature(b"body", "sha256=deadbeef", "s3cr3t") is False


def test_verify_signature_rejects_missing_header():
    assert verify_signature(b"body", None, "s3cr3t") is False


def test_verify_signature_rejects_malformed_header():
    assert verify_signature(b"body", "not-sha256=abc", "s3cr3t") is False
