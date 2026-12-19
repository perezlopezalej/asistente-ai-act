# Asistente AI Act

## Propósito
Asistente RAG en español sobre el Reglamento (UE) 2024/1689 (AI Act). Responde citando el artículo exacto, dice "no lo sé" si no hay contexto relevante y avisa de que no es asesoramiento legal.

## Stack
Python 3.12 + FastAPI (backend), Neon (Postgres + pgvector; psycopg 3), Cloudflare Workers AI para generación (`@cf/openai/gpt-oss-120b`) y embeddings (`@cf/baai/bge-m3`, 1024 dim), Next.js (frontend). Gestión de dependencias con uv.

## Comandos (desde `backend/`)
- `uv sync` — instalar dependencias
- `uv run uvicorn app.main:app --reload` — arrancar la API
- `uv run pytest` — tests (los de integración se saltan: nunca llama a red)
- `RUN_INTEGRATION=1 uv run pytest -m integracion` — tests de integración reales (Cloudflare y Neon; consumen cuota)
- `uv run ruff check .` — lint (y `uv run ruff format .` para formatear)
- `uv run pip-audit` — auditoría de dependencias

## Convenciones
- Commits convencionales (`feat:`, `fix:`, `chore:`, `docs:`...).
- Una rama por fase o funcionalidad.
- Tests en lo crítico.

## Reglas
- No leer ni mostrar secretos (`.env`, claves).
- Toda respuesta lleva cita de artículo verificada contra los fragmentos recuperados.
- El disclaimer legal debe ser siempre visible.
- Los modelos de Workers AI se retiran (p. ej. Qwen3-30b el 2026-11-20, HTTP 410): ante un error de modelo, revisar el changelog de Cloudflare antes de tocar el código.

## Seguridad
- No leer, mostrar ni editar `.env` (sí se puede editar `.env.example`).
- No ejecutar nada que llame a Cloudflare o Neon: scripts de `evals/` y `backend/scripts/` que usen red o BD (bloqueados en `.claude/settings.json`).
- Los tests de integración (`RUN_INTEGRATION=1`) son opt-in y los ejecuta el usuario, nunca Claude.
- No volcar variables de entorno (`env`, `printenv`, `set`, `Get-ChildItem Env:`, `echo $env:...`).
