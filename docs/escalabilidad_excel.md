# Prueba complementaria: escalabilidad de Excel

**No es una repetición del escenario B.** Mide solo el trabajo de Excel con las mismas fórmulas de
`referencia/procedimiento.md`, sin la parte manual, para comprobar con datos por qué el escenario B no
se ejecuta con 10^5 y 10^6 tickets. El límite de filas de Excel (1.048.576) no es el motivo: 10^6
tickets caben en una hoja.

- **Script:** `src/evaluacion/medir_excel.ps1` (PowerShell + Excel por automatización COM). Construye el
  libro desde `data/raw/n<N>` y cronometra: importación con Power Query, inserción de las fórmulas con el
  cálculo automático (incluye calcularlas, como al trabajar a mano), recálculo completo forzado
  (`CalculateFull`) y guardado. Comprueba K1 y el número de rechazados.
- **Ejecución (29/11/2026):** Excel 365 en el equipo de sobremesa del autor (el mismo de los escenarios A y B), sin otras tareas. 2 ejecuciones con
  10^3 y 10^4; 1 con 10^5, con un límite de 30 minutos (no se alcanzó). 10^6 no se ejecutó.
- **Resultados:** `resultados/tiempos/excel_escalabilidad.csv` (tabla en `resultados/tablas_memoria.md`).

| Tickets | Fórmulas y cálculo | Recálculo completo | Libro |
|---|---|---|---|
| 10^3 | 0,9 s | 0,02 s | 0,25 MB |
| 10^4 | 12,8 s | 0,73 s | 2,17 MB |
| 10^5 | 1.246,5 s (20,8 min) | 51,8 s | 21,63 MB |

Con 10 veces más datos, el tiempo de las fórmulas se multiplica por unas 14 (10^3 → 10^4) y por unas
97 (10^4 → 10^5): crece de forma cuadrática, porque la regla de unicidad compara cada fila con todas
las anteriores y las de integridad referencial buscan cada ticket en toda la tabla de equipos. Los
resultados fueron correctos en todos los tamaños (K1 = 96.000 y 4.065 rechazados con 10^5).

Si el crecimiento se mantuviera, 10^6 necesitaría del orden de 100 veces más que 10^5 (más de un día
solo de cálculo). Es una **extrapolación, no una medida**, y así debe presentarse.
