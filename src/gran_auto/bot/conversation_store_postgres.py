"""Igual que `conversation_store.py` (mismo API publico: get/save/clear/close)
pero respaldado por Postgres (Supabase) en vez de SQLite local. Se usa en
produccion porque el disco local de Render no esta garantizado a sobrevivir
un redeploy (solo un restart simple dentro del mismo deploy) -- Postgres si
sobrevive, y `app.py` elige este backend cuando `DATABASE_URL` esta
configurado, cayendo a SQLite si no (ver bot/app.py)."""
from __future__ import annotations

import json

import psycopg
from psycopg.types.json import Jsonb

from .conversation_store import ConversationState

_CREATE_TABLE = """
create table if not exists conversations (
    wa_id text primary key,
    state_json jsonb not null,
    updated_at timestamptz not null default now()
)
"""


class PostgresConversationStore:
    def __init__(self, database_url: str):
        self._database_url = database_url
        with self._connect() as conn:
            conn.execute(_CREATE_TABLE)
            conn.commit()

    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(self._database_url)

    def get(self, wa_id: str) -> ConversationState:
        with self._connect() as conn:
            row = conn.execute(
                "select state_json from conversations where wa_id = %s", (wa_id,)
            ).fetchone()
        if row is None:
            return ConversationState()
        return _state_from_jsonb(row[0])

    def save(self, wa_id: str, state: ConversationState) -> None:
        with self._connect() as conn:
            conn.execute(
                "insert into conversations (wa_id, state_json, updated_at) values (%s, %s, now()) "
                "on conflict (wa_id) do update set "
                "state_json = excluded.state_json, updated_at = excluded.updated_at",
                (wa_id, Jsonb(_state_to_dict(state))),
            )
            conn.commit()

    def clear(self, wa_id: str) -> None:
        with self._connect() as conn:
            conn.execute("delete from conversations where wa_id = %s", (wa_id,))
            conn.commit()

    def close(self) -> None:
        pass  # no hay conexion persistente que cerrar: cada operacion abre y cierra la suya


def _state_to_dict(state: ConversationState) -> dict:
    return json.loads(state.to_json())


def _state_from_jsonb(value: str | dict) -> ConversationState:
    data = json.loads(value) if isinstance(value, str) else value
    return ConversationState(**data)
