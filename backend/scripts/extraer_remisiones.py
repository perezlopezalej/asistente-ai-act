"""Extrae las remisiones explícitas del texto legal a data/processed/remisiones.json.

Local y determinista (sin red). Imprime estadísticas y, para el anexo III, los candidatos
«hacia atrás» (C2) con el elegido marcado, para poder revisar la heurística.

Uso (desde backend/): uv run python scripts/extraer_remisiones.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

from app.rag.corpus import cargar_corpus  # noqa: E402
from app.rag.remisiones import (  # noqa: E402
    REMISIONES_JSON,
    Remisiones,
    extraer_aristas,
    guardar_aristas,
    informe_atras,
)


def main() -> None:
    corpus = cargar_corpus()
    aristas = extraer_aristas(corpus)
    guardar_aristas(aristas)
    precisas = sum(1 for a in aristas if len(a.destinos) == 1)
    print(f"{len(aristas)} aristas ({precisas} a un único fragmento) -> {REMISIONES_JSON.name}")
    rem = Remisiones(aristas, corpus)
    print("\nCandidatos hacia atrás para el anexo III (en negrita, el elegido):")
    print("\n".join(informe_atras(rem, [i for i in corpus if i.startswith("anx-III-")])))


if __name__ == "__main__":
    main()
