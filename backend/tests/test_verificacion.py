import pytest

from app.rag.esquema import SalidaModelo
from app.rag.verificacion import (
    CITA_MAX_PALABRAS,
    CITA_MIN_PALABRAS,
    MOTIVOS_CITA,
    buscar_cita,
    normalizar,
    verificar_citas,
)
from tests.helpers import CITA, frag, salida

ENVIADOS = [
    frag("art-5-ap-1"),
    frag("anx-III-sec-1", "anexo"),
    frag("rct-27", "considerando"),
]


def _verificar(*afirmaciones, sin_informacion=False):
    return verificar_citas(
        SalidaModelo.model_validate(salida(*afirmaciones, sin_informacion=sin_informacion)),
        ENVIADOS,
    )


def test_ids_inventados_se_descartan_y_se_cuentan():
    v = _verificar(("Está prohibido.", ["art-5-ap-1", "art-999"]))
    assert [c.id for c in v.citas] == ["art-5-ap-1"]
    assert v.ids_descartados == 1
    assert v.afirmaciones_descartadas == 0


def test_afirmacion_con_solo_ids_inventados_se_descarta():
    v = _verificar(("Inventado.", ["art-999"]), ("Real.", ["art-5-ap-1"]))
    assert [a.texto for a in v.afirmaciones] == ["Real."]
    assert v.afirmaciones_descartadas == 1
    assert v.ids_descartados == 1


def test_afirmacion_solo_con_considerandos_se_descarta():
    v = _verificar(("Solo contexto.", ["rct-27"]))
    assert v.vacia
    assert v.afirmaciones_descartadas == 1
    assert v.citas == []


def test_considerando_puede_acompanar_a_un_articulo():
    v = _verificar(("Con apoyo.", ["rct-27", "art-5-ap-1"]))
    assert [c.tipo for c in v.citas] == ["considerando", "articulo"]
    assert v.afirmaciones[0].citas == [1, 2]


def test_todo_descartado_deja_la_verificacion_vacia():
    v = _verificar(("A.", ["x"]), ("B.", ["rct-27"]), ("C.", []))
    assert v.vacia
    assert v.afirmaciones_descartadas == 3


def test_numeracion_por_orden_de_aparicion_y_datos_desde_la_bd():
    v = _verificar(
        ("Primera.", ["anx-III-sec-1"]),
        ("Segunda.", ["art-5-ap-1", "anx-III-sec-1"]),
    )
    assert [(c.n, c.id) for c in v.citas] == [(1, "anx-III-sec-1"), (2, "art-5-ap-1")]
    assert v.afirmaciones[0].citas == [1]
    assert v.afirmaciones[1].citas == [1, 2]
    assert v.citas[0].cita == "CITA DE anx-III-sec-1"
    assert v.citas[0].url == "https://eur-lex.example/anx-III-sec-1"
    assert v.citas[0].tipo == "anexo"


def test_ids_duplicados_cuentan_una_vez():
    v = _verificar(("X.", ["art-5-ap-1", "art-5-ap-1"]))
    assert v.afirmaciones[0].citas == [1]
    assert len(v.citas) == 1


def test_se_quitan_marcadores_escritos_por_el_modelo():
    v = _verificar(("Está prohibido [3] y [1, 2].", ["art-5-ap-1"]))
    assert v.afirmaciones[0].texto == "Está prohibido y."


def test_texto_vacio_tras_limpiar_se_descarta():
    v = _verificar(("[1]", ["art-5-ap-1"]))
    assert v.vacia


def test_sin_informacion_del_modelo_ignora_las_afirmaciones():
    v = _verificar(("Algo.", ["art-5-ap-1"]), sin_informacion=True)
    assert v.vacia
    assert v.afirmaciones_descartadas == 0


# --- cita literal ---

# Texto con los caracteres que complican la comparación: comillas angulares, raya, guion blando
# dentro de una palabra y espacio fino (U+202F) entre palabras.
OFICIAL = (
    "1. Los Estados miembros proporcionarán a las pymes un acceso prioritario a los espacios "
    "controlados de pruebas, siempre que cumplan las condiciones de admi\u00adsibilidad — en "
    "su caso, con\u202fla «ayuda» de la Oficina de IA."
)
ART = frag("art-62-ap-1", texto=OFICIAL)
OTRO = frag("art-60-ap-1", texto="Los proveedores podrán realizar pruebas en condiciones reales.")
RCT = frag(
    "rct-9", "considerando", texto="Conviene que los proveedores puedan probar sus sistemas."
)


def _v(cita, ids=("art-62-ap-1",), enviados=(ART, OTRO, RCT)):
    s = SalidaModelo.model_validate(salida(("Afirmación.", list(ids), cita)))
    return verificar_citas(s, list(enviados))


def test_cita_exacta_se_acepta_y_el_tramo_sale_del_texto_de_la_bd():
    v = _v("un acceso prioritario a los espacios controlados de pruebas")
    a = v.afirmaciones[0]
    assert a.cita_literal.texto == "un acceso prioritario a los espacios controlados de pruebas"
    assert a.cita_literal.cita == 1 and a.citas == [1]


@pytest.mark.parametrize(
    "cita",
    [
        "UN ACCESO PRIORITARIO A LOS ESPACIOS CONTROLADOS",  # mayúsculas
        "acceso   prioritario\na los espacios controlados",  # espacios y saltos
        "acceso prioritario a los espacios controlados de pruebas siempre que cumplan",  # coma
        "las condiciones de admisibilidad - en su caso, con la",  # guion blando, raya ≠ guion
        'en su caso, con la "ayuda" de la Oficina',  # U+202F y comillas distintas
        "en su caso, con\u00a0la “ayuda” de la Oficina",  # NBSP y comillas tipográficas
        "acceso prioritario a los espacios\u200bcontrolados",  # ZWSP separa palabras
    ],
)
def test_normalizacion_tolera_formato_pero_no_palabras(cita):
    v = _v(cita)
    assert not v.vacia, v.descartes


def test_el_tramo_devuelto_conserva_los_caracteres_originales():
    v = _v('en su caso, con la "ayuda" de la Oficina')
    assert v.afirmaciones[0].cita_literal.texto == "en su caso, con\u202fla «ayuda» de la Oficina"


@pytest.mark.parametrize(
    "cita",
    [
        "Los Estados miembros podrán proporcionar a las pymes un acceso",  # modal cambiado
        "Los Estados miembros proporcionarán a las empresas un acceso prioritario",  # sinónimo
        "un acceso prioritario a los espacios de pruebas controlados",  # orden cambiado
        "un acceso prioritário a los espacios controlados de pruebas",  # tilde añadida
        "siempre que cumplan las condiciones en su caso con la ayuda",  # palabra omitida
    ],
)
def test_parafrasis_se_rechaza(cita):
    v = _v(cita)
    assert v.vacia
    assert v.descartes[0].motivo == "no_coincide"


def test_tildes_estrictas():
    sin_tilde = frag("art-1", texto="El proveedor podrá notificar el incidente a la autoridad.")
    v = _v("El proveedor podra notificar el incidente a", ids=["art-1"], enviados=[sin_tilde])
    assert v.vacia and v.descartes[0].motivo == "no_coincide"


@pytest.mark.parametrize(
    "cita",
    [
        "un acceso prioritario … espacios controlados de pruebas",
        "un acceso prioritario ... espacios controlados de pruebas",
        "un acceso prioritario [...] espacios controlados de pruebas",
    ],
)
def test_elision_se_rechaza_con_motivo_propio(cita):
    v = _v(cita)
    assert v.vacia and v.descartes[0].motivo == "elision"


def test_limites_de_longitud():
    palabras = OFICIAL.replace(",", "").split()[1:]  # sin el «1.»
    justa = " ".join(palabras[:CITA_MIN_PALABRAS])
    corta = " ".join(palabras[: CITA_MIN_PALABRAS - 1])
    assert not _v(justa).vacia
    assert _v(corta).descartes[0].motivo == "longitud"
    largo = frag("art-1", texto=" ".join(f"p{i}" for i in range(CITA_MAX_PALABRAS + 20)))
    cita_max = " ".join(f"p{i}" for i in range(CITA_MAX_PALABRAS))
    cita_larga = " ".join(f"p{i}" for i in range(CITA_MAX_PALABRAS + 1))
    assert not _v(cita_max, ids=["art-1"], enviados=[largo]).vacia
    assert _v(cita_larga, ids=["art-1"], enviados=[largo]).descartes[0].motivo == "longitud"


@pytest.mark.parametrize("cita", ["", "   "])
def test_sin_cita_se_descarta(cita):
    v = _v(cita)
    assert v.vacia and v.descartes[0].motivo == "sin_cita"


def test_cita_en_un_considerando_no_respalda():
    v = _v("Conviene que los proveedores puedan probar sus", ids=["art-62-ap-1", "rct-9"])
    assert v.vacia and v.descartes[0].motivo == "cita_en_considerando"


def test_correccion_de_id_si_la_cita_esta_en_un_unico_fragmento_enviado():
    # Cita art-62 pero la cita literal es de art-60 (enviado, no citado): se añade art-60.
    v = _v("Los proveedores podrán realizar pruebas en condiciones")
    assert v.ids_corregidos == 1
    a = v.afirmaciones[0]
    assert [c.id for c in v.citas] == ["art-62-ap-1", "art-60-ap-1"]
    assert a.citas == [1, 2] and a.cita_literal.cita == 2


def test_sin_correccion_si_la_cita_aparece_en_varios_fragmentos():
    gemelo = frag("art-61-ap-1", texto=OTRO.texto)
    v = _v("Los proveedores podrán realizar pruebas en condiciones", enviados=[ART, OTRO, gemelo])
    assert v.vacia and v.ids_corregidos == 0
    assert v.descartes[0].motivo == "ambigua"


def test_sin_correccion_si_la_cita_no_esta_en_los_enviados():
    no_enviado = "Los proveedores podrán realizar pruebas en condiciones"
    v = _v(no_enviado, enviados=[ART, RCT])
    assert v.vacia and v.descartes[0].motivo == "no_coincide"


def test_la_cita_se_busca_primero_en_los_fragmentos_citados():
    # Aparece en el citado y en otro enviado: vale la del citado, sin corrección ni ambigüedad.
    gemelo = frag("art-61-ap-1", texto=OTRO.texto)
    v = _v(
        "Los proveedores podrán realizar pruebas en condiciones",
        ids=["art-60-ap-1"],
        enviados=[OTRO, gemelo],
    )
    assert not v.vacia and v.ids_corregidos == 0
    assert [c.id for c in v.citas] == ["art-60-ap-1"]


def test_vaciada_por_cita_solo_si_todos_los_descartes_son_de_cita():
    s = SalidaModelo.model_validate(salida(("A.", ["art-5-ap-1"], "no está en ningún sitio aquí")))
    v = verificar_citas(s, ENVIADOS)
    assert v.vaciada_por_cita and v.descartes[0].motivo in MOTIVOS_CITA
    s = SalidaModelo.model_validate(
        salida(("A.", ["art-5-ap-1"], "no está en ningún sitio aquí"), ("B.", ["art-999"]))
    )
    assert not verificar_citas(s, ENVIADOS).vaciada_por_cita  # uno es por ids


def test_descartes_guardan_texto_ids_cita_y_motivo():
    v = _verificar(("Inventada.", ["art-999"]))
    d = v.descartes[0]
    assert (d.texto, d.fragmentos, d.cita_literal, d.motivo) == (
        "Inventada.",
        ["art-999"],
        CITA,
        "ids",
    )


def test_normalizar_y_buscar_cita_marcas_combinantes():
    # «á» descompuesta (a + U+0301) en el fragmento equivale a «á» compuesta en la cita.
    f = normalizar("El proveedor podra\u0301 notificar")
    assert f.palabras == ("el", "proveedor", "podrá", "notificar")
    assert buscar_cita(normalizar("podrá notificar"), f) == (13, 29)
