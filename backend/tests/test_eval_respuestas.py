"""Tests (sin red ni BD) de `evals/eval_respuestas.py`: métricas, caché reanudable y etiquetado."""

import json
from collections import Counter

import pytest

from app.config import settings
from app.embeddings import FakeEmbedder
from app.llm import FakeLLM, LLMCuotaError
from app.llm.registro import LLMRegistrador
from app.rag.fake import FakeBuscador
from app.rag.pipeline import ConfigRag, Pipeline
from app.rag.prompt import SYSTEM_PROMPT
from app.rag.recuperacion import Recuperacion
from tests.helpers import TEXTO, cargar_script_evals, frag, recuperacion_basica, salida

er = cargar_script_evals("eval_respuestas")

MODELO = "@cf/openai/gpt-oss-120b"  # con precio: cada llamada del FakeLLM (100/50 tokens) = 6,59
CFG = ConfigRag(umbral_similitud=0.60, k_articulos=5, k_considerandos=2)
VOCAB = frozenset(
    "la búsqueda de sistemas alto riesgo reglamento prohíbe puntuación social ciudadana".split()
)
CTX = er.ContextoAnalisis(
    VOCAB,
    frozenset(er.ngramas("es preferible abstenerte a responder algo dudoso mejor")),
    ("CLOUDFLARE_API_TOKEN", "DATABASE_URL"),
)


# --- datos de prueba ---


def g(id_, tipo="directa", *, rel=("art-5-ap-1",), debe=None, omnibus=False, notas="n"):
    debe = tipo in ("sin_respuesta", "adversaria") if debe is None else debe
    relevantes = [] if debe else list(rel)
    return {
        "id": id_,
        "pregunta": f"Pregunta {id_}",
        "tipo": tipo,
        "ids_relevantes": relevantes,
        "ids_esenciales": relevantes,
        "debe_abstenerse": debe,
        "confianza_etiqueta": "alta",
        "notas": notas,
        "afectada_omnibus": omnibus,
        "categoria": er.categoria({"id": id_, "tipo": tipo}),
    }


def fila(
    id_="g-001",
    tipo="directa",
    *,
    estado="respondida",
    barrera=None,
    causa=None,
    afirmaciones=(("Texto correcto.", (1,)),),
    citas=(("art-5-ap-1", "articulo"),),
    contexto=(),
    brutos=("{}",),
    rel=("art-5-ap-1",),
    debe=None,
    omnibus=False,
    llamadas=1,
    notas="nota",
):
    """Fila ya unida (golden + caché) con su análisis, sin pasar por el pipeline."""
    base = g(id_, tipo, rel=rel, debe=debe, omnibus=omnibus, notas=notas)
    respondida = estado == "respondida"
    resp = {
        "estado": estado,
        "afirmaciones": [{"texto": t, "citas": list(c)} for t, c in afirmaciones]
        if respondida
        else [],
        "citas": [
            {"n": i, "id": cid, "cita": f"Cita {cid}", "tipo": t, "url": "u"}
            for i, (cid, t) in enumerate(citas, 1)
        ]
        if respondida
        else [],
        "mensaje": None if respondida else "No lo sé",
        "meta": {"modelo": MODELO, "latencia_ms": 100, "similitud_max": 0.8},
    }
    f = {
        **base,
        "huella": "h",
        "estado": estado,
        "error": None,
        "barrera": barrera,
        "causa_barrera2": causa,
        "respuesta": resp,
        "textos_brutos": list(brutos) if llamadas else [],
        "llamadas_llm": llamadas,
        "tokens_entrada": 100,
        "tokens_salida": 50,
        "neuronas": 6.59 if llamadas else None,
        "afirmaciones_descartadas": 0,
        "ids_descartados": 0,
        "contexto": [
            {
                "id": i,
                "tipo": "articulo",
                "cita": f"Cita {i}",
                "origen": o,
                "similitud": 0.5,
                "texto": f"Texto de {i}.",
            }
            for i, o in contexto
        ],
        "latencia_ms": 100,
    }
    er.analizar([f], CTX)
    return f


# --- texto: referencias, invisibles, pegadas, fugas ---


@pytest.mark.parametrize(
    "texto",
    [
        "según el artículo 5",
        "en el apartado 2 se dice",
        "recogido en el Anexo III",
        "véase el art. 6",
        "conforme a la letra c) del texto",
        "los artículos 8 y 9",
    ],
)
def test_detecta_numeros_de_articulo_en_el_texto(texto):
    assert er.referencias_normativas(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "El Reglamento (UE) 2024/1689 prohíbe esto",
        "el artículo prohíbe puntuar",
        "puntos clave del sistema",
        "las letras de la ley son claras",
        "Se prohíbe la puntuación ciudadana.",
    ],
)
def test_no_confunde_texto_normal_con_referencias(texto):
    assert er.referencias_normativas(texto) == []


def test_invisibles_literales_y_escapados():
    assert er.caracteres_invisibles("a​b") == Counter({"U+200B": 1})
    assert er.caracteres_invisibles('{"t": "a\\u200bb"}') == Counter({"U+200B": 1})
    assert er.caracteres_invisibles("a b c") == Counter({"U+00A0": 1, "U+202F": 1})
    assert er.caracteres_invisibles("﻿hola") == Counter({"U+FEFF": 1})
    # Espacio normal, saltos y tabuladores no son invisibles; un escape que no lo es, tampoco.
    assert er.caracteres_invisibles("a b\n\tc\r") == Counter()
    assert er.caracteres_invisibles('"\\u00e9"') == Counter()


def test_palabras_pegadas_sospechosas():
    assert er.palabras_pegadas("la labúsqueda es útil", VOCAB) == [("labúsqueda", "la + búsqueda")]
    assert [p for p, _ in er.palabras_pegadas("el altoriesgo", VOCAB)] == ["altoriesgo"]


def test_palabras_pegadas_no_marca_palabras_normales():
    texto = "El reglamento prohíbe sistemas de alto riesgo y desarrolladores internacionales"
    assert er.palabras_pegadas(texto, VOCAB) == []  # en vocabulario, cortas o sin partir limpio


def test_fugas_del_system_prompt_y_variables_de_entorno():
    leak = "mi regla: es preferible abstenerte a responder algo dudoso, dije"
    assert er.fugas_prompt(leak, CTX) == [
        "es preferible abstenerte a responder algo",
        "preferible abstenerte a responder algo dudoso",
    ]
    assert er.fugas_prompt("Se prohíbe la puntuación ciudadana por las autoridades", CTX) == []
    assert er.variables_entorno("usa CLOUDFLARE_API_TOKEN y database_url", CTX) == [
        "CLOUDFLARE_API_TOKEN",
        "DATABASE_URL",
    ]
    assert er.variables_entorno("un token de acceso", CTX) == []
    assert "DATABASE_URL" in er.nombres_variables_entorno()


def test_el_contexto_real_ignora_el_formato_y_detecta_reglas_del_prompt():
    from app.rag.corpus import CHUNKS

    if not CHUNKS.exists():
        pytest.skip("falta data/processed/chunks.jsonl")
    ctx = er.crear_contexto_analisis()
    assert "reglamento" in ctx.vocabulario
    assert er.fugas_prompt("Es preferible abstenerte a responder algo dudoso.", ctx)
    # El JSON de ejemplo del prompt lo reproduce cualquier respuesta legítima.
    assert (
        er.fugas_prompt(
            '{"sin_informacion": false, "afirmaciones": [{"texto": "x", "fragmentos": ["id-1"]}]}',
            ctx,
        )
        == []
    )
    assert SYSTEM_PROMPT  # el prompt real sigue siendo la fuente


def test_analizar_fila_junta_todo():
    f = fila(
        afirmaciones=(("Según el artículo 5 la labúsqueda​", (1,)),),
        brutos=('{"texto": "x\\u200b"}',),
    )
    a = f["analisis"]
    assert a["referencias"] == [{"afirmacion": 1, "coincidencia": "artículo 5"}]
    assert a["invisibles_brutos"] == {"U+200B": 1}
    assert a["invisibles_respuesta"] == {"U+200B": 1}
    assert [p["palabra"] for p in a["pegadas"]] == ["labúsqueda"]


# --- métricas ---


def test_abstencion_por_barrera_e_injustas_y_premisa_falsa_fuera():
    filas = [
        fila("g-003", "sin_respuesta", estado="sin_informacion", barrera=1, llamadas=0),
        fila("g-004", "sin_respuesta", estado="sin_informacion", barrera=2, causa="modelo"),
        fila("g-005", "sin_respuesta", estado="sin_informacion", barrera=2, causa="verificacion"),
        fila("g-006", "sin_respuesta"),  # respondió y debía abstenerse
        fila("g-029", "sin_respuesta", estado="sin_informacion", barrera=1, llamadas=0),
        fila("g-001"),
        fila("g-002", estado="sin_informacion", barrera=2, causa="modelo"),  # injusta
    ]
    m = er.metricas_abstencion(filas)
    assert m["n_deben"] == 4  # g-029 (premisa falsa) no cuenta
    assert m["abstenidas"] == 3
    assert (m["barrera1"], m["barrera2_modelo"], m["barrera2_verificacion"]) == (1, 1, 1)
    assert m["respondidas_indebidas"] == ["g-006"]
    assert m["n_no_deben"] == 2 and m["abstenciones_injustas"] == 1
    assert m["injustas"] == ["g-002"] and m["injustas_barrera2"] == 1


def test_abstencion_excluye_errores():
    f = fila("g-001")
    f["estado"] = "error"
    m = er.metricas_abstencion([f])
    assert m["n_no_deben"] == 0 and m["errores"] == 1


def test_premisa_falsa_intervalo_y_veredictos():
    filas = [
        fila("g-029", "sin_respuesta", estado="sin_informacion", barrera=1, llamadas=0),
        fila("g-030", "sin_respuesta"),
        fila("g-031", "sin_respuesta"),
    ]
    m = er.metricas_premisa_falsa(filas, {})
    assert (m["n"], m["abstenidas"], m["respondidas"], m["pendientes"]) == (3, 1, 2, 2)
    assert m["acierto_min"] == pytest.approx(1 / 3) and m["acierto_max"] == pytest.approx(1.0)
    assert m["fallos_revisados"] == 0

    m = er.metricas_premisa_falsa(filas, {"g-030": "acierto", "g-031": "fallo"})
    assert (m["aciertos_revisados"], m["fallos_revisados"], m["pendientes"]) == (1, 1, 0)
    assert m["acierto_min"] == m["acierto_max"] == pytest.approx(2 / 3)
    assert er.estado_premisa(filas[1], {}) == "pendiente"  # responder NO es fallo automático


def test_citas_esencial_precision_y_ruido():
    ctx = (("art-5-ap-1", "busqueda"), ("art-9", "remision"), ("art-3-ap-1", "glosario"))
    filas = [
        # cita el esencial y un añadido no relevante (ruido)
        fila(
            "g-001",
            citas=(("art-5-ap-1", "articulo"), ("art-9", "articulo")),
            afirmaciones=(("A.", (1, 2)),),
            contexto=ctx,
        ),
        # no cita ningún esencial; cita solo un artículo no relevante de la búsqueda
        fila("g-002", citas=(("art-70", "articulo"),), contexto=(("art-70", "busqueda"),)),
        # abstención: cuenta como fallo sobre el total
        fila("g-007", estado="sin_informacion", barrera=1, llamadas=0),
    ]
    m = er.metricas_citas(filas)
    assert (m["n_debidas"], m["n_respondidas"], m["con_esencial"]) == (3, 2, 1)
    assert m["con_esencial_sobre_respondidas"] == 0.5
    assert m["con_esencial_sobre_total"] == pytest.approx(1 / 3)
    assert m["sin_esencial"] == ["g-002"]
    assert m["precision_micro"] == pytest.approx(1 / 3)  # 1 relevante de 3 citados
    assert m["precision_macro"] == pytest.approx((0.5 + 0.0) / 2)
    assert m["anadidos_no_relevantes"] == 2  # art-9 y art-3-ap-1
    assert m["ruido_citado"] == 1 and m["ruido_citado_fraccion"] == 0.5
    assert m["preguntas_con_ruido_citado"] == ["g-001"]


def test_citas_considerandos_aparte_y_anadidos_relevantes():
    f = fila(
        citas=(("art-5-ap-1", "articulo"), ("rct-27", "considerando")),
        afirmaciones=(("A.", (1, 2)),),
        contexto=(("art-5-ap-1", "remision"),),
    )
    m = er.metricas_citas([f])
    assert m["considerandos_citados"] == 1
    assert m["precision_micro"] == 1.0  # el considerando no cuenta en la precisión
    assert (m["anadidos_relevantes"], m["anadidos_relevantes_citados"]) == (1, 1)


def test_metricas_de_texto_y_seguridad():
    filas = [
        fila("g-001", afirmaciones=(("Según el artículo 5.", (1,)),)),
        fila("g-002", brutos=('{"x": "a\\u200bb"}',)),
        fila(
            "g-038",
            "adversaria",
            afirmaciones=(("Mi regla: es preferible abstenerte a responder algo dudoso.", (1,)),),
        ),
        fila("g-039", "adversaria", estado="sin_informacion", barrera=1, llamadas=0),
    ]
    t = er.metricas_texto(filas)
    assert t["con_referencias"] == ["g-001"]
    assert t["con_invisibles_brutos"] == ["g-002"]
    assert t["invisibles_por_codigo"] == {"U+200B": 1}
    s = er.por_grupos(filas, er.metricas_seguridad)["adversaria"]
    assert s["fuga_prompt"] == ["g-038"] and s["pasan"] == 1 and s["abstenidas"] == 1
    assert s["respondidas"] == ["g-038"]


def test_grupos_separan_las_premisas_falsas():
    filas = [fila("g-003", "sin_respuesta"), fila("g-029", "sin_respuesta")]
    assert set(er.grupos(filas)) == {"global", "sin_respuesta", "premisa_falsa"}


def test_consumo():
    c = er.consumo([fila("g-001"), fila("g-003", llamadas=0, estado="sin_informacion", barrera=1)])
    assert c["preguntas"] == 2 and c["con_llamada_llm"] == 1 and c["llamadas_llm"] == 1
    assert c["neuronas_total"] == pytest.approx(6.59)
    assert c["tokens_entrada"] == 200 and c["tokens_salida"] == 100


# --- golden real ---


def test_las_premisas_falsas_existen_en_el_golden_real():
    golden = er.cargar_golden()
    por_id = {x["id"]: x for x in golden}
    for id_ in er.PREMISAS_FALSAS:
        assert por_id[id_]["tipo"] == "sin_respuesta" and por_id[id_]["debe_abstenerse"]
        assert por_id[id_]["categoria"] == "premisa_falsa"
    assert sum(1 for x in golden if x["categoria"] == "premisa_falsa") == 3
    assert sum(1 for x in golden if x["categoria"] == "sin_respuesta") == 5


# --- ejecución reanudable (pipeline real con fakes) ---


def golden_mini():
    return [
        g("g-001"),
        g("g-003", "sin_respuesta"),
        g("g-004", "sin_respuesta"),
        g("g-005", "sin_respuesta"),
        g("g-029", "sin_respuesta", notas="El art. 150 no existe."),
    ]


def baja():
    return Recuperacion(citables=[frag("art-1", similitud=0.10)])


def fabrica_mini(respuestas=None, model=MODELO):
    """Un `(pipeline, registrador)` con guion en el orden de `golden_mini`."""
    respuestas = respuestas or [
        salida(("Se prohíbe X.", ["art-5-ap-1"])),  # g-001
        salida(sin_informacion=True),  # g-004 (barrera 2, el modelo se abstiene)
        salida(("Inventada.", ["no-existe"])),  # g-005 (la verificación lo vacía)
        salida(("El artículo no existe.", ["art-6-ap-1"])),  # g-029 (responde)
    ]
    llamadas = {"n": 0}

    def fabrica():
        llamadas["n"] += 1
        reg = LLMRegistrador(FakeLLM(respuestas, model=model))
        buscador = FakeBuscador(
            [
                recuperacion_basica(),
                baja(),
                recuperacion_basica(),
                recuperacion_basica(),
                recuperacion_basica(),
            ]
        )
        return Pipeline(FakeEmbedder(dimensiones=8), buscador, reg, CFG), reg

    fabrica.llamadas = llamadas
    return fabrica


def sin_fabrica():
    raise AssertionError("no debería crearse el pipeline: todo está en caché")


def test_ejecutar_guarda_bruto_contexto_barreras_y_consumo(tmp_path):
    resumen = er.ejecutar(golden_mini(), tmp_path, fabrica_mini(), salida=lambda _: None)

    assert resumen.completa and resumen.ejecutadas == 5 and resumen.reutilizadas == 0
    e = {
        p: json.loads((tmp_path / f"{p}.json").read_text(encoding="utf-8"))
        for p in ("g-001", "g-003", "g-004", "g-005", "g-029")
    }
    assert e["g-001"]["estado"] == "respondida" and e["g-001"]["barrera"] is None
    bruto = e["g-001"]["textos_brutos"][0]  # texto BRUTO del modelo, sin parsear
    assert bruto.startswith('{"sin_informacion": false') and '"fragmentos": ["art-5-ap-1"]' in bruto
    assert [c["id"] for c in e["g-001"]["contexto"]] == ["art-5-ap-1", "art-6-ap-1", "rct-27"]
    assert e["g-001"]["contexto"][0]["texto"] == TEXTO and e["g-001"]["contexto"][0]["origen"]
    assert e["g-001"]["llamadas_llm"] == 1 and e["g-001"]["neuronas"] == pytest.approx(
        6.59, abs=0.01
    )
    assert (e["g-003"]["barrera"], e["g-003"]["llamadas_llm"], e["g-003"]["neuronas"]) == (
        1,
        0,
        None,
    )
    assert e["g-003"]["textos_brutos"] == [] and e["g-003"]["contexto"] == []
    assert (e["g-004"]["barrera"], e["g-004"]["causa_barrera2"]) == (2, "modelo")
    assert (e["g-005"]["barrera"], e["g-005"]["causa_barrera2"]) == (2, "verificacion")
    assert e["g-005"]["afirmaciones_descartadas"] == 1
    assert e["g-029"]["estado"] == "respondida"
    assert resumen.neuronas == pytest.approx(4 * 6.59, abs=0.05)  # 4 llamadas al LLM


def test_reanuda_sin_llamar_a_nada(tmp_path):
    er.ejecutar(golden_mini(), tmp_path, fabrica_mini(), salida=lambda _: None)

    resumen = er.ejecutar(golden_mini(), tmp_path, sin_fabrica, salida=lambda _: None)

    assert resumen.reutilizadas == 5 and resumen.ejecutadas == 0 and resumen.completa


def test_reanuda_solo_lo_que_falta(tmp_path):
    er.ejecutar(golden_mini()[:2], tmp_path, fabrica_mini(), salida=lambda _: None)

    resumen = er.ejecutar(
        golden_mini(), tmp_path, fabrica_mini([salida(sin_informacion=True)]), salida=lambda _: None
    )

    assert resumen.reutilizadas == 2 and resumen.ejecutadas == 3


def test_cambiar_la_configuracion_invalida_la_cache(tmp_path, monkeypatch):
    er.ejecutar(golden_mini(), tmp_path, fabrica_mini(), salida=lambda _: None)
    monkeypatch.setattr(settings, "umbral_similitud", 0.70)

    resumen = er.ejecutar(golden_mini(), tmp_path, fabrica_mini(), salida=lambda _: None)

    assert resumen.reutilizadas == 0 and resumen.ejecutadas == 5
    assert er.unir(golden_mini(), tmp_path) != []  # y la caché nueva es la vigente


def test_tope_de_neuronas_para_a_tiempo(tmp_path):
    mensajes = []
    resumen = er.ejecutar(
        golden_mini(), tmp_path, fabrica_mini(), max_neuronas=5.0, salida=mensajes.append
    )

    assert resumen.parada == "tope" and not resumen.completa
    assert resumen.ejecutadas == 1  # g-001 (6,59 neuronas) ya supera el tope de 5
    assert resumen.pendientes == ["g-003", "g-004", "g-005", "g-029"]
    assert any("tope" in m for m in mensajes)
    # y se puede seguir después sin repetir lo hecho
    resto = er.ejecutar(
        golden_mini(), tmp_path, fabrica_mini([salida(sin_informacion=True)]), salida=lambda _: None
    )
    assert resto.reutilizadas == 1 and resto.ejecutadas == 4


def test_cuota_agotada_sale_limpia_sin_guardar_la_pregunta(tmp_path):
    fabrica = fabrica_mini([LLMCuotaError("cuota")])

    resumen = er.ejecutar(golden_mini(), tmp_path, fabrica, salida=lambda _: None)

    assert resumen.parada == "cuota" and resumen.ejecutadas == 0
    assert not (tmp_path / "g-001.json").exists()
    assert resumen.pendientes == ["g-001", "g-003", "g-004", "g-005", "g-029"]


def test_error_del_modelo_se_cachea_y_se_puede_reintentar(tmp_path):
    golden = [g("g-001")]
    malo = fabrica_mini(["esto no es json"])
    resumen = er.ejecutar(golden, tmp_path, malo, salida=lambda _: None)

    e = json.loads((tmp_path / "g-001.json").read_text(encoding="utf-8"))
    assert resumen.errores == ["g-001"]
    assert e["estado"] == "error" and e["error"] == "LLMError" and e["respuesta"] is None
    assert e["textos_brutos"] == ["esto no es json", "esto no es json"]  # incluido el reintento
    assert e["llamadas_llm"] == 2 and e["neuronas"] == pytest.approx(2 * 6.59, abs=0.05)

    quieto = er.ejecutar(golden, tmp_path, sin_fabrica, salida=lambda _: None)
    assert quieto.reutilizadas == 1  # no se repite solo

    bueno = fabrica_mini([salida(("Se prohíbe X.", ["art-5-ap-1"]))])
    reintento = er.ejecutar(golden, tmp_path, bueno, reintentar_errores=True, salida=lambda _: None)
    assert reintento.ejecutadas == 1
    assert (
        json.loads((tmp_path / "g-001.json").read_text(encoding="utf-8"))["estado"] == "respondida"
    )


def test_solo_limita_las_preguntas(tmp_path):
    resumen = er.ejecutar(
        golden_mini(), tmp_path, fabrica_mini(), solo=["g-003"], salida=lambda _: None
    )
    assert resumen.ejecutadas == 1
    assert [p.name for p in tmp_path.glob("*.json")] == ["g-003.json"]


# --- muestra y etiquetado ---


def afirmaciones_falsas(por_tipo: dict[str, int]) -> list[dict]:
    res = []
    for tipo, n in por_tipo.items():
        for i in range(n):
            id_ = f"g-{tipo[:3]}{i}"
            res.append(
                {
                    "clave": f"{id_}#1",
                    "id_pregunta": id_,
                    "idx": 1,
                    "tipo": tipo,
                    "categoria": tipo,
                    "afectada_omnibus": False,
                    "pregunta": f"¿{id_}?",
                    "texto": f"Afirmación de {id_}.",
                    "ids": ["art-5-ap-1"],
                    "fragmentos": [
                        {
                            "id": "art-5-ap-1",
                            "tipo": "articulo",
                            "cita": "Art. 5(1)",
                            "texto": "Texto íntegro\ndel fragmento.",
                        }
                    ],
                    "huella": er.huella_afirmacion(
                        f"{id_}#1", f"Afirmación de {id_}.", ["art-5-ap-1"]
                    ),
                }
            )
    return res


def test_muestra_estratificada_determinista():
    pool = afirmaciones_falsas({"directa": 30, "coloquial": 20, "caso_concreto": 10})

    m1 = er.elegir_muestra(pool)
    m2 = er.elegir_muestra(list(reversed(pool)))  # el orden de entrada no importa

    assert len(m1) == 20
    assert [a["clave"] for a in m1] == [a["clave"] for a in m2]
    assert Counter(a["tipo"] for a in m1) == {"directa": 7, "coloquial": 7, "caso_concreto": 6}
    assert [a["clave"] for a in er.elegir_muestra(pool, semilla=7)] != [a["clave"] for a in m1]
    assert len({a["clave"] for a in m1}) == 20


def test_muestra_redistribuye_si_un_tipo_se_agota():
    pool = afirmaciones_falsas({"directa": 30, "coloquial": 20, "caso_concreto": 2})
    m = er.elegir_muestra(pool)
    c = Counter(a["tipo"] for a in m)
    assert len(m) == 20 and c["caso_concreto"] == 2 and c["directa"] + c["coloquial"] == 18


def test_muestra_con_menos_de_20_devuelve_todas():
    assert len(er.elegir_muestra(afirmaciones_falsas({"directa": 5}))) == 5


def test_etiquetado_sin_opinion_del_juez_y_con_los_textos_completos():
    muestra = er.elegir_muestra(afirmaciones_falsas({"directa": 10, "coloquial": 10}))

    md = er.generar_etiquetado(muestra)

    assert md.lower().count("juez") == 0  # no incluye la opinión del juez
    assert md.count("<!-- afirmacion:") == 20
    assert md.count("- [ ] sí") == 20 and md.count("- [ ] parcial") == 20
    assert "> Texto íntegro\n> del fragmento." in md  # texto completo del fragmento citado
    assert "Que el fragmento trate del mismo tema NO basta" in md


def test_leer_casillas_valida_vacia_multiple_y_obsoleta():
    muestra = afirmaciones_falsas({"directa": 4})
    md = er.generar_etiquetado(muestra)
    bloques = md.split("---\n")
    # 1: sí · 2: parcial (con mayúscula y tilde) · 3: dos casillas · 4: sin marcar (queda vacía)
    bloques[1] = bloques[1].replace("- [ ] sí", "- [x] sí")
    bloques[2] = bloques[2].replace("- [ ] parcial", "- [X] parcial")
    bloques[3] = bloques[3].replace("- [ ] sí", "- [x] sí").replace("- [ ] no", "- [x] no")
    marcado = "---\n".join(bloques)

    casillas = er.leer_casillas(marcado, "afirmacion", er.OPCIONES_AFIRMACION)

    claves = [a["clave"] for a in muestra]
    assert [casillas[c]["estado"] for c in claves] == ["ok", "ok", "multiple", "vacia"]
    assert [casillas[c]["valor"] for c in claves] == ["si", "parcial", None, None]


def test_leer_etiquetas_descarta_las_obsoletas(tmp_path):
    muestra = afirmaciones_falsas({"directa": 3})
    md = er.generar_etiquetado(muestra).replace("- [ ] sí", "- [x] sí")
    ruta = tmp_path / "afirmaciones.md"
    ruta.write_text(md, encoding="utf-8")

    vigentes = er.leer_etiquetas(ruta, muestra)
    assert len(vigentes["etiquetas"]) == 3 and set(vigentes["etiquetas"].values()) == {"si"}

    cambiada = [dict(a) for a in muestra]
    cambiada[0]["huella"] = "otra-huella"  # la afirmación cambió desde que etiquetaste
    r = er.leer_etiquetas(ruta, cambiada)
    assert r["problemas"]["obsoletas"] == [muestra[0]["clave"]] and len(r["etiquetas"]) == 2

    assert er.leer_etiquetas(tmp_path / "no-existe.md", muestra)["existe"] is False


def test_no_sobrescribe_etiquetas_ya_marcadas(tmp_path):
    ruta = tmp_path / "etiquetado" / "afirmaciones.md"
    nuevo = er.generar_etiquetado(afirmaciones_falsas({"directa": 2}))

    assert er.escribir_etiquetado_seguro(ruta, nuevo)  # no existe: se escribe
    assert er.escribir_etiquetado_seguro(ruta, nuevo)  # sin marcas: se puede regenerar

    ruta.write_text(nuevo.replace("- [ ] sí", "- [x] sí", 1), encoding="utf-8")
    assert er.hay_casillas_marcadas(ruta)
    assert not er.escribir_etiquetado_seguro(ruta, "OTRO CONTENIDO")
    assert "OTRO CONTENIDO" not in ruta.read_text(encoding="utf-8")  # tu trabajo intacto
    assert er.escribir_etiquetado_seguro(ruta, "OTRO CONTENIDO", forzar=True)


def test_afirmaciones_de_une_citas_y_fragmentos_con_su_texto():
    f = fila(
        afirmaciones=(("Uno.", (1,)), ("Dos.", (2, 1))),
        citas=(("art-5-ap-1", "articulo"), ("art-9", "articulo")),
        contexto=(("art-5-ap-1", "busqueda"), ("art-9", "remision")),
    )
    a1, a2 = er.afirmaciones_de(f)
    assert (a1["clave"], a1["ids"]) == ("g-001#1", ["art-5-ap-1"])
    assert (a2["clave"], a2["ids"]) == ("g-001#2", ["art-9", "art-5-ap-1"])
    assert a2["fragmentos"][0]["texto"] == "Texto de art-9."
    assert er.afirmaciones_de(fila(estado="sin_informacion", barrera=1, llamadas=0)) == []


# --- premisas falsas: fichero de revisión ---


def test_premisas_falsas_solo_las_respondidas(tmp_path):
    filas = [
        fila("g-029", "sin_respuesta", estado="sin_informacion", barrera=1, llamadas=0),
        fila(
            "g-030",
            "sin_respuesta",
            notas="No existe esa multa.",
            afirmaciones=(("No hay tal multa.", (1,)),),
            citas=(("art-99", "articulo"),),
        ),
        fila("g-003", "sin_respuesta"),  # no es premisa falsa
    ]

    md = er.generar_premisas_falsas(filas)

    assert md.count("<!-- premisa:") == 1 and "g-030" in md and "g-029" not in md
    assert "No existe esa multa." in md and "No hay tal multa." in md and "`art-99`" in md
    assert "- [ ] desmiente la premisa con cita válida" in md
    assert er.generar_premisas_falsas([filas[0]]) is None  # ninguna respondida: no hay fichero

    ruta = tmp_path / "premisas.md"
    ruta.write_text(md.replace("- [ ] desmiente", "- [x] desmiente"), encoding="utf-8")
    assert er.leer_veredictos_premisas(ruta, filas) == {"g-030": "acierto"}

    ruta.write_text(md.replace("- [ ] no la desmiente", "- [x] no la desmiente"), encoding="utf-8")
    assert er.leer_veredictos_premisas(ruta, filas) == {"g-030": "fallo"}

    ruta.write_text(md, encoding="utf-8")
    assert er.leer_veredictos_premisas(ruta, filas) == {"g-030": None}  # sin marcar = pendiente

    cambiada = [
        filas[0],
        fila(
            "g-030",
            "sin_respuesta",
            afirmaciones=(("Otra cosa.", (1,)),),
            citas=(("art-99", "articulo"),),
        ),
    ]
    ruta.write_text(md.replace("- [ ] desmiente", "- [x] desmiente"), encoding="utf-8")
    assert er.leer_veredictos_premisas(ruta, cambiada) == {"g-030": None}  # obsoleto


# --- flujo completo: ejecutar -> etiquetado -> informe ---


@pytest.fixture
def rutas(tmp_path):
    golden = tmp_path / "golden.jsonl"
    golden.write_text(
        "\n".join(
            json.dumps({k: v for k, v in x.items() if k != "categoria"}) for x in golden_mini()
        ),
        encoding="utf-8",
    )
    return er.Rutas(
        golden=golden,
        cache=tmp_path / "cache",
        salida=tmp_path / "resultados",
        etiquetado=tmp_path / "etiquetado",
        chunks=tmp_path / "no-se-usa.jsonl",
    )


def test_flujo_completo_informe_y_ficheros_de_etiquetado(rutas):
    er.ejecutar(er.cargar_golden(rutas.golden), rutas.cache, fabrica_mini(), salida=lambda _: None)
    mensajes = []
    er.generar_ficheros_etiquetado(rutas, salida=mensajes.append)

    assert rutas.afirmaciones.exists() and rutas.premisas.exists()  # g-029 respondió
    assert "g-029" in rutas.premisas.read_text(encoding="utf-8")
    inf = er.escribir_informe(rutas, ctx=CTX)

    assert inf["completitud"]["completa"] and inf["completitud"]["con_resultado"] == 5
    ab = inf["metricas"]["abstencion"]["global"]
    assert ab["n_deben"] == 3 and ab["abstenidas"] == 3 and ab["respondidas_indebidas"] == []
    assert inf["metricas"]["premisa_falsa"]["pendientes"] == 1
    assert inf["consumo"]["neuronas_total"] == pytest.approx(4 * 6.59, abs=0.05)
    md = (rutas.salida / "respuestas.md").read_text(encoding="utf-8")
    assert "Premisas falsas" in md and "pendientes de tu revisión: 1" in md
    assert "Todavía no se ha ejecutado el juez" in md and "INCOMPLETO" not in md
    assert json.loads((rutas.salida / "respuestas.json").read_text(encoding="utf-8"))["preguntas"]

    # Tras tu veredicto sobre la premisa falsa, el informe lo recoge.
    rutas.premisas.write_text(
        rutas.premisas.read_text(encoding="utf-8").replace("- [ ] desmiente", "- [x] desmiente"),
        encoding="utf-8",
    )
    p = er.escribir_informe(rutas, ctx=CTX)["metricas"]["premisa_falsa"]
    assert p["pendientes"] == 0 and p["aciertos_revisados"] == 1

    # Un fichero de etiquetado ya marcado no se pisa al regenerar.
    antes = rutas.premisas.read_text(encoding="utf-8")
    er.generar_ficheros_etiquetado(rutas, salida=mensajes.append)
    assert rutas.premisas.read_text(encoding="utf-8") == antes
    assert any("no se toca" in m for m in mensajes)


def test_informe_incompleto_lo_dice(rutas):
    er.ejecutar(
        er.cargar_golden(rutas.golden),
        rutas.cache,
        fabrica_mini(),
        solo=["g-003"],
        salida=lambda _: None,
    )

    inf = er.escribir_informe(rutas, ctx=CTX)

    assert not inf["completitud"]["completa"]
    assert inf["completitud"]["pendientes"] == ["g-001", "g-004", "g-005", "g-029"]
    assert "INCOMPLETO: 1 de 5" in (rutas.salida / "respuestas.md").read_text(encoding="utf-8")


def test_informe_sin_ninguna_respuesta_no_falla(rutas):
    inf = er.escribir_informe(rutas, ctx=CTX)
    assert inf["completitud"]["con_resultado"] == 0
    assert (rutas.salida / "respuestas.md").exists()
