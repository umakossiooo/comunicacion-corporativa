from gran_auto.bot.conversation_store import ConversationState, ConversationStore


def test_get_unknown_wa_id_returns_idle_state(tmp_path):
    store = ConversationStore(tmp_path / "conversations.db")
    state = store.get("16505551234")
    assert state.step == "idle"
    assert state.category is None


def test_save_and_get_round_trip(tmp_path):
    store = ConversationStore(tmp_path / "conversations.db")
    state = ConversationState(
        step="awaiting_field",
        whatsapp_payload="Campañas de Salud",
        category="campanas_salud",
        key="01",
        pending_field="contenido",
        remaining_fields=["contenido"],
        collected={"titulo": "Vacuna anual"},
    )
    store.save("16505551234", state)

    loaded = store.get("16505551234")
    assert loaded == state


def test_save_overwrites_previous_state(tmp_path):
    store = ConversationStore(tmp_path / "conversations.db")
    store.save("1", ConversationState(step="awaiting_key", category="rifas"))
    store.save("1", ConversationState(step="idle"))

    assert store.get("1").step == "idle"
    assert store.get("1").category is None


def test_clear_resets_to_idle(tmp_path):
    store = ConversationStore(tmp_path / "conversations.db")
    store.save("1", ConversationState(step="awaiting_field", category="rifas", key="sorteo"))
    store.clear("1")

    assert store.get("1").step == "idle"


def test_store_persists_across_reconnect(tmp_path):
    db_path = tmp_path / "conversations.db"
    store = ConversationStore(db_path)
    store.save("1", ConversationState(step="awaiting_key", category="rifas"))
    store.close()

    reopened = ConversationStore(db_path)
    assert reopened.get("1").step == "awaiting_key"
