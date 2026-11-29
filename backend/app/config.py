from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# El .env vive en la raíz del repo (ver README); ruta absoluta para que funcione
# se ejecute desde backend/ o desde cualquier otro directorio.
RAIZ = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")

    cloudflare_account_id: str | None = None
    cloudflare_api_token: str | None = None
    embedding_model: str = "@cf/baai/bge-m3"
    database_url: str | None = None

    # Generación (Cloudflare Workers AI, misma cuenta y token que los embeddings)
    llm_model: str = "@cf/openai/gpt-oss-120b"
    llm_max_tokens: int = 3000
    llm_reasoning_effort: str = "low"
    llm_temperature: float = 0.1

    # Recuperación y abstención
    # Calibrado en la fase 4b: con 0.46 hay 0 rechazos injustos y 9 aceptaciones, igual que con
    # 0.48 pero sin rechazar g-022; g-038 está en 0.459, así que 0.45 deja margen. La barrera 1
    # solo filtra lo evidente: las distribuciones se solapan (con respuesta 0.464-0.806,
    # sin respuesta 0.257-0.605).
    umbral_similitud: float = 0.45
    k_articulos: int = 5
    k_considerandos: int = 2
    presupuesto_contexto_caracteres: int = 10000

    # Mejoras de búsqueda (fase 4c, ADR 004): A+B+C activadas. A requiere la migración 002 y
    # la ingesta de subfragmentos. C = remisiones hacia delante (C1) y hacia atrás (C2).
    busqueda_small_to_big: bool = True
    busqueda_glosario: bool = True
    busqueda_remisiones_adelante: bool = True
    busqueda_remisiones_atras: bool = True
    glosario_max: int = 3
    remisiones_max: int = 4
    # Con reescritura: máximo de definiciones del glosario que pueden venir SOLO de las
    # reformulaciones (las de la pregunta original siguen limitadas por `glosario_max`).
    glosario_reformulaciones_max: int = 1

    # Reescritura de consultas (fase 4c-E): el LLM reformula la pregunta con la terminología del
    # Reglamento y se busca también con las reformulaciones. Apagada hasta medirla.
    # Las reformulaciones solo sirven para buscar: nunca llegan al modelo que responde.
    busqueda_reescritura: bool = False
    reescritura_model: str = "@cf/qwen/qwen3-30b-a3b-fp8"  # alternativa: @cf/openai/gpt-oss-20b
    reescritura_max_tokens: int = 300
    reescritura_max_reformulaciones: int = 3
    # Qwen3 no recibe `reasoning_effort` (None = no se envía); gpt-oss-20b sí ("low").
    reescritura_reasoning_effort: str | None = None
    # Añade «/no_think» (interruptor de Qwen3) al mensaje; ponlo en false con gpt-oss.
    reescritura_no_think: bool = True
    # Puestos (de k_articulos) reservados a la búsqueda original al combinar (0 = sin reserva).
    reescritura_reserva_original: int = 0

    # Juez de fundamentación de la evaluación de respuestas (fase 4d): otra familia que el
    # generador (gpt-oss) para no corregirse a sí mismo.
    # Qwen3-30b se retiró el 2026-11-20 (HTTP 410): ver ADR 003.
    juez_model: str = "@cf/google/gemma-4-26b-a4b-it"
    juez_max_tokens: int = 2000  # independiente de LLM_MAX_TOKENS del generador
    # Sin `response_format`: el esquema va descrito en el prompt y la salida se valida en código.
    juez_enviar_esquema: bool = False


settings = Settings()
