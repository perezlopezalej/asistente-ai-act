---
name: cerrar-subfase
description: Cierra una subfase del proyecto: ejecuta tests, lint y auditoría, revisa los cambios, actualiza PROGRESS.md y APRENDIZAJES.md y propone (sin ejecutar) los comandos git add, commit y push. Úsala cuando el usuario diga que una subfase está terminada.
---

# Cerrar subfase

Sigue los pasos en orden. Si un paso falla, para e informa; no sigas.

## a) Verificación
Ejecuta desde `C:\Users\Ale\Desktop\Proyectos\asistente-ai-act\backend`:

```
cd C:\Users\Ale\Desktop\Proyectos\asistente-ai-act\backend
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run pip-audit
```

Si alguno falla, para e informa del fallo con su salida. No lo arregles sin que el usuario lo pida.

## b) Revisión de cambios
Ejecuta `git status` y `git diff --stat`. Resume qué ha cambiado y avisa si hay ficheros que no deberían commitearse:
- `.env` (solo `.env.example` es commiteable)
- `evals/cache/`
- resultados de ejecuciones fallidas o incompletas (`evals/resultados/`)

## c) Documentación
- Actualiza `PROGRESS.md` con el estado de la subfase.
- Si hubo aprendizajes nuevos, añádelos a `APRENDIZAJES.md` en formato chuleta de entrevista (pregunta, respuesta corta, por qué importa).

## d) Propuesta de git (NO ejecutar)
Propón, para que el usuario los ejecute, estos comandos:
- `git add` con ficheros concretos (nunca `git add .` ni `-A`).
- Un commit convencional en español (`feat:`, `fix:`, `docs:`...) con un `-m` por párrafo.
- `git push`.

Usa siempre la ruta completa en el cd (`cd C:\Users\Ale\Desktop\Proyectos\asistente-ai-act`), nunca `cd ..`.
**No ejecutes `git commit` ni `git push`.**

## e) Restricciones
Nunca ejecutes scripts de `evals/` ni de `backend/scripts/` que llamen a servicios externos (Cloudflare, Neon), ni tests con `RUN_INTEGRATION`. No leas ni muestres `.env`.
