"""Construye el pipeline real a partir de la configuración (.env).

Lo usan la API (`main.get_pipeline`) y las evaluaciones de extremo a extremo, para que midan
exactamente lo que se despliega.
"""

from app.config import settings
from app.embeddings.factory import crear_embedder
from app.llm.base import LLM
from app.llm.factory import crear_llm, crear_reescritor
from app.rag.pipeline import Pipeline
from app.rag.recuperacion import BuscadorPostgres


def crear_pipeline(llm: LLM | None = None, max_retries: int = 2) -> Pipeline:
    """`llm` permite envolver el LLM real (p. ej. con `LLMRegistrador`); `max_retries` bajo en
    el embedder: una petición web no debe esperar ~30 s."""
    if not (settings.cloudflare_account_id and settings.cloudflare_api_token):
        raise RuntimeError("Configuración incompleta: faltan credenciales de Cloudflare")
    if not settings.database_url:
        raise RuntimeError("Configuración incompleta: falta DATABASE_URL")
    reescritor = crear_reescritor() if settings.busqueda_reescritura else None
    return Pipeline(
        crear_embedder(max_retries=max_retries),
        BuscadorPostgres(),
        llm if llm is not None else crear_llm(),
        reescritor=reescritor,
    )
