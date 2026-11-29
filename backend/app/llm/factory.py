"""Construye el LLM real a partir de la configuración (.env)."""

from app.config import settings
from app.llm.base import LLMError
from app.llm.cloudflare import CloudflareLLM

TIMEOUT_REESCRITURA = 20.0  # la reescritura es opcional: mejor degradar que esperar


def _comprobar_credenciales() -> None:
    if not settings.cloudflare_account_id or not settings.cloudflare_api_token:
        raise LLMError(
            "Faltan CLOUDFLARE_ACCOUNT_ID y/o CLOUDFLARE_API_TOKEN (rellénalas en el .env "
            "de la raíz del repo)."
        )


def crear_llm_reescritura() -> CloudflareLLM:
    """LLM de la reescritura de consultas: otro modelo (REESCRITURA_MODEL), temperatura 0 y
    pocos tokens. Sin `reasoning_effort` salvo que se configure (Qwen3 no lo usa)."""
    _comprobar_credenciales()
    return CloudflareLLM(
        settings.cloudflare_account_id,
        settings.cloudflare_api_token,
        settings.reescritura_model,
        max_tokens=settings.reescritura_max_tokens,
        temperature=0.0,
        reasoning_effort=settings.reescritura_reasoning_effort,
        timeout=TIMEOUT_REESCRITURA,
    )


def chat_template_kwargs_juez(modelo: str) -> dict[str, bool] | None:
    """Gemma 4 trae el razonamiento activado y se lo come todo `max_tokens`: la documentación de
    Workers AI lo desactiva con `chat_template_kwargs.enable_thinking=false`. Solo para Gemma."""
    return {"enable_thinking": False} if "gemma" in modelo.casefold() else None


def crear_llm_juez(modelo: str | None = None) -> CloudflareLLM:
    """LLM del juez de fundamentación (evals): temperatura 0, sin `reasoning_effort` y con
    `response_format` solo si `JUEZ_ENVIAR_ESQUEMA` (por defecto no: el prompt describe el JSON)."""
    _comprobar_credenciales()
    return CloudflareLLM(
        settings.cloudflare_account_id,
        settings.cloudflare_api_token,
        modelo or settings.juez_model,
        max_tokens=settings.juez_max_tokens,
        temperature=0.0,
        reasoning_effort=None,
        enviar_esquema=settings.juez_enviar_esquema,
        chat_template_kwargs=chat_template_kwargs_juez(modelo or settings.juez_model),
    )


def crear_reescritor():
    from app.rag.reescritura import Reescritor

    return Reescritor(
        crear_llm_reescritura(),
        no_think=settings.reescritura_no_think,
        max_reformulaciones=settings.reescritura_max_reformulaciones,
    )


def crear_llm() -> CloudflareLLM:
    _comprobar_credenciales()
    return CloudflareLLM(
        settings.cloudflare_account_id,
        settings.cloudflare_api_token,
        settings.llm_model,
        max_tokens=settings.llm_max_tokens,
        temperature=settings.llm_temperature,
        reasoning_effort=settings.llm_reasoning_effort,
    )
