# Validación de usabilidad del dashboard (SUS)

- **Participantes:** 5–8 compañeros del área de TI (muestra de conveniencia). Participación voluntaria y anónima; consentimiento informado al inicio del formulario. No se recogen datos identificativos.
- **Sesión (~20 min):** breve explicación → 4–5 tareas guiadas con el dashboard → cuestionario SUS (10 ítems, escala 1–5, Brooke, 1996) → 2 preguntas abiertas.
- **Tareas propuestas:**
  1. ¿Qué modelo de equipo concentra más incidencias por equipo?
  2. ¿Qué prioridad tiene peor cumplimiento de SLA en el último trimestre?
  3. ¿Qué ubicación tiene mayor backlog?
  4. ¿Cuántas garantías han vencido en Madrid?
  5. ¿Cuántos registros se rechazaron por integridad referencial?
- **Ensayo (23/11/2026):** el autor recorrió las tareas antes de las sesiones. Varios términos no se entendían sin explicación («backlog», «MTTR», «parque», los nombres técnicos de las reglas de calidad), así que se aclararon en el dashboard (ver `dashboard/diseno.md`). En el formulario, la tarea 3 quedó como «¿Qué ubicación del usuario tiene más tickets pendientes (sin resolver)?» y el ítem 8 del SUS como «El dashboard me ha resultado poco práctico de usar» (adaptación de *cumbersome*, porque «engorroso» no se entendía; mantiene el sentido negativo del ítem, así que se puntúa igual). El ensayo (P0) no entra en el cálculo y su respuesta se borró del formulario antes de las sesiones.
- **Medidas:** puntuación SUS (0–100) por participante y media; % de tareas completadas; comentarios cualitativos. Referencia de interpretación: Bangor et al. (2008).
- **Sesiones (25–27/11/2026):** 8 participantes (P1–P8), todos en portátil. P8 no tuvo observador: midió él mismo tiempos y clics, sentado junto al autor, que hacía a la vez una repetición del escenario B.
- **Resultados (29/11/2026, `python -m src.evaluacion.sus`):** SUS medio 95,6 (DE 5,1; mediana 97,5; rango 87,5–100; IC 95 % 91,3–99,9), «aceptable» según Bangor et al. (2008). 40/40 tareas acertadas. Tiempo medio por tarea entre 12 s (tarea 1) y 53 s (tarea 3). Cuatro de los ocho participantes respondieron con el patrón extremo (100 puntos): con una muestra pequeña de compañeros del autor, la puntuación puede ser optimista. Detalle en `resultados/sus/`.
