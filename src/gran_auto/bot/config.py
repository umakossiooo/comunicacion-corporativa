"""Configuracion del bot de WhatsApp: variables de entorno requeridas para
hablar con la Cloud API y con OpenAI. Se leen en `load_settings()` (no al
importar el modulo) para que el resto del paquete siga siendo importable en
tests sin necesitar las variables reales."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from ..config import BASE_DIR

CONVERSATION_DB_PATH = BASE_DIR / "var" / "bot" / "conversations.db"
_DOTENV_PATH = BASE_DIR / ".env"

_REQUIRED_VARS = (
    "WHATSAPP_TOKEN",
    "WHATSAPP_PHONE_NUMBER_ID",
    "WHATSAPP_VERIFY_TOKEN",
    "WHATSAPP_APP_SECRET",
    "OPENAI_API_KEY",
)


class MissingSettingsError(Exception):
    pass


@dataclass(frozen=True)
class BotSettings:
    whatsapp_token: str
    phone_number_id: str
    verify_token: str
    app_secret: str
    openai_api_key: str
    graph_api_version: str
    conversation_db_path: Path
    database_url: str | None
    """Si esta configurada (Postgres/Supabase), el estado de conversacion se
    guarda ahi en vez de en el SQLite local -- el disco local de Render no
    esta garantizado a sobrevivir un redeploy. Opcional a proposito: sin
    ella, cae a SQLite (comodo para desarrollo local)."""


def load_settings() -> BotSettings:
    load_dotenv(_DOTENV_PATH)  # no-op si el archivo no existe (ej. en Render, que usa su propio dashboard)

    missing = [name for name in _REQUIRED_VARS if not os.environ.get(name)]
    if missing:
        raise MissingSettingsError(f"Faltan variables de entorno: {', '.join(missing)}")

    return BotSettings(
        whatsapp_token=os.environ["WHATSAPP_TOKEN"],
        phone_number_id=os.environ["WHATSAPP_PHONE_NUMBER_ID"],
        verify_token=os.environ["WHATSAPP_VERIFY_TOKEN"],
        app_secret=os.environ["WHATSAPP_APP_SECRET"],
        openai_api_key=os.environ["OPENAI_API_KEY"],
        graph_api_version=os.environ.get("GRAPH_API_VERSION", "v24.0"),
        conversation_db_path=CONVERSATION_DB_PATH,
        database_url=os.environ.get("DATABASE_URL") or None,
    )
