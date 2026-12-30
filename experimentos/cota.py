"""Cota inferior del viaje total: lo mínimo que viajaría cada equipo si estuviera solo.

    python -m experimentos.cota

Cada equipo sale de casa, visita de 1 a 3 sedes y regresa. Para cada equipo se eligen las
giras más cortas que cubren sus series fuera de casa, con programación entera. Ningún
calendario sin reglas rotas viaja menos que la suma. La cota casi nunca se alcanza, porque
las giras de un equipo estorban a las de otros.
"""

from __future__ import annotations

import csv
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import LinearConstraint, milp
from scipy.sparse import csc_matrix

from experimentos.torneos import MAXIMO_SEGUIDAS, TORNEOS, Torneo, leer_torneo

RESULTADOS = Path(__file__).resolve().parent / "resultados"


def giras(distancia: list, casa: int, sedes: list) -> dict:
    """``{sedes visitadas: millas}`` con el mejor orden y sin repetir rival en series seguidas."""
    mejor = {}
    for largo in range(1, MAXIMO_SEGUIDAS + 1):
        for orden in product(sedes, repeat=largo):
            if all(a != b for a, b in zip(orden, orden[1:])):
                ruta = (casa, *orden, casa)
                millas = sum(distancia[a][b] for a, b in zip(ruta, ruta[1:]))
                clave = tuple(sorted(orden))
                mejor[clave] = min(millas, mejor.get(clave, millas))
    return mejor


def viaje_minimo(torneo: Torneo, equipo: int) -> float:
    """Millas de las giras más cortas que cubren las series del equipo fuera de casa."""
    series = {j: torneo.en_casa[j][equipo] for j in range(torneo.equipos) if torneo.en_casa[j][equipo]}
    opciones = giras(torneo.distancia, equipo, list(series))
    renglon = {j: k for k, j in enumerate(series)}
    cubre = [(renglon[j], columna) for columna, sedes in enumerate(opciones) for j in sedes]
    matriz = csc_matrix((np.ones(len(cubre)), tuple(zip(*cubre))), shape=(len(series), len(opciones)))
    faltan = np.array(list(series.values()), float)
    r = milp(np.array(list(opciones.values())), constraints=LinearConstraint(matriz, faltan, faltan),
             integrality=np.ones(len(opciones)), options={"mip_rel_gap": 1e-6})
    if r.status != 0:
        raise RuntimeError(f"{torneo.nombre}, equipo {equipo + 1}: {r.message}")
    return r.mip_dual_bound


def cota(torneo: Torneo) -> float:
    return sum(viaje_minimo(torneo, i) for i in range(torneo.equipos))


def main() -> None:
    RESULTADOS.mkdir(exist_ok=True)
    with open(RESULTADOS / "cota.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["torneo", "millas"])
        for nombre in TORNEOS:
            millas = cota(leer_torneo(nombre))
            w.writerow([nombre, round(millas, 1)])
            print(f"{nombre}: {millas:,.0f} millas", flush=True)


if __name__ == "__main__":
    main()
