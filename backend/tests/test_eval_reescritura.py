"""Variantes con reescritura (E, E-reserva) de `evals/eval_busqueda.py`. Sin red ni BD."""

import json

from app.llm import FakeLLM
from app.rag.fake import FakeBuscador
from app.rag.recuperacion import Recuperacion
from app.rag.reescritura import Reescritor
from tests.helpers import frag
from tests.test_enriquecimiento import CORPUS, GLOSARIO
from tests.test_eval_busqueda import _fila, _fila_completa, _resultado, eb

REF1 = "sistema de IA destinado a interactuar directamente con personas físicas"
REF2 = "obligaciones de transparencia de los proveedores de sistemas de IA"
QWEN = "@cf/qwen/qwen3-30b-a3b-fp8"


def test_parsear_variante_con_reescritura():
    e = eb.parsear_variante("A+B+C+E")
    assert e.reescritura and e.reserva == 0 and e.small_to_big and e.glosario
    r = eb.parsear_variante("A+B+C+E-reserva")
    assert r.reescritura and r.reserva == eb.RESERVA_E == 3
    assert r.nombre == "A+B+C+E-reserva"
    assert not eb.parsear_variante("A+B+C").reescritura
    assert eb.parsear_variante("e-RESERVA").reserva == 3
    assert not any("E" in v.split("+") for v in eb.VARIANTES_TODAS)  # cuestan neuronas


def test_nombre_base_quita_la_reescritura():
    assert eb.nombre_base("A+B+C+E") == "A+B+C"
    assert eb.nombre_base("A+B+C+E-reserva") == "A+B+C"
    assert eb.nombre_base("A+B+C+k8") == "A+B+C+k8"
    assert eb.nombre_base("E") == "base"


def test_cache_de_reformulaciones_no_repite_llamadas(tmp_path):
    ruta = tmp_path / "c" / "ref.json"
    llm = FakeLLM([{"reformulaciones": [REF1]}], model=QWEN)
    r = Reescritor(llm)
    a = eb.reformulaciones_con_cache(["p1", "p2"], r, ruta)
    b = eb.reformulaciones_con_cache(["p1", "p2"], r, ruta)
    assert len(llm.llamadas) == 2  # la segunda pasada sale de la caché
    assert a[0].textos == b[0].textos == [REF1]
    assert b[0].neuronas == a[0].neuronas and b[0].latencia_ms == a[0].latencia_ms


def test_cache_de_reformulaciones_separa_prompt_y_modelo(tmp_path):
    ruta = tmp_path / "ref.json"
    llm = FakeLLM([{"reformulaciones": [REF1]}], model=QWEN)
    eb.reformulaciones_con_cache(["p1"], Reescritor(llm), ruta)
    eb.reformulaciones_con_cache(["p1"], Reescritor(llm, no_think=False), ruta)  # otra huella
    assert len(llm.llamadas) == 2
    otro = Reescritor(FakeLLM([{"reformulaciones": []}], model="otro-modelo"))
    eb.reformulaciones_con_cache(["p1"], otro, ruta)  # otro modelo
    assert len(json.loads(ruta.read_text(encoding="utf-8"))) == 3


def test_cache_de_reformulaciones_no_congela_los_fallos(tmp_path):
    ruta = tmp_path / "ref.json"
    llm = FakeLLM(["no es json", {"reformulaciones": [REF2]}], model=QWEN)
    r = Reescritor(llm)
    assert eb.reformulaciones_con_cache(["q"], r, ruta)[0].error
    assert not ruta.exists()  # el fallo no se guardó
    assert eb.reformulaciones_con_cache(["q"], r, ruta)[0].textos == [REF2]  # se reintenta


def test_clave_de_la_cache_de_reformulaciones():
    k = eb.clave_reformulacion
    assert k("m", "h", "p") == k("m", "h", "p")
    assert len({k("m", "h", "p"), k("m2", "h", "p"), k("m", "h2", "p"), k("m", "h", "p2")}) == 4


def _rec(*pares):
    return Recuperacion([frag(i, similitud=s) for i, s in pares])


def test_recuperar_pregunta_usa_una_sesion_y_combina_por_maximo():
    orig = _rec(("o1", 0.9), ("o2", 0.8))
    ref = _rec(("r1", 0.95), ("o2", 0.85))
    b = FakeBuscador([orig, orig, ref, ref])  # r20, rk, r20 de la reformulación, rk
    rec = eb.recuperar_pregunta(b, [0.0], [[1.0]], eb.parsear_variante("E"))
    assert b.sesiones == 1 and b.vectores == [[0.0], [0.0], [1.0], [1.0]]
    assert b.llamadas == [(20, 2), (5, 2), (20, 2), (5, 2)]
    assert [f.id for f in rec["r20"].citables] == ["o1", "o2"]  # la original, intacta
    assert rec["r20"].similitud_max == 0.9  # lo que usa la barrera 1
    assert [(f.id, f.similitud) for f in rec["rkc"].citables] == [
        ("r1", 0.95),
        ("o1", 0.9),
        ("o2", 0.85),
    ]


def test_recuperar_pregunta_sin_reformulaciones_es_la_original():
    b = FakeBuscador([_rec(("o1", 0.9))])
    rec = eb.recuperar_pregunta(b, [0.0], [], eb.parsear_variante("E"))
    assert len(b.llamadas) == 2 and rec["rkc"] is rec["rk"] and rec["r20c"] is rec["r20"]


def test_recuperar_pregunta_con_reserva():
    orig = _rec(*[(f"o{i}", 0.9 - i / 10) for i in range(1, 6)])  # 0,8 … 0,4
    ref = _rec(*[(f"r{i}", 0.95 - i / 100) for i in range(1, 5)])
    b = FakeBuscador([orig, orig, ref, ref])
    rec = eb.recuperar_pregunta(b, [0.0], [[1.0]], eb.parsear_variante("E-reserva"))
    assert {f.id for f in rec["rkc"].citables} == {"o1", "o2", "o3", "r1", "r2"}


def test_evaluar_contexto_con_reformulaciones_distingue_el_glosario():
    r = eb.evaluar_contexto(
        _fila(["art-3-ap-1"], pregunta="El operador de la tienda"),
        [frag("art-5-ap-1")],
        [],
        eb.parsear_variante("B+E"),
        10_000,
        corpus=CORPUS,
        glosario=GLOSARIO,
        reformulaciones=["proveedor de un sistema de IA e importador"],
    )
    assert r["terminos_glosario"] == ["operador"]
    # De término más largo a más corto, como `detectar`.
    assert r["terminos_glosario_reformulaciones"] == ["sistema de IA", "importador", "proveedor"]
    assert r["glosario_anadido_de_reformulaciones"] == ["sistema de IA"]  # solo 1
    assert [a["id"] for a in r["anadidos"]] == ["art-3-ap-3", "art-3-ap-1"]


def _rw(textos=(REF1,), neuronas=6.0, ms=1000, error=None, think=False, tokens=60):
    return {
        "textos": list(textos),
        "tokens_entrada": 600,
        "tokens_salida": tokens,
        "neuronas": neuronas,
        "latencia_ms": ms,
        "error": error,
        "descartadas": 0,
        "bloque_think": think,
    }


def test_resumen_reescritura():
    filas = [
        {"reescritura": _rw(neuronas=4.0, ms=800)},
        {"reescritura": _rw(textos=[], neuronas=2.0, ms=1200, think=True)},
        {"reescritura": _rw(textos=[], neuronas=None, ms=400, error="LLMError")},
        {},  # sin reescritura (no debería ocurrir en variantes E)
    ]
    s = eb.resumen_reescritura(filas)
    assert s["preguntas"] == 3 and s["con_reformulaciones"] == 1
    assert s["sin_reformulaciones"] == 1 and s["con_error"] == 1
    assert s["reformulaciones_total"] == 1
    assert s["neuronas_total"] == 6.0 and s["sin_dato_neuronas"] == 1
    assert s["latencia_media_ms"] == 800 and s["latencia_mediana_ms"] == 800
    assert s["con_bloque_think"] == 1


def _par(id_, tipo, sim, esenciales, en_ctx, **extra):
    return _fila_completa(id_, tipo, sim, not esenciales, esenciales, en_ctx, **extra)


def _base_y_e():
    base = {
        "variante": "A+B+C",
        "preguntas": [
            _par("g-001", "directa", 0.70, ["a"], ["a"]),
            _par("g-002", "directa", 0.65, ["b"], ["b"]),
            _par("g-016", "coloquial", 0.60, ["c"], ["x"]),
            _par("g-026", "sin_respuesta", 0.40, [], []),
        ],
    }
    e = [
        _par("g-001", "directa", 0.70, ["a"], ["a", "z"], reescritura=_rw()),
        _par("g-002", "directa", 0.65, ["b"], ["x"], reescritura=_rw()),  # empeora
        _par("g-016", "coloquial", 0.60, ["c"], ["c"], reescritura=_rw()),  # mejora
        _par("g-026", "sin_respuesta", 0.40, [], [], reescritura=_rw()),
    ]
    return base, e


def test_comparar_con_base_detecta_ganan_pierden_y_directas_que_empeoran():
    base, e = _base_y_e()
    c = eb.comparar_con_base(e, base)
    assert c["base"] == "A+B+C" and c["preguntas_comunes"] == 4
    assert c["barrera_identica"] == 4 and c["barrera_distintas"] == []
    assert c["ganan"] == [{"id": "g-016", "tipo": "coloquial"}]
    assert c["pierden"] == [{"id": "g-002", "tipo": "directa"}]
    assert c["directas_empeoran"] == ["g-002"]
    assert c["por_tipo"]["directa"] == {"n": 2, "base": 1.0, "variante": 0.5}
    assert c["por_tipo"]["coloquial"] == {"n": 1, "base": 0.0, "variante": 1.0}


def test_comparar_con_base_marca_si_la_barrera_1_cambia():
    base, e = _base_y_e()
    e[3]["similitud_max"] = 0.55  # una sin respuesta ahora superaría el umbral: ¡no debe pasar!
    c = eb.comparar_con_base(e, base)
    assert c["barrera_identica"] == 3
    assert c["barrera_distintas"] == [{"id": "g-026", "base": 0.40, "variante": 0.55}]


def test_resultado_y_md_con_reescritura():
    base, e = _base_y_e()
    var = eb.parsear_variante("A+B+C+E-reserva")
    res = eb.construir_resultado(e, "modelo", var, base=base)
    assert res["variante"] == "A+B+C+E-reserva" and res["reserva_original"] == 3
    assert res["reescritura"]["preguntas"] == 4 and res["comparacion"]["directas_empeoran"]
    md = eb.generar_md(res)
    assert "## Reescritura de consultas" in md and "reserva" in md
    assert "## Frente a `A+B+C`" in md
    assert "⚠ Directas que empeoran" in md and "g-002" in md
    assert "Barrera 1**: similitud de la pregunta original idéntica" in md
    assert REF1[:30] in md  # las reformulaciones, para revisarlas a mano
    assert "## Glosario con reformulaciones" in md


def test_md_sin_directas_que_empeoran_y_sin_base():
    base, e = _base_y_e()
    e[1] = _par("g-002", "directa", 0.65, ["b"], ["b"], reescritura=_rw())
    var = eb.parsear_variante("A+B+C+E")
    md = eb.generar_md(eb.construir_resultado(e, "modelo", var, base=base))
    assert "Ninguna pregunta `directa` empeora" in md
    md2 = eb.generar_md(eb.construir_resultado(e, "modelo", var, base=None))
    assert "No hay `busqueda_A+B+C.json`" in md2


def test_variante_sin_reescritura_no_lleva_secciones_de_reescritura():
    res = _resultado("A+B+C")
    assert "reescritura" not in res and "comparacion" not in res
    assert "Reescritura de consultas" not in eb.generar_md(res)


def test_comparativa_avisa_de_directas_que_empeoran_y_barrera(tmp_path):
    base, e = _base_y_e()
    res = eb.construir_resultado(e, "modelo", eb.parsear_variante("A+B+C+E"), base=base)
    md = eb.generar_comparativa([_resultado("A+B+C"), res])
    assert "`A+B+C+E` frente a `A+B+C`: ⚠ directas que empeoran: g-002; barrera 1 idéntica" in md
    eb.escribir_resultado(res, tmp_path)
    assert (tmp_path / "busqueda_A+B+C+E.json").exists()


def test_cargar_base(tmp_path):
    base, _ = _base_y_e()
    assert eb.cargar_base(eb.parsear_variante("A+B+C+E"), tmp_path) is None
    (tmp_path / "busqueda_A+B+C.json").write_text(json.dumps(base), encoding="utf-8")
    assert eb.cargar_base(eb.parsear_variante("A+B+C+E-reserva"), tmp_path)["variante"] == "A+B+C"
