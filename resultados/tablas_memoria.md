# Tablas de resultados para la memoria

Generadas por `python -m src.evaluacion.figuras` a partir de `resultados/`. No editar a mano.

## Escenario A: latencia del pipeline (5 ejecuciones por tamaño)

| Tickets | Latencia media (s) | DE (s) | Mín.–máx. (s) | Spark (s) | Arranque Spark (s) | Latencia + Power BI (s) | Ejecuciones con éxito |
|---|---|---|---|---|---|---|---|
| 10³ | 35,4 | 1,6 | 32,9–37,2 | 34,0 | 7,7 | 35,6 | 5/5 |
| 10⁴ | 35,0 | 2,7 | 32,9–38,0 | 33,7 | 7,4 | 35,3 | 5/5 |
| 10⁵ | 39,2 | 0,9 | 38,2–40,5 | 37,9 | 8,1 | 39,8 | 5/5 |
| 10⁶ | 53,7 | 3,0 | 49,9–56,8 | 52,6 | 8,8 | 59,2 | 5/5 |

## Actualización del modelo de Power BI (3 repeticiones)

| Tickets | Media (s) | Mín.–máx. (s) |
|---|---|---|
| 10³ | 0,22 | 0,21–0,22 |
| 10⁴ | 0,27 | 0,26–0,29 |
| 10⁵ | 0,60 | 0,59–0,61 |
| 10⁶ | 5,47 | 5,44–5,50 |

## Escenario A: detección de las anomalías inyectadas

| Tickets | Campos vacíos | Valores no válidos | Fechas incoherentes | Referencias inexistentes | Duplicados | Tasa total | Falsos positivos |
|---|---|---|---|---|---|---|---|
| 10³ | 10/10 | 10/10 | 10/10 | 10/10 | 1/1 | 100,0 % | 0 |
| 10⁴ | 100/100 | 100/100 | 100/100 | 100/100 | 6/6 | 100,0 % | 0 |
| 10⁵ | 1.000/1.000 | 1.000/1.000 | 1.000/1.000 | 1.000/1.000 | 65/65 | 100,0 % | 0 |
| 10⁶ | 10.000/10.000 | 10.000/10.000 | 10.000/10.000 | 10.000/10.000 | 650/650 | 100,0 % | 0 |

## Escenario A: variabilidad entre ejecuciones e indicadores disponibles

| Tickets | Registros rechazados en cada ejecución (r1–r5) | DE de los rechazados | Indicadores disponibles |
|---|---|---|---|
| 10³ | 41 · 41 · 41 · 41 · 41 | 0 | 10/10 en las 5 ejecuciones |
| 10⁴ | 406 · 406 · 406 · 406 · 406 | 0 | 10/10 en las 5 ejecuciones |
| 10⁵ | 4.065 · 4.065 · 4.065 · 4.065 · 4.065 | 0 | 10/10 en las 5 ejecuciones |
| 10⁶ | 40.650 · 40.650 · 40.650 · 40.650 · 40.650 | 0 | 10/10 en las 5 ejecuciones |

## Escenario A: calidad de la salida (verificación independiente)

| Tickets | Registros en la salida (usuarios + equipos + tickets) | Incumplimientos (comprobaciones) | Anomalías residuales | Registros perdidos o duplicados | Completitud mínima |
|---|---|---|---|---|---|
| 10³ | 1.075 | 0 de 13 | 0 | 0 | 100,0 % |
| 10⁴ | 10.750 | 0 de 13 | 0 | 0 | 100,0 % |
| 10⁵ | 107.500 | 0 de 13 | 0 | 0 | 100,0 % |
| 10⁶ | 1.075.000 | 0 de 13 | 0 | 0 | 100,0 % |

## Escenario B: repeticiones en Excel

| Tickets | Rep. | F1 (min) | F2 (min) | F3 (min) | F4 (min) | Total (min) | Detección | Falsos positivos | Valores iguales | Indicadores disponibles | Indicadores correctos |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10³ | 1 | 7,9 | 17,1 | 9,3 | 5,9 | 40,2 | 97,6 % | 66 | 26/46 | 9/10 | 6/10 |
| 10³ | 2 | 8,0 | 14,0 | 5,0 | 8,0 | 35,0 | 100,0 % | 0 | 46/46 | 10/10 | 10/10 |
| 10⁴ | 1 | 5,0 | 11,0 | 4,0 | 6,0 | 26,0 | 100,0 % | 0 | 48/48 | 10/10 | 10/10 |
| 10⁴ | 2 | 5,0 | 12,0 | 4,0 | 6,0 | 27,0 | 100,0 % | 0 | 48/48 | 10/10 | 10/10 |

## Comparación de los escenarios A y B

| Tickets | A: media (s) | A + Power BI (s) | B: media (min) | B: rango (min) | B/A |
|---|---|---|---|---|---|
| 10³ | 35,4 | 35,6 | 37,6 | 35,0–40,2 | 63,7 |
| 10⁴ | 35,0 | 35,3 | 26,5 | 26,0–27,0 | 45,4 |

## Prueba complementaria: escalabilidad de Excel (automatizada, sin trabajo manual)

| Tickets | Ejecuciones | Importación (s) | Fórmulas y cálculo (s) | Recálculo completo (s) | Guardado (s) | Libro (MB) | K1 / rechazados |
|---|---|---|---|---|---|---|---|
| 10³ | 2 | 3,8 | 0,9 | 0,02 | 0,1 | 0,25 | 960 / 41 |
| 10⁴ | 2 | 3,3 | 12,8 | 0,73 | 0,6 | 2,17 | 9.600 / 406 |
| 10⁵ | 1 | 5,3 | 1.246,5 | 51,80 | 4,5 | 21,63 | 96.000 / 4.065 |

## Validación SUS

| Participantes | Media | DE | Mediana | Rango | IC 95 % | Respuestas extremas |
|---|---|---|---|---|---|---|
| 8 | 95,6 | 5,1 | 97,5 | 87,5–100,0 | 91,3–99,9 | 4/8 |

### Ítems del SUS (escala 1–5)

| Ítem | Sentido | Media | Mín.–máx. | Aporte medio (0–4) |
|---|---|---|---|---|
| 1 | positivo | 5,00 | 5–5 | 4,00 |
| 2 | negativo | 1,00 | 1–1 | 4,00 |
| 3 | positivo | 4,88 | 4–5 | 3,88 |
| 4 | negativo | 1,63 | 1–3 | 3,38 |
| 5 | positivo | 4,88 | 4–5 | 3,88 |
| 6 | negativo | 1,13 | 1–2 | 3,88 |
| 7 | positivo | 4,75 | 4–5 | 3,75 |
| 8 | negativo | 1,00 | 1–1 | 4,00 |
| 9 | positivo | 4,88 | 4–5 | 3,88 |
| 10 | negativo | 1,38 | 1–2 | 3,63 |

### Tareas (8 participantes; P8 sin observador)

| Tarea | Aciertos | Tiempo medio (s) | Mín.–máx. (s) | Clics (media) |
|---|---|---|---|---|
| 1 | 8/8 | 12,4 | 8–16 | 4,2 |
| 2 | 8/8 | 35,5 | 25–53 | 14,0 |
| 3 | 8/8 | 53,4 | 45–72 | 17,5 |
| 4 | 8/8 | 35,9 | 10–58 | 12,9 |
| 5 | 8/8 | 26,0 | 18–36 | 6,6 |
