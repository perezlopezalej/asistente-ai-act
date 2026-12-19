import json

import pytest

from app.rag.esquema import ESQUEMA_SALIDA, SalidaInvalida, SalidaModelo, parsear_salida

VALIDA = {"sin_informacion": False, "afirmaciones": [{"texto": "Hola", "fragmentos": ["a"]}]}


def test_esquema_pelado_coincide_con_el_modelo_pydantic():
    generado = SalidaModelo.model_json_schema()
    assert set(ESQUEMA_SALIDA["properties"]) == set(generado["properties"])
    assert set(ESQUEMA_SALIDA["required"]) == set(generado["required"])
    item = ESQUEMA_SALIDA["properties"]["afirmaciones"]["items"]
    afirmacion = generado["$defs"]["Afirmacion"]
    assert set(item["properties"]) == set(afirmacion["properties"])
    # `cita_literal` es obligatoria en el esquema que se envía, pero tiene valor por defecto en
    # Pydantic: si el modelo la omite se descarta esa afirmación, no toda la salida.
    assert set(item["required"]) == set(afirmacion["required"]) | {"cita_literal"}


def test_esquema_pelado_exige_cita_literal_sin_limites_de_longitud():
    item = ESQUEMA_SALIDA["properties"]["afirmaciones"]["items"]
    assert item["properties"]["cita_literal"] == {"type": "string"}
    assert "cita_literal" in item["required"]


def test_cita_literal_ausente_no_invalida_la_salida():
    s = parsear_salida(json.dumps(VALIDA))
    assert s.afirmaciones[0].cita_literal == ""


def test_esquema_pelado_no_lleva_envoltorio_openai():
    assert "name" not in ESQUEMA_SALIDA
    assert "strict" not in ESQUEMA_SALIDA
    assert "schema" not in ESQUEMA_SALIDA
    assert "$ref" not in json.dumps(ESQUEMA_SALIDA)


def test_parsea_json_valido():
    assert parsear_salida(json.dumps(VALIDA)).afirmaciones[0].fragmentos == ["a"]


def test_parsea_json_dentro_de_valla_de_codigo():
    assert parsear_salida(f"```json\n{json.dumps(VALIDA)}\n```").sin_informacion is False


def test_parsea_json_con_texto_alrededor():
    assert parsear_salida(f"Aquí va: {json.dumps(VALIDA)} Gracias.").sin_informacion is False


@pytest.mark.parametrize(
    "texto",
    [
        "",
        "no es json",
        "{roto",
        "[]",
        '{"sin_informacion": "false", "afirmaciones": []}',  # bool estricto
        '{"sin_informacion": false}',
        '{"sin_informacion": false, "afirmaciones": [{"texto": "", "fragmentos": []}]}',
        '{"sin_informacion": false, "afirmaciones": [{"texto": "x"}]}',
    ],
)
def test_salida_invalida(texto):
    with pytest.raises(SalidaInvalida):
        parsear_salida(texto)


import pytest as _pytest  # noqa: E402

from app.schemas import limpiar_pregunta as _limpiar  # noqa: E402


@_pytest.mark.parametrize(
    "sep",
    [" ", " ", " ", "　", " ", "​", "\u0085", " ", "\n", "\t", "\r", "\x0b"],
)
def test_limpiar_separadores_entre_palabras_son_un_espacio(sep):
    assert _limpiar(f"notificar{sep}a las autoridades") == "notificar a las autoridades"
    assert _limpiar(f"notificar {sep}a") == "notificar a"  # se colapsan


@_pytest.mark.parametrize("c", ["‍", "‌", "⁠", "­", "﻿", "‮", "\x00"])
def test_limpiar_elimina_formato_y_control_que_no_separan(c):
    assert _limpiar(f"noti{c}ficar") == "notificar"
