"""Combinación de varias búsquedas (pregunta original + reformulaciones) en una sola recuperación.

Función pura, compartida por el pipeline y por el eval para que este mida lo que ocurre en
producción. La similitud de un fragmento es la MÁXIMA que obtuvo en cualquiera de las consultas.
"""

from collections.abc import Sequence

from app.rag.recuperacion import Fragmento, Recuperacion


def _maximos(listas: Sequence[Sequence[Fragmento]]) -> dict[str, Fragmento]:
    """Un fragmento por id, con la similitud máxima (conserva el orden de primera aparición)."""
    mejores: dict[str, Fragmento] = {}
    for lista in listas:
        for f in lista:
            actual = mejores.get(f.id)
            if actual is None or f.similitud > actual.similitud:
                mejores[f.id] = f
    return mejores


def combinar(
    recuperaciones: Sequence[Recuperacion],
    k_articulos: int,
    k_considerandos: int,
    reservados: int = 0,
) -> Recuperacion:
    """Fusiona las recuperaciones (la primera es la de la pregunta original).

    Artículos/anexos y considerandos: similitud máxima por fragmento, orden por similitud
    descendente y recorte a `k_articulos` / `k_considerandos`.

    Con `reservados > 0` (variante «reserva»), los `reservados` primeros puestos de los
    artículos/anexos son siempre los mejores de la búsqueda ORIGINAL (por su similitud en ella) y
    los restantes los rellena la combinación. El resultado queda ordenado por similitud.
    """
    if not recuperaciones:
        return Recuperacion()
    mejores = _maximos([r.citables for r in recuperaciones])
    por_similitud = sorted(mejores.values(), key=lambda f: -f.similitud)
    elegidos = por_similitud[:k_articulos]
    if reservados > 0:
        originales = sorted(recuperaciones[0].citables, key=lambda f: -f.similitud)
        fijos = [f.id for f in originales[: min(reservados, k_articulos)]]
        resto = [f for f in por_similitud if f.id not in fijos]
        elegidos = [mejores[i] for i in fijos] + resto[: k_articulos - len(fijos)]
        elegidos.sort(key=lambda f: -f.similitud)
    considerandos = sorted(
        _maximos([r.considerandos for r in recuperaciones]).values(), key=lambda f: -f.similitud
    )[:k_considerandos]
    return Recuperacion(elegidos, considerandos)
