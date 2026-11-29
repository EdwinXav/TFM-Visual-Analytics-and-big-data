"""Calidad del dato tras el proceso: verificación independiente de la salida del pipeline.

Comprueba la capa analítica (la que lee Power BI) sin reutilizar el código de validación de Spark,
para que la comprobación no sea circular:

1. Reglas: se vuelven a aplicar las cinco reglas de calidad (completitud, validez, consistencia
   temporal, unicidad e integridad referencial) a ``dim_usuario``, ``dim_equipo`` y ``fact_tickets``.
   Se espera 0 incumplimientos.
2. Anomalías residuales: ninguna clave del registro de anomalías inyectadas debe llegar a la salida
   (salvo los duplicados, cuya primera aparición es válida y debe quedar exactamente una vez).
3. Conservación: cada registro de ``raw`` termina en ``curated`` o en ``quarantine`` (ni se pierde ni
   se duplica), y la capa analítica tiene las mismas filas que ``curated``.
4. Completitud de la salida: porcentaje de valores no vacíos por columna obligatoria.

Uso:
    python -m src.evaluacion.verificar_salida --n 1000 10000 100000 1000000

Salidas (resultados/calidad/):
    verificacion_salida.csv     una fila por tamaño, tabla y comprobación, con los incumplimientos
    completitud_salida.csv      porcentaje de valores no vacíos por tabla y columna
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.pipeline.comun import base_dir, cargar_config, rutas

OBLIGATORIAS = {
    "dim_usuario": ["usuario_id", "departamento", "ubicacion", "rol"],
    "dim_equipo": ["equipo_id", "tipo", "marca", "modelo", "fecha_adquisicion", "fecha_fin_garantia", "estado",
                   "ubicacion"],
    "fact_tickets": ["ticket_id", "fecha_apertura", "categoria", "prioridad", "estado", "equipo_id", "usuario_id",
                     "tecnico"],
}
CLAVE = {"dim_usuario": "usuario_id", "dim_equipo": "equipo_id", "fact_tickets": "ticket_id"}
ORIGEN = {"dim_usuario": "usuarios", "dim_equipo": "inventario", "fact_tickets": "tickets"}
CERRADOS, ABIERTOS = ["Resuelto", "Cerrado"], ["Abierto", "En curso"]


def vacio(s: pd.Series) -> pd.Series:
    return s.isna() | (s.astype(str).str.strip() == "")


def reglas(tablas: dict[str, pd.DataFrame], cfg: dict) -> list[dict]:
    """Incumplimientos de cada regla en la salida (debe ser 0 en todas)."""
    cat = cfg["catalogos"]
    u, e, t = tablas["dim_usuario"], tablas["dim_equipo"], tablas["fact_tickets"]
    modelos = {(m["marca"], m["modelo"], m["tipo"]) for m in cat["modelos"]}
    tecnicos = {f"T{i:02d}" for i in range(1, cat["num_tecnicos"] + 1)}
    filas = []

    def anota(tabla, regla, mascara):
        filas.append({"tabla": tabla, "comprobacion": regla, "registros": len(mascara),
                      "incumplimientos": int(mascara.sum())})

    for nombre, df in tablas.items():
        m = pd.Series(False, index=df.index)
        for c in OBLIGATORIAS[nombre]:
            m |= vacio(df[c])
        if nombre == "fact_tickets":
            m |= df["estado"].isin(CERRADOS) & df["fecha_cierre"].isna()
        anota(nombre, "completitud", m)

    anota("dim_usuario", "validez", ~u["departamento"].isin(cat["departamento"]) | ~u["ubicacion"].isin(cat["ubicacion"])
          | ~u["rol"].isin(cat["rol"]))
    terna = pd.Series(list(zip(e["marca"], e["modelo"], e["tipo"])), index=e.index)
    anota("dim_equipo", "validez", ~terna.isin(modelos) | ~e["estado"].isin(cat["estado_equipo"])
          | ~e["ubicacion"].isin(cat["ubicacion"]))
    anota("fact_tickets", "validez", ~t["prioridad"].isin(cat["prioridad"]) | ~t["categoria"].isin(cat["categoria"])
          | ~t["estado"].isin(cat["estado_ticket"]) | ~t["tecnico"].isin(tecnicos))

    anota("dim_equipo", "consistencia_temporal",
          pd.to_datetime(e["fecha_fin_garantia"]) <= pd.to_datetime(e["fecha_adquisicion"]))
    anota("fact_tickets", "consistencia_temporal",
          (t["fecha_cierre"].notna() & (t["fecha_cierre"] < t["fecha_apertura"]))
          | (t["estado"].isin(ABIERTOS) & t["fecha_cierre"].notna()))

    for nombre, df in tablas.items():
        anota(nombre, "unicidad", df[CLAVE[nombre]].duplicated(keep=False))

    anota("dim_equipo", "integridad_referencial", e["usuario_id"].notna() & ~e["usuario_id"].isin(u["usuario_id"]))
    anota("fact_tickets", "integridad_referencial", ~t["equipo_id"].isin(e["equipo_id"])
          | ~t["usuario_id"].isin(u["usuario_id"]))
    return filas


def anomalias_residuales(tablas: dict[str, pd.DataFrame], iny: pd.DataFrame) -> list[dict]:
    """Claves inyectadas que siguen en la salida. Un duplicado debe quedar una sola vez (la primera)."""
    filas = []
    for nombre, df in tablas.items():
        claves = df[CLAVE[nombre]]
        a = iny[iny["tabla"] == ORIGEN[nombre]]
        no_dup = a[a["familia"] != "duplicados"]["clave"]
        dup = a[a["familia"] == "duplicados"]["clave"]
        conteo = claves.value_counts()
        filas.append({"tabla": nombre, "comprobacion": "anomalias_residuales", "registros": len(a),
                      "incumplimientos": int(no_dup.isin(claves).sum() + (conteo.reindex(dup).fillna(0) != 1).sum())})
    return filas


def conservacion(r: dict, tablas: dict[str, pd.DataFrame]) -> list[dict]:
    """raw = curated + quarantine, y analytics = curated (diferencia en registros)."""
    filas = []
    for nombre, origen in ORIGEN.items():
        raw = len(pd.read_csv(r["raw"] / f"{origen}.csv", dtype=str, keep_default_na=False))
        cur = len(pd.read_parquet(r["curated"] / origen))
        cua = len(pd.read_parquet(r["quarantine"] / origen))
        filas.append({"tabla": nombre, "comprobacion": "raw = curated + quarantine", "registros": raw,
                      "incumplimientos": abs(raw - cur - cua)})
        filas.append({"tabla": nombre, "comprobacion": "analytics = curated", "registros": cur,
                      "incumplimientos": abs(len(tablas[nombre]) - cur)})
    return filas


def completitud(tablas: dict[str, pd.DataFrame]) -> list[dict]:
    return [{"tabla": nombre, "columna": c, "registros": len(df),
             "pct_no_vacio": round(100 * (1 - vacio(df[c]).mean()), 3) if len(df) else None}
            for nombre, df in tablas.items() for c in OBLIGATORIAS[nombre]]


def verificar(n: int, base: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    base = base or base_dir()
    r, cfg = rutas(base, n), cargar_config(base)
    tablas = {nombre: pd.read_parquet(r["analytics"] / f"{nombre}.parquet") for nombre in OBLIGATORIAS}
    iny = pd.read_csv(r["raw"] / "anomalias_inyectadas.csv", dtype=str, keep_default_na=False)
    v = pd.DataFrame(reglas(tablas, cfg) + anomalias_residuales(tablas, iny) + conservacion(r, tablas))
    c = pd.DataFrame(completitud(tablas))
    v.insert(0, "n", n)
    c.insert(0, "n", n)
    return v, c


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Verificación independiente de la calidad de la salida del pipeline.")
    p.add_argument("--n", type=int, nargs="+", required=True)
    args = p.parse_args(argv)
    res = [verificar(n) for n in args.n]
    v = pd.concat([x[0] for x in res], ignore_index=True)
    c = pd.concat([x[1] for x in res], ignore_index=True)
    salida = base_dir() / "resultados" / "calidad"
    v.to_csv(salida / "verificacion_salida.csv", index=False)
    c.to_csv(salida / "completitud_salida.csv", index=False)
    print(v.to_string(index=False))
    print(f"\nIncumplimientos totales: {int(v['incumplimientos'].sum())}")
    print(f"Completitud mínima de las columnas obligatorias: {c['pct_no_vacio'].min()} %")


if __name__ == "__main__":
    main()
