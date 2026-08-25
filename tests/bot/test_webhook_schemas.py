from gran_auto.bot.webhook_schemas import parse_webhook_payload


def _wrap(message: dict) -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [{"id": "102290129340398", "changes": [{"value": {
            "messaging_product": "whatsapp",
            "metadata": {"display_phone_number": "15550783881", "phone_number_id": "106540352242922"},
            "messages": [message],
        }, "field": "messages"}]}],
    }


def test_parses_template_quick_reply_button():
    payload = _wrap({
        "from": "16505551234", "id": "wamid.1", "timestamp": "1750091045",
        "type": "button", "button": {"payload": "Campañas de Salud", "text": "Campañas de Salud"},
    })
    messages = parse_webhook_payload(payload)
    assert len(messages) == 1
    assert messages[0].wa_id == "16505551234"
    assert messages[0].kind == "button"
    assert messages[0].button_payload == "Campañas de Salud"


def test_parses_list_reply():
    payload = _wrap({
        "from": "16505551234", "id": "wamid.2", "timestamp": "1750091045",
        "type": "interactive",
        "interactive": {"type": "list_reply", "list_reply": {"id": "campanas_salud", "title": "Campañas de Salud", "description": ""}},
    })
    messages = parse_webhook_payload(payload)
    assert messages[0].kind == "list_reply"
    assert messages[0].list_reply_id == "campanas_salud"
    assert messages[0].list_reply_title == "Campañas de Salud"


def test_parses_interactive_button_reply_as_button_kind():
    payload = _wrap({
        "from": "1", "id": "wamid.3", "timestamp": "1",
        "type": "interactive",
        "interactive": {"type": "button_reply", "button_reply": {"id": "confirm", "title": "Confirmar"}},
    })
    messages = parse_webhook_payload(payload)
    assert messages[0].kind == "button"
    assert messages[0].button_payload == "Confirmar"


def test_parses_free_text():
    payload = _wrap({
        "from": "1", "id": "wamid.4", "timestamp": "1",
        "type": "text", "text": {"body": "Quiero un comunicado de rifas"},
    })
    messages = parse_webhook_payload(payload)
    assert messages[0].kind == "text"
    assert messages[0].text == "Quiero un comunicado de rifas"


def test_unsupported_message_type():
    payload = _wrap({"from": "1", "id": "wamid.5", "timestamp": "1", "type": "image", "image": {"id": "x"}})
    messages = parse_webhook_payload(payload)
    assert messages[0].kind == "unsupported"


def test_status_only_payload_returns_no_messages():
    payload = {
        "object": "whatsapp_business_account",
        "entry": [{"id": "1", "changes": [{"value": {
            "messaging_product": "whatsapp",
            "metadata": {"display_phone_number": "1", "phone_number_id": "1"},
            "statuses": [{"id": "wamid.x", "status": "delivered", "timestamp": "1", "recipient_id": "1"}],
        }, "field": "messages"}]}],
    }
    assert parse_webhook_payload(payload) == []


def test_multiple_entries_and_changes():
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {"id": "1", "changes": [{"value": {"messages": [
                {"from": "1", "id": "a", "timestamp": "1", "type": "text", "text": {"body": "hola"}},
            ]}, "field": "messages"}]},
            {"id": "2", "changes": [{"value": {"messages": [
                {"from": "2", "id": "b", "timestamp": "1", "type": "text", "text": {"body": "adios"}},
            ]}, "field": "messages"}]},
        ],
    }
    messages = parse_webhook_payload(payload)
    assert [m.wa_id for m in messages] == ["1", "2"]
