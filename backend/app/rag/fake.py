"""Buscador falso para tests (sin base de datos)."""

from contextlib import contextmanager

from app.rag.recuperacion import Recuperacion


class FakeBuscador:
    """Devuelve la recuperación guionizada. Con una lista, cada llamada consume la siguiente
    (al agotarse se repite la última); `sesiones` cuenta cuántas veces se abrió una sesión."""

    def __init__(self, recuperacion: Recuperacion | list[Recuperacion]) -> None:
        self._recuperaciones = (
            list(recuperacion) if isinstance(recuperacion, list) else [recuperacion]
        )
        self.llamadas: list[tuple[int, int]] = []
        self.vectores: list[list[float]] = []
        self.sesiones = 0

    def buscar(self, vector: list[float], k_articulos: int, k_considerandos: int) -> Recuperacion:
        self.llamadas.append((k_articulos, k_considerandos))
        self.vectores.append(vector)
        return self._recuperaciones[min(len(self.llamadas), len(self._recuperaciones)) - 1]

    @contextmanager
    def sesion(self):
        self.sesiones += 1
        yield self
