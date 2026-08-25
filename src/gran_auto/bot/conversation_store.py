"""Estado de la conversacion por usuario de WhatsApp (`wa_id`), guardado en
SQLite para sobrevivir a un restart del proceso (Render puede reiniciar la
instancia entre mensajes). Sin dependencia nueva -- usa `sqlite3` de la
libreria estandar."""
from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

Step = Literal["idle", "awaiting_disambiguation", "awaiting_key", "awaiting_field"]


@dataclass
class ConversationState:
    step: Step = "idle"
    whatsapp_payload: str | None = None
    """Texto del boton original tocado por el usuario (para resolver la
    desambiguacion de 'Especiales / Extras')."""
    category: str | None = None
    key: str | None = None
    pending_field: str | None = None
    remaining_fields: list[str] = field(default_factory=list)
    collected: dict[str, str] = field(default_factory=dict)
    pending_extraction: dict[str, str | None] | None = None
    """Guarda {titulo, contenido, fecha, hora} ya extraidos por NLU mientras
    se espera que el usuario elija la clave (plantilla) dentro de la
    categoria -- una vez elegida, se convierten a los campos reales de esa
    clave (ver bot/flow.py:_build_field_texts_from_extraction)."""

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, raw: str) -> ConversationState:
        return cls(**json.loads(raw))


class ConversationStore:
    def __init__(self, db_path: Path):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS conversations ("
                "wa_id TEXT PRIMARY KEY, state_json TEXT NOT NULL, "
                "updated_at TEXT NOT NULL DEFAULT (datetime('now')))"
            )
            self._conn.commit()

    def get(self, wa_id: str) -> ConversationState:
        with self._lock:
            row = self._conn.execute(
                "SELECT state_json FROM conversations WHERE wa_id = ?", (wa_id,)
            ).fetchone()
        if row is None:
            return ConversationState()
        return ConversationState.from_json(row[0])

    def save(self, wa_id: str, state: ConversationState) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO conversations (wa_id, state_json, updated_at) VALUES (?, ?, datetime('now')) "
                "ON CONFLICT(wa_id) DO UPDATE SET state_json = excluded.state_json, updated_at = excluded.updated_at",
                (wa_id, state.to_json()),
            )
            self._conn.commit()

    def clear(self, wa_id: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM conversations WHERE wa_id = ?", (wa_id,))
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()
