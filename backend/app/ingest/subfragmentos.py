"""Troceo de apartados largos por letras (small-to-big, experimento A de la fase 4c).

Los textos del corpus están aplanados: `"1. Quedan prohibidas…: a) la introducción…; b) …"`.
Un fragmento se trocea si tiene ≥ `MIN_CARACTERES` caracteres y ≥ `MIN_LETRAS` letras de
enumeración. Cada letra se convierte en un subfragmento con una cabecera de contexto
(artículo, apartado, letra y la entradilla de la lista). Los subfragmentos solo sirven para
BUSCAR: al recuperar uno se devuelve su fragmento padre completo.
"""

import re
from dataclasses import dataclass

from app.embeddings.texto import cabecera
from app.ingest.parser import Fragmento

MIN_CARACTERES = 1000
MIN_LETRAS = 3
MAX_ENTRADILLA = 300

# Marcador `x)` que no sea cola de otra palabra (`ii)`) ni vaya pegado a `)`.
_MARCADOR = re.compile(r"(?<![\w)])([a-z])\)\s")
# «… la letra c)», «… las letras b) y c)»: es una referencia, no el inicio de una letra.
_REFERENCIA_LETRA = re.compile(r"\bletras?\s*(?:[a-z]\)\s*(?:,|y|o|e)?\s*)*$")
_FIN_DE_FRASE = re.compile(r"\.\s+(?=[A-ZÁÉÍÓÚÑ¿¡])")
_LIMITE_FRASE = re.compile(r"(?<=\.)\s+(?=[A-ZÁÉÍÓÚÑ])")
_COLA = re.compile(r"[\s;,]+(?:y|o)?\s*$")


@dataclass(frozen=True)
class Subfragmento:
    id: str  # 'art-5-ap-1#c'
    padre_id: str
    letra: str
    texto: str  # texto original de la letra (sin cabecera)
    texto_embebido: str  # cabecera + entradilla + texto: lo que se embebe


@dataclass
class _Marca:
    letra: str
    inicio: int  # posición del marcador
    fin: int  # posición donde empieza el texto de la letra
    grupo: int


def _marcas(texto: str) -> list[_Marca]:
    """Letras en secuencia estricta a, b, c… Una `a)` tras «:» abre un grupo nuevo."""
    marcas: list[_Marca] = []
    esperada, grupo = "a", -1
    for m in _MARCADOR.finditer(texto):
        letra = m.group(1)
        antes = texto[: m.start()].rstrip()
        if _REFERENCIA_LETRA.search(antes):
            continue
        if letra == "a" and (esperada == "a" or antes.endswith(":")):
            grupo += 1
            esperada = "b"
        elif letra == esperada and not antes.endswith(":"):  # tras «:» es un subapartado (i)
            esperada = chr(ord(esperada) + 1)
        else:
            continue
        marcas.append(_Marca(letra, m.start(), m.end(), grupo))
    return marcas


def _entradilla(texto: str, hasta: int) -> str:
    """Última frase antes de la lista (p. ej. «Quedan prohibidas las siguientes prácticas:»)."""
    previo = texto[:hasta].strip()
    limites = list(_LIMITE_FRASE.finditer(previo))
    frase = previo[limites[-1].end() :] if limites else previo
    frase = re.sub(r"^\d+\.\s*", "", frase).strip()
    if len(frase) > MAX_ENTRADILLA:  # se conserva el final, que es el que enlaza con la lista
        frase = frase[-MAX_ENTRADILLA:]
        frase = "…" + frase[frase.find(" ") + 1 :]
    return frase


def _limpiar_cola(texto: str) -> str:
    return _COLA.sub("", texto).strip()


def trocear(fr: Fragmento) -> list[Subfragmento]:
    """Subfragmentos por letra de `fr`, o [] si no cumple el criterio de troceo."""
    if fr.tipo == "considerando" or len(fr.texto) < MIN_CARACTERES:
        return []
    marcas = _marcas(fr.texto)
    # Fin de cada letra: el inicio de la marca siguiente (o el final del texto).
    fines = {
        id(m): (marcas[k + 1].inicio if k + 1 < len(marcas) else len(fr.texto))
        for k, m in enumerate(marcas)
    }
    por_grupo: dict[int, list[_Marca]] = {}
    for m in marcas:
        por_grupo.setdefault(m.grupo, []).append(m)
    # Una `a)` suelta no es una lista: solo cuentan los grupos con al menos dos letras.
    validos = [g for g in por_grupo.values() if len(g) >= 2]
    if sum(len(g) for g in validos) < MIN_LETRAS:
        return []

    resultado: list[Subfragmento] = []
    cab = cabecera(fr)
    for g in validos:
        entradilla = _entradilla(fr.texto, g[0].inicio)
        for i, m in enumerate(g):
            cuerpo = fr.texto[m.fin : fines[id(m)]]
            if i == len(g) - 1:
                # La última letra no arrastra el párrafo que sigue a la lista.
                corte = _FIN_DE_FRASE.search(cuerpo)
                if corte:
                    cuerpo = cuerpo[: corte.start() + 1]
            cuerpo = _limpiar_cola(cuerpo)
            if not cuerpo:
                continue
            sufijo = m.letra if len(validos) == 1 else f"{m.letra}{m.grupo + 1}"
            resultado.append(
                Subfragmento(
                    id=f"{fr.id}#{sufijo}",
                    padre_id=fr.id,
                    letra=m.letra,
                    texto=cuerpo,
                    texto_embebido=f"{cab}, letra {m.letra}): {entradilla} {cuerpo}".strip(),
                )
            )
    return resultado
