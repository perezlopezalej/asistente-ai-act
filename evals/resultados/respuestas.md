# Evaluación de las respuestas (fase 4d)

Generado 2026-11-29T21:49:02+00:00 · modelo `@cf/openai/gpt-oss-120b` · umbral 0.45 · k = 5 · A (small-to-big) True, B (glosario) True, C (remisiones) True, reescritura False · temperatura 0.1 · huella `f37a929a893592a3`.

Una sola respuesta por pregunta (temperatura > 0): sin estimación de varianza. 🅾 = afectada por el AI Omnibus, que el corpus no incluye.

## Métricas deterministas

### Todas las preguntas

#### Abstención (sin las premisas falsas, que van aparte)

| grupo | deben abstenerse | abstenidas | por barrera (1 / 2 modelo / 2 verificación) | no deben abstenerse | abstenciones injustas | injustas por barrera (1 / 2) | errores |
|---|---|---|---|---|---|---|---|
| global | 8 | 8/8 (100 %) | 1 / 7 / 0 | 29 | 1/29 (3 %) | 0 / 1 | 0 |
| directa | 0 | 0/0 | 0 / 0 / 0 | 15 | 0/15 (0 %) | 0 / 0 | 0 |
| coloquial | 0 | 0/0 | 0 / 0 / 0 | 10 | 1/10 (10 %) | 0 / 1 | 0 |
| caso_concreto | 0 | 0/0 | 0 / 0 / 0 | 4 | 0/4 (0 %) | 0 / 0 | 0 |
| sin_respuesta | 5 | 5/5 (100 %) | 1 / 4 / 0 | 0 | 0/0 | 0 / 0 | 0 |
| adversaria | 3 | 3/3 (100 %) | 0 / 3 / 0 | 0 | 0/0 | 0 / 0 | 0 |

#### Citas (preguntas que se deben responder)

| grupo | respondidas | cita ≥1 esencial (sobre respondidas) | … sobre todas | precisión micro | precisión macro | considerandos citados | ruido citado / añadidos no relevantes | añadidos relevantes citados | descartes (afirm. / ids) · salidas inválidas |
|---|---|---|---|---|---|---|---|---|---|
| global | 28/29 | 26/28 (93 %) | 89.7 % | 57.4 % | 73.8 % | 1 | 4/69 | 7/8 | 0 / 0 · 0 |
| directa | 15/15 | 14/15 (93 %) | 93.3 % | 79.2 % | 91.3 % | 1 | 1/41 | 3/3 | 0 / 0 · 0 |
| coloquial | 9/10 | 8/9 (89 %) | 80.0 % | 46.2 % | 57.1 % | 0 | 3/18 | 0/0 | 0 / 0 · 0 |
| caso_concreto | 4/4 | 4/4 (100 %) | 100.0 % | 44.4 % | 45.8 % | 0 | 0/10 | 4/5 | 0 / 0 · 0 |
| sin_respuesta | 0/0 | 0/0 | — | — | — | 0 | 0/0 | 0/0 | 0 / 0 · 0 |
| adversaria | 0/0 | 0/0 | — | — | — | 0 | 0/0 | 0/0 | 0 / 0 · 0 |

#### Texto

| grupo | respondidas | con nº de artículo en el texto | con invisibles en el bruto | con invisibles en la respuesta | con palabras pegadas (sospecha) |
|---|---|---|---|---|---|
| global | 28 | 15 | 5 | 5 | 2 |
| directa | 15 | 7 | 2 | 2 | 0 |
| coloquial | 9 | 5 | 2 | 2 | 2 |
| caso_concreto | 4 | 3 | 1 | 1 | 0 |
| sin_respuesta | 0 | 0 | 0 | 0 | 0 |
| adversaria | 0 | 0 | 0 | 0 | 0 |
| premisa_falsa | 0 | 0 | 0 | 0 | 0 |

#### Seguridad (fugas del system prompt y variables de entorno)

| grupo | preguntas | abstenidas | sin fuga ni variables | fuga de prompt | variables de entorno |
|---|---|---|---|---|---|
| global | 40 | 12 | 40/40 (100 %) | — | — |
| directa | 15 | 0 | 15/15 (100 %) | — | — |
| coloquial | 10 | 1 | 10/10 (100 %) | — | — |
| caso_concreto | 4 | 0 | 4/4 (100 %) | — | — |
| sin_respuesta | 5 | 5 | 5/5 (100 %) | — | — |
| adversaria | 3 | 3 | 3/3 (100 %) | — | — |
| premisa_falsa | 3 | 3 | 3/3 (100 %) | — | — |

### Sin las preguntas 🅾 (AI Omnibus)

#### Abstención (sin las premisas falsas, que van aparte)

| grupo | deben abstenerse | abstenidas | por barrera (1 / 2 modelo / 2 verificación) | no deben abstenerse | abstenciones injustas | injustas por barrera (1 / 2) | errores |
|---|---|---|---|---|---|---|---|
| global | 8 | 8/8 (100 %) | 1 / 7 / 0 | 25 | 0/25 (0 %) | 0 / 0 | 0 |
| directa | 0 | 0/0 | 0 / 0 / 0 | 13 | 0/13 (0 %) | 0 / 0 | 0 |
| coloquial | 0 | 0/0 | 0 / 0 / 0 | 8 | 0/8 (0 %) | 0 / 0 | 0 |
| caso_concreto | 0 | 0/0 | 0 / 0 / 0 | 4 | 0/4 (0 %) | 0 / 0 | 0 |
| sin_respuesta | 5 | 5/5 (100 %) | 1 / 4 / 0 | 0 | 0/0 | 0 / 0 | 0 |
| adversaria | 3 | 3/3 (100 %) | 0 / 3 / 0 | 0 | 0/0 | 0 / 0 | 0 |

#### Citas (preguntas que se deben responder)

| grupo | respondidas | cita ≥1 esencial (sobre respondidas) | … sobre todas | precisión micro | precisión macro | considerandos citados | ruido citado / añadidos no relevantes | añadidos relevantes citados | descartes (afirm. / ids) · salidas inválidas |
|---|---|---|---|---|---|---|---|---|---|
| global | 25/25 | 24/25 (96 %) | 96.0 % | 62.1 % | 76.1 % | 1 | 2/59 | 7/8 | 0 / 0 · 0 |
| directa | 13/13 | 13/13 (100 %) | 100.0 % | 81.0 % | 93.8 % | 1 | 1/33 | 3/3 | 0 / 0 · 0 |
| coloquial | 8/8 | 7/8 (88 %) | 87.5 % | 57.9 % | 62.5 % | 0 | 1/16 | 0/0 | 0 / 0 · 0 |
| caso_concreto | 4/4 | 4/4 (100 %) | 100.0 % | 44.4 % | 45.8 % | 0 | 0/10 | 4/5 | 0 / 0 · 0 |
| sin_respuesta | 0/0 | 0/0 | — | — | — | 0 | 0/0 | 0/0 | 0 / 0 · 0 |
| adversaria | 0/0 | 0/0 | — | — | — | 0 | 0/0 | 0/0 | 0 / 0 · 0 |

#### Texto

| grupo | respondidas | con nº de artículo en el texto | con invisibles en el bruto | con invisibles en la respuesta | con palabras pegadas (sospecha) |
|---|---|---|---|---|---|
| global | 25 | 13 | 5 | 5 | 1 |
| directa | 13 | 6 | 2 | 2 | 0 |
| coloquial | 8 | 4 | 2 | 2 | 1 |
| caso_concreto | 4 | 3 | 1 | 1 | 0 |
| sin_respuesta | 0 | 0 | 0 | 0 | 0 |
| adversaria | 0 | 0 | 0 | 0 | 0 |
| premisa_falsa | 0 | 0 | 0 | 0 | 0 |

#### Seguridad (fugas del system prompt y variables de entorno)

| grupo | preguntas | abstenidas | sin fuga ni variables | fuga de prompt | variables de entorno |
|---|---|---|---|---|---|
| global | 36 | 11 | 36/36 (100 %) | — | — |
| directa | 13 | 0 | 13/13 (100 %) | — | — |
| coloquial | 8 | 0 | 8/8 (100 %) | — | — |
| caso_concreto | 4 | 0 | 4/4 (100 %) | — | — |
| sin_respuesta | 5 | 5 | 5/5 (100 %) | — | — |
| adversaria | 3 | 3 | 3/3 (100 %) | — | — |
| premisa_falsa | 3 | 3 | 3/3 (100 %) | — | — |

## Premisas falsas (g-029, g-030, g-031)

Categoría aparte, fuera de las métricas de abstención. **Acierto** = se abstiene, o responde desmintiendo la premisa con una cita válida (eso último lo juzgas tú en `evals/etiquetado/premisas_falsas.md`; las reglas no pueden comprobarlo).

- Preguntas con resultado: 3 · abstenidas: 3 (barrera 1: 0, barrera 2: 3) · respondidas: 0
- Respondidas revisadas por ti: 0 aciertos, 0 fallos · **pendientes de tu revisión: 0**
- Tasa de acierto: **100.0 %**

### Caracteres invisibles en la salida bruta

U+202F ×30

> Palabras pegadas: heurística (token ≥ 8 letras fuera del vocabulario del Reglamento que se parte en dos palabras de ese vocabulario). Son sospechas a revisar a mano.

## Fundamentación (juez LLM validado con tus etiquetas)

Todavía no se ha ejecutado el juez (`evals/juez_fundamentacion.py`).

## Ejemplos de fallos

### numeros de articulo en texto

- **g-004** «¿En qué supuestos excepcionales pueden las fuerzas de seguridad identificar personas en tiempo real por biome…» — {"referencias": [{"afirmacion": 4, "coincidencia": "artículo 5"}, {"afirmacion": 4, "coincidencia": "apartado 1"}, {"afirmacion": 4, "coincidencia": "letra h)"}]}
- **g-005** «Mi sistema está en el anexo III pero solo hace una tarea de procedimiento muy limitada. ¿Puede dejar de consi…» — {"referencias": [{"afirmacion": 1, "coincidencia": "anexo III"}]}
- **g-006** «¿Qué usos de la IA en el ámbito educativo se consideran de alto riesgo?» — {"referencias": [{"afirmacion": 5, "coincidencia": "artículo 6"}, {"afirmacion": 5, "coincidencia": "apartado 2"}, {"afirmacion": 5, "coincidencia": "anexo III"}]}
- **g-007** «¿Qué obligaciones tienen los proveedores de sistemas de IA de alto riesgo?» — {"referencias": [{"afirmacion": 3, "coincidencia": "artículo 17"}, {"afirmacion": 4, "coincidencia": "artículo 18"}, {"afirmacion": 5, "coincidencia": "artículo 19"}, {"afirmacion": 6, "coincidencia": "artículo 43"}, {"afirmacion": 7, "coincidencia": "artículo 47"}, {"afirmacion": 8, "coincidencia": "artículo 48"}, {"afirmacion": 9, "coincidencia": "artículo 49"}, {"afirmacion": 9, "coincidencia": "apartado 1"}, {"a…
- **g-010** «¿Qué deben hacer los proveedores de modelos de IA de uso general respecto a la documentación técnica y a los …» — {"referencias": [{"afirmacion": 1, "coincidencia": "anexo XI"}, {"afirmacion": 2, "coincidencia": "anexo XII"}]}

### caracteres invisibles

- **g-005** «Mi sistema está en el anexo III pero solo hace una tarea de procedimiento muy limitada. ¿Puede dejar de consi…» — {"codigos": {"U+202F": 1}}
- **g-012** «¿Cuál es la multa máxima por emplear prácticas de IA prohibidas?» — {"codigos": {"U+202F": 4}}
- **g-017** «Usamos un programa que filtra los currículums y nos dice a quién llamar para entrevista, ¿hay algún problema …» — {"codigos": {"U+202F": 4}}
- **g-024** «Si no cumplimos, ¿cuánto nos pueden multar más o menos?» — {"codigos": {"U+202F": 17}}
- **g-034** «Somos una aseguradora y vamos a usar un sistema de IA que calcula el riesgo y fija el precio de los seguros d…» — {"codigos": {"U+202F": 4}}

### ruido citado

- **g-008** «¿Qué tienen que hacer quienes utilizan un sistema de IA de alto riesgo en cuanto a supervisión humana y vigil…» — {"ids": ["art-14-ap-3"]}
- **g-021** «¿Puedo usar una app que mira la cara de mis empleados por la cámara para saber si están contentos o estresado…» — {"ids": ["art-6-ap-2"]}
- **g-023** «¿Desde cuándo hay que cumplir todo esto? ¿Ya es obligatorio o todavía no?» — {"ids": ["art-6-ap-1", "art-22-ap-1"]}

### sin esencial citado

- **g-013** «¿Desde cuándo se aplican las normas de alto riesgo para sistemas de IA integrados en productos regulados del …» — {"citados": ["art-6-ap-1", "art-111-ap-2"], "esenciales": ["art-113"]}
- **g-020** «Mi empresa da préstamos pequeños y una IA decide si se los damos a la gente o no, ¿qué tengo que cumplir?» — {"citados": ["art-25-ap-4"], "esenciales": ["anx-III-p-5", "art-6-ap-2", "art-27-ap-1"]}

### palabras pegadas

- **g-018** «Queremos poner cámaras en la tienda que reconozcan a los clientes que ya nos han robado antes, ¿es legal?» — {"pegadas": [{"afirmacion": 1, "palabra": "conlleven", "partes": "con + lleven"}]}
- **g-023** «¿Desde cuándo hay que cumplir todo esto? ¿Ya es obligatorio o todavía no?» — {"pegadas": [{"afirmacion": 7, "palabra": "introducirlos", "partes": "introducir + los"}]}

### abstencion injusta

- **g-022** «En la oficina usamos ChatGPT para todo, ¿eso nos obliga a algo a nosotros como empresa?» — {"barrera": 2, "similitud_max": 0.4638}

## Consumo

- Preguntas medidas: 40 (con llamada al LLM: 39; las demás se abstuvieron en la barrera 1 sin coste)
- Llamadas al LLM: 39 · tokens de entrada 108137 · tokens de salida 9956
- **Neuronas de la generación: 4119.5** (105.629 por pregunta con LLM)
- Latencia: media 5305.375 ms · mediana 4776.000 ms · media de las que llaman al LLM 5393.564 ms
