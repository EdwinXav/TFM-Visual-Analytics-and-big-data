"""Figuras y tablas de resultados para la memoria (capítulo 5.6).

Uso (fuera de Docker: necesita matplotlib, que no forma parte de la imagen del pipeline):
    python -m src.evaluacion.figuras

Lee solo ficheros ya guardados en ``resultados/`` (no mide nada) y escribe:
    resultados/figuras/*.png        figuras a 300 ppp, con coma decimal
    resultados/tablas_memoria.md    tablas en Markdown con los mismos números que las figuras
"""

from __future__ import annotations

import argparse
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

# Paleta categórica validada (orden fijo) y tintas de texto.
AZUL, NARANJA, AGUAMARINA, AMARILLO = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
TINTA, TINTA_2, GUIA = "#0b0b0b", "#52514e", "#d9d8d4"
TAMANOS = {1000: "10³", 10000: "10⁴", 100000: "10⁵", 1000000: "10⁶"}

plt.rcParams.update({
    "font.family": ["Calibri", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": GUIA,
    "axes.labelcolor": TINTA_2, "xtick.color": TINTA_2, "ytick.color": TINTA_2, "axes.titlesize": 11,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GUIA,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 300,
    "savefig.bbox": "tight", "figure.facecolor": "white",
})


def num(x: float, dec: int = 1) -> str:
    """Número con coma decimal y punto de miles."""
    d = Decimal(str(x)).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    return f"{d:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def coma(dec: int = 0):
    return FuncFormatter(lambda v, _: num(v, dec))


def barras_apiladas(ax, etiquetas, partes, colores, nombres, horizontal=False):
    """Barras apiladas con una separación blanca de 2 px entre segmentos."""
    base = [0.0] * len(etiquetas)
    for valores, color, nombre in zip(partes, colores, nombres):
        kw = dict(color=color, edgecolor="white", linewidth=1.5, label=nombre)
        if horizontal:
            ax.barh(etiquetas, valores, left=base, height=0.55, **kw)
        else:
            ax.bar(etiquetas, valores, bottom=base, width=0.55, **kw)
        base = [b + v for b, v in zip(base, valores)]
    return base


# ---------------------------------------------------------------- escenario A
def figura_latencia_a(res: Path, out: Path) -> pd.DataFrame:
    e = pd.read_csv(res / "tiempos/escenario_A_experimento.csv")
    e = e[(e["serie"] == "expA") & (e["estado"] == "success")]
    e["orquestacion_s"] = e["latencia_s"] - e["spark_s"]
    m = e.groupby("n")[["sesion_spark_s", "curar_s", "analitica_s", "orquestacion_s", "latencia_s"]].mean()
    fig, ax = plt.subplots(figsize=(6.3, 3.4))
    etiquetas = [TAMANOS[n] for n in m.index]
    tot = barras_apiladas(ax, etiquetas,
                          [m["sesion_spark_s"], m["curar_s"], m["analitica_s"], m["orquestacion_s"]],
                          [AZUL, NARANJA, AGUAMARINA, AMARILLO],
                          ["Arranque de la sesión Spark", "Curado (raw → curated)", "Analítica (indicadores)",
                           "Orquestación (Airflow)"])
    for x, t in zip(etiquetas, tot):
        ax.text(x, t + 0.8, f"{num(t)} s", ha="center", va="bottom", color=TINTA, fontsize=9)
    ax.set_ylabel("Latencia media (s)")
    ax.set_xlabel("Tickets por conjunto")
    ax.set_ylim(0, max(tot) * 1.15)
    ax.yaxis.set_major_formatter(coma())
    ax.grid(axis="x", visible=False)
    ax.legend(ncol=2, loc="upper left", fontsize=8.5)
    fig.savefig(out / "fig_latencia_escenario_A.png")
    plt.close(fig)
    return e


# ---------------------------------------------------------------- escenario B
def figura_fases_b(res: Path, out: Path) -> pd.DataFrame:
    b = pd.read_csv(res / "tiempos/escenario_B_repeticiones.csv")
    b = b.sort_values(["n", "repeticion"], ascending=[False, False])
    etiquetas = [f"{TAMANOS[n]} · r{r}" for n, r in zip(b["n"], b["repeticion"])]
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    tot = barras_apiladas(ax, etiquetas, [b[f"F{i}_s"] / 60 for i in range(1, 5)],
                          [AZUL, NARANJA, AGUAMARINA, AMARILLO],
                          ["F1 Importación", "F2 Detección de anomalías", "F3 Depuración y cálculo",
                           "F4 Indicadores"], horizontal=True)
    for y, (t, err) in enumerate(zip(tot, b["kpi_coincidentes"] < b["kpi_comparados"])):
        ax.text(t + 0.4, y, f"{num(t)} min" + ("  (con error de fórmula)" if err else ""),
                va="center", color=TINTA, fontsize=9)
    ax.set_xlabel("Tiempo (min)")
    ax.set_xlim(0, max(tot) * 1.45)
    ax.xaxis.set_major_formatter(coma())
    ax.grid(axis="y", visible=False)
    ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=8.5, handlelength=1.2,
              columnspacing=1.0)
    fig.savefig(out / "fig_fases_escenario_B.png")
    plt.close(fig)
    return b


def figura_a_frente_b(res: Path, out: Path) -> pd.DataFrame:
    c = pd.read_csv(res / "tiempos/comparacion_AB.csv").dropna(subset=["b_latencia_media"])
    fig, ax = plt.subplots(figsize=(6.3, 2.6))
    filas = []
    for n, a, bm, k in zip(c["n"], c["a_latencia_media"], c["b_latencia_media"], c["cociente_b_a"]):
        filas += [(f"{TAMANOS[n]} · A (pipeline)", a / 60, AZUL, f"{num(a)} s"),
                  (f"{TAMANOS[n]} · B (Excel)", bm / 60, NARANJA, f"{num(bm / 60)} min  ·  {num(k, 0)} veces A")]
    filas.reverse()
    ax.barh([f[0] for f in filas], [f[1] for f in filas], color=[f[2] for f in filas], height=0.55)
    for y, f in enumerate(filas):
        ax.text(f[1] + 0.4, y, f[3], va="center", color=TINTA, fontsize=9)
    ax.set_xlabel("Latencia media (min)")
    ax.set_xlim(0, c["b_latencia_media"].max() / 60 * 1.6)
    ax.xaxis.set_major_formatter(coma())
    ax.grid(axis="y", visible=False)
    fig.savefig(out / "fig_comparacion_A_B.png")
    plt.close(fig)
    return c


# ---------------------------------------------------------------- SUS
def figura_sus(res: Path, out: Path) -> pd.DataFrame:
    p = pd.read_csv(res / "sus/sus_participantes.csv").sort_values("codigo", ascending=False)
    media = p["sus"].mean()
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    ax.axvspan(70, 100, color=AGUAMARINA, alpha=0.10, linewidth=0)
    ax.barh(p["codigo"], p["sus"], color=AZUL, height=0.55, zorder=2)
    for y, v in enumerate(p["sus"]):
        ax.text(2, y, num(v), va="center", ha="left", color="white", fontsize=8.5, zorder=3)
    arriba = len(p) - 0.45
    ax.axvline(68, color=TINTA_2, linewidth=1, linestyle=":", zorder=3)
    ax.text(67, arriba, "68: media habitual", ha="right", va="bottom", fontsize=8, color=TINTA_2)
    ax.text(71, -0.85, "> 70: aceptable", ha="left", va="center", fontsize=8, color=TINTA_2)
    ax.axvline(media, color=TINTA, linewidth=1.2, zorder=3)
    ax.text(media - 1, arriba, f"Media {num(media)}", ha="right", va="bottom", fontsize=8, color=TINTA)
    ax.set_xlim(0, 100)
    ax.set_ylim(-1.15, len(p) + 0.1)
    ax.set_xlabel("Puntuación SUS (0–100)")
    ax.grid(axis="y", visible=False)
    fig.savefig(out / "fig_sus_participantes.png")
    plt.close(fig)
    return p


def figura_tareas(res: Path, out: Path) -> pd.DataFrame:
    h = pd.read_csv(res / "sus/hoja_control_sesiones.csv", sep=";", dtype=str, keep_default_na=False,
                    encoding="utf-8-sig")
    h = h[(h["codigo"] != "P0") & (h["fecha"] != "")]
    sin_obs = h["observaciones"].str.contains("Sin observador", case=False)
    nombres = ["1. Modelo con más\ntickets por equipo", "2. Peor SLA\nen 2025-T4", "3. Ubicación con\nmás pendientes",
               "4. Garantías vencidas\nen Madrid", "5. Rechazos por\nintegridad referencial"]
    fig, ax = plt.subplots(figsize=(6.3, 3.3))
    for i in range(5):
        s = pd.to_numeric(h[f"t{i + 1}_segundos"])
        desplaz = [(-0.12 + 0.24 * k / max(len(s) - 1, 1)) for k in range(len(s))]
        ax.scatter([i + d for d, o in zip(desplaz, sin_obs) if not o], s[~sin_obs.values], s=28, color=AZUL,
                   edgecolor="white", linewidth=0.8, zorder=3, label="Participante" if i == 0 else None)
        ax.scatter([i + d for d, o in zip(desplaz, sin_obs) if o], s[sin_obs.values], s=28, facecolor="white",
                   edgecolor=AZUL, linewidth=1.2, zorder=3, label="P8 (sin observador)" if i == 0 else None)
        ax.hlines(s.mean(), i - 0.25, i + 0.25, color=TINTA, linewidth=2, zorder=4,
                  label="Media" if i == 0 else None)
        ax.text(i + 0.28, s.mean(), f"{num(s.mean())} s", va="center", fontsize=8.5, color=TINTA)
    ax.set_xticks(range(5), nombres, fontsize=8.5)
    ax.set_ylabel("Tiempo de la tarea (s)")
    ax.set_ylim(0, 80)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=8.5, ncol=3)
    fig.savefig(out / "fig_tareas_tiempos.png")
    plt.close(fig)
    return h


# ---------------------------------------------------------------- tablas
def md(df: pd.DataFrame) -> str:
    cab = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    return cab + "\n".join("| " + " | ".join(str(v) for v in fila) + " |" for fila in df.values) + "\n"


def tablas(res: Path, e: pd.DataFrame, b: pd.DataFrame, c: pd.DataFrame) -> str:
    partes = ["# Tablas de resultados para la memoria\n\nGeneradas por `python -m src.evaluacion.figuras` "
              "a partir de `resultados/`. No editar a mano.\n"]
    pbi = pd.read_csv(res / "tiempos/powerbi_actualizacion.csv", encoding="utf-8-sig").groupby("n")["segundos"]
    g = e.groupby("n")
    a = pd.DataFrame({
        "Tickets": [TAMANOS[n] for n in g.groups],
        "Latencia media (s)": [num(v) for v in g["latencia_s"].mean()],
        "DE (s)": [num(v) for v in g["latencia_s"].std()],
        "Mín.–máx. (s)": [f"{num(x)}–{num(y)}" for x, y in zip(g["latencia_s"].min(), g["latencia_s"].max())],
        "Spark (s)": [num(v) for v in g["spark_s"].mean()],
        "Arranque Spark (s)": [num(v) for v in g["sesion_spark_s"].mean()],
        "Latencia + Power BI (s)": [num(v + pbi.mean()[n]) for n, v in g["latencia_s"].mean().items()],
        "Ejecuciones con éxito": [f"{len(x)}/5" for _, x in g],
    })
    partes.append("## Escenario A: latencia del pipeline (5 ejecuciones por tamaño)\n\n" + md(a))

    partes.append("## Actualización del modelo de Power BI (3 repeticiones)\n\n" + md(pd.DataFrame({
        "Tickets": [TAMANOS[n] for n in pbi.groups], "Media (s)": [num(v, 2) for v in pbi.mean()],
        "Mín.–máx. (s)": [f"{num(x, 2)}–{num(y, 2)}" for x, y in zip(pbi.min(), pbi.max())]})))

    filas = []
    for n in TAMANOS:
        d = pd.read_csv(res / f"calidad/n{n}/deteccion.csv").set_index("familia")
        filas.append([TAMANOS[n]] + [f"{num(d.loc[f, 'aciertos'], 0)}/{num(d.loc[f, 'inyectadas'], 0)}" for f in
                     ["nulos", "fuera_de_catalogo", "fechas_incoherentes", "huerfanos", "duplicados"]]
                     + [num(100 * d.loc["total", "tasa_deteccion"]) + " %", int(d.loc["total", "falsos_positivos"])])
    partes.append("## Escenario A: detección de las anomalías inyectadas\n\n" + md(pd.DataFrame(filas, columns=[
        "Tickets", "Campos vacíos", "Valores no válidos", "Fechas incoherentes", "Referencias inexistentes",
        "Duplicados", "Tasa total", "Falsos positivos"])))

    # Variabilidad entre las 5 ejecuciones e indicadores disponibles (escenario A)
    filas = []
    for n in TAMANOS:
        rech = []
        for k in range(1, 6):
            inf = json.loads((res / f"calidad/n{n}/calidad_expA_r{k}_n{n}.json").read_text(encoding="utf-8"))
            rech.append(sum(x["rechazados"] for x in inf["tablas"].values()))
        ind = e[e["n"] == n]
        filas.append([TAMANOS[n], " · ".join(num(x, 0) for x in rech),
                      "0" if len(set(rech)) == 1 else num(pd.Series(rech).std()),
                      f"{int(ind['indicadores_disponibles'].min())}/10 en las {len(ind)} ejecuciones"
                      if ind["indicadores_disponibles"].nunique() == 1 else
                      f"{int(ind['indicadores_disponibles'].min())}–{int(ind['indicadores_disponibles'].max())}/10"])
    partes.append("## Escenario A: variabilidad entre ejecuciones e indicadores disponibles\n\n" + md(pd.DataFrame(
        filas, columns=["Tickets", "Registros rechazados en cada ejecución (r1–r5)", "DE de los rechazados",
                        "Indicadores disponibles"])))

    v = pd.read_csv(res / "calidad/verificacion_salida.csv")
    comp = pd.read_csv(res / "calidad/completitud_salida.csv").groupby("n")["pct_no_vacio"].min()
    es_regla = ~v["comprobacion"].isin(["anomalias_residuales", "raw = curated + quarantine", "analytics = curated"])
    filas = []
    for n, g in v.groupby("n"):
        r_ = g[es_regla.loc[g.index]]
        salida = g[g["comprobacion"] == "analytics = curated"]["registros"].sum()
        filas.append([TAMANOS[n], num(salida, 0), f"{int(r_['incumplimientos'].sum())} de {len(r_)}",
                      int(g[g["comprobacion"] == "anomalias_residuales"]["incumplimientos"].sum()),
                      int(g[g["comprobacion"].isin(["raw = curated + quarantine", "analytics = curated"])]
                          ["incumplimientos"].sum()),
                      num(comp[n]) + " %"])
    partes.append("## Escenario A: calidad de la salida (verificación independiente)\n\n" + md(pd.DataFrame(filas, columns=[
        "Tickets", "Registros en la salida (usuarios + equipos + tickets)", "Incumplimientos (comprobaciones)", "Anomalías residuales",
        "Registros perdidos o duplicados", "Completitud mínima"])))

    bb = b.sort_values(["n", "repeticion"])
    partes.append("## Escenario B: repeticiones en Excel\n\n" + md(pd.DataFrame({
        "Tickets": [TAMANOS[n] for n in bb["n"]], "Rep.": bb["repeticion"],
        **{f"F{i} (min)": [num(v / 60) for v in bb[f"F{i}_s"]] for i in range(1, 5)},
        "Total (min)": [num(v / 60) for v in bb["latencia_s"]],
        "Detección": [num(100 * v) + " %" for v in bb["tasa_deteccion"]],
        "Falsos positivos": bb["falsos_positivos"],
        "Valores iguales": [f"{x}/{y}" for x, y in zip(bb["kpi_coincidentes"], bb["kpi_comparados"])],
        "Indicadores disponibles": [f"{x}/{y}" for x, y in zip(bb["indicadores_disponibles"], bb["indicadores_definidos"])],
        "Indicadores correctos": [f"{x}/{y}" for x, y in zip(bb["indicadores_correctos"], bb["indicadores_definidos"])]})))

    partes.append("## Comparación de los escenarios A y B\n\n" + md(pd.DataFrame({
        "Tickets": [TAMANOS[n] for n in c["n"]], "A: media (s)": [num(v) for v in c["a_latencia_media"]],
        "A + Power BI (s)": [num(v + pbi.mean()[n]) for n, v in zip(c["n"], c["a_latencia_media"])],
        "B: media (min)": [num(v / 60) for v in c["b_latencia_media"]],
        "B: rango (min)": [f"{num(bb[bb['n'] == n]['latencia_s'].min() / 60)}–{num(bb[bb['n'] == n]['latencia_s'].max() / 60)}"
                           for n in c["n"]],
        "B/A": [num(v, 1) for v in c["cociente_b_a"]]})))

    fx = res / "tiempos/excel_escalabilidad.csv"
    if fx.exists():
        x = pd.read_csv(fx, encoding="utf-8-sig")
        filas = []
        for n, g in x.groupby("n"):
            ok = g[g["completado"] == "si"]
            if len(ok):
                filas.append([TAMANOS[n], len(ok), num(ok["importacion_s"].mean()), num(ok["formulas_y_calculo_s"].mean()),
                              num(ok["recalculo_completo_s"].mean(), 2), num(ok["guardado_s"].mean()),
                              num(ok["libro_mb"].mean(), 2), f"{num(ok['k1'].iloc[0], 0)} / {num(ok['rechazados'].iloc[0], 0)}"])
            else:
                filas.append([TAMANOS[n], 0, "", "", "", "", "", str(g["completado"].iloc[0])])
        partes.append("## Prueba complementaria: escalabilidad de Excel (automatizada, sin trabajo manual)\n\n"
                      + md(pd.DataFrame(filas, columns=[
                          "Tickets", "Ejecuciones", "Importación (s)", "Fórmulas y cálculo (s)",
                          "Recálculo completo (s)", "Guardado (s)", "Libro (MB)", "K1 / rechazados"])))

    s = pd.read_csv(res / "sus/sus_resumen.csv").iloc[0]
    partes.append("## Validación SUS\n\n" + md(pd.DataFrame([{
        "Participantes": int(s["n"]), "Media": num(s["media"]), "DE": num(s["desviacion"]),
        "Mediana": num(s["mediana"]), "Rango": f"{num(s['minimo'])}–{num(s['maximo'])}",
        "IC 95 %": f"{num(s['ic95_inf'])}–{num(s['ic95_sup'])}",
        "Respuestas extremas": f"{int(s['respuestas_extremas'])}/{int(s['n'])}"}])))
    it = pd.read_csv(res / "sus/sus_items.csv")
    partes.append("### Ítems del SUS (escala 1–5)\n\n" + md(pd.DataFrame({
        "Ítem": it["item"], "Sentido": it["sentido"], "Media": [num(v, 2) for v in it["media"]],
        "Mín.–máx.": [f"{x}–{y}" for x, y in zip(it["minimo"], it["maximo"])],
        "Aporte medio (0–4)": [num(v, 2) for v in it["aporte_medio"]]})))
    t = pd.read_csv(res / "sus/tareas_resumen.csv")
    t = t[t["grupo"] == "todos"]
    partes.append("### Tareas (8 participantes; P8 sin observador)\n\n" + md(pd.DataFrame({
        "Tarea": t["tarea"], "Aciertos": [f"{x}/{y}" for x, y in zip(t["aciertos"], t["n"])],
        "Tiempo medio (s)": [num(v) for v in t["segundos_media"]],
        "Mín.–máx. (s)": [f"{x}–{y}" for x, y in zip(t["segundos_min"], t["segundos_max"])],
        "Clics (media)": [num(v) for v in t["clics_media"]]})))
    return "\n".join(partes)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Figuras y tablas de resultados para la memoria.")
    p.add_argument("--resultados", type=Path, default=Path("resultados"))
    args = p.parse_args(argv)
    res = args.resultados
    out = res / "figuras"
    out.mkdir(exist_ok=True)
    e = figura_latencia_a(res, out)
    b = figura_fases_b(res, out)
    c = figura_a_frente_b(res, out)
    figura_sus(res, out)
    figura_tareas(res, out)
    (res / "tablas_memoria.md").write_text(tablas(res, e, b, c), encoding="utf-8")
    print("Figuras en", out, "y tablas en", res / "tablas_memoria.md")


if __name__ == "__main__":
    main()
