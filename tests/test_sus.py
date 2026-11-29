"""Pruebas del análisis SUS y de tareas."""

import pandas as pd
import pytest

from src.evaluacion.sus import (ITEMS, acierta, aceptabilidad, discrepancias, leer_hoja, participantes,
                                puntuacion_sus, resumen, tareas)


def test_puntuacion_sus_extremos_y_neutro():
    assert puntuacion_sus([5, 1] * 5) == 100
    assert puntuacion_sus([1, 5] * 5) == 0
    assert puntuacion_sus([3] * 10) == 50


def test_puntuacion_sus_caso_mixto():
    # impares: 4+4+3+4+4 = 19; pares: 4+2+4+4+4 = 18 → 37 × 2,5
    assert puntuacion_sus([5, 1, 5, 3, 4, 1, 5, 1, 5, 1]) == 92.5


def test_puntuacion_sus_rechaza_respuestas_fuera_de_escala():
    with pytest.raises(ValueError):
        puntuacion_sus([6, 1, 5, 1, 5, 1, 5, 1, 5, 1])
    with pytest.raises(ValueError):
        puntuacion_sus([5, 1, 5])


def test_aceptabilidad_segun_bangor():
    assert aceptabilidad(45) == "no aceptable"
    assert aceptabilidad(70) == "marginal"
    assert aceptabilidad(70.5) == "aceptable"


def test_acierto_tolera_tildes_mayusculas_y_separadores():
    assert acierta(1, "ProBook") and acierta(2, "Crítica ") and acierta(2, "Critico")
    assert acierta(3, "Valencia ") and acierta(4, "679") and acierta(5, "1.000")
    assert not acierta(5, "10000") and not acierta(3, "Bilbao")


def _resp(filas):
    df = pd.DataFrame([{"codigo": c, **{f"tarea{t}": r for t, r in enumerate(tar, 1)},
                        **dict(zip(ITEMS, sus))} for c, tar, sus in filas])
    return df


def test_resumen_con_intervalo_y_respuestas_extremas():
    resp = _resp([("P1", ["ProBook"] * 5, [5, 1] * 5), ("P2", ["ProBook"] * 5, [3] * 10)])
    r = resumen(participantes(resp)).iloc[0]
    assert r["n"] == 2 and r["media"] == 75 and r["respuestas_extremas"] == 1
    assert r["ic95_sup"] <= 100


def _hoja(tmp_path, filas):
    cab = "codigo;fecha;dispositivo;" + ";".join(f"t{t}_segundos;t{t}_clics;t{t}_acierto" for t in range(1, 6))
    f = tmp_path / "hoja.csv"
    f.write_text(cab + ";observaciones\n" + "\n".join(filas) + "\n", encoding="utf-8-sig")
    return leer_hoja(f)


def test_hoja_excluye_ensayo_y_filas_vacias_y_separa_sin_observador(tmp_path):
    h = _hoja(tmp_path, ["P0;23/11/2026;PC;" + "10;1;si;" * 5 + "ensayo",
                         "P1;25/11/2026;Laptop;" + "10;2;si;" * 5 + "ninguna",
                         "P2;26/11/2026;Laptop;" + "20;4;no;" * 5 + "Sin observador: medido por el participante",
                         "P3;" + ";" * 17])
    assert h["codigo"].tolist() == ["P1", "P2"]
    t = tareas(h)
    todos = t[(t["grupo"] == "todos") & (t["tarea"] == 1)].iloc[0]
    con = t[(t["grupo"] == "con_observador") & (t["tarea"] == 1)].iloc[0]
    assert todos["n"] == 2 and todos["segundos_media"] == 15 and todos["pct_acierto"] == 50
    assert con["n"] == 1 and con["segundos_media"] == 10


def test_discrepancia_entre_formulario_y_hoja(tmp_path):
    h = _hoja(tmp_path, ["P1;25/11/2026;Laptop;" + "10;2;si;" * 5 + "T5: error de tecleo"])
    resp = _resp([("P1", ["ProBook 450", "Critica", "Valencia", "679", "10000"], [5, 1] * 5)])
    d = discrepancias(resp, h)
    assert len(d) == 1 and d[0]["tarea"] == 5 and d[0]["hoja"] == "si"
