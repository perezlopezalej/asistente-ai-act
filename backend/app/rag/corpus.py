"""Corpus local (data/processed/chunks.jsonl) para el glosario y las remisiones.

Es el mismo fichero con el que se ingesta Neon, así que no hace falta ninguna consulta extra.
"""

from functools import lru_cache
from pathlib import Path

from app.config import RAIZ
from app.ingest.chunks import leer_chunks
from app.rag.recuperacion import Fragmento

CHUNKS = RAIZ / "data" / "processed" / "chunks.jsonl"


def cargar_corpus(ruta: Path = CHUNKS) -> dict[str, Fragmento]:
    """id -> Fragmento (sin similitud: 0.0). Solo artículos y anexos (lo citable)."""
    return {
        f.id: Fragmento(
            id=f.id,
            tipo=f.tipo,
            cita=f.cita,
            url_fuente=f.url_fuente,
            texto=f.texto,
            similitud=0.0,
            numero=f.numero,
            apartado=f.apartado,
            titulo_articulo=f.titulo_articulo,
            capitulo=f.capitulo,
        )
        for f in leer_chunks(ruta)
        if f.tipo != "considerando"
    }


@lru_cache(maxsize=1)
def corpus_por_defecto() -> dict[str, Fragmento]:
    return cargar_corpus()
