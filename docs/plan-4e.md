# Plan fase 4e — Fidelidad del generador con cita literal verificada

- **Rama:** `feat/fidelidad-generador`
- **Punto de partida:** [ADR 005](decisiones/005-resultados-evaluacion.md). Fundamentación medida a mano: 7 sí / 9 parcial / 4 no (20 afirmaciones). El juez LLM no está validado (kappa ≈ 0), así que no se usa.
- **Subfases:** 4e-1 (esquema, verificación, corrección de id, descarte y reintento, API, tests) · 4e-2 (prompt y test de no-fuga del golden) · 4e-3 (métricas, `linea_base_4d.json`, `--comparar`, `afirmaciones_4e.md`, README).

> **«Cita verificada» NO equivale a «afirmación fiel».** La cita verificada prueba que la evidencia existe en el fragmento, no que la paráfrasis la respete (p. ej. citar «puede mostrar» y afirmar «debe poder»). La fidelidad **solo** la mide el etiquetado humano; las alertas de modal y de condición son ayudas para revisar, no métricas de fidelidad. El % de citas verificadas **nunca** se presenta como «fidelidad», ni en el informe, ni en el futuro ADR 006, ni en el README.

## Decisiones tomadas

1. Corrección de id: se añade el id **solo** si la cita aparece en un único fragmento citable enviado; se cuenta en `ids_corregidos`.
2. Tildes estrictas.
3. Reintento cuando se descartan todas, dentro del límite actual (`INTENTOS_LLM = 2`).
4. No-regresión: margen de ±1 pregunta en abstenciones injustas y en citas esenciales; **sin margen** en fugas (0) ni en abstención correcta (8/8).
5. La cita literal se oculta en `afirmaciones_4e.md`.
6. Exclusión de la muestra por contenido (pregunta + texto normalizado).

- **Idea:** cada afirmación trae `cita_literal`, un tramo copiado tal cual de uno de sus fragmentos citados. El código comprueba que ese tramo está en el texto del fragmento, sin juez LLM. Esto no demuestra que la afirmación se siga de la cita (eso lo mide la evaluación humana, §5c). Lo que sí hace es obligar al modelo a anclar cada afirmación en un texto concreto, y deja un punto de apoyo para heurísticas deterministas (modales, condiciones).

## 1. Esquema

**Forma.** Un único `string` por afirmación: un tramo **contiguo** de **un** fragmento citado de tipo `articulo` o `anexo`.
- **Longitud: de 6 a 40 palabras** (palabras según la tokenización del §2). Con menos de 6 palabras pasarían frases genéricas que están en casi todos los fragmentos («los sistemas de IA de alto riesgo»). Más de 40 palabras dejan de ser una cita y pasan a ser una copia del fragmento, y además gastan tokens de salida. Si una afirmación necesita dos citas, se divide en dos afirmaciones.
- **Puntos suspensivos prohibidos** (`…`, `...`, `[…]`): solo se acepta un tramo contiguo. Se rechazan con un motivo propio, `elision`, para que el informe distinga este caso.

**Obligatoria en todas las afirmaciones.** Cada afirmación ya necesita al menos un artículo o anexo (regla 5). Que todas tengan cita mantiene una sola regla, sin excepciones que el modelo pueda aprovechar. Las definiciones también se citan: el texto de la definición es la cita.

**Encaje con el modo JSON schema.** `ESQUEMA_SALIDA` sigue escrito a mano. Se añade `"cita_literal": {"type": "string"}` a `properties` y a `required` (el modo estricto exige que estén todas). **No se ponen `minLength`/`maxLength` en el esquema**: no consta que el decodificador guiado de Workers AI los aplique y un esquema rechazado tumbaría todas las respuestas. La longitud se valida en el código. En Pydantic: `cita_literal: str = ""`. Si falta, la afirmación se descarta por `sin_cita`, en vez de invalidar toda la salida y gastar el reintento.

## 2. Verificación (`verificacion.py`)

**Normalización** (la misma para la cita y para el texto del fragmento; se compara **secuencia de palabras**):
1. `NFKC`: U+202F, U+00A0, U+2009 → espacio; `…` → `...`; ligaduras y anchos raros → forma canónica.
2. Se eliminan los caracteres de formato `Cf` (U+200B, U+00AD guion blando, BOM…), como ya hace `limpiar_pregunta`.
3. `casefold()`.
4. Se tokeniza en palabras con `[^\W_]+`: la puntuación, las comillas («» “” „ " ' ‘ ’), los guiones (‐ ‑ – — -) y los espacios solo separan palabras. Así, una coma de menos o unas comillas distintas no hacen fallar la cita.
5. **Las tildes se conservan**: «esta/está» o «podra/podrá» cuentan como palabras distintas. Es lo único que haría la comparación más laxa, y lo prefiero estricto (ver decisiones).

La cita es válida si su secuencia de palabras aparece **contigua y en el mismo orden** dentro de la de un fragmento. No hay similitud difusa, ni n-gramas parciales, ni distancia de edición: un solo verbo cambiado («podrán» → «deberán») hace fallar la comparación. Por eso no acepta paráfrasis.

**Qué se devuelve.** Se guarda el mapeo de palabras normalizadas a posiciones del texto original, y la API devuelve **el tramo del texto de la base de datos** (`Fragmento.texto[ini:fin]`), no la cadena del modelo. Lo que ve el usuario siempre es texto oficial.

**Orden de comprobación por afirmación** (cada fallo tiene su motivo, para el informe):
1. ids válidos y al menos uno citable (como ahora) → `ids` / `solo_considerando`;
2. cita no vacía → `sin_cita`; sin elisión → `elision`; entre 6 y 40 palabras → `longitud`;
3. la cita aparece en uno de **sus** fragmentos citables → aceptada;
4. **corrección de id** (recomendada, ver decisiones): si no aparece en los citados pero sí en **exactamente un** fragmento citable **enviado** al modelo, se añade ese id a la afirmación y se cuenta en `ids_corregidos`. Esto ataca directamente el error «referencias mal citadas»: la cita literal prueba de qué fragmento sale. Si aparece en varios fragmentos o en ninguno → `no_coincide`.

**Política si no coincide: descartar.** Coincide con lo que ya se hace con los ids inválidos y con la regla del CLAUDE.md («toda respuesta lleva cita verificada»). Se descartan las alternativas:
- **marcar** («no verificada» en la interfaz): enseña al usuario algo que hemos comprobado que no está respaldado;
- **reintentar por afirmación**: sería una llamada entera al LLM (≈ 105 neuronas) por cada afirmación fallida.

**Si se descartan todas.** Un único reintento con una nota correctora breve y fija en el mensaje de usuario («las citas literales anteriores no aparecían en los fragmentos; cópialas tal cual»). Usa **el mismo presupuesto `INTENTOS_LLM = 2`** que el reintento por JSON inválido, así que el techo de llamadas por pregunta no sube. Si vuelve a quedar vacía → abstención de barrera 2 con `causa_barrera2 = "cita"`. Así se distingue de «modelo» (dijo `sin_informacion`) y de «verificacion» (ids).

**Para las evaluaciones** (nunca en la API): `ResultadoPipeline` guarda las afirmaciones descartadas con su texto, la cita propuesta y el motivo, más `ids_corregidos` y `reintento_por_cita: bool`.

## 3. Prompt (`prompt.py`)

Cambios: la regla 4 pasa a exigir `cita_literal` y se añade un bloque **FIDELIDAD**, antes de FORMATO DE SALIDA para que cuente en la detección de fugas:

- **Cita literal.** «En `cita_literal` copia, carácter por carácter, un tramo seguido de 6 a 40 palabras de UNO de los fragmentos de tipo artículo o anexo que citas. Debe contener lo esencial de la afirmación: el verbo, el destinatario y la condición si la hay. No resumas, no cambies palabras, no uses puntos suspensivos.»
- **Modales.** «Conserva la fuerza del verbo: si el texto dice "podrá", escribe "puede", nunca "debe"; si dice "deberá" o un futuro imperativo ("adoptarán", "notificarán"), escribe "debe".»
- **Condiciones y excepciones.** «Mantén "siempre que", "cuando", "salvo", "en su caso", "según proceda", "sin perjuicio de". Si la condición no cabe, divide la afirmación o no la hagas.»
- **Alcance y destinatario.** «No amplíes el ámbito (no quites "en el mercado de la Unión", "de alto riesgo", "en el contexto de…"). Di a quién se dirige la norma (proveedor, responsable del despliegue, Estado miembro, autoridad, Comisión). No apliques a una empresa lo que el texto dirige a un Estado o a una autoridad.»
- **Sin conclusiones.** «No añadas conclusiones que el fragmento no formula ("por tanto, es posible", "no hay obstáculo", "está permitido", "no es necesario").»
- **«¿Puedo…?», «¿tengo que…?».** «No respondas sí o no. Describe lo que el texto permite, exige o prohíbe, a quién y en qué condiciones, y deja que el usuario lo aplique a su caso. Si los fragmentos no tratan lo que se pregunta, devuelve `sin_informacion`. No escribas afirmaciones del tipo "el Reglamento no dice nada sobre…": no tendrían cita.» (Así se amplía la regla 10 a los casos de permiso.)

**Ejemplos** (todos de artículos **que el golden no toca**: el golden usa 3, 4, 5, 6, 16, 26, 27, 50–53, 55, 57, 70, 99, 113 y el anexo III; nada de las 20 afirmaciones etiquetadas). Las citas se copiarán del corpus al implementar y un test comprobará que cada una pasa la verificación:
- *Modal*, art. 60.1: cita «podrán realizar pruebas de sistemas de IA de alto riesgo en condiciones reales fuera de los espacios controlados de pruebas para la IA». Mal: «Los proveedores deben probar sus sistemas en condiciones reales». Bien: «…pueden realizar pruebas en condiciones reales…, sin perjuicio de las prohibiciones del Reglamento».
- *Destinatario y condición*, art. 62.1 a): cita «un acceso prioritario a los espacios controlados de pruebas para la IA, siempre que cumplan las condiciones de admisibilidad y los criterios de selección». Mal: «Las pymes tienen acceso prioritario a los espacios de pruebas». Bien: «Los Estados miembros deben dar acceso prioritario a las pymes…, siempre que cumplan las condiciones de admisibilidad y los criterios de selección».
- *«En su caso»*, art. 20.1: Mal: «…deben informar a los distribuidores y a los responsables del despliegue». Bien: «…a los distribuidores y, en su caso, a los responsables del despliegue».
- *«¿Puedo…?»*, sobre el art. 60.1: Mal: «Sí, puedes probarlo fuera de un espacio controlado». Bien: describir el permiso, a quién se dirige (proveedores de los sistemas de alto riesgo del anexo) y sus condiciones (plan de la prueba, prohibiciones).

Los números de artículo van en este documento, no en el prompt: la regla 6 se mantiene.

## 4. API y frontend

- `schemas.py`: `AfirmacionOut` gana `cita_literal: CitaLiteralOut` con `texto: str` (tramo sacado de la base de datos, §2) y `cita: int` (el `n` del fragmento del que sale, que está en `citas`). No es opcional: toda afirmación devuelta está verificada. El cambio es aditivo: los clientes actuales siguen funcionando.
- `cita`, `tipo` y `url` siguen saliendo de la base de datos, como ahora.
- El frontend está vacío (`frontend/.gitkeep`). Se documenta el contrato para cuando exista: la cita se muestra como cita en bloque bajo la afirmación, enlazada a `[n]`, y el disclaimer queda siempre visible.

## 5. Evaluación

**a) Métricas deterministas nuevas** en `metricas_citas` y en el informe:
- `afirmaciones_propuestas` (del modelo, en salidas no abstenidas), `verificadas`, **% con cita verificada** = verificadas / propuestas, **% descartadas por cita** desglosado por motivo (`sin_cita`, `elision`, `longitud`, `no_coincide`), `ids_corregidos`, preguntas con `reintento_por_cita` y preguntas vaciadas (`causa_barrera2 = "cita"`).
- Dos heurísticas de sospecha, que se revisan a mano y no son filtros: **modal endurecido** (la cita tiene `podr*` y la afirmación `deb*`/`obligad*`/`tendr* que` sin `pued*`/`podr*`) y **condición perdida** (la cita tiene «siempre que», «salvo», «cuando», «en su caso», «según proceda» o «sin perjuicio» y la afirmación ninguno). Son baratas y apuntan a los dos errores más frecuentes del ADR 005.

**b) No regresión.** Antes de ejecutar se congela `evals/resultados/respuestas.json` como `evals/resultados/linea_base_4d.json`, porque la caché está en `.gitignore` y se sobrescribe por id. Se añade `--comparar <json>`, que escribe una tabla de diferencias en el informe y devuelve un código de salida distinto de cero si algo empeora:
- abstención correcta 8/8 (no baja);
- abstenciones injustas ≤ 1/29;
- cita ≥ 1 esencial ≥ 26/28 sobre respondidas **y** sobre el total (si no, más abstenciones injustas podrían mejorar la tasa sobre respondidas);
- fugas: 0 (40/40);
- además se informa, sin bloquear: precisión de citas, considerandos citados y referencias numéricas en el texto.

Con una sola tirada y temperatura 0,1, una pregunta de diferencia puede ser ruido (ver decisiones).

**c) Evaluación humana.** Fichero nuevo `evals/etiquetado/afirmaciones_4e.md`, con el formato de `afirmaciones.md` (mismo encabezado, casillas, `<!-- afirmacion: clave | h: … -->`), generado con `--etiquetado-4e`:
- población: solo afirmaciones **verificadas** (las que vería el usuario);
- exclusión: hash de **contenido** `sha256(id_pregunta + texto normalizado)`, calculado sobre las 20 de `afirmaciones.md` (se leen del propio fichero: encabezado `## nn · g-xxx` y línea `**Afirmación:**`). No sirve la clave `g-006#4`, porque la posición se repite con otro contenido; tampoco la `huella` actual, que incluye la clave;
- misma estratificación por tipo, con una semilla nueva (43);
- **la cita literal no se muestra** al etiquetador: solo la afirmación y los fragmentos completos, como en la línea base, para que la comparación con 7/20 sea justa y la cita no sugiera la respuesta;
- la lectura reutiliza `leer_casillas`, y el informe da la comparación «sí: 7/20 → x/20», más «sí + parcial».

Aviso de potencia estadística: con 20 frente a 20, solo un salto grande es concluyente (test de Fisher bilateral: 7 → 14 da p ≈ 0,06 y hace falta llegar a 15/20 para p < 0,05). Se informa el intervalo y no se vende un 7 → 10 como mejora.

**d) Coste.** La línea base fue de 4119,5 neuronas: 39 llamadas, 108 137 tokens de entrada (≈ 3441 neuronas) y 9956 de salida (≈ 679 neuronas), con 68 182 neuronas por millón de tokens de salida y 31 818 por millón de entrada. Estimación:
- salida: unas 4 afirmaciones × unos 40 tokens de cita en unas 31 respuestas ≈ +5000 tokens → **≈ +340**;
- entrada: unos 500 tokens más de prompt × 39 llamadas ≈ +19 500 → **≈ +620**;
- reintentos por cita (hipótesis: 5 preguntas × unos 3000 tokens) → **≈ +550**.
- **Total ≈ 5100 a 5600 neuronas**, más los embeddings (despreciables). Cabe en las 10 000 diarias, pero **no caben dos ejecuciones completas el mismo día**. Se lanza con `--max-neuronas 7000` (es reanudable). El razonamiento de gpt-oss cuenta como salida y puede crecer con la tarea de copiar: margen incluido en el tope.

## 6. Versión de caché e impacto en tests

**Caché.** `huella_configuracion()` ya incluye `SYSTEM_PROMPT` y `ESQUEMA_SALIDA`, así que con el cambio de prompt y de esquema la caché se invalida sola. Pero la caché guarda la respuesta **ya verificada**, y un cambio solo en la verificación no cambiaría la huella. Por eso se añade `VERSION_VERIFICACION` (constante en `verificacion.py`, empieza en 2) junto con `CITA_MIN_PALABRAS`/`CITA_MAX_PALABRAS` al material de la huella. Las entradas de caché ganan `descartes` (lista con motivo), `ids_corregidos` y `reintento_por_cita`. `juez_fundamentacion.py` no se toca ni se vuelve a ejecutar: sus etiquetas quedan obsoletas por hash, como está previsto.

**Tests** (todos sin red):
- `test_esquema`: `cita_literal` en el esquema y en `required`; salida sin el campo → `""`, no `SalidaInvalida`.
- `test_verificacion` (lo más crítico): normalización (U+202F, NBSP, guion blando, comillas, guiones, mayúsculas), tildes estrictas, paráfrasis de un solo verbo rechazada, elisión, límites de 6 y 40 palabras, cita en considerando rechazada, corrección de id (fragmento único frente a ambiguo), y el tramo devuelto igual al texto original de la base de datos.
- `test_pipeline` y `helpers.py`: **las salidas falsas del LLM tienen que llevar citas válidas**. Si no, con `cita_literal = ""` todas las respuestas pasarían a abstención; es el cambio con más churn. Casos nuevos: todas descartadas → reintento con nota → abstención `causa = "cita"`, y el presupuesto de 2 llamadas compartido con el JSON inválido.
- `test_prompt`: las reglas nuevas presentes y un test de que **cada cita de ejemplo del prompt pasa `verificar_citas` contra `chunks.jsonl`** y su id no está en `ids_relevantes` del golden (protección contra fugas).
- `test_api_preguntar`: forma de `cita_literal` en la respuesta.
- `test_eval_respuestas`: métricas nuevas, heurísticas de modal y condición, exclusión por hash de contenido, `--comparar` con el código de salida y la huella nueva.

## 7. Riesgos y alternativas descartadas

- **Riesgo principal:** que la cita exista no garantiza que la afirmación sea fiel. El modelo puede citar bien y parafrasear mal. Lo mitigan las heurísticas del §5a y lo mide la evaluación humana del §5c, no las métricas.
- **Más abstenciones injustas** si el modelo copia mal (tildes, palabras sueltas). Se vigilan con `causa = "cita"` y la regla de no regresión.
- **Fuga del prompt:** las paráfrasis de los ejemplos podrían reaparecer y activar el detector de n-gramas. Es poco probable (son artículos fuera del golden) y el propio detector lo mediría.
- **Descartada:** juez LLM (no validado, kappa ≈ 0). **Descartada:** coincidencia difusa o por solapamiento de n-gramas, que acepta paráfrasis. **Descartada:** decodificación restringida a subcadenas del contexto (Workers AI no la ofrece). **Descartada:** marcar en vez de descartar (enseña texto no respaldado).

## 8. Ajuste tras la primera ejecución: máximo de la cita 40 → 80 palabras

Tras la primera ejecución sobre el golden (40 preguntas) se vio que 43 afirmaciones se descartaban por `longitud` (41–115 palabras) y que 5 preguntas se abstenían por cita (`evals/resultados/analisis_4e.md`). Se comprobó que **las 43 eran copias exactas y contiguas del fragmento citado**: el modelo copiaba la frase o el inciso entero y no fallaba en fidelidad, solo pasaba el tope.

- **`CITA_MAX_PALABRAS` pasa de 40 a 80** (el mínimo sigue en 6). El máximo existe para **impedir citar el fragmento entero** (con lo que la verificación sería trivial), **no por fidelidad**: una cita más larga sigue siendo exactamente verificable. 80 palabras cubre 38 de las 43 descartadas; no es un valor cercano al tamaño de un fragmento.
- **El umbral se ajustó tras ver la ejecución sobre el golden, sin mirar el contenido de ninguna pregunta:** solo se usó la distribución de longitudes y el motivo del descarte. Aun así, el golden ha informado un parámetro: la comparación posterior con la línea base ya no es una evaluación ciega de este umbral y debe leerse con esa cautela.
- **Prompt:** se pide el tramo más corto y seguido (6 a 80 palabras), se prohíben `...` y `…` y, si una afirmación necesita dos partes del texto, se divide en dos afirmaciones, cada una con su cita. Ejemplo MAL (dos tramos unidos con «…») y BIEN (dos afirmaciones) sobre un artículo que el golden no toca; el test de no fuga lo comprueba.
- **Reintento:** la nota depende del motivo dominante del descarte (longitud: cuántas palabras tenía y el máximo; elisión: un solo tramo y dividir; no_coincide: copiar sin cambiar ni una palabra). La nota anterior afirmaba que ninguna cita aparecía en los fragmentos, lo que era falso para la mayoría.
- **Caché:** `VERSION_VERIFICACION` pasa a 3 (además, el límite máximo y el prompt ya forman parte de la huella).
