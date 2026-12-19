"""Utilidades compartidas por los tests del pipeline RAG (sin red ni base de datos)."""

from app.rag.recuperacion import Fragmento, Recuperacion

# Texto por defecto de los fragmentos falsos y una cita literal válida dentro de él (6+ palabras):
# así las salidas falsas del LLM pasan la verificación de `cita_literal` sin repetirla en cada test.
TEXTO = "Los proveedores de sistemas de IA de alto riesgo adoptarán las medidas necesarias."
CITA = "sistemas de IA de alto riesgo adoptarán"


def frag(id_: str, tipo: str = "articulo", similitud: float = 0.8, texto: str = TEXTO) -> Fragmento:
    return Fragmento(
        id=id_,
        tipo=tipo,
        cita=f"CITA DE {id_}",
        url_fuente=f"https://eur-lex.example/{id_}",
        texto=texto,
        similitud=similitud,
    )


def recuperacion_basica() -> Recuperacion:
    return Recuperacion(
        citables=[frag("art-5-ap-1", similitud=0.82), frag("art-6-ap-1", similitud=0.70)],
        considerandos=[frag("rct-27", "considerando", similitud=0.66)],
    )


def salida(*afirmaciones: tuple, sin_informacion: bool = False) -> dict:
    """Salida del modelo. Cada afirmación es `(texto, ids)` (cita literal = `CITA`) o
    `(texto, ids, cita_literal)`."""
    return {
        "sin_informacion": sin_informacion,
        "afirmaciones": [
            {"texto": a[0], "fragmentos": a[1], "cita_literal": a[2] if len(a) > 2 else CITA}
            for a in afirmaciones
        ],
    }


def cargar_script_evals(nombre: str):
    """Importa `evals/<nombre>.py` (que no es un paquete) una sola vez y lo registra en
    `sys.modules`, de modo que `import <nombre>` dentro de otro script reciba el mismo módulo."""
    import importlib.util
    import sys
    from pathlib import Path

    if nombre in sys.modules:
        return sys.modules[nombre]
    raiz = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(nombre, raiz / "evals" / f"{nombre}.py")
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo
