"""Glosario y remisiones en el contexto (sin red ni BD), orden del contexto y pipeline."""

from dataclasses import replace

import pytest

from app.embeddings import FakeEmbedder
from app.llm import FakeLLM
from app.rag import enriquecimiento
from app.rag.contexto import construir_contexto
from app.rag.enriquecimiento import OpcionesEnriquecimiento, complementar
from app.rag.fake import FakeBuscador
from app.rag.glosario import Glosario
from app.rag.pipeline import ConfigRag, Pipeline
from app.rag.recuperacion import BuscadorPostgres, Fragmento, Recuperacion
from app.rag.remisiones import Remisiones, extraer_aristas
from tests.helpers import frag, salida
from tests.test_remisiones import MINI


def definicion(n: int, termino: str) -> Fragmento:
    return Fragmento(
        id=f"art-3-ap-{n}",
        tipo="articulo",
        cita=f"Artículo 3, punto {n}",
        url_fuente="u",
        texto=f"«{termino}»: definición del término a efectos del presente Reglamento.",
        similitud=0.0,
        numero="3",
    )


CORPUS = {**MINI}
TERMINOS = ["sistema de IA", "proveedor", "operador", "importador"]
for i, t in enumerate(TERMINOS, 1):
    CORPUS[f"art-3-ap-{i}"] = definicion(i, t)
GLOSARIO = Glosario(CORPUS)
REMISIONES = Remisiones(extraer_aristas(CORPUS), CORPUS)


def comp(citables, pregunta="", **opciones):
    return complementar(
        citables, pregunta, OpcionesEnriquecimiento(**opciones), CORPUS, GLOSARIO, REMISIONES
    )


def test_sin_opciones_no_anade_nada_ni_carga_el_corpus(monkeypatch):
    def no_debe_cargarse():
        raise AssertionError("no debería cargar el corpus")

    monkeypatch.setattr(enriquecimiento, "corpus_por_defecto", no_debe_cargarse)
    assert complementar([frag("art-7-ap-1")], "proveedor", OpcionesEnriquecimiento()) == []


def test_glosario_anade_definiciones_con_origen_y_sin_duplicar():
    r = comp([frag("art-3-ap-2")], "El proveedor y el operador de un sistema de IA", glosario=True)
    assert [(x.id, x.origen) for x in r] == [("art-3-ap-1", "glosario"), ("art-3-ap-3", "glosario")]
    # art-3-ap-2 (proveedor) ya estaba recuperado: no se repite


def test_glosario_respeta_el_tope():
    q = "sistema de IA, proveedor, operador e importador"
    assert len(comp([], q, glosario=True, glosario_max=2)) == 2
    assert len(comp([], q, glosario=True, glosario_max=3)) == 3


def test_remisiones_adelante_y_atras_por_separado():
    citables = [frag("art-7-ap-1", similitud=0.7), frag("anx-III-p-2", "anexo", similitud=0.6)]
    adelante = comp(citables, remisiones_adelante=True)
    assert [x.id for x in adelante] == ["art-6-ap-2", "art-8", "art-9"]
    assert {x.origen for x in adelante} == {"remision"}
    atras = comp(citables, remisiones_atras=True)
    assert [x.id for x in atras] == ["art-6-ap-2"]  # 1 por X: la remisión pura más corta
    ambas = comp(citables, remisiones_adelante=True, remisiones_atras=True)
    assert [x.id for x in ambas] == ["art-6-ap-2", "art-8", "art-9"]  # sin duplicados


def test_remisiones_respeta_el_tope_global():
    r = comp([frag("art-7-ap-1")], remisiones_adelante=True, remisiones_max=2)
    assert [x.id for x in r] == ["art-6-ap-2", "art-8"]


def test_el_contexto_pone_los_anadidos_entre_recuperados_y_considerandos():
    recuperado = frag("art-5-ap-1", similitud=0.5)
    anadido = replace(frag("art-3-ap-1", similitud=0.0), origen="glosario")
    ctx = construir_contexto(
        [anadido, recuperado], [frag("rct-1", "considerando", similitud=0.99)], 10_000
    )
    assert [f.id for f in ctx.fragmentos] == ["art-5-ap-1", "art-3-ap-1", "rct-1"]


def test_los_anadidos_pueden_ser_expulsados_por_el_presupuesto():
    grande = frag("art-5-ap-1", texto="x" * 800, similitud=0.8)
    anadido = replace(frag("art-3-ap-1", texto="y" * 800), origen="glosario")
    ctx = construir_contexto([grande, anadido], [], 1000)
    assert [f.id for f in ctx.fragmentos] == ["art-5-ap-1"]
    assert ctx.omitidos == 1


def test_pipeline_con_glosario_envia_la_definicion_y_permite_citarla(monkeypatch):
    monkeypatch.setattr(enriquecimiento, "corpus_por_defecto", lambda: CORPUS)
    monkeypatch.setattr(enriquecimiento, "glosario_por_defecto", lambda: GLOSARIO)
    cfg = ConfigRag(umbral_similitud=0.6, enriquecimiento=OpcionesEnriquecimiento(glosario=True))
    cita = "«operador»: definición del término a efectos"
    llm = FakeLLM([salida(("Un operador es X.", ["art-3-ap-3"], cita))])
    rec = Recuperacion(citables=[frag("art-5-ap-1", similitud=0.8)])
    p = Pipeline(FakeEmbedder(dimensiones=8), FakeBuscador(rec), llm, cfg)

    r = p.responder("¿Qué es un operador?")

    assert 'id="art-3-ap-3"' in llm.llamadas[0]["usuario"]
    assert r.respuesta.estado == "respondida"
    assert [c.id for c in r.respuesta.citas] == ["art-3-ap-3"]


def test_pipeline_sin_opciones_no_cambia_el_contexto():
    llm = FakeLLM([salida(("X.", ["art-5-ap-1"]))])
    rec = Recuperacion(citables=[frag("art-5-ap-1", similitud=0.8)])
    Pipeline(FakeEmbedder(dimensiones=8), FakeBuscador(rec), llm, ConfigRag()).responder(
        "¿Qué es un operador?"
    )
    assert llm.llamadas[0]["usuario"].count("<fragmento ") == 1


@pytest.mark.parametrize(
    ("small_to_big", "funcion"),
    [(False, "buscar_fragmentos("), (True, "buscar_fragmentos_con_hijos(")],
)
def test_buscador_elige_la_funcion_sql(small_to_big, funcion):
    assert funcion in BuscadorPostgres(small_to_big=small_to_big)._sql_citables


def test_buscador_toma_el_valor_por_defecto_de_settings(monkeypatch):
    monkeypatch.setattr("app.rag.recuperacion.settings.busqueda_small_to_big", False)
    assert "con_hijos" not in BuscadorPostgres()._sql_citables


def test_settings_por_defecto_activan_a_b_c():
    cfg = ConfigRag.desde_settings()
    assert cfg.enriquecimiento.glosario
    assert cfg.enriquecimiento.remisiones_adelante and cfg.enriquecimiento.remisiones_atras
    assert "con_hijos" in BuscadorPostgres()._sql_citables
    assert cfg.k_articulos == 5  # k8 empeora (ADR 004)


# --- fase 4c-E: glosario con reformulaciones ---


def comp_ref(pregunta, reformulaciones, **opciones):
    return complementar(
        [],
        pregunta,
        OpcionesEnriquecimiento(glosario=True, **opciones),
        CORPUS,
        GLOSARIO,
        REMISIONES,
        reformulaciones,
    )


def test_glosario_original_mas_como_maximo_una_definicion_de_las_reformulaciones():
    r = comp_ref("El operador de la tienda", ["proveedor de un sistema de IA e importador"])
    # original: operador (3); de las reformulaciones solo 1: la del término más largo
    assert [x.id for x in r] == ["art-3-ap-3", "art-3-ap-1"]


def test_reformulaciones_no_cuelan_terminos_que_el_tope_dejo_fuera_de_la_original():
    # «proveedor» (más largo) ocupa el único hueco; «operador» queda fuera por el tope y
    # no vuelve a entrar por la vía de las reformulaciones.
    r = comp_ref("proveedor y operador", ["el operador"], glosario_max=1)
    assert [x.id for x in r] == ["art-3-ap-2"]


def test_sin_cupo_para_reformulaciones_no_se_anade_nada_de_ellas():
    r = comp_ref("nada", ["sistema de IA y proveedor"], glosario_reformulaciones_max=0)
    assert r == []


def test_una_definicion_ya_presente_no_gasta_el_cupo_de_reformulaciones():
    r = complementar(
        [frag("art-3-ap-1")],  # «sistema de IA» ya recuperado
        "nada",
        OpcionesEnriquecimiento(glosario=True),
        CORPUS,
        GLOSARIO,
        REMISIONES,
        ["sistema de IA y proveedor"],
    )
    assert [x.id for x in r] == ["art-3-ap-2"]


def test_glosario_detectado_separa_original_y_reformulaciones():
    from app.rag.enriquecimiento import glosario_detectado

    original, extra = glosario_detectado(
        "el operador", ["el operador y el proveedor", "proveedor e importador"], GLOSARIO
    )
    assert [t.termino for t in original] == ["operador"]
    assert [t.termino for t in extra] == ["proveedor", "importador"]


def test_sin_reformulaciones_el_glosario_se_comporta_como_antes():
    assert comp_ref("operador y proveedor", []) == comp([], "operador y proveedor", glosario=True)
