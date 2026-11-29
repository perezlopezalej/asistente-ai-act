import pytest

from app.llm import FakeLLM, LLMError
from app.llm.registro import LLMRegistrador


def test_registra_el_texto_bruto_y_delega():
    llm = FakeLLM(['{"a": 1}', "texto ​ crudo"], model="m-x")
    reg = LLMRegistrador(llm)

    r1 = reg.generar("sys", "usr", {"type": "object"})
    r2 = reg.generar("sys", "usr", {"type": "object"})

    assert reg.model == "m-x"
    assert [r.texto for r in reg.respuestas] == ['{"a": 1}', "texto ​ crudo"]
    assert reg.respuestas[0] is r1 and reg.respuestas[1] is r2
    assert reg.respuestas[0].tokens_entrada == 100  # tokens tal como llegaron
    assert len(llm.llamadas) == 2


def test_vaciar_devuelve_y_empieza_de_cero():
    reg = LLMRegistrador(FakeLLM(["a", "b"]))
    reg.generar("s", "u", {})
    assert [r.texto for r in reg.vaciar()] == ["a"]
    assert reg.respuestas == []
    reg.generar("s", "u", {})
    assert [r.texto for r in reg.vaciar()] == ["b"]


def test_un_error_sube_y_no_se_registra():
    reg = LLMRegistrador(FakeLLM([LLMError("boom")]))
    with pytest.raises(LLMError):
        reg.generar("s", "u", {})
    assert reg.respuestas == []


def test_diagnostico_delegado_con_valor_por_defecto():
    llm = FakeLLM(["a"])
    assert LLMRegistrador(llm).diagnostico == {}
    llm.diagnostico = {"bloque_think": True}
    assert LLMRegistrador(llm).diagnostico == {"bloque_think": True}
