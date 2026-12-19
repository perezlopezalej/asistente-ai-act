"""Tests (sin red ni BD) de las funciones de métricas de `evals/eval_busqueda.py`."""

import importlib.util
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("eval_busqueda", RAIZ / "evals" / "eval_busqueda.py")
eb = importlib.util.module_from_spec(_spec)
sys.modules["eval_busqueda"] = eb
_spec.loader.exec_module(eb)

RANKING = ["a", "b", "c", "d", "e", "f", "g"]


def test_posiciones():
    assert eb.posiciones(["a", "g", "z"], RANKING) == {"a": 1, "g": 7, "z": None}


def test_hit_y_recall():
    assert eb.hit_en_k(["c", "z"], RANKING, 5)
    assert not eb.hit_en_k(["f", "z"], RANKING, 5)
    assert eb.recall_en_k(["a", "f", "c", "z"], RANKING, 5) == 0.5
    assert eb.recall_en_k([], RANKING, 5) == 0.0


def test_todos_esenciales():
    assert eb.todos_esenciales_en_k(["a", "e"], RANKING, 5)
    assert not eb.todos_esenciales_en_k(["a", "f"], RANKING, 5)


def test_mrr_primer_esencial():
    assert eb.rr_primer_esencial(["a"], RANKING) == 1.0
    assert eb.rr_primer_esencial(["z", "c"], RANKING) == 1 / 3
    assert eb.rr_primer_esencial(["z"], RANKING) == 0.0


def test_metricas_agregadas():
    filas = [
        {
            "ids_relevantes": ["a", "b"],
            "ids_esenciales": ["a"],
            "ranking5": RANKING[:5],
            "ranking20": RANKING,
        },
        {
            "ids_relevantes": ["f"],
            "ids_esenciales": ["f"],
            "ranking5": RANKING[:5],
            "ranking20": RANKING,
        },
    ]
    m = eb.metricas(filas)
    assert m["hit@5"] == 0.5
    assert m["recall@5"] == 0.5
    assert m["esenciales@5"] == 0.5
    assert m["mrr"] == (1 + 1 / 6) / 2


def test_curva_umbral_borde_inclusivo():
    curva = eb.curva_umbral([0.50, 0.60], [0.50, 0.45], [0.50, 0.51])
    assert curva[0] == {"umbral": 0.50, "rechazos_injustos": 0, "aceptaciones": 1}
    assert curva[1] == {"umbral": 0.51, "rechazos_injustos": 1, "aceptaciones": 0}


def test_recomendar_umbral():
    curva = eb.curva_umbral([0.50, 0.55, 0.60, 0.70], [0.40], [0.45, 0.50, 0.55, 0.60, 0.65])
    # rechazos: 0.45→0, 0.50→0, 0.55→1, 0.60→2, 0.65→3
    assert eb.recomendar_umbral(curva) == 0.50  # hay umbrales con 0: no se admite 1
    assert eb.recomendar_umbral(curva, max_rechazos=0) == 0.50
    # ninguno con 0 rechazos: se admite 1, el más alto con 1
    c1 = [
        {"umbral": 0.45, "rechazos_injustos": 1, "aceptaciones": 5},
        {"umbral": 0.46, "rechazos_injustos": 1, "aceptaciones": 4},
        {"umbral": 0.47, "rechazos_injustos": 2, "aceptaciones": 3},
    ]
    assert eb.recomendar_umbral(c1) == 0.46
    assert eb.recomendar_umbral([]) is None
    assert (
        eb.recomendar_umbral([{"umbral": 0.4, "rechazos_injustos": 5, "aceptaciones": 0}]) is None
    )


def test_cache_no_repite_llamadas(tmp_path):
    class Falso:
        llamadas = 0

        def embed_query(self, t):
            self.llamadas += 1
            return [float(len(t))]

    emb, ruta = Falso(), tmp_path / "c" / "e.json"
    assert eb.vectores_con_cache(["hola", "ab"], "m1", emb, ruta) == [[4.0], [2.0]]
    assert eb.vectores_con_cache(["hola", "ab"], "m1", emb, ruta) == [[4.0], [2.0]]
    assert emb.llamadas == 2
    eb.vectores_con_cache(["hola"], "m2", emb, ruta)  # otro modelo → otra clave
    assert emb.llamadas == 3
    assert eb.clave_cache("m1", "x") != eb.clave_cache("m2", "x")


# --- fase 4c: variantes, contexto final, comparativa ---

from app.rag.contexto import formatear_fragmento  # noqa: E402
from app.rag.remisiones import Remisiones, extraer_aristas  # noqa: E402
from tests.helpers import frag  # noqa: E402
from tests.test_remisiones import MINI  # noqa: E402

REM_MINI = Remisiones(extraer_aristas(MINI), MINI)


def test_parsear_variante():
    base = eb.parsear_variante("base")
    assert not (base.small_to_big or base.glosario or base.remisiones_adelante) and base.k == 5
    v = eb.parsear_variante("A+B+C+k8")
    assert (v.small_to_big, v.glosario, v.remisiones_adelante, v.remisiones_atras) == (
        True,
        True,
        True,
        True,
    )
    assert v.k == 8 and v.nombre == "A+B+C+k8"
    c1, c2 = eb.parsear_variante("C1"), eb.parsear_variante("c2")
    assert (c1.remisiones_adelante, c1.remisiones_atras) == (True, False)
    assert (c2.remisiones_adelante, c2.remisiones_atras) == (False, True)
    assert eb.parsear_variante("D").k == 8
    for malo in ("", "Z", "A+Q"):
        with pytest.raises(ValueError):
            eb.parsear_variante(malo)
    assert set(eb.VARIANTES_TODAS) >= {"base", "A", "B", "C1", "C2", "C", "k8", "A+B+C+k8"}


def _fila(esenciales, **extra):
    return {"pregunta": "q", "ids_esenciales": esenciales, **extra}


def test_evaluar_contexto_distingue_anadidos_esenciales_y_no():
    r = eb.evaluar_contexto(
        _fila(["art-6-ap-2", "art-7-ap-1"]),
        [frag("art-7-ap-1", similitud=0.7)],
        [],
        eb.parsear_variante("C1"),
        10_000,
        corpus=MINI,
        remisiones=REM_MINI,
    )
    assert r["ids_contexto"] == ["art-7-ap-1", "art-6-ap-2", "art-8", "art-9"]
    assert r["anadidos"] == [
        {"id": "art-6-ap-2", "origen": "remision", "esencial": True},
        {"id": "art-8", "origen": "remision", "esencial": False},
        {"id": "art-9", "origen": "remision", "esencial": False},
    ]
    assert r["expulsados"] == []
    assert r["n_fragmentos"] == 4 and r["caracteres"] > 0


def test_evaluar_contexto_cuenta_los_esenciales_expulsados_por_origen():
    primero = frag("art-7-ap-1", similitud=0.7)
    presupuesto = len(formatear_fragmento(primero)) + 5  # solo cabe el recuperado
    r = eb.evaluar_contexto(
        _fila(["art-6-ap-2"]),
        [primero],
        [],
        eb.parsear_variante("C1"),
        presupuesto,
        corpus=MINI,
        remisiones=REM_MINI,
    )
    assert r["ids_contexto"] == ["art-7-ap-1"]
    assert r["expulsados"] == [{"id": "art-6-ap-2", "origen": "remision"}]


def test_evaluar_contexto_base_no_anade_nada():
    r = eb.evaluar_contexto(
        _fila(["art-7-ap-1"]), [frag("art-7-ap-1")], [], eb.parsear_variante("base"), 10_000
    )
    assert r["anadidos"] == [] and r["terminos_glosario"] == []


def _fc(tipo, esenciales, en_ctx, relevantes=None, anadidos=(), expulsados=(), n=3, car=100):
    return {
        "tipo": tipo,
        "ids_esenciales": esenciales,
        "ids_relevantes": relevantes or esenciales,
        "ids_contexto": en_ctx,
        "n_fragmentos": n,
        "caracteres": car,
        "anadidos": list(anadidos),
        "expulsados": list(expulsados),
    }


def test_metricas_contexto():
    filas = [
        _fc("directa", ["a"], ["a", "x"], n=2, car=100),
        _fc(
            "directa",
            ["a", "b"],
            ["a"],
            anadidos=[{"id": "z", "origen": "glosario", "esencial": False}],
            expulsados=[{"id": "b", "origen": "busqueda"}],
            n=4,
            car=300,
        ),
        _fc("coloquial", ["c"], [], expulsados=[{"id": "c", "origen": "remision"}]),
    ]
    m = eb.metricas_contexto_por_tipo(filas)
    g = m["global"]
    assert g["esenciales"] == 1 / 3
    assert g["hit"] == 2 / 3 and g["recall"] == (1 + 0.5 + 0) / 3
    assert g["fragmentos"] == 3 and g["caracteres"] == 500 / 3
    assert g["expulsados"] == 2
    assert g["expulsados_por_origen"] == {"busqueda": 1, "glosario": 0, "remision": 1}
    assert (g["anadidos_esenciales"], g["anadidos_no_esenciales"]) == (0, 1)
    assert m["directa"]["esenciales"] == 0.5 and m["coloquial"]["esenciales"] == 0.0
    assert "caso_concreto" not in m


def test_disparos_glosario_cuenta_preguntas_no_repeticiones():
    filas = [
        {"terminos_glosario": ["sistema de IA", "sistema de IA", "proveedor"]},
        {"terminos_glosario": ["sistema de IA"]},
        {"terminos_glosario": []},
        {},
    ]
    assert eb.disparos_glosario(filas) == {"sistema de IA": 2, "proveedor": 1}


def _fila_completa(id_, tipo, sim, abst, esenciales, en_ctx, **extra):
    f = {
        "id": id_,
        "pregunta": f"pregunta {id_}",
        "tipo": tipo,
        "debe_abstenerse": abst,
        "afectada_omnibus": False,
        "ids_relevantes": esenciales,
        "ids_esenciales": esenciales,
        "similitud_max": sim,
        "ranking5": en_ctx,
        "ranking20": en_ctx,
        "similitudes20": [sim] * len(en_ctx),
        "k5_coincide_con_prefijo_k20": True,
        "ids_contexto": en_ctx,
        "n_fragmentos": len(en_ctx),
        "caracteres": 500,
        "anadidos": [],
        "expulsados": [],
        "terminos_glosario": [],
    }
    f.update(extra)
    return f


def _resultado(nombre):
    filas = [
        _fila_completa("g-001", "directa", 0.7, False, ["a"], ["a"]),
        _fila_completa("g-002", "coloquial", 0.6, False, ["b"], ["x"]),
        _fila_completa("g-003", "sin_respuesta", 0.3, True, [], []),
    ]
    return eb.construir_resultado(filas, "modelo", eb.parsear_variante(nombre))


def test_resultado_y_md_incluyen_contexto_final_y_fallos():
    res = _resultado("base")
    assert res["contexto"]["global"]["esenciales"] == 0.5
    assert res["fallos_contexto"] == [{"id": "g-002", "faltan": ["b"]}]
    md = eb.generar_md(res)
    assert "variante `base`" in md and "Contexto final (métrica principal)" in md
    assert "entre los umbrales con el mínimo de rechazos injustos, el más alto" in md
    assert "como mucho" not in md


def test_comparativa_una_fila_por_variante_en_orden_y_sin_resultados_viejos():
    viejo = {"variante": "viejo"}  # sin métricas de contexto: se ignora
    md = eb.generar_comparativa([_resultado("A"), viejo, _resultado("base"), _resultado("A+B+C")])
    filas = [ln.split("|")[1].strip() for ln in md.splitlines() if ln.startswith("| `")]
    assert filas == ["`base`", "`A`", "`A+B+C`"]
    assert "esenciales ctx" in md and "expulsados" in md
    assert "Sin resultados" in eb.generar_comparativa([])


def test_escribir_resultado_y_comparativa(tmp_path):
    eb.escribir_resultado(_resultado("C1"), tmp_path)
    eb.escribir_resultado(_resultado("base"), tmp_path)
    eb.escribir_comparativa(tmp_path)
    assert (tmp_path / "busqueda_C1.md").exists() and (tmp_path / "busqueda_base.json").exists()
    assert "`C1`" in (tmp_path / "comparativa.md").read_text(encoding="utf-8")


def test_md_de_c2_lista_candidatos_del_anexo_iii():
    res = _resultado("C2")
    assert "informe_c2" in res and "art_6_ap_2" in res["informe_c2"]
    md = eb.generar_md(res)
    assert "Candidatos hacia atrás para el anexo III" in md and "art-6-ap-2" in md
