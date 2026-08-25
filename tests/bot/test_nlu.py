import json
from dataclasses import dataclass

from gran_auto.bot.nlu import NLUExtractor


@dataclass
class FakeResponse:
    output_text: str


class FakeResponses:
    def __init__(self, output: dict):
        self._output = output
        self.last_call = None

    def create(self, **kwargs):
        self.last_call = kwargs
        return FakeResponse(output_text=json.dumps(self._output))


class FakeClient:
    def __init__(self, output: dict):
        self.responses = FakeResponses(output)


def test_extract_returns_parsed_fields():
    output = {"categoria": "campanas_salud", "titulo": "Vacunacion anual", "contenido": "Trae tu credencial.", "fecha": "15 de marzo", "hora": "10:00"}
    client = FakeClient(output)
    extractor = NLUExtractor(client)

    result = extractor.extract("Necesito un comunicado de la jornada de vacunacion...")

    assert result.categoria == "campanas_salud"
    assert result.titulo == "Vacunacion anual"
    assert result.contenido == "Trae tu credencial."
    assert result.fecha == "15 de marzo"
    assert result.hora == "10:00"


def test_extract_passes_message_as_input():
    client = FakeClient({"categoria": None, "titulo": None, "contenido": None, "fecha": None, "hora": None})
    extractor = NLUExtractor(client)

    extractor.extract("hola quiero un comunicado")

    assert client.responses.last_call["input"] == "hola quiero un comunicado"
    assert client.responses.last_call["text"]["format"]["type"] == "json_schema"
    assert client.responses.last_call["text"]["format"]["strict"] is True


def test_categoria_valida_returns_none_for_unknown_category():
    output = {"categoria": "algo_inventado", "titulo": None, "contenido": None, "fecha": None, "hora": None}
    extractor = NLUExtractor(FakeClient(output))

    result = extractor.extract("mensaje ambiguo")

    assert result.categoria == "algo_inventado"
    assert result.categoria_valida is None


def test_categoria_valida_passes_through_known_category():
    output = {"categoria": "rifas", "titulo": None, "contenido": None, "fecha": None, "hora": None}
    result = NLUExtractor(FakeClient(output)).extract("sorteo del mes")

    assert result.categoria_valida == "rifas"


def test_extract_uses_configured_model():
    client = FakeClient({"categoria": None, "titulo": None, "contenido": None, "fecha": None, "hora": None})
    extractor = NLUExtractor(client, model="gpt-4.1-mini")

    extractor.extract("texto")

    assert client.responses.last_call["model"] == "gpt-4.1-mini"
