"""Glosario (experimento B): detecta en la pregunta los términos definidos en el artículo 3.

Los términos son los que van entre «» en cada `art-3-ap-N`. La detección no distingue
mayúsculas ni tildes y admite singular/plural. Un término más largo «consume» su tramo, de
modo que «riesgo sistémico» no dispara también «riesgo»; «alto riesgo» consume su tramo
porque en el Reglamento es un concepto propio, no el «riesgo» definido en el art. 3.
"""

import re
import unicodedata
from dataclasses import dataclass

from app.rag.recuperacion import Fragmento

_TERMINO = re.compile(r"«([^»]+)»")
_PREPOSICIONES = {"de", "del", "en", "para", "por", "con", "a", "al", "sobre", "sin", "y", "o"}
# Frases que contienen un término pero no lo usan en su sentido definido («riesgo», art. 3.2).
FRASES_CONSUMIDAS = ("alto riesgo",)


def normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFD", texto.casefold())
    sin_tildes = "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sin_tildes).strip()


def _plural(palabra: str) -> str:
    if palabra.endswith("s"):  # ya plural (datos, especiales) o invariable
        return palabra
    if palabra.endswith("z"):
        return palabra[:-1] + "ces"
    if palabra.endswith(("a", "e", "i", "o", "u")):
        return palabra + "s"
    return palabra + "es"  # consonante: autoridad -> autoridades, introduccion -> introducciones


def _singular(palabra: str) -> str:
    if palabra.endswith("ces"):
        return palabra[:-3] + "z"
    if palabra.endswith(("ones", "ades", "ores", "ales")):
        return palabra[:-2]
    if palabra.endswith("s") and len(palabra) > 3:
        return palabra[:-1]
    return palabra


def _variar(termino: str, f) -> str:
    """Aplica `f` al sintagma nominal inicial (hasta la primera preposición), salvo adverbios."""
    palabras = termino.split(" ")
    for i, p in enumerate(palabras):
        if p in _PREPOSICIONES:
            break
        if not p.endswith("mente"):
            palabras[i] = f(p)
    return " ".join(palabras)


def variantes(termino: str) -> set[str]:
    """Término normalizado + singular + plural. Ej.: «sistema de IA» -> «sistemas de ia»."""
    t = normalizar(termino)
    return {t, _variar(t, _plural), _variar(t, _singular)}


@dataclass(frozen=True)
class Termino:
    termino: str  # tal cual en el art. 3
    id_fragmento: str
    patron: re.Pattern


class Glosario:
    def __init__(self, corpus: dict[str, Fragmento]) -> None:
        terminos = []
        for f in corpus.values():
            if not f.id.startswith("art-3-ap-"):
                continue
            m = _TERMINO.search(f.texto)
            if not m:
                continue
            alternativas = sorted(variantes(m.group(1)), key=len, reverse=True)
            patron = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, alternativas)) + r")(?!\w)")
            terminos.append(Termino(m.group(1), f.id, patron))
        # Más largos primero: consumen su tramo antes de que lo vean los más cortos.
        self._terminos = sorted(terminos, key=lambda t: -len(t.termino))

    def __len__(self) -> int:
        return len(self._terminos)

    def detectar(self, pregunta: str) -> list[Termino]:
        """Términos presentes en la pregunta, de más largo a más corto."""
        texto = normalizar(pregunta)
        for frase in map(normalizar, FRASES_CONSUMIDAS):
            texto = texto.replace(frase, "·" * len(frase))
        encontrados = []
        for t in self._terminos:
            if t.patron.search(texto):
                encontrados.append(t)
                texto = t.patron.sub(lambda m: "·" * len(m.group(0)), texto)
        return encontrados
