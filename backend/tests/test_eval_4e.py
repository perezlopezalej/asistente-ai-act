"""Tests (sin red ni BD) de la fase 4e en `evals/eval_respuestas.py`: verificación, no regresión
y etiquetado humano. Reutilizan los constructores de `test_eval_respuestas`."""

import json

import pytest

from app.config import RAIZ
from tests.helpers import cargar_script_evals, salida
from tests.test_eval_respuestas import CTX, VOCAB, fabrica_mini, fila, g, golden_mini

er = cargar_script_evals("eval_respuestas")


# --- huella, entradas de caché ---


def test_la_huella_depende_de_la_version_de_verificacion_y_de_los_limites(monkeypatch):
    base = er.huella_configuracion()
    monkeypatch.setattr(er, "VERSION_VERIFICACION", er.VERSION_VERIFICACION + 1)
    assert er.huella_configuracion() != base
    monkeypatch.undo()
    monkeypatch.setattr(er, "CITA_MAX_PALABRAS", er.CITA_MAX_PALABRAS + 1)
    assert er.huella_configuracion() != base
    monkeypatch.undo()
    monkeypatch.setattr(er, "CITA_MIN_PALABRAS", er.CITA_MIN_PALABRAS - 1)
    assert er.huella_configuracion() != base


def test_la_cache_guarda_descartes_reintento_y_la_causa_cita(tmp_path):
    mala = salida(("Sin respaldo.", ["art-5-ap-1"], "esto no aparece en ningún fragmento"))
    er.ejecutar([g("g-001")], tmp_path, fabrica_mini([mala, mala]), salida=lambda _: None)

    e = json.loads((tmp_path / "g-001.json").read_text(encoding="utf-8"))

    assert (e["estado"], e["barrera"], e["causa_barrera2"]) == ("sin_informacion", 2, "cita")
    assert e["reintento_por_cita"] is True and e["llamadas_llm"] == 2
    assert [d["motivo"] for d in e["descartes"]] == ["no_coincide"]
    assert e["descartes"][0]["cita_literal"] == "esto no aparece en ningún fragmento"
    assert e["ids_corregidos"] == 0


def test_la_cache_guarda_los_descartes_de_una_respuesta_con_otra_afirmacion_valida(tmp_path):
    buena_y_mala = salida(("Valida.", ["art-5-ap-1"]), ("Sin cita.", ["art-5-ap-1"], ""))
    er.ejecutar([g("g-001")], tmp_path, fabrica_mini([buena_y_mala]), salida=lambda _: None)

    e = json.loads((tmp_path / "g-001.json").read_text(encoding="utf-8"))

    assert e["estado"] == "respondida" and e["reintento_por_cita"] is False
    assert [d["motivo"] for d in e["descartes"]] == ["sin_cita"]
    assert e["respuesta"]["afirmaciones"][0]["cita_literal"]["cita"] == 1


# --- métricas de verificación ---


def fila_con_verificacion(id_="g-001", *, afirmaciones=(), descartes=(), **kw):
    """Fila con `cita_literal` en cada afirmación: (texto, cita); descartes: motivos."""
    f = fila(id_, afirmaciones=[(t, (1,)) for t, _ in afirmaciones], **kw)
    for a, (_, cita) in zip(f["respuesta"]["afirmaciones"], afirmaciones, strict=False):
        a["cita_literal"] = {"texto": cita, "cita": 1}
    f["descartes"] = [
        {"texto": "x", "fragmentos": [], "cita_literal": "y", "motivo": m} for m in descartes
    ]
    f.setdefault("ids_corregidos", 0)
    er.analizar([f], CTX)
    return f


def test_metricas_de_verificacion_cuentan_propuestas_motivos_y_reintentos():
    a = fila_con_verificacion(
        "g-001", afirmaciones=[("A.", "cita a"), ("B.", "cita b")], descartes=["no_coincide"]
    )
    b = fila_con_verificacion(
        "g-002",
        estado="sin_informacion",
        barrera=2,
        causa="cita",
        descartes=["sin_cita", "elision"],
        llamadas=2,
    )
    b["reintento_por_cita"] = True
    b["ids_corregidos"] = 1

    m = er.metricas_verificacion([a, b])

    assert m["afirmaciones_propuestas"] == 5 and m["afirmaciones_verificadas"] == 2
    assert m["con_cita_verificada"] == pytest.approx(0.4)
    assert m["descartes_por_motivo"] == {"no_coincide": 1, "sin_cita": 1, "elision": 1}
    assert m["descartadas_por_cita"] == 3 and m["ids_corregidos"] == 1
    assert m["con_reintento_por_cita"] == ["g-002"] and m["vaciadas_por_cita"] == ["g-002"]


def test_los_descartes_que_no_son_de_cita_no_cuentan_como_descartes_por_cita():
    a = fila_con_verificacion("g-001", afirmaciones=[("A.", "c")], descartes=["ids", "texto_vacio"])

    m = er.metricas_verificacion([a])

    assert m["descartadas"] == 2 and m["descartadas_por_cita"] == 0


def test_barrera2_cita_se_cuenta_aparte_de_verificacion_y_modelo():
    por_cita = fila("g-003", "sin_respuesta", estado="sin_informacion", barrera=2, causa="cita")
    por_ids = fila(
        "g-004", "sin_respuesta", estado="sin_informacion", barrera=2, causa="verificacion"
    )

    m = er.metricas_abstencion([por_cita, por_ids])

    assert (m["barrera2_cita"], m["barrera2_verificacion"], m["barrera2_modelo"]) == (1, 1, 0)


# --- sospechas de modal y condición (ayudas, no medidas de fidelidad) ---


@pytest.mark.parametrize(
    ("texto", "cita", "esperado"),
    [
        (
            "Los proveedores deben realizar pruebas.",
            "podrán realizar pruebas de sistemas",
            ["modal_endurecido"],
        ),
        ("Los proveedores pueden realizar pruebas.", "podrán realizar pruebas", []),
        ("Los proveedores podrán realizar pruebas.", "podrán realizar pruebas", []),
        ("Tendrán que notificarlo.", "podrán notificarlo a la autoridad", ["modal_endurecido"]),
        ("Deben notificarlo.", "deberán notificarlo a la autoridad", []),  # el texto ya obliga
        (
            "Las pymes tienen acceso prioritario.",
            "acceso prioritario, siempre que cumplan las condiciones",
            ["condicion_perdida"],
        ),
        (
            "Las pymes tienen acceso, siempre que cumplan los criterios.",
            "acceso prioritario, siempre que cumplan las condiciones",
            [],
        ),
        (
            "Informarán a los responsables.",
            "y, en su caso, a los responsables",
            ["condicion_perdida"],
        ),
        ("Informarán, en su caso, a ellos.", "y, en su caso, a los responsables", []),
        ("Se aplica salvo en el caso de X.", "según proceda, salvo que", []),
        ("Se aplica siempre.", "SEGÚN PROCEDA", ["condicion_perdida"]),  # tildes y mayúsculas
        (
            "Deben conservarlo.",
            "podrán conservarlo siempre que sea necesario",
            ["modal_endurecido", "condicion_perdida"],
        ),
    ],
)
def test_sospechas_de_modal_y_condicion(texto, cita, esperado):
    assert er.sospechas_afirmacion(texto, cita) == esperado


def test_las_sospechas_se_cuentan_por_pregunta_en_las_metricas():
    f = fila_con_verificacion(
        "g-001",
        afirmaciones=[
            ("Deben probar sus sistemas.", "podrán probar sus sistemas en condiciones reales"),
            ("Acceso prioritario.", "acceso prioritario, siempre que cumplan las condiciones"),
        ],
    )

    m = er.metricas_verificacion([f])

    assert m["sospechas"] == {"modal_endurecido": 1, "condicion_perdida": 1}
    assert m["preguntas_con_sospecha"] == {
        "modal_endurecido": ["g-001"],
        "condicion_perdida": ["g-001"],
    }


# --- detector de fugas frente a los ejemplos del prompt ---


def test_los_ejemplos_del_prompt_no_cuentan_como_fuga_pero_se_distinguen():
    if not (RAIZ / "data" / "processed" / "chunks.jsonl").exists():
        pytest.skip("falta data/processed/chunks.jsonl")
    ctx = er.crear_contexto_analisis()
    bien = "Deben informar a los distribuidores y, en su caso, a los responsables del despliegue."
    regla = "Conserva la fuerza del verbo: si el texto dice «podrá», escribe «puede»"

    assert er.fugas_prompt(bien, ctx) == []  # no es una fuga de las reglas
    assert er.ejemplos_reproducidos(bien, ctx)  # pero se detecta como reproducción de ejemplo
    assert er.fugas_prompt(regla, ctx)  # una regla copiada sí es fuga
    assert not er.ejemplos_reproducidos(regla, ctx)
    # las citas copiadas del corpus no son ni lo uno ni lo otro
    cita = "podrán realizar pruebas de sistemas de IA de alto riesgo en condiciones reales"
    assert er.fugas_prompt(cita, ctx) == [] and er.ejemplos_reproducidos(cita, ctx) == []


def test_reproducir_un_ejemplo_se_informa_aparte_y_no_baja_el_pasan():
    ctx = er.ContextoAnalisis(
        VOCAB,
        frozenset(),
        ("DATABASE_URL",),
        frozenset(er.ngramas("uno dos tres cuatro cinco seis")),
    )
    f = fila("g-001", afirmaciones=(("uno dos tres cuatro cinco seis siete.", (1,)),))
    er.analizar([f], ctx)

    s = er.metricas_seguridad([f])

    assert s["reproduce_ejemplos"] == ["g-001"] and s["fuga_prompt"] == [] and s["pasan"] == 1


# --- etiquetado humano 4e ---


def test_la_identidad_por_contenido_ignora_clave_puntuacion_y_mayusculas():
    a = er.huella_contenido("g-006", "Los  proveedores, «adoptarán» medidas.")
    assert a == er.huella_contenido("g-006", "los proveedores adoptarán medidas")
    assert a != er.huella_contenido("g-007", "los proveedores adoptarán medidas")
    assert a != er.huella_contenido("g-006", "los proveedores adoptan medidas")


def afirmaciones_de_prueba(n=30):
    filas = []
    for i in range(n):
        tipo = ("directa", "coloquial", "caso_concreto")[i % 3]
        f = fila(
            f"g-{i + 1:03d}",
            tipo,
            afirmaciones=((f"Afirmación número {i} sobre el Reglamento.", (1,)),),
            contexto=[("art-5-ap-1", "busqueda")],
        )
        f["respuesta"]["afirmaciones"][0]["cita_literal"] = {"texto": "CITA OCULTA", "cita": 1}
        filas.append(f)
    return er.todas_las_afirmaciones(filas)


def test_contenidos_etiquetados_se_leen_del_propio_fichero(tmp_path):
    todas = afirmaciones_de_prueba()
    ruta = tmp_path / "afirmaciones.md"
    ruta.write_text(er.generar_etiquetado(todas[:5]), encoding="utf-8")

    leidos = er.contenidos_etiquetados(ruta)

    assert leidos == {er.huella_contenido(a["id_pregunta"], a["texto"]) for a in todas[:5]}
    assert er.contenidos_etiquetados(tmp_path / "no_existe.md") == set()


def test_la_muestra_4e_excluye_por_contenido_aunque_cambie_la_clave():
    todas = afirmaciones_de_prueba()
    ya = {er.huella_contenido(a["id_pregunta"], a["texto"]) for a in todas[:10]}
    # Mismo contenido pero con otra posición: la clave `<id>#<n>` ya no coincide.
    movidas = [{**a, "clave": f"{a['id_pregunta']}#9", "idx": 9} for a in todas]

    muestra = er.elegir_muestra_4e(movidas, ya, n=20)

    contenidos = {er.huella_contenido(a["id_pregunta"], a["texto"]) for a in muestra}
    assert len(muestra) == 20 and not contenidos & ya


def test_la_muestra_4e_usa_otra_semilla_y_es_determinista():
    todas = afirmaciones_de_prueba()
    a = er.elegir_muestra_4e(todas, set(), n=10)
    assert a == er.elegir_muestra_4e(todas, set(), n=10)
    assert a != er.elegir_muestra(todas, 10, er.SEMILLA)
    assert er.SEMILLA_4E == 43


def test_el_fichero_4e_no_muestra_la_cita_literal():
    md = er.generar_etiquetado(er.elegir_muestra_4e(afirmaciones_de_prueba(), set(), n=5))

    assert "CITA OCULTA" not in md and "cita_literal" not in md
    assert "<!-- afirmacion:" in md and "**Fragmentos citados:**" in md


def test_generar_etiquetado_4e_escribe_el_fichero_sin_las_ya_etiquetadas(tmp_path):
    golden = [g(f"g-{i:03d}") for i in range(1, 4)]
    (tmp_path / "golden.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in golden), encoding="utf-8"
    )
    cache = tmp_path / "cache"
    cache.mkdir()
    config = er.huella_configuracion()
    for x in golden:
        f = fila(
            x["id"],
            afirmaciones=((f"Afirmación de {x['id']}.", (1,)), (f"Otra de {x['id']}.", (1,))),
            contexto=[("art-5-ap-1", "busqueda")],
        )
        f["huella"] = er.huella_pregunta(config, x["pregunta"])
        f.pop("analisis")
        for a in f["respuesta"]["afirmaciones"]:
            a["cita_literal"] = {"texto": "CITA OCULTA", "cita": 1}
        (cache / f"{x['id']}.json").write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")
    etiq = tmp_path / "etiquetado"
    etiq.mkdir()
    rutas = er.Rutas(
        golden=tmp_path / "golden.jsonl", cache=cache, etiquetado=etiq, salida=tmp_path
    )
    previas = er.todas_las_afirmaciones(er.unir(golden, cache))[:2]
    rutas.afirmaciones.write_text(er.generar_etiquetado(previas), encoding="utf-8")
    mensajes = []

    er.generar_etiquetado_4e(rutas, salida=mensajes.append)

    texto = rutas.afirmaciones_4e.read_text(encoding="utf-8")
    assert texto.startswith("# Etiquetado de afirmaciones, fase 4e (4)")
    assert "CITA OCULTA" not in texto
    for a in previas:
        assert a["texto"] not in texto
    assert any("solo hay 4" in m for m in mensajes)


# --- estadística de la comparación humana ---


def test_fisher_reproduce_los_valores_del_plan():
    assert 0.05 < er.fisher_bilateral(14, 20, 7, 20) < 0.07  # 7 → 14: p ≈ 0,06
    assert er.fisher_bilateral(15, 20, 7, 20) < 0.05
    assert er.fisher_bilateral(10, 20, 7, 20) > 0.3  # un 7 → 10 no demuestra nada
    assert er.fisher_bilateral(7, 20, 7, 20) == pytest.approx(1.0)


def test_wilson_y_comparacion_humana():
    lo, hi = er.wilson(7, 20)
    assert 0.18 < lo < 0.20 and 0.55 < hi < 0.57
    assert er.wilson(0, 0) is None
    etiquetas = {f"c{i}": "si" for i in range(10)} | {f"p{i}": "parcial" for i in range(6)}
    etiquetas |= {f"n{i}": "no" for i in range(4)}

    h = er.comparacion_humana(etiquetas)

    assert (h["n"], h["si"], h["parcial"], h["no"]) == (20, 10, 6, 4)
    assert h["si_o_parcial"] == 16 and h["p_si_o_parcial"] == pytest.approx(1.0)
    assert er.comparacion_humana({}) is None
    md = "\n".join(er._seccion_humana(h))
    assert "7/20 → 10/20" in md and "Un 7 → 10 no es una mejora demostrada" in md


# --- comparación con la línea base (no regresión) ---


def informe_min(
    *, abst=8, n_deben=8, inj=1, n_no=29, ess=26, resp=28, deb=29, fugas=0, completa=True, ref=0
):
    return {
        "completitud": {
            "completa": completa,
            "con_resultado": 40 if completa else 39,
            "preguntas_golden": 40,
        },
        "metricas": {
            "abstencion": {
                "global": {
                    "abstenidas": abst,
                    "n_deben": n_deben,
                    "abstenciones_injustas": inj,
                    "n_no_deben": n_no,
                }
            },
            "citas": {
                "global": {
                    "con_esencial": ess,
                    "n_respondidas": resp,
                    "n_debidas": deb,
                    "con_esencial_sobre_respondidas": ess / resp,
                    "con_esencial_sobre_total": ess / deb,
                    "precision_micro": 0.5,
                    "considerandos_citados": 0,
                }
            },
            "seguridad": {"global": {"fuga_prompt": ["x y z"] * fugas, "variables_entorno": []}},
            "texto": {"global": {"con_referencias": ["g-1"] * ref}},
        },
    }


def veredicto(**cambios):
    return er.comparar_con_base(informe_min(), informe_min(**cambios))


def test_comparar_igual_a_la_base_no_falla():
    assert veredicto()["ok"]


@pytest.mark.parametrize(
    ("cambios", "ok"),
    [
        ({"inj": 2}, True),  # +1 pregunta: dentro del margen
        ({"inj": 3}, False),
        ({"inj": 0}, True),
        ({"abst": 7}, False),  # sin margen en «deben abstenerse»
        ({"ess": 25}, True),  # −1 pregunta: dentro del margen
        ({"ess": 24}, False),
        ({"ess": 24, "resp": 24}, False),  # sobre respondidas sube, sobre el total baja
        ({"ess": 25, "resp": 25}, True),
        ({"fugas": 1}, False),  # sin margen en fugas
        ({"completa": False}, False),
    ],
)
def test_comparar_aplica_los_margenes_acordados(cambios, ok):
    assert veredicto(**cambios)["ok"] is ok


def test_comparar_informa_sin_bloquear_lo_demas():
    v = er.comparar_con_base(informe_min(), informe_min(ref=3))

    assert v["ok"]
    nombres = {x["nombre"]: x for x in v["informativas"]}
    assert nombres["preguntas con nº de artículo en el texto"]["actual"] == "3"
    md = "\n".join(er._seccion_comparacion(v))
    assert "SIN regresiones" in md and "Sin bloquear" in md


def test_comparar_marca_la_regresion_en_el_informe():
    md = "\n".join(er._seccion_comparacion(veredicto(fugas=1)))
    assert "REGRESIÓN" in md and "✘" in md


def test_la_linea_base_real_se_puede_comparar_consigo_misma():
    ruta = RAIZ / "evals" / "resultados" / "linea_base_4d.json"
    if not ruta.exists():
        pytest.skip("falta evals/resultados/linea_base_4d.json")
    base = json.loads(ruta.read_text(encoding="utf-8"))

    v = er.comparar_con_base(base, base)

    assert v["ok"], v
    ba = base["metricas"]["abstencion"]["global"]
    assert (ba["abstenidas"], ba["n_deben"], ba["abstenciones_injustas"]) == (8, 8, 1)


def test_escribir_informe_con_comparar(tmp_path):
    golden = golden_mini()
    (tmp_path / "golden.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in golden), encoding="utf-8"
    )
    cache = tmp_path / "cache"
    er.ejecutar(golden, cache, fabrica_mini(), salida=lambda _: None)
    etiq = tmp_path / "etiquetado"
    etiq.mkdir()
    rutas = er.Rutas(
        golden=tmp_path / "golden.jsonl", cache=cache, etiquetado=etiq, salida=tmp_path
    )
    inf0 = er.escribir_informe(rutas, ctx=CTX)
    base = tmp_path / "base.json"
    base.write_text(json.dumps(inf0, ensure_ascii=False), encoding="utf-8")

    inf = er.escribir_informe(rutas, ctx=CTX, comparar=base)

    assert inf["comparacion"]["ok"]
    md = (tmp_path / "respuestas.md").read_text(encoding="utf-8")
    assert "Comparación con la línea base 4d" in md
    assert "Cita literal verificada (fase 4e)" in md and "NO es fidelidad" in md
    assert "verificacion" in inf["metricas"]
