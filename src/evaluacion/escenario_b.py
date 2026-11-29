"""Evaluación del escenario B: compara lo exportado desde Excel con la referencia.

- Detección: ``rechazados.csv`` frente a las anomalías inyectadas.
- Indicadores: ``kpi.csv`` frente a los calculados por el pipeline (escenario A).

Excel guarda los CSV con la configuración regional: separador ``;`` y coma decimal.

Uso:
    python -m src.evaluacion.escenario_b --n 1000 --rechazados <csv> --kpi <csv>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from src.evaluacion.deteccion import REGLA_A_FAMILIA, comparar
from src.pipeline.comun import base_dir, rutas

TOLERANCIA = 0.01  # diferencia absoluta admitida por el redondeo entre herramientas
CLAVES = ["kpi", "dimension", "categoria"]


def leer_rechazados(fichero: Path) -> pd.DataFrame:
    df = pd.read_csv(fichero, sep=";", dtype=str, keep_default_na=False, encoding="latin-1")
    return pd.DataFrame({"tabla": df["tabla"], "clave": df["clave"],
                         "familia": df["motivo"].map(REGLA_A_FAMILIA)})


def leer_kpi_excel(fichero: Path) -> pd.DataFrame:
    """Lee el CSV de Excel. Un error de fórmula (p. ej. ``#DIV/0!``) queda como valor no numérico
    y cuenta como discrepancia; se limpian espacios (incluido el no separable) de las cabeceras."""
    df = pd.read_csv(fichero, sep=";", dtype=str, keep_default_na=False, encoding="latin-1")
    df.columns = [c.strip() for c in df.columns]
    texto = df["valor"].str.strip()
    df["valor"] = pd.to_numeric(texto.str.replace(",", ".", regex=False), errors="coerce")
    df["error_excel"] = texto.str.startswith("#")
    return df


def comparar_kpi(excel: pd.DataFrame, pipeline: pd.DataFrame, tolerancia: float = TOLERANCIA) -> dict:
    """Empareja por indicador, dimensión y categoría, y lista las diferencias."""
    m = pipeline[CLAVES + ["valor"]].merge(excel[CLAVES + ["valor"]], on=CLAVES, how="outer",
                                           suffixes=("_a", "_b"), indicator=True)
    # Una categoría sin registros (p. ej. un modelo sin tickets) vale 0 o queda vacía en Excel
    # y no genera fila en Spark: no es una discrepancia.
    vacia = (m["_merge"] == "right_only") & (m["valor_b"].isna() | (m["valor_b"] == 0))
    m = m[~vacia]
    faltan = m[m["_merge"] != "both"]
    ambos = m[m["_merge"] == "both"].copy()
    ambos["diferencia"] = (ambos["valor_a"].astype(float) - ambos["valor_b"].astype(float)).abs()
    # Un valor vacío o con error en Excel frente a uno de Spark (diferencia NaN) también es distinto.
    distintos = ambos[~(ambos["diferencia"] <= tolerancia)]
    return {
        "valores_comparados": len(ambos),
        "coincidentes": int((ambos["diferencia"] <= tolerancia).sum()),
        "diferencia_maxima": round(float(ambos["diferencia"].max()), 6) if len(ambos) else None,
        "sin_emparejar": faltan[CLAVES].to_dict("records"),
        "distintos": distintos[CLAVES + ["valor_a", "valor_b"]].to_dict("records"),
    }


def por_indicador(excel: pd.DataFrame, pipeline: pd.DataFrame, comparacion: dict) -> dict:
    """Disponibilidad por indicador (K1–K10), como en el escenario A.

    Disponible: Excel lo exporta y ninguno de sus valores es un error de fórmula.
    Correcto: disponible y con todos sus valores iguales a los del pipeline (dentro de la tolerancia).
    """
    definidos = sorted(pipeline["kpi"].unique(), key=lambda k: int(k[1:]))
    con_error = set(excel.loc[excel.get("error_excel", pd.Series(False, index=excel.index)), "kpi"])
    disponibles = [k for k in definidos if k in set(excel["kpi"]) and k not in con_error]
    fallan = {f["kpi"] for f in comparacion["distintos"] + comparacion["sin_emparejar"]}
    correctos = [k for k in disponibles if k not in fallan]
    return {"definidos": len(definidos), "disponibles": len(disponibles), "correctos": len(correctos),
            "no_disponibles": [k for k in definidos if k not in disponibles],
            "incorrectos": [k for k in disponibles if k in fallan]}


def evaluar(n: int, rechazados: Path, kpi: Path, base: Path | None = None) -> dict:
    r = rutas(base or base_dir(), n)
    iny = pd.read_csv(r["raw"] / "anomalias_inyectadas.csv", dtype=str, keep_default_na=False)
    excel, ref = leer_kpi_excel(kpi), pd.read_parquet(r["analytics"] / "kpi_resumen.parquet")
    indicadores = comparar_kpi(excel, ref)
    return {
        "deteccion": comparar(iny[["tabla", "clave", "familia"]], leer_rechazados(rechazados)),
        "indicadores": indicadores,
        "por_indicador": por_indicador(excel, ref, indicadores),
    }


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Evaluación del escenario B (Excel).")
    parser.add_argument("--n", type=int, required=True)
    parser.add_argument("--rechazados", type=Path, required=True)
    parser.add_argument("--kpi", type=Path, required=True)
    args = parser.parse_args(argv)
    print(json.dumps(evaluar(args.n, args.rechazados, args.kpi), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
