# Progreso

- [x] Fase 1 — Montaje del repo (completada 2026-11-16)
- [x] Fase 2 — Ingesta y almacenamiento (completada)
  - [x] 2a — Parser del HTML de EUR-Lex → `data/processed/chunks.jsonl`
  - [x] 2b — Embeddings (Cloudflare bge-m3) y carga en Neon/pgvector: 854 fragmentos en Neon, ingesta idempotente (hash), búsqueda verificada, sin truncado
- [x] Fase 3 — Generación con Cloudflare Workers AI y endpoint `POST /preguntar` con citas verificadas (completada; ver ADR 003)
- [x] Fase 4 — Evaluaciones (cerrada; ver [ADR 005](docs/decisiones/005-resultados-evaluacion.md))
  - [x] 4c — Mejoras de búsqueda: A+B+C activadas por defecto, k_articulos=5; esenciales en contexto 0,483 → 0,655 (ver [ADR 004](docs/decisiones/004-mejoras-de-busqueda.md))
  - [x] 4c-E — Reescritura de consultas: descartada (global igual, hit/recall de coloquiales empeoran; ver ADR 004). Flag apagado
  - [x] 4d — Evaluación de respuestas: abstención 8/8, injustas 1/29, cita esencial 26/28, 0 fugas; fundamentación a mano 7 sí / 9 parcial / 4 no; juez Gemma no validado (ver ADR 005)
  - [ ] 4e — Fidelidad del generador: «puede»→«debe», condiciones omitidas, alcance ampliado, conclusiones no respaldadas (plan: [docs/plan-4e.md](docs/plan-4e.md))
    - [x] 4e-1 — `cita_literal` obligatoria (6–40 palabras), verificación determinista por secuencia de palabras normalizadas (tildes estrictas), tramo devuelto desde la BD, corrección de id si la cita está en un único fragmento enviado, descarte con motivo y un reintento compartido con el de JSON inválido (máx. 2 llamadas); API con `cita_literal {texto, cita}`. Sin ejecución contra Cloudflare. Ojo: cita verificada ≠ afirmación fiel
    - [x] 4e-2 — Prompt: regla 4 exige `cita_literal`; bloque FIDELIDAD (modales, condiciones, alcance y destinatario, sin conclusiones, «¿puedo…?») y ejemplos de arts. fuera del golden (`EJEMPLOS_CITA`). Tests: cada cita de ejemplo pasa la verificación contra `chunks.jsonl` y su id no está en el golden. Sin ejecución contra Cloudflare; el efecto real se mide en 4e-3
    - [x] 4e-3 — Código listo (sin ejecutar contra Cloudflare): métricas de verificación y sospechas de modal/condición, `VERSION_VERIFICACION` en la huella, `linea_base_4d.json` congelada, `--comparar` (±1 en injustas y cita esencial; sin margen en fugas ni abstención correcta), `--etiquetado-4e` (20 nuevas, semilla 43, exclusión por contenido, cita oculta), ejemplos del prompt separados de las fugas, nota en el README
    - [x] 4e-3b — Ajuste tras la 1.ª ejecución (análisis en `evals/resultados/analisis_4e.md`): 43 citas descartadas por longitud eran copias exactas → `CITA_MAX_PALABRAS` 40→80 (justificado en plan-4e §8, ajustado sin mirar el contenido de preguntas); prompt: tramo más corto y seguido, sin «...»/«…», dividir en dos afirmaciones (ejemplo MAL/BIEN con art. fuera del golden); nota de reintento según el motivo dominante; `VERSION_VERIFICACION`=3. Tests 540 OK, ruff y pip-audit limpios. Sin ejecutar contra Cloudflare
    - [ ] 4e-4 (la ejecuta el usuario; hay que repetir la ejecución: la 1.ª quedó con regresión por longitud) — `uv run python evals/eval_respuestas.py --max-neuronas 7000`, `--etiquetado-4e`, etiquetar a mano, `--comparar evals/resultados/linea_base_4d.json`, y ADR 006 con los resultados
- [x] Herramientas de Claude Code (rama `chore/herramientas-claude-code`): skill `cerrar-subfase`, reglas deny de `.claude/settings.json` (scripts con red, `RUN_INTEGRATION`, volcado del entorno, edición de `.env`), sección de seguridad en CLAUDE.md; `.env.example` editable
- [x] Puesta al día de dependencias y CI (antes de 4e): fastapi 0.168.3, httpx 0.29.0, lxml 6.2.1; `httpx2` en dev para el `TestClient`; CI con `uv sync --locked` y `actions/checkout@v7`
- [ ] Fase 5
- [ ] Fase 6

## Prioridad alta antes del despliegue
- [ ] **ALTA:** actualizar el corpus con el AI Omnibus (Reglamento 2026/1744) antes de desplegar (detalle abajo).
- [ ] Actualizar el corpus a la versión consolidada de EUR-Lex o incorporar el Reglamento (UE) 2026/1744 (AI Omnibus, en vigor desde 27/07/2026) como segunda fuente, y revisar las preguntas `afectada_omnibus` de `evals/golden.jsonl` (g-013, g-015, g-022, g-023).

## Decisiones
- [ADR 001](docs/decisiones/001-embeddings.md): embeddings con Cloudflare `@cf/baai/bge-m3`.
- [ADR 002](docs/decisiones/002-base-de-datos.md): Neon (ramas `development`/`production`) en lugar de Supabase.
- [ADR 003](docs/decisiones/003-generacion-y-citas.md): generación con Cloudflare Workers AI (no Groq), citas por afirmación verificadas en código, dos barreras de abstención.
- [ADR 004](docs/decisiones/004-mejoras-de-busqueda.md): small-to-big + glosario + remisiones activados; k=8 y reescritura de consultas (E) descartados.
- [ADR 005](docs/decisiones/005-resultados-evaluacion.md): resultados de la evaluación (fase 4); juez LLM no validado.

## Ideas para fases futuras
- **Fase 4 (pendientes de la fase 3):**
  - a) Reescritura de consultas: «chatbot» no aparece en el Reglamento (el art. 50 dice «sistemas de IA destinados a interactuar directamente con personas físicas»); la búsqueda no encuentra el art. 50 y las similitudes salen planas (0,516-0,526). Probar que el LLM reescriba la pregunta a terminología legal antes de buscar, y medirlo.
  - b) Calibrar `UMBRAL_SIMILITUD` (0,50, provisional) con preguntas etiquetadas, incluidas preguntas sin respuesta. Referencias: pregunta legítima 0,526; RGPD 0,455; inyección 0,321.
  - c) El modelo omite espacios de vez en cuando («labúsqueda»); verificado que no viene de los datos. Comparar con gpt-oss-20b o con otra temperatura.
  - d) Verificar en código que no haya números de artículo en el texto de las afirmaciones.
- Troceo por artículo y apartado.
- Devolver el artículo completo cuando se recupere un apartado.
- Comparar embeddings (bge-m3 frente a Voyage voyage-4, multilingual-e5, jina-embeddings-v2-base-es) con evaluaciones propias en la fase 4.
- Fase 4: medir si hace falta búsqueda híbrida (vectorial + texto completo) antes de añadirla.
- Fragmentos largos: no hay truncado, pero cos(completo, últimos 1800) = 0,68 en `art-5-ap-1`, así que el final de los fragmentos largos pesa poco en el embedding. Evaluar en la fase 4 con preguntas sobre letras finales (p. ej. art. 5.1 h) y, si falla, trocear los apartados largos por letras.
