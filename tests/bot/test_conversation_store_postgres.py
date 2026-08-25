import pytest

from gran_auto.bot import conversation_store_postgres as pg_module
from gran_auto.bot.conversation_store import ConversationState
from gran_auto.bot.conversation_store_postgres import PostgresConversationStore


class FakeCursor:
    def __init__(self, row=None):
        self._row = row

    def fetchone(self):
        return self._row


class FakeConnection:
    """Simula lo suficiente de la API de psycopg3 (conn.execute/.commit,
    uso como context manager) para probar PostgresConversationStore sin una
    base de datos real -- la 'tabla' es un dict compartido entre conexiones
    fake, igual que compartirian la misma base de datos real."""

    def __init__(self, table: dict):
        self.table = table
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def execute(self, sql, params=None):
        self.executed.append((sql.strip().split()[0].lower(), params))
        sql_lower = sql.strip().lower()

        if sql_lower.startswith("create table"):
            return FakeCursor()
        if sql_lower.startswith("select"):
            (wa_id,) = params
            row = self.table.get(wa_id)
            return FakeCursor((row,) if row is not None else None)
        if sql_lower.startswith("insert"):
            wa_id, jsonb_value = params
            self.table[wa_id] = jsonb_value.obj
            return FakeCursor()
        if sql_lower.startswith("delete"):
            (wa_id,) = params
            self.table.pop(wa_id, None)
            return FakeCursor()
        raise AssertionError(f"SQL inesperado en el fake: {sql}")

    def commit(self):
        pass


@pytest.fixture
def fake_db(monkeypatch):
    table: dict = {}

    def fake_connect(database_url):
        return FakeConnection(table)

    monkeypatch.setattr(pg_module.psycopg, "connect", fake_connect)
    return table


def test_get_unknown_wa_id_returns_idle_state(fake_db):
    store = PostgresConversationStore("postgresql://fake")
    state = store.get("16505551234")
    assert state.step == "idle"


def test_save_and_get_round_trip(fake_db):
    store = PostgresConversationStore("postgresql://fake")
    state = ConversationState(
        step="awaiting_field", category="campanas_salud", key="01",
        pending_field="contenido", remaining_fields=["contenido"], collected={"titulo": "Vacuna anual"},
    )
    store.save("1", state)

    assert store.get("1") == state


def test_save_overwrites_previous_state(fake_db):
    store = PostgresConversationStore("postgresql://fake")
    store.save("1", ConversationState(step="awaiting_key", category="rifas"))
    store.save("1", ConversationState(step="idle"))

    assert store.get("1").step == "idle"
    assert store.get("1").category is None


def test_clear_resets_to_idle(fake_db):
    store = PostgresConversationStore("postgresql://fake")
    store.save("1", ConversationState(step="awaiting_field", category="rifas", key="sorteo"))
    store.clear("1")

    assert store.get("1").step == "idle"


def test_state_stored_as_plain_dict_not_wrapped(fake_db):
    """El valor guardado en la 'tabla' debe ser un dict serializable a JSON
    directamente (lo que psycopg mandaria como jsonb), no un objeto Python
    con tipos raros -- confirma que _state_to_dict hace un round-trip limpio."""
    store = PostgresConversationStore("postgresql://fake")
    store.save("1", ConversationState(step="awaiting_key", category="extras", remaining_fields=["a", "b"]))

    stored = fake_db["1"]
    assert stored["step"] == "awaiting_key"
    assert stored["remaining_fields"] == ["a", "b"]


def test_get_handles_value_returned_as_json_string(fake_db):
    """Defensivo: si el driver alguna vez regresa el jsonb como string en
    vez de dict ya parseado, get() lo debe manejar igual."""
    import json

    fake_db["1"] = json.dumps({
        "step": "idle", "whatsapp_payload": None, "category": None, "key": None,
        "pending_field": None, "remaining_fields": [], "collected": {}, "pending_extraction": None,
    })
    store = PostgresConversationStore("postgresql://fake")
    assert store.get("1").step == "idle"
