"""Troceo por letras (experimento A). Sin red ni base de datos."""

from pathlib import Path

import pytest

from app.ingest.chunks import leer_chunks
from app.ingest.parser import Fragmento
from app.ingest.subfragmentos import MIN_CARACTERES, trocear

RAIZ = Path(__file__).resolve().parents[2]
CHUNKS = RAIZ / "data" / "processed" / "chunks.jsonl"
RELLENO = " palabra" * 160  # ~1300 caracteres


def fr(texto: str, id_: str = "art-9-ap-1", tipo: str = "articulo") -> Fragmento:
    return Fragmento(
        id=id_,
        tipo=tipo,
        numero="9",
        apartado="1",
        titulo_articulo="Título del artículo",
        texto=texto,
        cita="Artículo 9, apartado 1",
        url_fuente="https://eur-lex.example",
    )


def test_trocea_letras_con_cabecera_y_entradilla():
    texto = (
        "1. Otra frase previa. Los proveedores deberán:"
        f" a) hacer X{RELLENO}; b) hacer Y; y c) hacer Z. Párrafo final que no es la letra c)."
    )
    subs = trocear(fr(texto))
    assert [s.id for s in subs] == ["art-9-ap-1#a", "art-9-ap-1#b", "art-9-ap-1#c"]
    assert all(s.padre_id == "art-9-ap-1" for s in subs)
    assert subs[1].texto == "hacer Y"  # sin «; y» de cola
    assert subs[2].texto == "hacer Z."  # la última letra se corta al acabar la frase
    emb = subs[1].texto_embebido
    assert emb.startswith("Artículo 9. Título del artículo. Apartado 1, letra b): ")
    assert "Los proveedores deberán:" in emb and "Otra frase previa" not in emb
    assert emb.endswith("hacer Y")


def test_referencias_a_letras_y_subapartados_romanos_no_son_letras():
    texto = (
        f"1. Se prohíbe:{RELLENO} a) uno con arreglo a la letra c) del apartado; "
        "b) dos con las letras c) y d) anteriores; "
        "c) tres en las situaciones siguientes: i) un trato; ii) otro trato; "
        "d) cuatro."
    )
    assert [s.letra for s in trocear(fr(texto))] == ["a", "b", "c", "d"]


def test_una_a_tras_dos_puntos_abre_una_segunda_lista():
    texto = (
        f"1. Procedimientos siguientes:{RELLENO} a) uno; o b) dos. "
        "El proveedor se atendrá a otro cuando: a) tres; b) cuatro con la letra a); c) cinco."
    )
    subs = trocear(fr(texto))
    assert [s.id.split("#")[1] for s in subs] == ["a1", "b1", "a2", "b2", "c2"]
    assert subs[1].texto == "dos."  # no arrastra «El proveedor se atendrá…»
    assert "otro cuando:" in subs[2].texto_embebido


@pytest.mark.parametrize(
    "texto",
    [
        "1. Corto: a) uno; b) dos; c) tres.",  # < MIN_CARACTERES
        f"1. Largo sin letras.{RELLENO}",
        f"1. Solo dos: a) uno; b) dos.{RELLENO}",  # < MIN_LETRAS
        f"1. Una suelta: a) uno.{RELLENO}",
    ],
)
def test_no_trocea_si_no_cumple_el_criterio(texto):
    assert trocear(fr(texto)) == []


def test_no_trocea_considerandos():
    assert trocear(fr(f"a) uno; b) dos; c) tres.{RELLENO}", "rct-1", "considerando")) == []


def test_umbral_de_longitud_documentado():
    assert MIN_CARACTERES == 1000


def test_corpus_real():
    chunks = {f.id: f for f in leer_chunks(CHUNKS)}
    # Las letras a–h de 5.1; el `i)` bajo la letra h) es un subapartado, no una letra.
    assert [s.letra for s in trocear(chunks["art-5-ap-1"])] == list("abcdefgh")
    assert [s.letra for s in trocear(chunks["anx-III-p-5"])] == list("abcd")
    assert len(trocear(chunks["art-43-ap-1"])) == 6  # dos listas
    todos = [s for f in chunks.values() for s in trocear(f)]
    assert 250 <= len(todos) <= 320
    assert len({s.id for s in todos}) == len(todos)  # ids únicos
    assert all(s.id.split("#")[0] in chunks for s in todos)
    assert all(s.texto and len(s.texto) < len(chunks[s.padre_id].texto) for s in todos)


def test_migracion_002_define_tabla_y_funcion():
    sql = (RAIZ / "db" / "migrations" / "002_subfragmentos.sql").read_text(encoding="utf-8")
    assert "create table subfragmentos" in sql
    assert "references fragmentos (id) on delete cascade" in sql
    assert "create function buscar_fragmentos_con_hijos" in sql
    assert "hnsw" in sql
