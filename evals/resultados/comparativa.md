# Comparativa de variantes de búsqueda

Métrica principal: **esenciales en el contexto final** (fracción de preguntas con todos los esenciales en lo que recibiría el LLM), global y por tipo. «expulsados» = esenciales que el presupuesto deja fuera (búsqueda/glosario/remisión). «añadidos» = fragmentos añadidos por glosario o remisiones que eran esenciales / no lo eran. «umbral» = rechazos injustos y aceptaciones indebidas con el umbral configurado.

| variante | esenciales ctx | directa | coloquial | caso_concreto | hit ctx | recall ctx | fragm. | caract. | expulsados | añadidos | esenciales@5 | MRR | umbral recomendado | umbral config. (inj./acep.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `base` | 0.483 | 0.600 | 0.400 | 0.250 | 0.862 | 0.559 | 6.2 | 8035 | 0 (0/0/0) | 0/0 | 0.483 | 0.665 | 0.46 | 0.45: 0/10 |
| `A` | 0.483 | 0.600 | 0.400 | 0.250 | 0.931 | 0.573 | 6.2 | 8154 | 0 (0/0/0) | 0/0 | 0.483 | 0.741 | 0.46 | 0.45: 0/10 |
| `B` | 0.552 | 0.733 | 0.400 | 0.250 | 0.897 | 0.611 | 6.7 | 8158 | 0 (0/0/0) | 2/12 | 0.483 | 0.665 | 0.46 | 0.45: 0/10 |
| `C1` | 0.552 | 0.667 | 0.400 | 0.500 | 0.862 | 0.597 | 7.5 | 8715 | 1 (0/0/1) | 4/50 | 0.483 | 0.665 | 0.46 | 0.45: 0/10 |
| `C2` | 0.517 | 0.667 | 0.400 | 0.250 | 0.862 | 0.576 | 7.2 | 8159 | 1 (0/0/1) | 2/36 | 0.483 | 0.665 | 0.46 | 0.45: 0/10 |
| `C` | 0.552 | 0.667 | 0.400 | 0.500 | 0.862 | 0.597 | 8.1 | 8829 | 1 (0/0/1) | 4/76 | 0.483 | 0.665 | 0.46 | 0.45: 0/10 |
| `k8` | 0.483 | 0.600 | 0.400 | 0.250 | 0.897 | 0.584 | 8.0 | 9126 | 0 (0/0/0) | 0/0 | 0.483 | 0.665 | 0.46 | 0.45: 0/10 |
| `A+B+C` | 0.655 | 0.800 | 0.400 | 0.750 | 0.966 | 0.676 | 8.5 | 9121 | 1 (0/0/1) | 8/88 | 0.483 | 0.741 | 0.46 | 0.45: 0/10 |
| `A+B+C+k8` | 0.586 | 0.733 | 0.400 | 0.500 | 0.931 | 0.639 | 9.3 | 9619 | 3 (1/1/1) | 5/113 | 0.483 | 0.741 | 0.46 | 0.45: 0/10 |
| `A+B+C+E` | 0.655 | 0.867 | 0.400 | 0.500 | 0.931 | 0.663 | 8.6 | 8974 | 1 (1/0/0) | 5/93 | 0.552 | 0.763 | 0.46 | 0.45: 0/10 |
| `A+B+C+E-reserva` | 0.621 | 0.867 | 0.400 | 0.250 | 0.931 | 0.672 | 8.3 | 9023 | 2 (1/0/1) | 6/93 | 0.552 | 0.763 | 0.46 | 0.45: 0/10 |
| `A+B+C1` | 0.586 | 0.733 | 0.400 | 0.500 | 0.966 | 0.645 | 7.7 | 8884 | 1 (0/0/1) | 5/61 | 0.483 | 0.741 | 0.46 | 0.45: 0/10 |

- `A+B+C+E` frente a `A+B+C`: ninguna directa empeora; barrera 1 idéntica.
- `A+B+C+E-reserva` frente a `A+B+C`: ninguna directa empeora; barrera 1 idéntica.
