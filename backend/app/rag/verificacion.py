"""Verificación determinista de las citas del modelo (lo más crítico del sistema).

Nada de lo que el modelo diga sobre "dónde" está una afirmación se acepta sin comprobarlo:
los ids deben ser de fragmentos que enviamos, cada afirmación necesita al menos un
artículo/anexo, y la cita legible, el tipo y la url salen siempre de la base de datos.

Además, cada afirmación trae una `cita_literal` que debe aparecer, como secuencia contigua de
palabras normalizadas, en un fragmento citable. OJO: una cita verificada prueba que la evidencia
EXISTE en el fragmento, NO que la afirmación la parafrasee fielmente (se puede citar «podrá
mostrar» y afirmar «debe poder»). La fidelidad solo la mide el etiquetado humano.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from app.rag.esquema import SalidaModelo
from app.rag.recuperacion import Fragmento
from app.schemas import AfirmacionOut, CitaLiteralOut, CitaOut

# Entra en la huella de la caché de las evaluaciones: súbela si cambia la lógica de verificación.
VERSION_VERIFICACION = 3
CITA_MIN_PALABRAS = 6
# El máximo existe para impedir citar el fragmento entero (verificación trivial), no por fidelidad.
CITA_MAX_PALABRAS = 80

# Motivos de descarte. Los de `MOTIVOS_CITA` se deben a la cita literal (y disparan el reintento).
MOTIVOS_CITA = frozenset(
    ("sin_cita", "elision", "longitud", "no_coincide", "ambigua", "cita_en_considerando")
)

# Marcadores tipo "[1]" o "[1, 2]" que el modelo haya escrito: no coincidirían con nuestra
# numeración, así que se quitan del texto.
_MARCADORES = re.compile(r"\s*\[\d+(?:\s*[,;–-]\s*\d+)*\]")
# Puntos suspensivos (la cita debe ser un tramo contiguo): «…», «...», «[…]», «(...)».
_ELISION = re.compile(r"…|\.\s*\.\s*\.")
_PALABRA = re.compile(r"[^\W_]+")
_ESPACIO_INVISIBLE = "​"  # zero-width space: SEPARA palabras (ver `limpiar_pregunta`)


@dataclass(frozen=True)
class TextoNormalizado:
    """Palabras normalizadas de un texto y, para cada una, su tramo [ini, fin) en el original."""

    palabras: tuple[str, ...]
    tramos: tuple[tuple[int, int], ...]


def normalizar(texto: str) -> TextoNormalizado:
    """NFKC (U+202F, U+00A0... → espacio; «…» → «...») y casefold por grupo «carácter base +
    marcas combinantes», se quitan los Cf (guion blando, ZWJ, BOM...; U+200B cuenta como espacio)
    y se parte en palabras `[^\\W_]+`: puntuación, comillas y guiones solo separan. Las tildes SE
    CONSERVAN («esta» ≠ «está»). Cada carácter normalizado recuerda su grupo de origen, para poder
    devolver el tramo exacto del texto original."""
    normal: list[str] = []
    origen: list[tuple[int, int]] = []
    i, n = 0, len(texto)
    while i < n:
        j = i + 1
        while j < n and unicodedata.category(texto[j]).startswith("M"):
            j += 1
        grupo = texto[i:j]
        if grupo == _ESPACIO_INVISIBLE:
            salida = " "
        elif unicodedata.category(grupo[0]) == "Cf":
            salida = ""
        else:
            salida = unicodedata.normalize("NFKC", grupo).casefold()
        for c in salida:
            normal.append(c)
            origen.append((i, j))
        i = j
    s = "".join(normal)
    palabras, tramos = [], []
    for m in _PALABRA.finditer(s):
        palabras.append(m.group())
        tramos.append((origen[m.start()][0], origen[m.end() - 1][1]))
    return TextoNormalizado(tuple(palabras), tuple(tramos))


def buscar_cita(cita: TextoNormalizado, fragmento: TextoNormalizado) -> tuple[int, int] | None:
    """Tramo [ini, fin) en el texto original del fragmento donde aparece la cita (secuencia
    contigua y en orden de palabras normalizadas), o None."""
    k = len(cita.palabras)
    if not k:
        return None
    primera = cita.palabras[0]
    p = fragmento.palabras
    for i in range(len(p) - k + 1):
        if p[i] == primera and p[i : i + k] == cita.palabras:
            return fragmento.tramos[i][0], fragmento.tramos[i + k - 1][1]
    return None


@dataclass
class Descarte:
    """Afirmación descartada (para evaluaciones y logs agregados; nunca se devuelve en la API)."""

    texto: str
    fragmentos: list[str]
    cita_literal: str
    motivo: str


@dataclass
class Verificacion:
    afirmaciones: list[AfirmacionOut] = field(default_factory=list)
    citas: list[CitaOut] = field(default_factory=list)
    descartes: list[Descarte] = field(default_factory=list)
    ids_descartados: int = 0
    ids_corregidos: int = 0  # ids añadidos porque la cita solo estaba en ese fragmento enviado

    @property
    def vacia(self) -> bool:
        return not self.afirmaciones

    @property
    def afirmaciones_descartadas(self) -> int:
        return len(self.descartes)

    @property
    def vaciada_por_cita(self) -> bool:
        """Todas las afirmaciones propuestas se descartaron por la cita literal."""
        return (
            self.vacia
            and bool(self.descartes)
            and all(d.motivo in MOTIVOS_CITA for d in self.descartes)
        )


@dataclass(frozen=True)
class _Origen:
    """De qué fragmento sale la cita literal, su tramo en el original y si hubo que añadir id."""

    id: str
    ini: int
    fin: int
    corregido: bool = False


def _localizar_cita(
    cita_literal: str,
    validos: list[str],
    por_id: dict[str, Fragmento],
    normalizados: dict[str, TextoNormalizado],
) -> _Origen | str:
    """`_Origen` si la cita se verifica; si no, el motivo de descarte."""
    if not cita_literal.strip():
        return "sin_cita"
    if _ELISION.search(cita_literal):
        return "elision"
    cita = normalizar(cita_literal)
    if not CITA_MIN_PALABRAS <= len(cita.palabras) <= CITA_MAX_PALABRAS:
        return "longitud"
    # 1) En uno de SUS fragmentos citables (el primero en el orden en que los citó).
    for i in validos:
        if por_id[i].citable and (tramo := buscar_cita(cita, normalizados[i])):
            return _Origen(i, *tramo)
    # 2) Corrección de id: solo si la cita aparece en UN ÚNICO fragmento enviado (de cualquier
    # tipo) y ese fragmento es citable.
    apariciones = [(i, t) for i, n in normalizados.items() if (t := buscar_cita(cita, n))]
    if not apariciones:
        return "no_coincide"
    if all(not por_id[i].citable for i, _ in apariciones):
        return "cita_en_considerando"
    if len(apariciones) > 1:
        return "ambigua"
    i, tramo = apariciones[0]
    return _Origen(i, *tramo, corregido=True)


def verificar_citas(salida: SalidaModelo, enviados: list[Fragmento]) -> Verificacion:
    por_id = {f.id: f for f in enviados}
    resultado = Verificacion()
    numeros: dict[str, int] = {}  # id -> n, por orden de primera aparición

    if salida.sin_informacion:
        return resultado  # se ignora cualquier afirmación que acompañe a la abstención

    normalizados: dict[str, TextoNormalizado] | None = None
    for afirmacion in salida.afirmaciones:
        ids = list(dict.fromkeys(afirmacion.fragmentos))  # sin duplicados, en orden
        validos = [i for i in ids if i in por_id]
        resultado.ids_descartados += len(ids) - len(validos)
        texto = _MARCADORES.sub("", afirmacion.texto).strip()

        origen: _Origen | str
        if not texto:
            origen = "texto_vacio"
        elif not validos:
            origen = "ids"
        elif not any(por_id[i].citable for i in validos):
            origen = "solo_considerando"
        else:
            if normalizados is None:
                normalizados = {f.id: normalizar(f.texto) for f in enviados}
            origen = _localizar_cita(afirmacion.cita_literal, validos, por_id, normalizados)
        if isinstance(origen, str):
            resultado.descartes.append(
                Descarte(afirmacion.texto, ids, afirmacion.cita_literal, origen)
            )
            continue
        if origen.corregido:
            validos.append(origen.id)
            resultado.ids_corregidos += 1

        for i in validos:
            if i not in numeros:
                numeros[i] = len(numeros) + 1
                f = por_id[i]
                resultado.citas.append(
                    CitaOut(n=numeros[i], id=f.id, cita=f.cita, tipo=f.tipo, url=f.url_fuente)
                )
        resultado.afirmaciones.append(
            AfirmacionOut(
                texto=texto,
                citas=sorted(numeros[i] for i in validos),
                cita_literal=CitaLiteralOut(
                    texto=por_id[origen.id].texto[origen.ini : origen.fin],
                    cita=numeros[origen.id],
                ),
            )
        )
    return resultado
