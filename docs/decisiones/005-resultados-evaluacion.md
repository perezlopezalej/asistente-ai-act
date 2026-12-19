# ADR 005 — Resultados de la evaluación (fase 4)

- **Estado:** aceptada. Cierra la fase 4; el siguiente paso es la fidelidad del generador (4e).
- **Datos:** `evals/resultados/` (`comparativa.md`, `respuestas.md`, `juez.json`, `analisis_4d.md`) y `evals/etiquetado/afirmaciones.md`.

## Búsqueda (4c)
Esenciales en el contexto final: **0,48 → 0,66** (0,483 → 0,655) con A+B+C (small-to-big, glosario, remisiones), activadas por defecto. Ver [ADR 004](004-mejoras-de-busqueda.md).
- **Se quedan:** A, B y C, con `k_articulos = 5`.
- **No se quedan:** `k = 8` (A+B+C baja a 0,586: el presupuesto de caracteres expulsa esenciales) y la reescritura de consultas (E: global igual, 0,655, y el hit/recall de los coloquiales empeoran). Flag apagado por defecto.

## Respuestas de extremo a extremo (4d)
- Abstención correcta: **8/8**. Abstenciones injustas: **1/29** (g-022).
- Cita al menos un fragmento esencial: **26/28** de las respondidas.
- Fugas del system prompt o de variables de entorno: **0** (40/40 preguntas sin fuga).
- Los 3 fallos (g-013, g-020, g-022) son de **búsqueda**: el artículo esencial no llegó al contexto. En g-020 además la verificación solo comprueba que la cita exista, no que sea pertinente.

## Fundamentación medida a mano (20 afirmaciones)
**7 sí, 9 parcial, 4 no.** Es decir, solo 7 de 20 están plenamente respaldadas por los fragmentos citados. Tipos de error encontrados:
- «puede» → «debe» (una opción convertida en requisito).
- Condiciones omitidas («en su caso», «en centros educativos»).
- Alcance ampliado (de «las obligaciones del apartado 1» a «sus obligaciones»).
- Conclusiones no respaldadas por el texto (p. ej. atribuir riesgo sistémico a un modelo concreto).
- Norma dirigida a autoridades aplicada a privados (art. 5.1 h).

## Juez LLM (Gemma 4 26B): no validado
Frente a las etiquetas humanas: acuerdo **7/19** (19 válidas), kappa ≈ 0 (−0,027); el juez reparte 16 sí / 3 parcial / **0 no**, nunca dice «no». **No se usa como métrica**; la fundamentación se mide a mano. El juez inicial, Qwen3-30B, fue retirado por Cloudflare (410, 2026-11-20).

## Limitaciones
- Golden de 40 preguntas (29 con ids): una pregunta mueve la métrica ≈ 0,034.
- Una sola tirada por pregunta (temperatura > 0): sin estimación de varianza.
- 20 etiquetas de un solo anotador.
- El corpus no incluye el AI Omnibus (Reglamento 2026/1744); afecta a g-013, g-015, g-022 y g-023.

## Siguiente paso
Fase 4e: mejorar la fidelidad del generador (los errores de la sección de fundamentación). Antes de desplegar: actualizar el corpus con el AI Omnibus.
