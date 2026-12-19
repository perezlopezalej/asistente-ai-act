"""Remisiones (experimento C). Sin red ni base de datos."""

from app.rag.corpus import cargar_corpus
from app.rag.recuperacion import Fragmento
from app.rag.remisiones import (
    REMISIONES_JSON,
    Remisiones,
    cargar_aristas,
    extraer_aristas,
    informe_atras,
)


def f(id_: str, texto: str, tipo: str = "articulo", numero: str = "") -> Fragmento:
    partes = id_.split("-")
    return Fragmento(
        id=id_,
        tipo=tipo,
        cita=id_,
        url_fuente="u",
        texto=texto,
        similitud=0.0,
        numero=numero or partes[1],
    )


MINI = {
    x.id: x
    for x in [
        f("art-6-ap-1", "1. Primero."),
        f("art-6-ap-2", "2. También son de alto riesgo los contemplados en el anexo III."),
        f("art-6-ap-3", "3. No obstante lo dispuesto en el apartado 2, el anexo III no aplica."),
        f("art-7-ap-1", "1. Se refiere al artículo 6, apartado 2, y a los artículos 8 y 9."),
        f("art-8", "Texto del artículo 8."),
        f("art-9", "Texto. Véase el artículo 6 del Reglamento (UE) 2016/679 y el artículo 8."),
        f("art-10-ap-1", "1. Remite al anexo III, punto 2, y al anexo I, sección A."),
        f("art-11-ap-1", "1. Cita el anexo III y el artículo 8 y el artículo 9."),
        f("anx-III-intro", "Introducción.", "anexo", "III"),
        f("anx-III-p-2", "Punto dos.", "anexo", "III"),
        f("anx-I-sec-A", "Lista A.", "anexo", "I"),
        f("anx-I-sec-B", "Lista B.", "anexo", "I"),
    ]
}
ARISTAS = extraer_aristas(MINI)


def destinos(origen: str, frase_contiene: str) -> list[tuple[str, ...]]:
    return [a.destinos for a in ARISTAS if a.origen == origen and frase_contiene in a.frase]


def test_referencia_a_apartado_exacto():
    assert destinos("art-7-ap-1", "artículo 6, apartado 2") == [("art-6-ap-2",)]


def test_apartado_relativo_en_el_mismo_articulo():
    assert destinos("art-6-ap-3", "apartado 2") == [("art-6-ap-2",)]


def test_lista_de_articulos_da_destinos_de_articulo_entero():
    assert destinos("art-7-ap-1", "artículos 8 y 9") == [("art-8",), ("art-9",)]


def test_referencia_a_otro_acto_se_descarta():
    assert destinos("art-9", "artículo 6") == []
    assert destinos("art-9", "artículo 8") == [("art-8",)]


def test_anexos_con_punto_seccion_y_enteros():
    assert destinos("art-10-ap-1", "anexo III, punto 2") == [("anx-III-p-2",)]
    assert destinos("art-10-ap-1", "anexo I, sección A") == [("anx-I-sec-A",)]
    assert destinos("art-6-ap-2", "anexo III") == [("anx-III-intro", "anx-III-p-2")]


def test_sin_autorreferencias():
    assert all(a.origen not in a.destinos for a in ARISTAS)


def test_hacia_delante_solo_destinos_de_un_fragmento():
    rem = Remisiones(ARISTAS, MINI)
    assert rem.adelante("art-7-ap-1") == ["art-6-ap-2", "art-8", "art-9"]
    assert rem.adelante("art-6-ap-2") == []  # «anexo III» entero no es un único fragmento
    assert rem.adelante("art-10-ap-1") == ["anx-III-p-2", "anx-I-sec-A"]


def test_hacia_atras_solo_remisiones_puras_y_la_mas_corta_primero():
    rem = Remisiones(ARISTAS, MINI)
    # art-6-ap-2 (solo cita el anexo III) y art-6-ap-3 (anexo III + su propio art. 6) son puras;
    # art-10-ap-1 cita también el anexo I y art-11-ap-1 los arts. 8 y 9: no lo son.
    assert rem.candidatos_atras("anx-III-intro") == ["art-6-ap-2", "art-6-ap-3"]
    assert rem.candidatos_atras("anx-III-p-2") == ["art-6-ap-2", "art-6-ap-3"]
    assert rem.candidatos_atras("anx-I-sec-A") == []
    assert rem.candidatos_atras("no-existe") == []


def test_informe_atras_marca_el_elegido():
    rem = Remisiones(ARISTAS, MINI)
    assert informe_atras(rem, ["anx-III-p-2", "anx-I-sec-B"]) == [
        "- `anx-III-p-2`: **art-6-ap-2**, art-6-ap-3",
        "- `anx-I-sec-B`: sin candidatos",
    ]


def test_fichero_versionado_esta_al_dia_y_las_frases_son_literales():
    corpus = cargar_corpus()
    guardadas = cargar_aristas()
    assert guardadas == extraer_aristas(corpus), (
        "remisiones.json desactualizado: uv run python scripts/extraer_remisiones.py"
    )
    assert guardadas
    for a in guardadas:
        assert a.frase in corpus[a.origen].texto
        assert all(d in corpus for d in a.destinos)
    assert "politica" in REMISIONES_JSON.read_text(encoding="utf-8")


def test_corpus_real_art_27_cita_su_remision_literal():
    rem = Remisiones(cargar_aristas(), cargar_corpus())
    # «a que se refiere el artículo 6, apartado 2» y «anexo III, punto 5» están en su texto.
    assert {"art-6-ap-2", "anx-III-p-5"} <= set(rem.adelante("art-27-ap-1"))
