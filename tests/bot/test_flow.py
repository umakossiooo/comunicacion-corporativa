import pytest
from PIL import Image

from gran_auto.bot import flow as flow_module
from gran_auto.bot.conversation_store import ConversationStore
from gran_auto.bot.flow import FlowDependencies, _build_body_text, _build_field_texts_from_extraction, handle_message
from gran_auto.bot.nlu import ExtractedComunicado
from gran_auto.bot.webhook_schemas import IncomingMessage
from gran_auto.config import COMUNICADOS_COORDINATES_PATH
from gran_auto.render.coordinates import load_coordinates

COORDINATES = load_coordinates(COMUNICADOS_COORDINATES_PATH)


class FakeWhatsApp:
    def __init__(self):
        self.texts = []
        self.lists = []
        self.list_titles = []
        self.images = []
        self.templates = []

    def send_template(self, to, name, language_code):
        self.templates.append((to, name, language_code))
        return {}

    def send_text(self, to, body):
        self.texts.append((to, body))
        return {}

    def send_list(self, to, body_text, button_text, rows, section_title="Opciones"):
        self.lists.append((to, body_text, [r.id for r in rows]))
        self.list_titles.append([r.title for r in rows])
        return {}

    def send_image(self, to, image_bytes, mime_type="image/png", caption=None):
        self.images.append((to, mime_type, caption))
        return {}


class FakeNLU:
    def __init__(self, result: ExtractedComunicado):
        self._result = result

    def extract(self, message: str) -> ExtractedComunicado:
        return self._result


def _deps(tmp_path, nlu_result=None, whatsapp=None) -> tuple[FlowDependencies, FakeWhatsApp]:
    whatsapp = whatsapp or FakeWhatsApp()
    nlu = FakeNLU(nlu_result or ExtractedComunicado(None, None, None, None, None))
    store = ConversationStore(tmp_path / "conversations.db")
    deps = FlowDependencies(store=store, whatsapp=whatsapp, nlu=nlu, coordinates=COORDINATES, font_manager=None)
    return deps, whatsapp


def test_button_tap_single_category_with_multiple_keys_asks_for_key(tmp_path):
    """reclutamiento_interno sigue preguntando (a diferencia de las
    categorias de puro diseno) porque cada clave es una marca real -- y las
    filas deben mostrar el nombre de la marca, no el codigo interno."""
    deps, whatsapp = _deps(tmp_path)
    handle_message("1", IncomingMessage(wa_id="1", kind="button", button_payload="Reclutamiento Interno"), deps)

    assert len(whatsapp.lists) == 1
    assert whatsapp.lists[0][2] == [f"12-{i:02d}" for i in range(1, 13)]
    assert whatsapp.list_titles[0][0] == "Nissan"
    assert whatsapp.list_titles[0][5] == "RAM"
    assert deps.store.get("1").step == "awaiting_key"
    assert deps.store.get("1").category == "reclutamiento_interno"


@pytest.mark.parametrize("payload,category,valid_keys", [
    ("Campañas de Salud", "campanas_salud", ["01", "02", "03", "04", "05"]),
    ("Eventos Internos", "eventos_internos", ["01", "02", "03", "04"]),
])
def test_pure_design_categories_auto_select_without_asking(tmp_path, payload, category, valid_keys):
    """campanas_salud y eventos_internos: las claves son solo variantes
    visuales, no algo que le importe a la persona -- el bot elige al azar en
    vez de mandar una lista de codigos sin significado."""
    deps, whatsapp = _deps(tmp_path)
    handle_message("1", IncomingMessage(wa_id="1", kind="button", button_payload=payload), deps)

    assert whatsapp.lists == []
    assert whatsapp.texts, "deberia ir directo a pedir el primer campo"
    state = deps.store.get("1")
    assert state.step == "awaiting_field"
    assert state.category == category
    assert state.key in valid_keys


def test_extras_auto_selects_after_disambiguation(tmp_path):
    """'Especiales / Extras' siempre desambigua primero (mapea a 3
    categorias internas) -- pero una vez que la persona elige 'extras' ahi,
    tampoco se le debe preguntar por clave (son solo variantes visuales)."""
    deps, whatsapp = _deps(tmp_path)
    deps.store.save("1", flow_module.ConversationState(step="awaiting_disambiguation", pending_extraction=None))

    handle_message("1", IncomingMessage(wa_id="1", kind="list_reply", list_reply_id="extras"), deps)

    assert whatsapp.lists == []
    state = deps.store.get("1")
    assert state.step == "awaiting_field"
    assert state.category == "extras"
    assert state.key in ["base", "general", "1", "2", "3", "4", "5"]


def test_button_tap_especiales_extras_asks_for_disambiguation(tmp_path):
    deps, whatsapp = _deps(tmp_path)
    handle_message("1", IncomingMessage(wa_id="1", kind="button", button_payload="Especiales / Extras"), deps)

    assert whatsapp.lists[0][2] == ["fechas_especiales", "extras", "hoja_membretada"]
    assert deps.store.get("1").step == "awaiting_disambiguation"


def test_unrecognized_button_payload_is_ignored(tmp_path):
    deps, whatsapp = _deps(tmp_path)
    handle_message("1", IncomingMessage(wa_id="1", kind="button", button_payload="Otro Template Ajeno"), deps)

    assert whatsapp.texts == []
    assert whatsapp.lists == []
    assert deps.store.get("1").step == "idle"


@pytest.mark.parametrize("stuck_step", ["awaiting_disambiguation", "awaiting_key"])
@pytest.mark.parametrize("keyword", ["menu", "Menu", "MENÚ", "hola", "  Hola  ", "cancelar"])
def test_reset_keyword_escapes_stuck_state(tmp_path, stuck_step, keyword):
    """Regresion: un usuario atorado en un paso de lista (ej. tras el menu de
    nivel superior) no tenia como salir con texto libre -- cualquier mensaje
    de texto ahi disparaba _UNRECOGNIZED_TEXT_HELP indefinidamente. Estas
    palabras, en cualquier estado, deben reiniciar y mostrar el menu."""
    deps, whatsapp = _deps(tmp_path)
    deps.store.save("1", flow_module.ConversationState(step=stuck_step, category="campanas_salud"))

    handle_message("1", IncomingMessage(wa_id="1", kind="text", text=keyword), deps)

    assert whatsapp.templates == [("1", flow_module._MENU_TEMPLATE_NAME, flow_module._MENU_TEMPLATE_LANGUAGE)]
    assert deps.store.get("1").step == "idle"
    assert deps.store.get("1").category is None


def test_non_keyword_text_in_stuck_state_still_sends_unrecognized_help(tmp_path):
    deps, whatsapp = _deps(tmp_path)
    deps.store.save("1", flow_module.ConversationState(step="awaiting_key", category="campanas_salud"))

    handle_message("1", IncomingMessage(wa_id="1", kind="text", text="quiero el de vacunas"), deps)

    assert whatsapp.texts == [("1", flow_module._UNRECOGNIZED_TEXT_HELP)]


def test_disambiguation_reply_resolves_to_sub_category(tmp_path):
    deps, whatsapp = _deps(tmp_path)
    deps.store.save("1", flow_module.ConversationState(step="awaiting_disambiguation"))

    handle_message("1", IncomingMessage(wa_id="1", kind="list_reply", list_reply_id="rifas"), deps)

    # rifas tiene 3 claves -> debe volver a preguntar, esta vez por la clave
    assert whatsapp.lists[-1][2] == ["campana_informativa", "sorteo", "servicios_disponibles"]
    assert deps.store.get("1").step == "awaiting_key"
    assert deps.store.get("1").category == "rifas"


def test_disambiguation_reply_with_unknown_row_id_sends_help(tmp_path):
    """El menu de nivel superior ya no es un list message propio (reenvia el
    template real, ver _present_top_level_menu) -- si llega un list_reply con
    un id que no es una categoria interna valida mientras se espera
    desambiguacion, se manda el mensaje de ayuda en vez de intentar
    resolverlo."""
    deps, whatsapp = _deps(tmp_path)
    deps.store.save("1", flow_module.ConversationState(step="awaiting_disambiguation", pending_extraction=None))

    handle_message("1", IncomingMessage(wa_id="1", kind="list_reply", list_reply_id="Especiales / Extras"), deps)

    assert whatsapp.texts == [("1", flow_module._UNRECOGNIZED_TEXT_HELP)]


def test_key_choice_starts_field_collection(tmp_path):
    deps, whatsapp = _deps(tmp_path)
    deps.store.save("1", flow_module.ConversationState(step="awaiting_key", category="hoja_membretada"))

    handle_message("1", IncomingMessage(wa_id="1", kind="list_reply", list_reply_id="01"), deps)

    state = deps.store.get("1")
    assert state.step == "awaiting_field"
    assert state.key == "01"
    assert state.pending_field == "contenido"
    assert state.remaining_fields == ["atentamente"]
    assert whatsapp.texts[-1][1] == "Cuéntame el contenido del comunicado (puedes incluir fecha, horario y lugar)."


def test_invalid_key_choice_sends_help_and_does_not_crash(tmp_path):
    deps, whatsapp = _deps(tmp_path)
    deps.store.save("1", flow_module.ConversationState(step="awaiting_key", category="rifas"))

    handle_message("1", IncomingMessage(wa_id="1", kind="list_reply", list_reply_id="clave_invalida"), deps)

    assert whatsapp.texts, "deberia mandar un mensaje de ayuda"


def test_field_answer_completes_flow_and_renders(tmp_path, monkeypatch):
    fake_image = Image.new("RGB", (10, 10), "white")
    captured = {}

    def fake_compose(category, key, field_texts, coordinates, font_manager):
        captured["category"] = category
        captured["key"] = key
        captured["field_texts"] = dict(field_texts)
        return fake_image

    monkeypatch.setattr(flow_module, "compose_comunicado", fake_compose)

    deps, whatsapp = _deps(tmp_path)
    deps.store.save("1", flow_module.ConversationState(
        step="awaiting_field", category="hoja_membretada", key="01",
        pending_field="atentamente", remaining_fields=[], collected={"contenido": "Cuerpo del aviso"},
    ))

    handle_message("1", IncomingMessage(wa_id="1", kind="text", text="Dirección de Recursos Humanos"), deps)

    assert captured["category"] == "hoja_membretada"
    assert captured["key"] == "01"
    assert captured["field_texts"] == {"contenido": "Cuerpo del aviso", "atentamente": "Dirección de Recursos Humanos"}
    assert len(whatsapp.images) == 1
    assert deps.store.get("1").step == "idle"  # se limpio


def test_free_text_with_unknown_category_shows_top_level_menu(tmp_path):
    # texto que NO es una palabra clave de reinicio, para probar el camino
    # real de "el NLU no reconocio ninguna categoria" (ver _RESET_KEYWORDS)
    extracted = ExtractedComunicado(categoria=None, titulo=None, contenido=None, fecha=None, hora=None)
    deps, whatsapp = _deps(tmp_path, nlu_result=extracted)

    handle_message("1", IncomingMessage(wa_id="1", kind="text", text="no se que tipo de aviso necesito"), deps)

    assert whatsapp.templates == [("1", flow_module._MENU_TEMPLATE_NAME, flow_module._MENU_TEMPLATE_LANGUAGE)]
    assert deps.store.get("1").step == "idle"


def test_free_text_with_full_fields_skips_straight_to_render(tmp_path, monkeypatch):
    fake_image = Image.new("RGB", (10, 10), "white")
    captured = {}

    def fake_compose(category, key, field_texts, coordinates, font_manager):
        captured["field_texts"] = dict(field_texts)
        return fake_image

    monkeypatch.setattr(flow_module, "compose_comunicado", fake_compose)

    extracted = ExtractedComunicado(
        categoria="hoja_membretada", titulo="Aviso importante", contenido="Cuerpo del mensaje.",
        fecha=None, hora=None,
    )
    deps, whatsapp = _deps(tmp_path, nlu_result=extracted)

    # hoja_membretada tiene 2 claves -> primero pregunta la clave
    handle_message("1", IncomingMessage(wa_id="1", kind="text", text="necesito un aviso"), deps)
    assert deps.store.get("1").step == "awaiting_key"

    # el usuario elige la clave 02 (un solo campo 'contenido', sin titulo separado)
    handle_message("1", IncomingMessage(wa_id="1", kind="list_reply", list_reply_id="02"), deps)

    assert whatsapp.images, "deberia haber renderizado directo sin volver a preguntar"
    assert "Aviso importante" in captured["field_texts"]["contenido"]
    assert "Cuerpo del mensaje." in captured["field_texts"]["contenido"]


def test_unsupported_message_sends_help(tmp_path):
    deps, whatsapp = _deps(tmp_path)
    handle_message("1", IncomingMessage(wa_id="1", kind="unsupported"), deps)
    assert whatsapp.texts


# --- helpers de formateo ---

def test_build_body_text_includes_title_when_no_separate_title_field():
    body = _build_body_text("Titulo", "Contenido", "15 de marzo", "10:00", include_title=True)
    assert body.startswith("Titulo\n\nContenido")
    assert "• Fecha: **15 de marzo**" in body
    assert "• Hora: **10:00**" in body


def test_build_body_text_omits_title_when_separate_field_exists():
    body = _build_body_text("Titulo", "Contenido", None, None, include_title=False)
    assert "Titulo" not in body
    assert body == "Contenido"


def test_build_field_texts_from_extraction_none_returns_empty():
    assert _build_field_texts_from_extraction(None, ["contenido"]) == {}


def test_build_field_texts_never_fills_atentamente():
    extraction = {"titulo": "T", "contenido": "C", "fecha": None, "hora": None}
    result = _build_field_texts_from_extraction(extraction, ["contenido", "atentamente"])
    assert "atentamente" not in result
