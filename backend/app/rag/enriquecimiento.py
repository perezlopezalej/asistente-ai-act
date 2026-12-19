"""Fragmentos que se añaden al contexto además de los recuperados (glosario y remisiones).

Único punto de entrada, usado por el pipeline y por el eval, para que el eval mida
exactamente lo que ocurre en producción.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import lru_cache

from app.rag.corpus import corpus_por_defecto
from app.rag.glosario import Glosario, Termino
from app.rag.recuperacion import Fragmento
from app.rag.remisiones import Remisiones, cargar_aristas


@dataclass
class OpcionesEnriquecimiento:
    glosario: bool = False
    remisiones_adelante: bool = False
    remisiones_atras: bool = False
    glosario_max: int = 3
    remisiones_max: int = 4
    # Definiciones que pueden venir SOLO de las reformulaciones (reescritura de consultas).
    glosario_reformulaciones_max: int = 1

    @property
    def activo(self) -> bool:
        return self.glosario or self.remisiones_adelante or self.remisiones_atras


@lru_cache(maxsize=1)
def glosario_por_defecto() -> Glosario:
    return Glosario(corpus_por_defecto())


@lru_cache(maxsize=1)
def remisiones_por_defecto() -> Remisiones:
    return Remisiones(cargar_aristas(), corpus_por_defecto())


def glosario_detectado(
    pregunta: str, reformulaciones: Sequence[str] = (), glosario: Glosario | None = None
) -> tuple[list[Termino], list[Termino]]:
    """(términos de la pregunta original, términos que SOLO aparecen en las reformulaciones).

    Los de las reformulaciones excluyen los ya detectados en la original (incluidos los que el
    tope `glosario_max` deja fuera: no se cuelan por esta vía) y no se repiten entre sí.
    """
    glosario = glosario or glosario_por_defecto()
    originales = glosario.detectar(pregunta)
    vistos = {t.id_fragmento for t in originales}
    extra: list[Termino] = []
    for texto in reformulaciones:
        for t in glosario.detectar(texto):
            if t.id_fragmento not in vistos:
                vistos.add(t.id_fragmento)
                extra.append(t)
    return originales, extra


def complementar(
    citables: list[Fragmento],
    pregunta: str,
    opciones: OpcionesEnriquecimiento,
    corpus: dict[str, Fragmento] | None = None,
    glosario: Glosario | None = None,
    remisiones: Remisiones | None = None,
    reformulaciones: Sequence[str] = (),
) -> list[Fragmento]:
    """Fragmentos a añadir (con `origen` "glosario" o "remision"), sin repetir los ya presentes.

    Orden: definiciones del glosario; remisiones hacia delante; remisiones hacia atrás. Las
    remisiones parten de los fragmentos recuperados por similitud descendente.

    Glosario: primero los términos de la pregunta original (hasta `glosario_max`) y después,
    como máximo `glosario_reformulaciones_max` definiciones que solo salgan de las
    `reformulaciones` (la pregunta original siempre tiene prioridad).
    """
    if not opciones.activo:
        return []
    corpus = corpus if corpus is not None else corpus_por_defecto()
    presentes = {f.id for f in citables}
    anadidos: list[Fragmento] = []

    def meter(id_: str, origen: str) -> bool:
        if id_ in presentes or id_ not in corpus:
            return False
        presentes.add(id_)
        anadidos.append(replace(corpus[id_], origen=origen))
        return True

    if opciones.glosario:
        glosario = glosario or glosario_por_defecto()
        originales, extra = glosario_detectado(pregunta, reformulaciones, glosario)
        n = 0
        for termino in originales:  # de término más largo a más corto
            if n >= opciones.glosario_max:
                break
            n += meter(termino.id_fragmento, "glosario")
        n = 0
        for termino in extra:
            if n >= opciones.glosario_reformulaciones_max:
                break
            n += meter(termino.id_fragmento, "glosario")

    if opciones.remisiones_adelante or opciones.remisiones_atras:
        remisiones = remisiones or remisiones_por_defecto()
        por_similitud = sorted(citables, key=lambda f: -f.similitud)
        n = 0
        if opciones.remisiones_adelante:
            for x in por_similitud:
                for destino in remisiones.adelante(x.id):
                    if n < opciones.remisiones_max:
                        n += meter(destino, "remision")
        if opciones.remisiones_atras:
            for x in por_similitud:
                candidatos = remisiones.candidatos_atras(x.id)[:1]  # 1 por X: el más corto
                for c in candidatos:
                    if n < opciones.remisiones_max:
                        n += meter(c, "remision")
    return anadidos
