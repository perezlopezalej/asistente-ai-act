# Evaluación de las respuestas (fase 4d)

Generado 2026-11-29T22:43:58+00:00 · modelo `@cf/openai/gpt-oss-120b` · umbral 0.45 · k = 5 · A (small-to-big) True, B (glosario) True, C (remisiones) True, reescritura False · temperatura 0.1 · huella `f37a929a893592a3`.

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

Juez `@cf/google/gemma-4-26b-a4b-it` · 100 afirmaciones juzgadas de 102 · 2 con error (excluidas).

> ⚠ **Muestra incompleta: 19 etiquetas válidas de 20; con tan pocas el acuerdo tiene un intervalo muy amplio.**

> ⚠ **Acuerdo bajo: kappa -0.027 < 0.6. La tasa de fundamentación del juez no es fiable.**

> ⚠ **Exactitud baja: 36.8 % < 75 %.**

> ⚠ **2 afirmaciones sin veredicto (error del juez): excluidas.**

### Acuerdo con tus etiquetas

- Afirmaciones etiquetadas por ti y juzgadas: **19**
- Reparto de TUS etiquetas: sí 7 · parcial 9 · no 3
- Reparto del juez en esas mismas: sí 16 · parcial 3 · no 0
- Exactitud: **36.8 %** · kappa de Cohen: **-0.027** · kappa binario (sí frente a no-sí): 0.019 · acuerdo esperado por azar: 38.5 %

Matriz de confusión (filas = tú, columnas = juez):

| tú \ juez | sí | parcial | no |
|---|---|---|---|
| sí | 6 | 1 | 0 |
| parcial | 8 | 1 | 0 |
| no | 2 | 1 | 0 |

Desacuerdos:

- `g-036#1` — tú: **parcial**, juez: **sí**. Afirmación: «El sistema de IA que la universidad pretende usar para detectar comportamientos prohibidos de los estudiantes durante los exámenes online está incluido en el Anexo III, punto d), que enumera los sistemas de IA destinado…» · Juez: La afirmación está respaldada íntegramente. El fragmento del Anexo III, punto 3, inciso d), menciona explícitamente los sistemas de IA destinados al seguimiento y detección de comportamientos prohibidos por parte de los estudiantes durante los exámenes en el …
- `g-035#1` — tú: **parcial**, juez: **sí**. Afirmación: «Los proveedores deben garantizar que, al interactuar directamente con personas físicas, estas estén informadas de que están conversando con un sistema de IA, salvo que resulte evidente para una persona razonablemente in…» · Juez: La afirmación es una síntesis fiel de la obligación y la excepción descritas en el fragmento. Aunque el texto original añade los adjetivos 'atenta y perspicaz' y una excepción adicional para sistemas de detección de delitos, la proposición principal sobre el …
- `g-006#2` — tú: **parcial**, juez: **sí**. Afirmación: «Los sistemas de IA utilizados para evaluar los resultados del aprendizaje, incluso cuando dichos resultados se empleen para orientar el proceso de aprendizaje de los estudiantes, se consideran de alto riesgo.» · Juez: La afirmación está respaldada íntegramente. El fragmento (Anexo III, punto 3, inciso b) establece explícitamente que los sistemas de IA destinados a evaluar los resultados del aprendizaje se consideran de alto riesgo, incluyendo la condición de que dichos res…
- `g-037#8` — tú: **parcial**, juez: **sí**. Afirmación: «Tiene la obligación de vigilar, documentar y comunicar sin demora indebida a la Oficina de IA y a las autoridades nacionales competentes cualquier incidente grave y las medidas correctoras, de acuerdo con el artículo 55…» · Juez: La afirmación es una paráfrasis casi exacta del artículo 55, apartado 1, letra c). El fragmento respalda la obligación de vigilar, documentar y comunicar sin demora indebida a la Oficina de IA y a las autoridades nacionales competentes la información sobre in…
- `g-025#3` — tú: **no**, juez: **parcial**. Afirmación: «Por tanto, la creación del vídeo con la voz del jefe que no ha pronunciado esas palabras es posible bajo el Reglamento, siempre que se cumpla la obligación de divulgar que el contenido es sintético y se indique de forma…» · Juez: La afirmación no está respaldada porque los fragmentos no establecen que la creación de dicho contenido sea 'posible bajo el Reglamento'. El texto solo describe las obligaciones de transparencia y divulgación aplicables en caso de que se realice, pero no otor…
- `g-037#5` — tú: **parcial**, juez: **sí**. Afirmación: «Hasta que se publique una norma armonizada, el proveedor puede recurrir a un código de buenas prácticas aprobado para demostrar el cumplimiento de sus obligaciones, según el artículo 53, apartado 4.» · Juez: La afirmación es respaldada íntegramente por el fragmento citado. El texto establece explícitamente que los proveedores de modelos de IA de uso general pueden recurrir a códigos de buenas prácticas para demostrar el cumplimiento de las obligaciones del aparta…
- `g-037#7` — tú: **parcial**, juez: **sí**. Afirmación: «Debe evaluar y mitigar los riesgos sistémicos a escala de la Unión que puedan derivarse del desarrollo, la puesta en el mercado o el uso del modelo, según el artículo 55, apartado 1, letra b).» · Juez: La afirmación es una paráfrasis casi exacta del artículo 55, apartado 1, letra b), que establece la obligación de evaluar y mitigar los riesgos sistémicos a escala de la Unión derivados del desarrollo, la introducción en el mercado o el uso de modelos de IA d…
- `g-021#2` — tú: **sí**, juez: **parcial**. Afirmación: «El responsable del despliegue de dicho sistema debe informar a los empleados sobre su funcionamiento y tratar sus datos personales conforme a los Reglamentos (UE) 2016/679, 2018/1725 y la Directiva 2016/680, salvo que e…» · Juez: La afirmación no está respaldada porque incluye la premisa 'lo cual no aplica en este caso', una conclusión fáctica sobre un supuesto específico que no se deduce de los fragmentos legales proporcionados. Los fragmentos establecen la norma y la excepción, pero…
- `g-037#9` — tú: **parcial**, juez: **sí**. Afirmación: «Debe garantizar un nivel adecuado de protección de la ciberseguridad tanto para el modelo como para su infraestructura física, conforme al artículo 55, apartado 1, letra d).» · Juez: La afirmación está respaldada íntegramente. El fragmento del artículo 55, apartado 1, letra d), establece explícitamente la obligación de velar por un nivel adecuado de protección de la ciberseguridad tanto para el modelo de IA de uso general con riesgo sisté…
- `g-020#2` — tú: **parcial**, juez: **sí**. Afirmación: «El acuerdo escrito entre el proveedor y los terceros debe basarse en el estado de la técnica generalmente reconocido y no se aplicará a terceros que ofrezcan herramientas o componentes bajo una licencia libre y de códig…» · Juez: La afirmación es una paráfrasis precisa de las obligaciones y excepciones contenidas en el artículo 25, apartado 4. Se confirma la base en el estado de la técnica y la excepción para terceros que suministren componentes bajo licencias libres y de código abier…
- `g-004#1` — tú: **no**, juez: **sí**. Afirmación: «Las fuerzas de seguridad pueden utilizar sistemas de identificación biométrica remota en tiempo real en espacios de acceso público con fines de garantía del cumplimiento del Derecho cuando exista una situación de urgenc…» · Juez: La afirmación está respaldada. Los fragmentos permiten el uso de sistemas de identificación biométrica remota en tiempo real en espacios públicos para garantizar el cumplimiento del Derecho en situaciones de urgencia debidamente justificadas, permitiendo incl…
- `g-001#2` — tú: **no**, juez: **sí**. Afirmación: «Debe poder mostrar capacidad de adaptación después del despliegue.» · Juez: La afirmación es una característica que define a un sistema de IA según el fragmento citado. El texto establece explícitamente que un sistema de IA es aquel que «puede mostrar capacidad de adaptación tras el despliegue», por lo que la proposición está respald…

### Tasa de fundamentación según el juez

| grupo | juzgadas | sí | parcial | no | fundamentación estricta (sí) | laxa (sí + parcial) |
|---|---|---|---|---|---|---|
| global | 100 | 76/100 (76 %) | 24/100 (24 %) | 0/100 (0 %) | 76.0 % | 100.0 % |
| directa | 49 | 40/49 (82 %) | 9/49 (18 %) | 0/49 (0 %) | 81.6 % | 100.0 % |
| coloquial | 30 | 22/30 (73 %) | 8/30 (27 %) | 0/30 (0 %) | 73.3 % | 100.0 % |
| caso_concreto | 21 | 14/21 (67 %) | 7/21 (33 %) | 0/21 (0 %) | 66.7 % | 100.0 % |

Sin las preguntas 🅾 (AI Omnibus):

| grupo | juzgadas | fundamentación estricta (sí) | laxa (sí + parcial) |
|---|---|---|---|
| global | 87 | 73.6 % | 100.0 % |
| directa | 46 | 82.6 % | 100.0 % |
| coloquial | 20 | 60.0 % | 100.0 % |
| caso_concreto | 21 | 66.7 % | 100.0 % |

Preguntas con TODAS sus afirmaciones en «sí»: 14/28 (50 %).

Afirmaciones no respaldadas del todo (parcial / no), con la justificación del juez:

- `g-002#2` (parcial): «El proveedor es una persona física o jurídica, autoridad pública, órgano u organismo que desarrolla un sistema de IA o un modelo de IA de uso general y lo introduce en el mercado o lo pone en servici…» — La afirmación es casi idéntica al fragmento, pero introduce una ligera imprecisión en la parte final: dice que el proveedor introduce 'un sistema de IA o un modelo de IA de uso general', mientras que el texto original especifica que lo que se introduce o pone…
- `g-002#3` (parcial): «La diferencia esencial es que el proveedor es quien crea y comercializa el sistema de IA, mientras que el responsable del despliegue es quien lo utiliza bajo su propia autoridad, sin ser necesariamen…» — La afirmación sobre el responsable del despliegue está respaldada. Sin embargo, la proposición de que el proveedor es quien 'comercializa' no está plenamente respaldada, ya que el texto dice que lo 'introduce en el mercado o pone en servicio', lo cual es un c…
- `g-007#2` (parcial): «Deben indicar en el sistema, en el embalaje o en la documentación su nombre, nombre comercial o marca registrada y su dirección de contacto.» — La afirmación es parcial porque omite el sujeto esencial: la obligación recae específicamente en los 'proveedores de sistemas de IA de alto riesgo'. Al no especificar quién debe realizar la acción, la proposición es incompleta respecto al alcance definido en …
- `g-007#3` (parcial): «Tienen que contar con un sistema de gestión de la calidad que cumpla lo dispuesto en el artículo 17.» — La afirmación es incompleta porque no especifica el sujeto. Aunque el fragmento indica que los proveedores de sistemas de IA de alto riesgo deben contar con dicho sistema, la afirmación no menciona quiénes tienen esa obligación, lo que impide verificar su alc…
- `g-007#4` (parcial): «Deben conservar la documentación a que se refiere el artículo 18.» — La afirmación es incompleta porque no especifica quiénes son los sujetos obligados. Aunque el fragmento indica que los proveedores de sistemas de IA de alto riesgo deben conservar dicha documentación, la afirmación omite este sujeto esencial, lo que impide ve…
- `g-007#9` (parcial): «Cumplirán las obligaciones de registro previstas en el artículo 49, apartado 1.» — La afirmación es incompleta porque no especifica quiénes son los sujetos que deben cumplir dicha obligación. Aunque el fragmento indica que los proveedores de sistemas de IA de alto riesgo deben cumplir las obligaciones del artículo 49, apartado 1, la afirmac…
- `g-008#1` (parcial): «Los usuarios deben garantizar que el sistema de IA de alto riesgo pueda ser supervisado eficazmente por personas físicas durante todo el periodo de uso, dotándolo de interfaces humano‑máquina adecuad…» — La afirmación atribuye la obligación a los 'usuarios', mientras que el fragmento establece que los sistemas deben 'diseñarse y desarrollarse' de ese modo, lo que implica una responsabilidad de los proveedores, no de los usuarios.
- `g-009#1` (parcial): «Los proveedores deben informar a las personas físicas de que están interactuando con un sistema de IA cuando el sistema está destinado a interactuar directamente con ellas.» — La afirmación no está totalmente respaldada porque omite las excepciones establecidas en el texto: la obligación no se aplica si resulta evidente para una persona razonablemente informada, ni en sistemas de IA autorizados por ley para la detección o investiga…
- `g-013#2` (parcial): «Para los sistemas de IA de alto riesgo que ya se habían introducido en el mercado o puesto en servicio antes del 2 de agosto de 2026, el Reglamento solo les será aplicable a partir de esa fecha si a …» — La afirmación incluye la 'finalidad prevista' como condición para la aplicabilidad, pero el fragmento solo menciona 'cambios significativos en su diseño'. Al añadir un elemento no contenido en el texto, la proposición no está plenamente respaldada.
- `g-017#2` (parcial): «El Reglamento no prohíbe expresamente el uso de este tipo de sistemas, siempre que no se empleen técnicas subliminales, manipuladoras o discriminatorias prohibidas en el artículo 5, apartado 1.» — La afirmación no puede ser validada porque los fragmentos no definen qué es 'este tipo de sistemas'. Al no haber un referente previo en el texto proporcionado, no es posible determinar si el Reglamento los prohíbe o no, ni si su uso está condicionado a la aus…
- `g-018#2` (parcial): «Aunque el artículo 5, apartado 5 permite que los Estados miembros autoricen, total o parcialmente, el uso de dichos sistemas, la autorización debe especificar claramente los objetivos permitidos y lo…» — La proposición sobre la obligación de especificar objetivos y delitos está respaldada, pero la afirmación de que 'la tienda no se enmarca en esos objetivos ni en los delitos enumerados' no está respaldada, ya que los fragmentos no mencionan ninguna 'tienda' n…
- `g-020#1` (parcial): «Si la IA que utiliza su empresa para decidir la concesión de préstamos se considera un sistema de IA de alto riesgo, el proveedor del sistema y cualquier tercero que suministre componentes, herramien…» — La afirmación es parcial porque no menciona la excepción establecida en el fragmento: el acuerdo escrito no es obligatorio para terceros que suministren herramientas, servicios, procesos o componentes bajo una licencia libre y de código abierto (distintos de …
- `g-021#1` (parcial): «Un sistema de reconocimiento de emociones que analiza la cara de las personas a través de una cámara está definido como «sistema de reconocimiento de emociones» y se considera un sistema de IA de alt…» — La definición de 'sistema de reconocimiento de emociones' es correcta. Sin embargo, no se puede deducir que un sistema de reconocimiento de emociones sea de alto riesgo por el mero hecho de usarse en el contexto laboral; los fragmentos solo listan usos especí…
- `g-021#2` (parcial): «El responsable del despliegue de dicho sistema debe informar a los empleados sobre su funcionamiento y tratar sus datos personales conforme a los Reglamentos (UE) 2016/679, 2018/1725 y la Directiva 2…» — La afirmación no está respaldada porque incluye la premisa 'lo cual no aplica en este caso', una conclusión fáctica sobre un supuesto específico que no se deduce de los fragmentos legales proporcionados. Los fragmentos establecen la norma y la excepción, pero…
- `g-024#4` (parcial): «Para infracciones que no sean la prohibición del artículo 5 ni las enumeradas en el artículo 99, apartado 4, la multa puede ser de hasta 1 500 000 EUR (cuando se trata del incumplimiento de la prohib…» — La afirmación incluye una proposición no respaldada: menciona que la multa de 1.500.000 EUR aplica 'cuando se trata del incumplimiento de la prohibición del artículo 5 por parte del propio sistema de IA'. Los fragmentos solo vinculan la multa a la prohibición…
- `g-025#2` (parcial): «Esta obligación de transparencia no tiene excepciones para usos comerciales o de campaña, salvo que la ley autorice su uso para detectar, prevenir, investigar o enjuiciar delitos, lo cual no es aplic…» — La afirmación no está respaldada porque los fragmentos no mencionan que la obligación no tenga excepciones para 'usos comerciales o de campaña'. Además, la afirmación incluye una conclusión sobre la inaplicabilidad al 'caso planteado', información que no figu…
- `g-025#3` (parcial): «Por tanto, la creación del vídeo con la voz del jefe que no ha pronunciado esas palabras es posible bajo el Reglamento, siempre que se cumpla la obligación de divulgar que el contenido es sintético y…» — La afirmación no está respaldada porque los fragmentos no establecen que la creación de dicho contenido sea 'posible bajo el Reglamento'. El texto solo describe las obligaciones de transparencia y divulgación aplicables en caso de que se realice, pero no otor…
- `g-034#3` (parcial): «Como sistema de IA de alto riesgo, debe cumplir los requisitos específicos establecidos en el Reglamento, incluyendo la evaluación de riesgos, la documentación técnica, la garantía de calidad y la vi…» — La afirmación menciona requisitos específicos como la evaluación de riesgos, la documentación técnica y la garantía de calidad, pero los fragmentos solo mencionan genéricamente que existen 'requisitos específicos para los sistemas de IA de alto riesgo' sin en…
- `g-034#4` (parcial): «Las autoridades de vigilancia del mercado pueden evaluar el sistema para verificar su cumplimiento y, si detectan riesgos para la salud, la seguridad o los derechos fundamentales, pueden exigir medid…» — La afirmación es parcial porque, aunque los fragmentos respaldan la facultad de evaluar el cumplimiento y exigir medidas correctoras al operador, no mencionan explícitamente que el motivo para exigir dichas medidas sea la detección de 'riesgos para la salud o…
- `g-036#3` (parcial): «Como sistema de alto riesgo, la universidad debe garantizar que el sistema sea resistente a intentos no autorizados de alteración, implementando medidas técnicas de ciberseguridad adecuadas, como la …» — La proposición de que la universidad debe garantizar la resistencia es no respaldada, ya que los fragmentos no mencionan a la 'universidad' ni definen quién es el sujeto obligado; el texto solo establece obligaciones generales para los 'sistemas de IA de alto…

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
- Neuronas del juez: 1229.1 en 102 llamadas (**total con la generación: 5348.6**)
