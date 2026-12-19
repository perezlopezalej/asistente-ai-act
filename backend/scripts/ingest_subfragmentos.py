"""Trocea por letras los apartados largos de chunks.jsonl, embebe los subfragmentos y los sube.

Idempotente (mismo patrón que embed_and_upload.py): se salta los subfragmentos cuyo hash
(texto embebido + modelo) no ha cambiado. Requiere la migración 002 y los fragmentos padre
ya cargados (embed_and_upload.py). No borra: avisa de los subfragmentos huérfanos.

Uso (desde backend/): uv run python scripts/ingest_subfragmentos.py
"""

import sys
from pathlib import Path

from pgvector import Vector

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

from app.db import conectar  # noqa: E402
from app.embeddings.factory import crear_embedder  # noqa: E402
from app.embeddings.texto import calcular_hash  # noqa: E402
from app.ingest.chunks import leer_chunks  # noqa: E402
from app.ingest.subfragmentos import trocear  # noqa: E402

CHUNKS = RAIZ / "data" / "processed" / "chunks.jsonl"
LOTE = 64

UPSERT = """
insert into subfragmentos (
    id, padre_id, letra, texto, embedding, modelo_embedding, hash_contenido
) values (%s, %s, %s, %s, %s, %s, %s)
on conflict (id) do update set
    padre_id = excluded.padre_id,
    letra = excluded.letra,
    texto = excluded.texto,
    embedding = excluded.embedding,
    modelo_embedding = excluded.modelo_embedding,
    hash_contenido = excluded.hash_contenido,
    updated_at = now()
"""


def main() -> None:
    embedder = crear_embedder()
    modelo = embedder.model
    subs = [s for fr in leer_chunks(CHUNKS) for s in trocear(fr)]
    padres = len({s.padre_id for s in subs})
    print(f"{len(subs)} subfragmentos de {padres} fragmentos; modelo {modelo}")

    with conectar() as conn:
        existentes = dict(conn.execute("select id, hash_contenido from subfragmentos").fetchall())

        pendientes = []  # (subfragmento, hash)
        nuevos = actualizados = saltados = 0
        for s in subs:
            h = calcular_hash(s.texto_embebido, modelo)
            if s.id not in existentes:
                nuevos += 1
            elif existentes[s.id] != h:
                actualizados += 1
            else:
                saltados += 1
                continue
            pendientes.append((s, h))
        print(f"Nuevos: {nuevos} · a actualizar: {actualizados} · sin cambios: {saltados}")

        subidos = 0
        for i in range(0, len(pendientes), LOTE):
            tanda = pendientes[i : i + LOTE]
            vectores = embedder.embed_documents([s.texto_embebido for s, _ in tanda])
            filas = [
                (s.id, s.padre_id, s.letra, s.texto, Vector(v), modelo, h)
                for (s, h), v in zip(tanda, vectores, strict=True)
            ]
            with conn.cursor() as cur:
                cur.executemany(UPSERT, filas)
            subidos += len(tanda)
            print(f"  progreso: {subidos}/{len(pendientes)}", flush=True)

        huerfanos = sorted(set(existentes) - {s.id for s in subs})

    print("\nResumen")
    print(f"  nuevos:       {nuevos}")
    print(f"  actualizados: {actualizados}")
    print(f"  sin cambios:  {saltados}")
    if huerfanos:
        print(f"  AVISO: en la base de datos pero ya no generados (no se borran): {len(huerfanos)}")
        print(f"    {', '.join(huerfanos[:10])}{' …' if len(huerfanos) > 10 else ''}")


if __name__ == "__main__":
    main()
