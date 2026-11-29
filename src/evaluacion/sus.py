"""Análisis de la validación de usabilidad del dashboard (SUS y tareas).

Uso:
    python -m src.evaluacion.sus

Entradas (resultados/sus/):
    respuestas_forms.csv         respuestas anonimizadas del formulario (una fila por participante)
    hoja_control_sesiones.csv    tiempos, clics y aciertos que anota el observador

Salidas (resultados/sus/):
    sus_participantes.csv  puntuación SUS de cada participante
    sus_items.csv          media y rango de cada ítem y su aportación a la puntuación
    sus_resumen.csv        media, desviación, mediana, rango e intervalo de confianza del 95 %
    tareas_resumen.csv     acierto, tiempo y clics por tarea (todos y solo sesiones con observador)

La puntuación sigue a Brooke (1996): en los ítems impares se resta 1 a la respuesta y en los pares
se resta la respuesta a 5; la suma (0–40) se multiplica por 2,5. La aceptabilidad usa los rangos de
Bangor et al. (2008): < 50 no aceptable, 50–70 marginal, > 70 aceptable. El ensayo (P0) no cuenta.
"""

from __future__ import annotations

import argparse
import math
import unicodedata
from pathlib import Path

import pandas as pd

ITEMS = [f"sus{i}" for i in range(1, 11)]
TAREAS = [1, 2, 3, 4, 5]
# Respuesta correcta de cada tarea con n100000 (dashboard/diseno.md, sección 5), ya normalizada.
CORRECTAS = {1: "probook", 2: "critic", 3: "valencia", 4: "679", 5: "1000"}
# t de Student bilateral al 95 % según los grados de libertad (n - 1).
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262,
       10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110,
       18: 2.101, 19: 2.093, 20: 2.086}


def puntuacion_sus(respuestas: list[int]) -> float:
    """Puntuación SUS (0–100) a partir de las diez respuestas (1–5) en el orden original."""
    if len(respuestas) != 10 or any(r not in (1, 2, 3, 4, 5) for r in respuestas):
        raise ValueError(f"se esperan diez respuestas entre 1 y 5: {respuestas}")
    suma = sum((r - 1) if i % 2 == 0 else (5 - r) for i, r in enumerate(respuestas))
    return suma * 2.5


def aceptabilidad(sus: float) -> str:
    if sus < 50:
        return "no aceptable"
    return "marginal" if sus <= 70 else "aceptable"


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes, espacios ni separadores de miles."""
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    return "".join(c for c in t if c not in " . ")


def acierta(tarea: int, respuesta: str) -> bool:
    r = normalizar(respuesta)
    return r.startswith(CORRECTAS[tarea]) if tarea in (1, 2, 3) else r == CORRECTAS[tarea]


def leer_respuestas(fichero: Path) -> pd.DataFrame:
    df = pd.read_csv(fichero, sep=";", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df["codigo"] = df["codigo"].str.strip().str.upper()
    df = df[df["codigo"] != "P0"].copy()
    for c in ITEMS:
        df[c] = df[c].astype(int)
    if df["codigo"].duplicated().any():
        raise ValueError(f"códigos repetidos en el formulario: {df.loc[df['codigo'].duplicated(), 'codigo'].tolist()}")
    return df


def leer_hoja(fichero: Path) -> pd.DataFrame:
    """Hoja de control sin el ensayo (P0) ni las filas vacías."""
    df = pd.read_csv(fichero, sep=";", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df = df[(df["codigo"] != "P0") & (df["fecha"].str.strip() != "")].copy()
    for t in TAREAS:
        df[f"t{t}_segundos"] = pd.to_numeric(df[f"t{t}_segundos"])
        df[f"t{t}_clics"] = pd.to_numeric(df[f"t{t}_clics"])
        df[f"t{t}_acierto"] = df[f"t{t}_acierto"].str.strip().str.lower() == "si"
    df["con_observador"] = ~df["observaciones"].str.contains("Sin observador", case=False)
    return df


def participantes(resp: pd.DataFrame) -> pd.DataFrame:
    out = resp[["codigo"]].copy()
    out["sus"] = [puntuacion_sus(fila) for fila in resp[ITEMS].values.tolist()]
    # Patrón extremo: 5 en todos los ítems positivos y 1 en todos los negativos.
    out["respuesta_extrema"] = [fila == [5, 1] * 5 for fila in resp[ITEMS].values.tolist()]
    out["aceptabilidad"] = out["sus"].map(aceptabilidad)
    return out.sort_values("codigo").reset_index(drop=True)


def items(resp: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for i, c in enumerate(ITEMS):
        aporte = (resp[c] - 1) if i % 2 == 0 else (5 - resp[c])
        filas.append({"item": i + 1, "sentido": "positivo" if i % 2 == 0 else "negativo",
                      "media": round(resp[c].mean(), 3), "minimo": int(resp[c].min()), "maximo": int(resp[c].max()),
                      "aporte_medio": round(aporte.mean(), 3)})
    return pd.DataFrame(filas)


def resumen(part: pd.DataFrame) -> pd.DataFrame:
    s = part["sus"]
    n = len(s)
    de = s.std(ddof=1) if n > 1 else float("nan")
    margen = T95.get(n - 1, 1.96) * de / math.sqrt(n) if n > 1 else float("nan")
    return pd.DataFrame([{
        "n": n, "media": round(s.mean(), 2), "desviacion": round(de, 2), "mediana": s.median(),
        "minimo": s.min(), "maximo": s.max(),
        "ic95_inf": round(s.mean() - margen, 2), "ic95_sup": round(min(s.mean() + margen, 100.0), 2),
        "respuestas_extremas": int(part["respuesta_extrema"].sum()),
        "aceptabilidad": aceptabilidad(s.mean()),
    }])


def tareas(hoja: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for grupo, df in (("todos", hoja), ("con_observador", hoja[hoja["con_observador"]])):
        for t in TAREAS:
            seg, cli = df[f"t{t}_segundos"], df[f"t{t}_clics"]
            filas.append({"grupo": grupo, "tarea": t, "n": len(df), "aciertos": int(df[f"t{t}_acierto"].sum()),
                          "pct_acierto": round(100 * df[f"t{t}_acierto"].mean(), 1),
                          "segundos_media": round(seg.mean(), 1), "segundos_mediana": seg.median(),
                          "segundos_min": seg.min(), "segundos_max": seg.max(),
                          "clics_media": round(cli.mean(), 1), "clics_mediana": cli.median()})
    return pd.DataFrame(filas)


def discrepancias(resp: pd.DataFrame, hoja: pd.DataFrame) -> list[dict]:
    """Tareas en que la respuesta escrita no coincide con el acierto anotado por el observador."""
    m = resp.merge(hoja, on="codigo", how="outer", indicator=True)
    out = [{"codigo": c, "problema": "solo en el formulario" if lado == "left_only" else "solo en la hoja"}
           for c, lado in zip(m["codigo"], m["_merge"]) if lado != "both"]
    for _, f in m[m["_merge"] == "both"].iterrows():
        for t in TAREAS:
            if acierta(t, f[f"tarea{t}"]) != f[f"t{t}_acierto"]:
                out.append({"codigo": f["codigo"], "tarea": t, "formulario": f[f"tarea{t}"],
                            "hoja": "si" if f[f"t{t}_acierto"] else "no", "observaciones": f["observaciones"]})
    return out


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Análisis SUS y de tareas de la validación del dashboard.")
    p.add_argument("--carpeta", type=Path, default=Path("resultados/sus"))
    args = p.parse_args(argv)
    resp = leer_respuestas(args.carpeta / "respuestas_forms.csv")
    hoja = leer_hoja(args.carpeta / "hoja_control_sesiones.csv")
    part = participantes(resp)
    salidas = {"sus_participantes.csv": part, "sus_items.csv": items(resp),
               "sus_resumen.csv": resumen(part), "tareas_resumen.csv": tareas(hoja)}
    for nombre, df in salidas.items():
        df.to_csv(args.carpeta / nombre, index=False)
        print(f"\n{nombre}\n{df.to_string(index=False)}")
    print("\nDiscrepancias formulario/hoja:")
    for d in discrepancias(resp, hoja) or ["ninguna"]:
        print(" ", d)


if __name__ == "__main__":
    main()
