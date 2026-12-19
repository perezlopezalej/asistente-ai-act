# ADR 004 — Mejoras de búsqueda (fase 4c)

- **Estado:** aceptada. Decisión: activar A+B+C por defecto; `k_articulos` se queda en 5.
- **Datos:** `evals/resultados/comparativa.md` (golden de 40 preguntas; 29 con ids). Métrica principal: preguntas con **todos** los esenciales en el contexto final (lo que recibiría el LLM tras `construir_contexto`, presupuesto de 10 000 caracteres).

## Contexto
Con la búsqueda base, solo el 48,3 % de las preguntas tenía todos sus esenciales en el contexto. Los fallos venían de apartados largos con letras (el final pesa poco en el embedding), de definiciones del art. 3 y de artículos «puente» (art. 6.2 ↔ anexo III). Se probaron cuatro mejoras deterministas, cada una detrás de un flag en `settings`:

- **A** small-to-big: cada letra de los apartados largos se indexa como subfragmento (migración 002); un acierto suma al padre y se devuelve el padre completo.
- **B** glosario: los términos del art. 3 detectados en la pregunta añaden su definición.
- **C1 / C2** remisiones: se añaden los fragmentos que el texto legal vincula explícitamente (C1 hacia delante, C2 hacia atrás), extraídos de las referencias literales y versionados en `data/processed/remisiones.json`.
- **D** `k_articulos` 5 → 8.

## Resultados (esenciales en el contexto final)
| variante | global | directa | coloquial | caso concreto | fragm. | caract. | expulsados | añadidos esenc./no |
|---|---|---|---|---|---|---|---|---|
| base | 0,483 | 0,600 | 0,400 | 0,250 | 6,2 | 8035 | 0 | 0/0 |
| A | 0,483 | 0,600 | 0,400 | 0,250 | 6,2 | 8154 | 0 | 0/0 |
| B | 0,552 | 0,733 | 0,400 | 0,250 | 6,7 | 8158 | 0 | 2/12 |
| C1 | 0,552 | 0,667 | 0,400 | 0,500 | 7,5 | 8715 | 1 | 4/50 |
| C2 | 0,517 | 0,667 | 0,400 | 0,250 | 7,2 | 8159 | 1 | 2/36 |
| C (=C1+C2) | 0,552 | 0,667 | 0,400 | 0,500 | 8,1 | 8829 | 1 | 4/76 |
| k8 | 0,483 | 0,600 | 0,400 | 0,250 | 8,0 | 9126 | 0 | 0/0 |
| A+B+C1 | 0,586 | 0,733 | 0,400 | 0,500 | 7,7 | 8884 | 1 | 5/61 |
| **A+B+C** | **0,655** | **0,800** | 0,400 | **0,750** | 8,5 | 9121 | 1 | 8/88 |
| A+B+C+k8 | 0,586 | 0,733 | 0,400 | 0,500 | 9,3 | 9619 | 3 | 5/113 |

El umbral de abstención no cambia: con 0,45 hay 0 rechazos injustos y 10 aceptaciones indebidas en todas las variantes (recomendado 0,46); A no sube la similitud de las preguntas sin respuesta lo bastante para recalibrar. Con A, hit en el contexto pasa de 0,862 a 0,966 en A+B+C y el MRR de 0,665 a 0,741.

## Decisión: activar A+B+C
A+B+C llega a 0,655 (de 0,483). Cada pieza por separado aporta poco o nada en la métrica principal (A: 0,483; B y C1: 0,552), pero la combinación suma más que ellas.

- **Por qué C2 se queda aunque sola no mejore** (C2: 0,517 frente a 0,552 de C1 y de C). C2 interactúa con A y B: A+B+C (con C2) da 0,655 frente a 0,586 de A+B+C1. Evaluar C2 sola subestima su efecto; la decisión se toma sobre la combinación.
- **Por qué no k8.** Subir a 8 fragmentos no mejora nada solo (0,483) y empeora la combinación (0,655 → 0,586): el contexto crece (9 619 caracteres de media), el presupuesto expulsa 3 esenciales (frente a 1) y entran 113 fragmentos añadidos no esenciales en lugar de 88. Más contexto no es mejor contexto. `k_articulos` sigue en 5.
- **Aristas de remisión.** `remisiones.json` tiene 710 aristas y no las 513 estimadas en el plan porque el extractor definitivo también resuelve listas («artículos 8 y 9», rangos) y los «apartado N» relativos al mismo artículo, que el prototipo no contaba.

## Riesgos y límites
- **Ruido de las remisiones.** A+B+C añade 8 fragmentos esenciales frente a 88 no esenciales. No sabemos aún cuánto daño hace ese ruido a la respuesta del LLM (distracción, citas innecesarias, coste en tokens): hay que medirlo con generación en la **fase 4d**.
- **Las coloquiales no mejoran:** siguen en 0,40 en todas las variantes. Es un desajuste de vocabulario entre la pregunta del usuario y el texto legal, que ninguna de estas mejoras ataca. Motiva la reescritura de consultas (fase 4c-E).
- **Muestra pequeña.** Con 29 preguntas con ids, cada pregunta pesa ≈ 0,034 en la métrica global y 0,25 en los casos concretos (n = 4): diferencias de una pregunta (p. ej. 0,552 frente a 0,586) no son concluyentes.
- **Operativa:** A requiere la migración 002 y la ingesta de subfragmentos en cada rama de Neon antes de desplegar; si se actualiza el corpus hay que repetir `ingest_subfragmentos.py` y `extraer_remisiones.py` (un test comprueba que `remisiones.json` está al día).

## Reescritura de consultas (E): descartada

- **Estado:** descartada (fase 4c-E). `busqueda_reescritura` se queda en `False`. El código (`reescritura.py`, `multiconsulta.py`, variantes `E` y `E-reserva` del eval) se conserva, apagado.
- **Qué se probó:** el LLM (`@cf/qwen/qwen3-30b-a3b-fp8`) genera 1-3 reformulaciones con terminología del Reglamento; se busca con la original y con cada una, y se fusionan por similitud máxima recortando a k=5. `E-reserva`: los 3 primeros puestos son siempre de la búsqueda original. La barrera 1 usa solo la pregunta original.

### Resultados (frente a A+B+C)
- **Global:** igual, 0,655. **E-reserva:** peor, 0,621.
- **Coloquiales:** esenciales 0,40 = 0,40, pero **hit 0,90 → 0,80 y recall 0,468 → 0,403** (empeoran). Que la métrica principal no se mueva esconde un empeoramiento.
- **Caso concreto:** −1 pregunta. **Directas:** +1 (g-008).
- **Coste:** ≈ 6,2 neuronas y ≈ 0,9 s por pregunta.

### Causa observada
- Las reformulaciones añaden coletillas genéricas («según el Reglamento (UE) 2024/1689», «texto normativo») que inflan la similitud con artículos genéricos. Con fusión por máximo y k=5, esos artículos desplazan a los específicos.
  - g-017: el anexo III p. 4 pasa de estar dentro a la posición 8 y se pierde también el art. 6.2 (por C2).
  - g-021: el art. 5.1 pasa de la posición 10 a la 19.
- No acierta con el vocabulario clave: no produce «ultrasuplantación» y sugiere «responsable del tratamiento» (término del RGPD).

### Trabajo futuro
A validar con un conjunto de preguntas **nuevo**, no con el golden (ya se ha mirado en detalle y se sobreajustaría):
- Fusión RRF (por posición) en lugar de máximo de similitud, menos sensible a similitudes infladas.
- Prompt que prohíba coletillas genéricas y refuerce el vocabulario del Reglamento.

