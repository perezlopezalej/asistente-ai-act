"""Glosario del art. 3 (experimento B). Sin red ni base de datos."""

from app.rag.corpus import cargar_corpus
from app.rag.glosario import Glosario, normalizar, variantes
from app.rag.recuperacion import Fragmento


def definicion(n: int, termino: str) -> Fragmento:
    return Fragmento(
        id=f"art-3-ap-{n}",
        tipo="articulo",
        cita=f"Artículo 3, punto {n} («{termino}»)",
        url_fuente="u",
        texto=f"«{termino}»: definición.",
        similitud=0.0,
        numero="3",
    )


TERMINOS = [
    "sistema de IA",
    "riesgo",
    "proveedor",
    "riesgo sistémico",
    "organismo notificado",
    "modificación sustancial",
    "datos personales",
]
GLOSARIO = Glosario({f"art-3-ap-{i}": definicion(i, t) for i, t in enumerate(TERMINOS, 1)})


def ids(pregunta: str) -> list[str]:
    return [t.id_fragmento for t in GLOSARIO.detectar(pregunta)]


def test_normalizar_quita_tildes_y_mayusculas():
    assert normalizar("  MODIFICACIÓN   Sustancial ") == "modificacion sustancial"


def test_variantes_singular_y_plural():
    assert {"sistema de ia", "sistemas de ia"} <= variantes("sistema de IA")
    assert {"organismo notificado", "organismos notificados"} <= variantes("organismo notificado")
    assert "modificaciones sustanciales" in variantes("modificación sustancial")
    assert "dato personal" in variantes("datos personales")
    assert "proveedores" in variantes("proveedor")
    assert "usos indebidos razonablemente previsibles" in variantes(
        "uso indebido razonablemente previsible"
    )


def test_detecta_sin_distinguir_mayusculas_ni_tildes_con_plurales():
    assert ids("¿Qué es una MODIFICACION SUSTANCIAL?") == ["art-3-ap-6"]
    assert ids("Los proveedores de sistemas de IA") == ["art-3-ap-1", "art-3-ap-3"]
    assert ids("organismos notificados") == ["art-3-ap-5"]


def test_palabra_completa():
    assert ids("un superproveedor o proveedoras") == []


def test_termino_largo_consume_al_corto():
    assert ids("¿Qué es un riesgo sistémico?") == ["art-3-ap-4"]  # no dispara «riesgo»
    assert ids("¿Qué es el riesgo?") == ["art-3-ap-2"]


def test_alto_riesgo_no_es_el_riesgo_definido():
    assert ids("sistemas de alto riesgo") == []
    assert ids("un sistema de alto riesgo y el riesgo de daño") == ["art-3-ap-2"]


def test_orden_de_mas_largo_a_mas_corto():
    assert ids("datos personales y proveedor") == ["art-3-ap-7", "art-3-ap-3"]


def test_corpus_real_tiene_los_68_terminos():
    g = Glosario(cargar_corpus())
    assert len(g) == 68
    assert [t.termino for t in g.detectar("¿Quién es el responsable del despliegue?")] == [
        "responsable del despliegue"
    ]
