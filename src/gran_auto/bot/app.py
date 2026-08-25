"""App de FastAPI: expone GET/POST /webhook para la WhatsApp Cloud API.
GET hace el handshake de verificacion que pide Meta al registrar el webhook;
POST valida la firma de cada request (X-Hub-Signature-256) y despacha cada
mensaje entrante a `flow.handle_message` en un BackgroundTask, para que el
ack a WhatsApp sea inmediato mientras se espera a OpenAI o se renderiza la
imagen (evita que Meta reintente el webhook por timeout)."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, Query, Request, Response
from openai import OpenAI

from ..config import COMUNICADOS_COORDINATES_PATH, FONT_FILES
from ..render.coordinates import load_coordinates
from ..render.fonts import FontManager
from .config import BotSettings, load_settings
from .conversation_store import ConversationStore
from .conversation_store_postgres import PostgresConversationStore
from .flow import FlowDependencies, handle_message
from .nlu import NLUExtractor
from .webhook_schemas import parse_webhook_payload
from .whatsapp_client import WhatsAppClient, verify_signature

logging.basicConfig(level=logging.INFO, force=True)  # uvicorn puede ya haber configurado el root logger sin esto
logger = logging.getLogger(__name__)


def _build_store(settings: BotSettings):
    if settings.database_url:
        return PostgresConversationStore(settings.database_url)
    return ConversationStore(settings.conversation_db_path)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()
    store = _build_store(settings)

    app.state.settings = settings
    app.state.flow_deps = FlowDependencies(
        store=store,
        whatsapp=WhatsAppClient(settings),
        nlu=NLUExtractor(OpenAI(api_key=settings.openai_api_key)),
        coordinates=load_coordinates(COMUNICADOS_COORDINATES_PATH),
        font_manager=FontManager(FONT_FILES),
    )
    try:
        yield
    finally:
        store.close()


app = FastAPI(lifespan=lifespan)


@app.get("/webhook")
def verify_webhook(
    request: Request,
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
):
    settings = request.app.state.settings
    if hub_mode == "subscribe" and hub_verify_token == settings.verify_token:
        return Response(content=hub_challenge, media_type="text/plain")
    return Response(status_code=403)


@app.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    settings = request.app.state.settings

    if not verify_signature(raw_body, signature, settings.app_secret):
        return Response(status_code=403)

    payload = await request.json()
    deps = request.app.state.flow_deps

    logger.info("Webhook payload recibido: %r", payload)

    for message in parse_webhook_payload(payload):
        background_tasks.add_task(_handle_safely, message.wa_id, message, deps)

    return Response(status_code=200)


def _handle_safely(wa_id: str, message, deps: FlowDependencies) -> None:
    try:
        handle_message(wa_id, message, deps)
    except Exception:
        logger.exception("Error procesando mensaje de %s", wa_id)
