# Análisis de descartes por cita literal (primera ejecución tras la 4e)

Fuente: `evals/cache/respuestas/*.json` (40 ficheros: 21 respondidas, 19 abstenidas; ver nota) y `textos_brutos` (todas las salidas del modelo, incluido el primer intento). Se volvió a pasar cada afirmación por `verificacion.py` en local (sin red). Las cifras de «descartes» guardadas en la caché solo cubren el último intento; las de abajo cubren **ambos intentos** (97 afirmaciones propuestas + 13 salidas con `sin_informacion`).

> Nota: el enunciado hablaba de 37/40 preguntas; en la caché hay 40 ficheros. Las 6 preguntas de la regresión están entre ellos.

## 1. Descartes por motivo (todos los intentos)

| Motivo | Afirmaciones | Preguntas afectadas | Notas |
|---|---|---|---|
| **longitud** (>40 palabras) | **43** (33 en 1.er intento, 10 en el 2.º) | 21 | Todas **> 40**; ninguna < 6 |
| elision (`...` / `…`) | 15 (14 + 1) | 6 | 13 con `...`, 2 con `…` |
| no_coincide | 2 | 2 (g-001, g-003) | g-001: «infiera» por «infiere» (art-3-ap-1); g-003: omite «o recabaron» |
| ambigua / sin_cita / cita_en_considerando / ids / solo_considerando | 0 | 0 | |
| ok (verificadas) | 42 | | |

Distribución de `longitud`: 41–50 palabras: 13; 51–70: 25; >70: 5 (máx. 115).

**Preguntas vaciadas por cita (barrera 2, `causa_barrera2 = "cita"`, reintento hecho): 5** — g-003 (no_coincide), g-005, g-010, g-012, g-035 (longitud). g-013 también falla por longitud en el 1.er intento (109 y 64 palabras) y en el reintento el modelo se abstiene él mismo (`causa = modelo`, aunque con el coste de 2 llamadas).

## 2. Detalle de las abstenidas por cita

Hallazgo clave: **las 43 citas descartadas por longitud son copias literales y contiguas del fragmento citado** (se comprobó una a una); solo fallan por pasar de 40 palabras. El modelo copia la frase o el inciso entero.

| Pregunta | Intento | Motivo | Palabras | Fallo exacto |
|---|---|---|---|---|
| g-003 | 1 | longitud | 74 | Copia literal de art-5-ap-1 (la letra c, i + ii completos) |
| g-003 | 2 | no_coincide | 31 | Recorta bien, pero **omite en silencio «o recabaron»**: fragmento «…donde se generaron *o recabaron* los datos originalmente», cita «…donde se generaron los datos». Es lo único distinto. |
| g-005 | 1 / 2 | longitud | 89 / 90 | Copia el párrafo entero de art-6-ap-3 incl. «a) que el sistema…». El 2.º intento añade además «3.» al principio (con ello sigue siendo contigua; se descarta solo por longitud) |
| g-010 | 1 | longitud | 66, 51 | art-53-ap-1 letra a) completa (66) y letra c) completa (51), copiadas tal cual |
| g-010 | 2 | longitud | 56, 51 | Igual, quitando el encabezado «Los proveedores… general: a)»: 56 y 51 |
| g-012 | 1 / 2 | longitud | 57 / 58 | art-99-ap-3, la frase completa de la multa; el 2.º añade «3.» |
| g-035 | 1 | longitud | 55, 61 | art-50-ap-1 (55) y art-50-ap-2 (61), frases completas |
| g-035 | 2 | longitud | 68, 61 | Idem, ahora con la frase entera hasta el punto final |
| g-013 | 1 | longitud | 109, 64 | art-6-ap-1 completo (a+b) y art-111-ap-2 |

En ningún caso el motivo es formato (letras «a)», saltos de línea, «», números…): la normalización ya las trata como separadores o las deja iguales en ambos lados.

### 10 descartes en preguntas que sí se respondieron

| Pregunta | Motivo | Palabras | Detalle |
|---|---|---|---|
| g-002 | longitud | 67 | Definición de «proveedor» copiada entera (art-3) |
| g-006 | longitud | 42 / 43 | Dos puntos del anexo III copiados completos: pasa por 2–3 palabras |
| g-007 | longitud | 43 / 45 | Letras b) y h) de art-16: copia con «b)»/«h)» incluido; pasa por 3–5 |
| g-008 | longitud | 41 / 70 / 115 | art-14 aps. 1, 2 y 3 copiados enteros; el de 41 pasa por 1 palabra |
| g-008 | elision | – | art-14-ap-4 y art-26-ap-5: cita con puntos suspensivos entre dos tramos |
| g-017 | elision | – | «…colectivos de personas... que provoque un trato perjudicial…» (une dos tramos distintos de art-5.1.c) |
| g-018 | elision | – | `...` entre dos trozos de art-5-ap-1 / art-5-ap-5 |
| g-024 | elision | – | «El incumplimiento de cualquiera… que figuran a continuación ... estará sujeto a multas…» (une cabecera y consecuencia) |
| g-037 | elision | – | Cita con `...` para saltar listas largas (se repite 5 veces en la misma respuesta) |
| g-019 | longitud | 58 / 59 / 61 | Frases completas de art-50 |

## 3. Clasificación de los fallos (por afirmación, ambos intentos; 60 en total)

| Tipo | Nº | Qué es |
|---|---|---|
| (a) parafrasea / cambia palabras | 2 | g-001 1.er intento («infiera» en vez de «infiere»; la pregunta sí se respondió) y g-003 2.º intento (borra «o recabaron» dentro de la cita; también podría verse como b) |
| (b) une trozos / elide | 15 | Todos los `elision` (13 con `...`, 2 con `…`) |
| (c) formato que la normalización debería igualar | **0** | Ningún caso |
| (d) fragmento equivocado / considerando | 0 | Ninguno: los ids siempre eran correctos |
| (e) longitud (>40) | **43** | Copias literales demasiado largas |

## 4. Recomendación

- **Verificación (tipo c): no hay nada que arreglar.** No se ha encontrado ningún fallo de formato; no se debe tocar la normalización ni aceptar paráfrasis. Lo único que sí es una decisión de diseño (no del tipo c) es `CITA_MAX_PALABRAS = 40`: 13 de las 43 fallan por ≤10 palabras de más y el modelo copia frases enteras; **subirlo a 60–70 recuperaría ~25–35 de las 43**, pero afloja el criterio de «cita corta y precisa»; lo dejo a tu decisión.
- **Prompt (a, b, e) — el arreglo principal:** (1) pedir explícitamente «copia el trozo más corto que sostenga la afirmación, máx. 40 palabras; si la frase es más larga, copia solo el inciso decisivo (sin «a)», «3.» ni encabezados)»; (2) prohibir `...`/`…` con un ejemplo de «mala cita» (unir dos tramos) y otro de «buena» (un solo tramo); (3) añadir «no omitas palabras intermedias».
- **Mensaje de reintento (`prompt.py:118`):** hoy dice «ninguna cita_literal aparecía tal cual en los fragmentos», que es **falso** para el 90 % de los casos (aparecían, pero eran largas). Hacerlo específico por motivo (longitud → «acorta a ≤40 palabras copiando solo un tramo seguido»; elisión → «no uses puntos suspensivos») evita gastar ~280 neuronas en un reintento condenado a repetir el error.
