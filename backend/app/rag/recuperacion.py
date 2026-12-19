"""Recuperación de fragmentos: dos búsquedas (citables y considerandos) en una conexión."""

from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from typing import Protocol

import psycopg
from pgvector import Vector

from app.config import settings
from app.db import conectar

TIPOS_CITABLES = ("articulo", "anexo")


@dataclass(frozen=True)
class Fragmento:
    id: str
    tipo: str
    cita: str
    url_fuente: str
    texto: str
    similitud: float
    numero: str = ""
    apartado: str | None = None
    titulo_articulo: str | None = None
    capitulo: str | None = None
    # De dónde viene en el contexto: "busqueda" (recuperado), "glosario" o "remision".
    origen: str = "busqueda"

    @property
    def citable(self) -> bool:
        return self.tipo in TIPOS_CITABLES


@dataclass
class Recuperacion:
    citables: list[Fragmento] = field(default_factory=list)  # artículos y anexos
    considerandos: list[Fragmento] = field(default_factory=list)

    @property
    def similitud_max(self) -> float:
        """Mejor similitud entre artículos/anexos (0.0 si no hay resultados)."""
        return max((f.similitud for f in self.citables), default=0.0)


class Buscador(Protocol):
    def buscar(
        self, vector: list[float], k_articulos: int, k_considerandos: int
    ) -> Recuperacion: ...

    def sesion(self) -> AbstractContextManager["Buscador"]:
        """Buscador que reutiliza UNA conexión para todas las búsquedas de una pregunta."""
        ...


_SQL = """
    select id, tipo, numero, apartado, titulo_articulo, capitulo, texto, cita, url_fuente,
           similitud
    from buscar_fragmentos(%s::vector, %s, %s::text[])
"""


_SQL_CON_HIJOS = _SQL.replace("buscar_fragmentos(", "buscar_fragmentos_con_hijos(")


class BuscadorPostgres:
    """Usa la función SQL `buscar_fragmentos` de Neon (pgvector, similitud coseno).

    Con `small_to_big=True` los artículos/anexos se buscan con
    `buscar_fragmentos_con_hijos` (migración 002): la similitud de un fragmento es el máximo
    entre él y sus subfragmentos (letras) y siempre se devuelve el fragmento padre completo.
    Los considerandos no tienen subfragmentos y usan siempre la función normal.
    """

    def __init__(self, small_to_big: bool | None = None) -> None:
        if small_to_big is None:
            small_to_big = settings.busqueda_small_to_big
        self._sql_citables = _SQL_CON_HIJOS if small_to_big else _SQL

    def buscar(self, vector: list[float], k_articulos: int, k_considerandos: int) -> Recuperacion:
        with conectar() as conn:
            return self._buscar(conn, vector, k_articulos, k_considerandos)

    @contextmanager
    def sesion(self):
        """Abre una sola conexión y devuelve un buscador que la reutiliza (se cierra al salir)."""
        with conectar() as conn:
            yield _BuscadorConConexion(self, conn)

    def _buscar(
        self, conn: psycopg.Connection, vector: list[float], k_articulos: int, k_considerandos: int
    ) -> Recuperacion:
        citables = conn.execute(
            self._sql_citables, (Vector(vector), k_articulos, list(TIPOS_CITABLES))
        )
        citables = [self._fila(f) for f in citables.fetchall()]
        considerandos = conn.execute(_SQL, (Vector(vector), k_considerandos, ["considerando"]))
        considerandos = [self._fila(f) for f in considerandos.fetchall()]
        return Recuperacion(citables, considerandos)

    @staticmethod
    def _fila(f: tuple) -> Fragmento:
        id_, tipo, numero, apartado, titulo, capitulo, texto, cita, url, similitud = f
        return Fragmento(
            id=id_,
            tipo=tipo,
            cita=cita,
            url_fuente=url,
            texto=texto,
            similitud=float(similitud),
            numero=numero,
            apartado=apartado,
            titulo_articulo=titulo,
            capitulo=capitulo,
        )


class _BuscadorConConexion:
    """Buscador ligado a una conexión ya abierta (la que gestiona `BuscadorPostgres.sesion`)."""

    def __init__(self, buscador: BuscadorPostgres, conn: psycopg.Connection) -> None:
        self._buscador = buscador
        self._conn = conn

    def buscar(self, vector: list[float], k_articulos: int, k_considerandos: int) -> Recuperacion:
        return self._buscador._buscar(self._conn, vector, k_articulos, k_considerandos)

    @contextmanager
    def sesion(self):
        yield self  # ya estamos dentro de una sesión: se reutiliza la misma conexión
