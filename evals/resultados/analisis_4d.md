# Análisis de la evaluación de respuestas (4d)

Fuentes: `evals/resultados/respuestas.json`, `evals/golden.jsonl` y, para el contexto enviado al modelo y los textos de las afirmaciones, la caché local `evals/cache/respuestas/<id>.json` (el JSON resumen no guarda el contexto). Solo lectura: no se ha llamado a red ni se ha tocado código ni golden.

## 1. Abstención injusta (coloquial, 🅾)

**g-022** — «En la oficina usamos ChatGPT para todo, ¿eso nos obliga a algo a nosotros como empresa?»
- Esenciales: `art-4`, `art-3-ap-4` (relevantes además: `art-50-ap-4`).
- Barrera 2 (el modelo devolvió `sin_informacion: true`); similitud máx. 0,4638 (pasó la barrera 1, umbral 0,45).
- Contexto enviado: `art-50-ap-4` (0,4638), `art-53-ap-1`, `art-50-ap-1`, `art-54-ap-3`, `art-50-ap-2`, `anx-XII-intro` (remisión), `rct-114`, `rct-92`.
- ¿Algún esencial en el contexto? **No** (ni `art-4` ni `art-3-ap-4`). Sí estaba `art-50-ap-4`, relevante pero no esencial.

**Conclusión:** fallo de **búsqueda**. Con ese contexto (obligaciones de proveedores de modelos de uso general y de transparencia) la abstención del modelo es coherente. Es, como mucho, algo conservadora, porque `art-50-ap-4` permitía una respuesta parcial.
**Omnibus:** no sirve para defenderla. El Omnibus modifica la alfabetización en IA (art. 4), pero el modelo no se abstuvo por eso: nunca vio el art. 4. Excluir g-022 de la métrica «sin 🅾» es legítimo, pero el fallo de recuperación es real y se daría igual sin Omnibus.

## 2. Respondidas sin ninguna cita esencial

**g-013** (directa 🅾) — «¿Desde cuándo se aplican las normas de alto riesgo para sistemas de IA integrados en productos regulados del anexo I?»
- Esenciales: `art-113`.
- Contexto: `art-2-ap-2`, `art-6-ap-1`, `art-111-ap-2`, `art-72-ap-4`, `art-25-ap-3`, `art-3-ap-1` (glosario), `art-102`…`art-105` (remisiones), `rct-177`. **`art-113` no estaba.**
- Citados: `art-6-ap-1`, `art-111-ap-2`.
- Fallo de **búsqueda** (no recupera el art. 113). Además, el modelo respondió con el régimen transitorio del art. 111.2 (2 ago 2026), que no contesta a «desde cuándo» para el anexo I (2 ago 2027): respuesta engañosa. El golden tiene además la fecha desactualizada por el Omnibus.

**g-020** (coloquial) — «Mi empresa da préstamos pequeños y una IA decide si se los damos a la gente o no, ¿qué tengo que cumplir?»
- Esenciales: `anx-III-p-5`, `art-6-ap-2`, `art-27-ap-1`.
- Contexto: `art-50-ap-1`, `art-50-ap-3`, `art-92-ap-5`, `art-25-ap-4`, `art-101-ap-1`, `art-93-ap-3` y `art-92-ap-4` (remisiones), `rct-109`. **Ningún esencial.**
- Citados: `art-25-ap-4` (acuerdo escrito entre proveedor y terceros; no aplica a quien solo despliega).
- Fallo de **búsqueda** (el lenguaje coloquial «préstamos… una IA decide» no llega al anexo III punto 5) y también de **generación/verificación**: debió abstenerse y respondió con un fragmento fuera de tema; la verificación solo comprueba que la cita exista, no que sea pertinente.

## 3. Precisión de citas (ids citados no esenciales)

Clases: (a) relevante, debería estar en el golden; (b) relacionado pero prescindible; (c) ruido. «ya en rel.» = ya figura en `ids_relevantes` (no se propone añadir, solo no es esencial).

| id | citado no esencial | clase | justificación |
|---|---|---|---|
| g-004 | art-5-ap-2 | (a) ya en rel. | Condiciones del uso excepcional (necesidad, evaluación de impacto, registro); complementa la autorización del 5.3. |
| g-008 | art-14-ap-1 | (b) | Diseño para vigilancia humana: obligación del proveedor; el deployer cumple con 26.2. |
| g-008 | art-14-ap-2 | (b) | Objetivo de la supervisión humana; contexto, no obligación del usuario. |
| g-008 | art-14-ap-3 | (b) | Medidas proporcionales al riesgo; el análisis automático lo marcó ruido, lo veo como contexto prescindible. |
| g-008 | art-14-ap-4 | (b) | Capacidades que debe ofrecer el sistema al responsable del despliegue; el más cercano a la pregunta. |
| g-010 | rct-106 | (b) | Considerando que explica las obligaciones del art. 53; no aporta nada que no diga el articulado. |
| g-013 | art-6-ap-1 | (b) ya en rel. | Define la vía de clasificación del anexo I; no da la fecha. |
| g-013 | art-111-ap-2 | (c) | Régimen transitorio de sistemas ya comercializados; sustituye indebidamente al art. 113 y desorienta. |
| g-017 | art-5-ap-1 | (b) | Útil para descartar que el cribado de CV sea práctica prohibida; prescindible. |
| g-018 | art-5-ap-5 | (c) | Autorización por ley nacional de la biometría en tiempo real por fuerzas de seguridad; no aplica a una tienda. |
| g-019 | art-50-ap-2 | (a) ya en rel. | Marcado de contenido sintético (imágenes); relacionado con la pregunta. |
| g-020 | art-25-ap-4 | (c) | Contrato proveedor–tercero; no aplica a quien presta dinero y despliega. |
| g-021 | art-6-ap-2 | (b) | Remite al anexo III; el reconocimiento de emociones en el trabajo es sobre todo práctica prohibida (5.1.f). |
| g-021 | anx-III-p-4 | (b) | Empleo como alto riesgo; solo relevante si no fuese prohibido. |
| g-021 | art-50-ap-3 | (a) ya en rel. | Información a expuestos a reconocimiento de emociones. |
| g-021 | anx-VII-p-4 | (c) | Control de documentación técnica por organismo notificado; nada que ver con la pregunta. |
| g-023 | art-111-ap-3 | (b) | Plazo transitorio de modelos de uso general; trata de fechas, aunque no es lo esencial. |
| g-023 | art-112-ap-7 | (c) | Evaluación de la Comisión en 2028; no es una fecha de aplicación. |
| g-023 | art-23-ap-1 | (c) | Obligaciones del importador, sin fechas. |
| g-023 | art-83-ap-1 | (c) | Incumplimiento formal y vigilancia del mercado, sin fechas. |
| g-023 | art-6-ap-1 | (c) | Clasificación de alto riesgo; no responde al «desde cuándo». |
| g-023 | art-22-ap-1 | (c) | Representante autorizado de proveedores de terceros países. |
| g-024 | art-99-ap-5 | (a) ya en rel. | Multa por información inexacta a autoridades (7,5 M€). |
| g-024 | art-100-ap-2 | (b) | Multas a instituciones de la UE; la pregunta es de una empresa. |
| g-024 | art-100-ap-3 | (b) | Ídem. |
| g-034 | art-1-ap-2 | (c) | Objeto del Reglamento. |
| g-034 | art-79-ap-2 | (c) | Procedimiento de vigilancia del mercado, no obligaciones de la aseguradora. |
| g-034 | art-82-ap-1 | (c) | Ídem (sistemas conformes que presentan riesgo). |
| g-035 | art-50-ap-2 | (a) **nuevo** | Marcado de texto sintético a cargo de proveedores de sistemas generativos; relevante para un asistente que genera texto. Justificación algo marginal. |
| g-036 | art-15-ap-5 | (c) | Ciberresiliencia del sistema; no es la pregunta. |
| g-036 | art-82-ap-1 | (c) | Procedimiento de vigilancia del mercado. |
| g-036 | art-60-ap-6 | (c) | Pruebas en condiciones reales; sin relación. |
| g-036 | art-5-ap-1 | (b) | Descarta prácticas prohibidas (p. ej. inferencia de emociones en educación); prescindible. |
| g-037 | art-53-ap-3 | (a) **nuevo** | Obligación de cooperar con la Comisión: forma parte de «qué tiene que hacer» el proveedor del modelo. |
| g-037 | art-53-ap-4 | (b) | Códigos de buenas prácticas como vía de cumplimiento; opcional. |

Recuento: (a) 5 (3 ya en `ids_relevantes`, **2 nuevos**: `art-50-ap-2` en g-035 y `art-53-ap-3` en g-037); (b) 13; (c) 15. (Los ids de g-008 y g-010 y varios de g-023 son los que más bajan la precisión.)

## 4. Texto: invisibles y palabras pegadas

**Invisibles** — todo es **U+202F** (espacio estrecho sin salto, NARROW NO-BREAK SPACE), 30 apariciones en total; aparece como separador en «Anexo III», «punto 4», «35 000 000 EUR», «artículo 5». Es tipografía legítima del modelo, no corrupción; basta normalizarlo (a espacio normal o U+00A0) si estorba al renderizar o buscar.

| id | nº U+202F | fragmento (±30) |
|---|---|---|
| g-005 | 1 | `ema de IA incluido en el anexo␣III puede dejar de considerars` |
| g-012 | 4 | `as administrativas de hasta 35␣000␣000␣EUR, o bien hasta el 7` |
| g-017 | 4 | `ito del empleo, según el Anexo␣III, punto␣4, que recoge los s` |
| g-024 | 17 | ` multa puede alcanzar hasta 35␣000␣000␣EUR o, si el infractor` |
| g-034 | 4 | `ncluido en el Anexo III, punto␣c), por lo que se considera un` |

(␣ = U+202F; el fragmento es la primera aparición en cada respuesta.)

**Palabras pegadas** — ambas son **falsos positivos** de la heurística:

| id | palabra | fragmento (±30) |
|---|---|---|
| g-018 | «conlleven» (con + lleven) | `echosos de delitos graves que conlleven penas de al menos cuatro años` |
| g-023 | «introducirlos» (introducir + los) | `sentante autorizado) antes de introducirlos en el mercado.` |

Son palabras españolas correctas (verbo «conllevar»; infinitivo con clítico).
