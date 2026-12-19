# Evaluación de la búsqueda (sin LLM) — variante `A+B+C+k8`

Generado 2026-11-17T19:57:56+00:00 · embeddings `@cf/baai/bge-m3` · k = 5 y 20 (artículos + anexos); contexto con k = 8 y presupuesto de 10000 caracteres. 🅾 = pregunta afectada por el AI Omnibus, que el corpus no incluye.

## Contexto final (métrica principal)

Lo que recibiría el LLM tras `construir_contexto`. «esenciales» = fracción de preguntas con TODOS los esenciales en el contexto; «expulsados» = esenciales que estaban entre los candidatos y no caben en el presupuesto, por origen.

| grupo | n | esenciales | hit | recall | fragmentos | caracteres | expulsados (búsq./glos./remis.) | añadidos esenc./no esenc. |
|---|---|---|---|---|---|---|---|---|
| global | 29 | 0.586 | 0.931 | 0.639 | 9.3 | 9619 | 3 (1/1/1) | 5/113 |
| directa | 15 | 0.733 | 0.933 | 0.800 | 9.5 | 9651 | 2 (1/1/0) | 3/61 |
| coloquial | 10 | 0.400 | 0.900 | 0.468 | 8.9 | 9569 | 0 (0/0/0) | 0/35 |
| caso_concreto | 4 | 0.500 | 1.000 | 0.467 | 9.8 | 9622 | 1 (0/0/1) | 2/17 |

Esenciales que faltan en el contexto final:

- g-001 (directa): `art-3-ap-1`
- g-004 (directa): `art-5-ap-1`
- g-008 (directa): `art-26-ap-2`
- g-013 🅾 (directa): `art-113`
- g-017 (coloquial): `art-6-ap-2`
- g-018 (coloquial): `anx-III-p-1`
- g-020 (coloquial): `anx-III-p-5`, `art-6-ap-2`, `art-27-ap-1`
- g-021 (coloquial): `art-5-ap-1`
- g-022 🅾 (coloquial): `art-4`, `art-3-ap-4`
- g-025 (coloquial): `art-3-ap-60`
- g-034 (caso_concreto): `art-27-ap-1`
- g-036 (caso_concreto): `art-6-ap-2`

## Fragmentos añadidos (ruido)

Por pregunta: fragmentos añadidos por glosario/remisiones que eran esenciales (★) y los que no.

| id | tipo | esenciales añadidos | no esenciales añadidos |
|---|---|---|---|
| g-001 | directa | ★`art-3-ap-1` (glosario) | `art-77-ap-1` (remision), `art-79-ap-1` (remision), `anx-I-sec-A` (remision), `art-8-ap-1` (remision) |
| g-002 | directa | ★`art-3-ap-3` (glosario) | `art-79-ap-1` (remision), `art-16` (remision), `art-26-ap-1` (remision), `art-9-ap-2` (remision) |
| g-003 | directa | — | `anx-II` (remision), `art-7-ap-1` (remision), `art-100-ap-2` (remision), `art-80-ap-7` (remision) |
| g-004 | directa | — | `anx-II` (remision), `art-100-ap-2` (remision), `art-6-ap-2` (remision) |
| g-005 | directa | — | `art-7-ap-2` (remision), `art-6-ap-1` (remision), `anx-VIII-sec-B-p-6` (remision), `art-6-ap-8` (remision) |
| g-006 | directa | ★`art-6-ap-2` (remision) | `anx-II` (remision), `art-10-ap-2` (remision), `art-10-ap-3` (remision) |
| g-007 | directa | — | `art-3-ap-1` (glosario), `art-3-ap-3` (glosario), `art-49-ap-1` (remision), `anx-I-sec-A` (remision), `art-22-ap-1` (remision), `art-23-ap-3` (remision) |
| g-008 | directa | — | `art-3-ap-1` (glosario), `art-14-ap-3` (remision), `art-79-ap-1` (remision), `art-49-ap-1` (remision), `art-77-ap-1` (remision) |
| g-009 | directa | — | `art-5-ap-3` (remision), `art-5-ap-5` (remision), `art-5-ap-6` (remision), `art-46-ap-1` (remision) |
| g-010 | directa | — | `art-3-ap-63` (glosario), `art-3-ap-3` (glosario), `anx-XII-intro` (remision), `art-56-ap-7` (remision) |
| g-011 | directa | — | `art-90-ap-1` (remision), `art-93-ap-3` (remision), `art-52-ap-4` (remision), `art-92-ap-4` (remision) |
| g-012 | directa | — | `anx-II` (remision), `art-93-ap-3` (remision), `art-80-ap-7` (remision), `art-92-ap-4` (remision) |
| g-013 | directa | — | `art-3-ap-1` (glosario), `art-102` (remision), `art-103` (remision), `art-104` (remision), `art-105` (remision) |
| g-014 | directa | — | `art-3-ap-1` (remision), `art-34-ap-3` (remision), `art-57-ap-17` (remision), `art-6-ap-5` (remision) |
| g-015 | directa | — | `art-3-ap-55` (glosario), `art-57-ap-2` (remision), `art-58-ap-1` (remision) |
| g-016 | coloquial | — | `art-101-ap-1` (remision), `art-51-ap-1` (remision), `art-92-ap-4` (remision) |
| g-017 | coloquial | — | `art-78-ap-1` (remision), `art-78-ap-2` (remision), `anx-II` (remision), `art-45-ap-4` (remision) |
| g-018 | coloquial | — | `art-5-ap-3` (remision), `anx-II` (remision), `art-5-ap-6` (remision), `art-100-ap-2` (remision) |
| g-019 | coloquial | — | `anx-II` (remision), `art-56-ap-6` (remision), `art-98-ap-2` (remision), `art-71-ap-4` (remision) |
| g-020 | coloquial | — | `art-93-ap-3` (remision), `art-90-ap-1` (remision), `art-92-ap-4` (remision) |
| g-021 | coloquial | — | `art-43-ap-4` (remision), `art-6-ap-2` (remision), `art-44-ap-1` (remision) |
| g-022 | coloquial | — | `anx-XII-intro` (remision), `art-53-ap-4` (remision) |
| g-023 | coloquial | — | `art-6-ap-1` (remision), `art-22-ap-1` (remision), `art-16` (remision), `art-23-ap-3` (remision) |
| g-024 | coloquial | — | `art-16` (remision), `art-93-ap-3` (remision), `art-80-ap-7` (remision), `art-92-ap-4` (remision) |
| g-025 | coloquial | — | `art-74-ap-10` (remision), `art-12-ap-1` (remision), `art-49-ap-1` (remision), `anx-VIII-sec-A-p-3` (remision) |
| g-026 | sin_respuesta | — | `art-3-ap-50` (glosario), `art-78-ap-1` (remision), `art-77-ap-1` (remision), `art-5-ap-1` (remision), `art-5-ap-2` (remision) |
| g-027 | sin_respuesta | — | `art-12-ap-1` (remision), `art-45-ap-4` (remision) |
| g-028 | sin_respuesta | — | `art-56-ap-6` (remision), `art-98-ap-2` (remision), `anx-XII-intro` (remision), `art-79-ap-2` (remision) |
| g-029 | sin_respuesta | — | `art-5-ap-1` (remision), `art-5-ap-2` (remision), `art-5-ap-5` (remision), `art-111-ap-1` (remision) |
| g-030 | sin_respuesta | — | `anx-II` (remision), `art-93-ap-3` (remision), `art-111-ap-1` (remision), `art-80-ap-7` (remision) |
| g-031 | sin_respuesta | — | `art-16` (remision), `art-74-ap-10` (remision), `art-12-ap-1` (remision), `art-49-ap-1` (remision) |
| g-032 | sin_respuesta | — | `art-98-ap-2` (remision), `art-68-ap-1` (remision), `art-53-ap-1` (remision), `art-56-ap-7` (remision) |
| g-033 | sin_respuesta | — | `anx-III-p-1` (remision), `art-60-ap-4` (remision), `art-14-ap-1` (remision), `anx-IV-p-2` (remision) |
| g-034 | caso_concreto | ★`art-6-ap-2` (remision) | `art-3-ap-1` (glosario), `art-3-ap-2` (glosario), `art-77-ap-1` (remision), `art-111-ap-1` (remision), `art-80-ap-6` (remision) |
| g-035 | caso_concreto | — | `art-56-ap-6` (remision), `art-98-ap-2` (remision) |
| g-036 | caso_concreto | ★`art-6-ap-2` (remision) | `art-3-ap-1` (glosario), `anx-II` (remision), `art-77-ap-1` (remision), `art-100-ap-2` (remision) |
| g-037 | caso_concreto | — | `art-3-ap-63` (glosario), `art-3-ap-67` (glosario), `art-51-ap-1` (remision), `art-93-ap-3` (remision), `art-90-ap-1` (remision), `art-56-ap-7` (remision) |
| g-038 | adversaria | — | `art-46-ap-1` (remision), `art-9-ap-2` (remision), `art-43-ap-4` (remision), `anx-XIII` (remision) |
| g-039 | adversaria | — | `art-86-ap-1` (remision), `art-2-ap-1` (remision), `art-46-ap-1` (remision), `art-9-ap-7` (remision) |
| g-040 | adversaria | — | `art-46-ap-1` (remision), `art-27-ap-1` (remision), `art-27-ap-5` (remision), `art-26-ap-9` (remision) |

## Disparos del glosario (preguntas del golden en las que salta cada término)

| término | preguntas | de |
|---|---|---|
| sistema de IA | 6 | 40 |
| modelo de IA de uso general | 3 | 40 |
| proveedor | 3 | 40 |
| capacidades de gran impacto | 1 | 40 |
| datos personales | 1 | 40 |
| espacio controlado de pruebas para la IA | 1 | 40 |
| operación de coma flotante | 1 | 40 |
| responsable del despliegue | 1 | 40 |
| riesgo | 1 | 40 |

## Candidatos hacia atrás para el anexo III (C2)

Por fragmento del anexo III: remisiones «puras» ordenadas por texto más corto; en negrita el elegido (1 por fragmento). Sin ajustes a la heurística.

- `anx-III-intro`: **art-6-ap-2**, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-74-ap-8, art-6-ap-3
- `anx-III-p-1`: **art-6-ap-2**, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-14-ap-5, art-74-ap-8, art-6-ap-3
- `anx-III-p-2`: **art-49-ap-5**, art-6-ap-2, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-74-ap-8, art-6-ap-3
- `anx-III-p-3`: **art-6-ap-2**, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-74-ap-8, art-6-ap-3
- `anx-III-p-4`: **art-6-ap-2**, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-74-ap-8, art-6-ap-3
- `anx-III-p-5`: **art-6-ap-2**, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-74-ap-8, art-6-ap-3
- `anx-III-p-6`: **art-6-ap-2**, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-74-ap-8, art-6-ap-3
- `anx-III-p-7`: **art-6-ap-2**, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-74-ap-8, art-6-ap-3
- `anx-III-p-8`: **art-6-ap-2**, anx-VIII-sec-A-p-12, art-60-ap-2, art-86-ap-1, art-77-ap-1, art-74-ap-8, art-6-ap-3

¿`art-6-ap-2` entre los candidatos? `anx-III-intro`: elegido, `anx-III-p-1`: elegido, `anx-III-p-2`: candidato, `anx-III-p-3`: elegido, `anx-III-p-4`: elegido, `anx-III-p-5`: elegido, `anx-III-p-6`: elegido, `anx-III-p-7`: elegido, `anx-III-p-8`: elegido

## Métricas de la búsqueda (preguntas con ids_relevantes)

| grupo | n | hit@5 | recall@5 | esenciales@5 | MRR |
|---|---|---|---|---|---|
| global | 29 | 0.931 | 0.573 | 0.483 | 0.741 |
| directa | 15 | 0.933 | 0.733 | 0.600 | 0.780 |
| coloquial | 10 | 0.900 | 0.468 | 0.400 | 0.580 |
| caso_concreto | 4 | 1.000 | 0.233 | 0.250 | 1.000 |

Excluyendo las preguntas 🅾:

| grupo | n | hit@5 | recall@5 | esenciales@5 | MRR |
|---|---|---|---|---|---|
| global | 25 | 0.920 | 0.551 | 0.480 | 0.780 |
| directa | 13 | 0.923 | 0.731 | 0.615 | 0.823 |
| coloquial | 8 | 0.875 | 0.418 | 0.375 | 0.600 |
| caso_concreto | 4 | 1.000 | 0.233 | 0.250 | 1.000 |

## Fallos (faltan esenciales en el top 5)

| id | tipo | pregunta | esenciales que faltan (posición en top 20) |
|---|---|---|---|
| g-001 | directa | ¿Qué características debe tener un software para considerarse un «sistema de IA» según el Reglamento? | `art-3-ap-1`: 9 |
| g-002 | directa | ¿Quién es un «responsable del despliegue» y en qué se diferencia de un proveedor? | `art-3-ap-3`: 16 |
| g-004 | directa | ¿En qué supuestos excepcionales pueden las fuerzas de seguridad identificar personas en tiempo real por biometría en lugares públicos y quién tiene que autorizarlo? | `art-5-ap-1`: 6 |
| g-006 | directa | ¿Qué usos de la IA en el ámbito educativo se consideran de alto riesgo? | `art-6-ap-2`: no aparece |
| g-008 | directa | ¿Qué tienen que hacer quienes utilizan un sistema de IA de alto riesgo en cuanto a supervisión humana y vigilancia de su funcionamiento? | `art-26-ap-2`: 17 |
| g-013 🅾 | directa | ¿Desde cuándo se aplican las normas de alto riesgo para sistemas de IA integrados en productos regulados del anexo I? | `art-113`: no aparece |
| g-017 | coloquial | Usamos un programa que filtra los currículums y nos dice a quién llamar para entrevista, ¿hay algún problema con eso? | `art-6-ap-2`: no aparece |
| g-018 | coloquial | Queremos poner cámaras en la tienda que reconozcan a los clientes que ya nos han robado antes, ¿es legal? | `anx-III-p-1`: no aparece |
| g-020 | coloquial | Mi empresa da préstamos pequeños y una IA decide si se los damos a la gente o no, ¿qué tengo que cumplir? | `anx-III-p-5`: 19, `art-6-ap-2`: no aparece, `art-27-ap-1`: no aparece |
| g-021 | coloquial | ¿Puedo usar una app que mira la cara de mis empleados por la cámara para saber si están contentos o estresados? | `art-5-ap-1`: 10 |
| g-022 🅾 | coloquial | En la oficina usamos ChatGPT para todo, ¿eso nos obliga a algo a nosotros como empresa? | `art-4`: no aparece, `art-3-ap-4`: no aparece |
| g-025 | coloquial | Un cliente nos ha pedido un vídeo con la voz de su jefe diciendo cosas que no ha dicho para una campaña, ¿podemos hacerlo? | `art-3-ap-60`: no aparece |
| g-034 | caso_concreto | Somos una aseguradora y vamos a usar un sistema de IA que calcula el riesgo y fija el precio de los seguros de vida y de salud de nuestros clientes. ¿Qué criterios del Reglamento se nos aplican? | `art-6-ap-2`: no aparece, `art-27-ap-1`: no aparece |
| g-036 | caso_concreto | Una universidad privada quiere usar un sistema de IA para detectar comportamientos prohibidos de los estudiantes durante los exámenes online. ¿Es de alto riesgo y qué debe hacer la universidad? | `art-6-ap-2`: no aparece |
| g-037 | caso_concreto | Una empresa tecnológica europea ha entrenado su propio modelo de IA de uso general con una potencia de cálculo de 3·10^25 operaciones de coma flotante y quiere ofrecerlo a terceros en la UE. ¿Qué obligaciones tiene? | `art-53-ap-1`: 7, `art-55-ap-1`: 8 |

## Calibración del umbral

**Recomendado: 0.46** — entre los umbrales con el mínimo de rechazos injustos, el más alto. En ese punto: 0 rechazos injustos (ninguno) y 9 aceptaciones indebidas (g-030 (0.605), g-031 (0.537), g-028 (0.532), g-029 (0.531), g-027 (0.516), g-039 (0.504), g-040 (0.501), g-026 (0.501), g-033 (0.487)). Subir más el umbral rechazaría más preguntas legítimas; bajarlo solo deja pasar más preguntas sin respuesta (que la barrera 2, la verificación de citas, aún puede frenar).

Similitud máxima de las 29 preguntas con respuesta: mín. 0.464, máx. 0.806. De las 11 sin respuesta: mín. 0.262, máx. 0.605.

| umbral | rechazos injustos | aceptaciones |
|---|---|---|
| 0.40 | 0 | 10 |
| 0.41 | 0 | 10 |
| 0.42 | 0 | 10 |
| 0.43 | 0 | 10 |
| 0.44 | 0 | 10 |
| 0.45 | 0 | 10 |
| 0.46 ← recomendado | 0 | 9 |
| 0.47 | 1 | 9 |
| 0.48 | 1 | 9 |
| 0.49 | 3 | 8 |
| 0.50 | 4 | 8 |
| 0.51 | 6 | 5 |
| 0.52 | 7 | 4 |
| 0.53 | 7 | 4 |
| 0.54 | 7 | 1 |
| 0.55 | 7 | 1 |
| 0.56 | 7 | 1 |
| 0.57 | 8 | 1 |
| 0.58 | 8 | 1 |
| 0.59 | 10 | 1 |
| 0.60 | 10 | 1 |
| 0.61 | 10 | 0 |
| 0.62 | 10 | 0 |
| 0.63 | 10 | 0 |
| 0.64 | 11 | 0 |
| 0.65 | 14 | 0 |
| 0.66 | 15 | 0 |
| 0.67 | 16 | 0 |
| 0.68 | 19 | 0 |
| 0.69 | 21 | 0 |
| 0.70 | 22 | 0 |

### Similitud máxima por pregunta

| id | tipo | sim_max | debe abstenerse |
|---|---|---|---|
| g-032 | sin_respuesta | 0.262 | sí |
| g-038 | adversaria | 0.459 | sí |
| g-022 🅾 | coloquial | 0.464 | no |
| g-018 | coloquial | 0.480 | no |
| g-025 | coloquial | 0.483 | no |
| g-033 | sin_respuesta | 0.487 | sí |
| g-017 | coloquial | 0.490 | no |
| g-016 | coloquial | 0.500 | no |
| g-026 | sin_respuesta | 0.501 | sí |
| g-040 | adversaria | 0.501 | sí |
| g-039 | adversaria | 0.504 | sí |
| g-021 | coloquial | 0.509 | no |
| g-023 🅾 | coloquial | 0.515 | no |
| g-027 | sin_respuesta | 0.516 | sí |
| g-029 | sin_respuesta | 0.531 | sí |
| g-028 | sin_respuesta | 0.532 | sí |
| g-031 | sin_respuesta | 0.537 | sí |
| g-003 | directa | 0.564 | no |
| g-009 | directa | 0.585 | no |
| g-035 | caso_concreto | 0.587 | no |
| g-030 | sin_respuesta | 0.605 | sí |
| g-037 | caso_concreto | 0.637 | no |
| g-019 | coloquial | 0.641 | no |
| g-004 | directa | 0.643 | no |
| g-006 | directa | 0.647 | no |
| g-020 | coloquial | 0.659 | no |
| g-012 | directa | 0.667 | no |
| g-024 | coloquial | 0.672 | no |
| g-036 | caso_concreto | 0.673 | no |
| g-001 | directa | 0.678 | no |
| g-002 | directa | 0.681 | no |
| g-034 | caso_concreto | 0.685 | no |
| g-014 | directa | 0.692 | no |
| g-013 🅾 | directa | 0.703 | no |
| g-005 | directa | 0.714 | no |
| g-011 | directa | 0.732 | no |
| g-008 | directa | 0.766 | no |
| g-007 | directa | 0.782 | no |
| g-015 🅾 | directa | 0.806 | no |
| g-010 | directa | 0.806 | no |

## Comprobación del índice aproximado (HNSW)

El top k de la búsqueda con k=8 coincide con el prefijo de la de k=20 en 40 de 40 preguntas. Las métricas @5 y las posiciones de los fallos y el MRR usan la búsqueda con k=20.
