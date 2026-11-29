"""Pruebas de la verificación de la salida: debe detectar cada tipo de error si existe."""

import pandas as pd

from src.evaluacion.verificar_salida import anomalias_residuales, completitud, reglas

CFG = {"catalogos": {
    "departamento": ["TI"], "ubicacion": ["Madrid"], "rol": ["Empleado"], "estado_equipo": ["En uso"],
    "modelos": [{"marca": "HP", "modelo": "ProBook 450", "tipo": "Portatil"}],
    "categoria": ["Red"], "prioridad": ["Alta"], "estado_ticket": ["Abierto", "Cerrado"], "num_tecnicos": 2,
}}


def _tablas():
    u = pd.DataFrame({"usuario_id": ["U1", "U2"], "departamento": ["TI", "TI"], "ubicacion": ["Madrid"] * 2,
                      "rol": ["Empleado"] * 2})
    e = pd.DataFrame({"equipo_id": ["E1"], "tipo": ["Portatil"], "marca": ["HP"], "modelo": ["ProBook 450"],
                      "fecha_adquisicion": [pd.Timestamp("2024-01-01").date()],
                      "fecha_fin_garantia": [pd.Timestamp("2026-01-01").date()], "estado": ["En uso"],
                      "ubicacion": ["Madrid"], "usuario_id": ["U1"]})
    t = pd.DataFrame({"ticket_id": ["T1", "T2"], "fecha_apertura": pd.to_datetime(["2025-01-01", "2025-02-01"]),
                      "fecha_cierre": pd.to_datetime(["2025-01-02", None]), "categoria": ["Red"] * 2,
                      "prioridad": ["Alta"] * 2, "estado": ["Cerrado", "Abierto"], "equipo_id": ["E1"] * 2,
                      "usuario_id": ["U1", "U2"], "tecnico": ["T01", "T02"]})
    return {"dim_usuario": u, "dim_equipo": e, "fact_tickets": t}


def _incumplimientos(tablas):
    return {(f["tabla"], f["comprobacion"]): f["incumplimientos"] for f in reglas(tablas, CFG)}


def test_salida_correcta_no_tiene_incumplimientos():
    assert sum(_incumplimientos(_tablas()).values()) == 0
    assert all(c["pct_no_vacio"] == 100 for c in completitud(_tablas()))


def test_detecta_cada_regla():
    t = _tablas()
    t["dim_usuario"].loc[1, "rol"] = " "                                   # completitud
    t["fact_tickets"].loc[0, "prioridad"] = "Urgentisima"                  # validez
    t["fact_tickets"].loc[1, "fecha_cierre"] = pd.Timestamp("2025-03-01")  # abierto con cierre
    t["dim_equipo"] = pd.concat([t["dim_equipo"]] * 2, ignore_index=True)  # unicidad
    t["fact_tickets"].loc[0, "usuario_id"] = "U9"                          # integridad referencial
    i = _incumplimientos(t)
    assert i[("dim_usuario", "completitud")] == 1
    assert i[("fact_tickets", "validez")] == 1
    assert i[("fact_tickets", "consistencia_temporal")] == 1
    assert i[("dim_equipo", "unicidad")] == 2
    assert i[("fact_tickets", "integridad_referencial")] == 1


def test_cerrado_sin_fecha_y_garantia_anterior_a_la_compra():
    t = _tablas()
    t["fact_tickets"].loc[0, "fecha_cierre"] = pd.NaT
    t["dim_equipo"].loc[0, "fecha_fin_garantia"] = pd.Timestamp("2023-01-01").date()
    i = _incumplimientos(t)
    assert i[("fact_tickets", "completitud")] == 1 and i[("dim_equipo", "consistencia_temporal")] == 1


def test_anomalia_residual_y_duplicado():
    iny = pd.DataFrame({"tabla": ["tickets", "inventario"], "clave": ["T2", "E1"],
                        "familia": ["nulos", "duplicados"]})
    t = _tablas()
    r = {f["tabla"]: f["incumplimientos"] for f in anomalias_residuales(t, iny)}
    assert r["fact_tickets"] == 1 and r["dim_equipo"] == 0      # T2 se coló; E1 queda una vez
    t["dim_equipo"] = pd.concat([t["dim_equipo"]] * 2, ignore_index=True)
    r = {f["tabla"]: f["incumplimientos"] for f in anomalias_residuales(t, iny)}
    assert r["dim_equipo"] == 1                                  # el duplicado sigue dos veces
