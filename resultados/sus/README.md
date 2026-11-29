# Resultados de la validación SUS

- `hoja_control_sesiones.csv`: la rellena el observador durante cada sesión. Una fila por participante, identificado solo por su código (P1, P2…), que es el mismo que escribe en el formulario.
  - `tN_segundos`: tiempo de la tarea N, desde que se lee el enunciado hasta que se da la respuesta.
  - `tN_clics`: clics sobre el dashboard durante la tarea.
  - `tN_acierto`: `si` / `no`, comprobado después con la respuesta escrita en el formulario.
  - `dispositivo`: portátil, monitor externo, etc.
- `respuestas_forms.csv`: respuestas de Microsoft Forms (exportadas el 29/11/2026), sin datos identificativos: número de respuesta, horas de inicio y envío (UTC), código, respuestas a las tareas, ítems SUS (1–5) y preguntas abiertas. El ensayo P0 se borró del formulario antes de las sesiones.
- Salidas de `python -m src.evaluacion.sus`:
  - `sus_participantes.csv`: puntuación SUS de cada participante y si respondió con el patrón extremo (5 en los ítems positivos y 1 en los negativos).
  - `sus_items.csv`: media, rango y aportación media de cada ítem.
  - `sus_resumen.csv`: media, desviación, mediana, rango e intervalo de confianza del 95 % (t de Student).
  - `tareas_resumen.csv`: acierto, tiempo y clics por tarea, con todos los participantes y solo con las sesiones con observador (P8 se midió a sí mismo).
  - El script avisa de las tareas en que la respuesta escrita no coincide con el acierto anotado (P2, tarea 5: error de tecleo comprobado de palabra en la sesión).

Respuestas correctas con el conjunto `n100000` (ver `dashboard/diseno.md`, sección 5):

| Tarea | Respuesta |
|---|---|
| 1 | ProBook 450 (31,16 tickets por equipo) |
| 2 | Crítica (77,7 % en 2025-T4) |
| 3 | Valencia (1 261) |
| 4 | 679 |
| 5 | 1 000 |

El formulario tiene cuatro secciones: consentimiento y código de participante, las cinco tareas (texto corto), los diez ítems SUS (escala Likert 1–5, en el orden original de Brooke, 1996) y dos preguntas abiertas opcionales. Es anónimo: no registra nombre ni correo.
