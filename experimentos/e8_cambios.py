"""E8. ¿Qué tienen los cambios de turnos que sí mejoran el calendario?

Corre el algoritmo completo de E2 y anota uno de cada 250 cambios medidos: qué
cambio era, qué se podía saber de él antes de medirlo y si mejoró el costo. Es una
medición, no una comparación de métodos.

Lo que se sabe antes de medir (las terminales de ``motor_turnos_nodos``):

- ``series``: cuántas series del calendario cambian;
- ``turnos_entre``: turnos entre los dos que se intercambian;
- ``lejos``: distancia entre los lugares que se intercambian, entre la distancia
  media del torneo.

    python -m experimentos.e8_cambios

Guarda cuentas por tramo en ``e8_cambios.csv`` y, en ``e8_prediccion.csv``, qué tan
bien se distinguen los cambios que mejoran con esos tres datos (área bajo la
curva ROC: 0.5 es adivinar y 1 es acertar siempre).
"""

from __future__ import annotations

import argparse
import csv
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np

from experimentos.e2_piezas import RESULTADOS, REPARTO, reglas_elegidas
from experimentos.rapido import CASTIGO, MOVIMIENTOS, archivo_inicial, correr
from experimentos.torneos import TORNEOS, leer_torneo

CADA = 250
# Límite inferior de cada tramo.
TRAMOS = {"series": (0, 4, 8, 12, 20), "turnos_entre": (1, 2, 4, 8, 16), "lejos": (0, 0.25, 0.5, 1, 2)}


def leer_muestra(ruta, turnos: int) -> dict:
    """Columnas de la muestra, sin los cambios que dejan el calendario igual."""
    with open(ruta, encoding="utf-8") as f:
        encabezado = f.readline().strip().split(",")
        filas = [r.split(",") for r in f]
    tipo = np.array([r[0] for r in filas])
    x = {c: np.array([float(r[k]) for r in filas]) for k, c in enumerate(encabezado) if k}
    vale = x["vacio"] == 0
    x["turnos_entre"] = np.rint(x["separacion"] * turnos)
    return {"tipo": tipo[vale], **{c: v[vale] for c, v in x.items()}}


def contar(torneo: str, m: dict, cuentas: dict) -> None:
    """Suma medidos, mejoran, aceptados y neutros por movimiento, mitad de la corrida y tramo."""
    mitad = np.where(m["avance"] < 0.5, 1, 2)
    for tipo in MOVIMIENTOS:
        for h in (1, 2):
            grupo = (m["tipo"] == tipo) & (mitad == h)
            for rasgo, limites in TRAMOS.items():
                if rasgo == "turnos_entre" and tipo == "equipos":
                    continue  # cambia varios turnos
                donde = np.searchsorted(limites, m[rasgo], side="right") - 1
                for k in range(len(limites)):
                    d = m["diferencia"][grupo & (donde == k)]
                    a = m["aceptado"][grupo & (donde == k)] == 1
                    cuentas[torneo, tipo, h, rasgo, k] += (len(d), (d < 0).sum(), a.sum(), (d == 0).sum())


def rasgos(m: dict) -> np.ndarray:
    """Columnas del modelo: los tres datos, el avance y una marca por movimiento."""
    return np.column_stack([np.log(m["series"]), np.log1p(m["turnos_entre"]), m["lejos"], m["avance"],
                            *((m["tipo"] == t).astype(float) for t in MOVIMIENTOS)])


def ajustar_logistica(x: np.ndarray, y: np.ndarray, vueltas: int = 30) -> np.ndarray:
    """Regresión logística por el método de Newton, con una penalización mínima."""
    b = np.zeros(x.shape[1])
    for _ in range(vueltas):
        p = 1 / (1 + np.exp(-np.clip(x @ b, -30, 30)))
        gradiente = x.T @ (y - p) - 1e-3 * b
        curvatura = (x * (p * (1 - p))[:, None]).T @ x + 1e-3 * np.eye(len(b))
        paso = np.linalg.solve(curvatura, gradiente)
        b += paso
        if np.abs(paso).max() < 1e-8:
            break
    return b


def area_bajo_la_curva(puntos: np.ndarray, y: np.ndarray) -> float:
    """Probabilidad de que un cambio que mejora reciba más puntos que uno que no."""
    orden = np.argsort(puntos, kind="stable")
    _, inverso, veces = np.unique(puntos[orden], return_inverse=True, return_counts=True)
    fin = np.cumsum(veces)
    rangos = (fin - (veces - 1) / 2)[inverso]  # los empates comparten lugar
    si = y[orden] == 1
    n1, n0 = si.sum(), (~si).sum()
    return float((rangos[si].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--inicios", type=int, nargs=2, default=(6001, 6010), metavar=("PRIMERO", "ÚLTIMO"))
    p.add_argument("--pasos", type=int, default=5_000_000)
    p.add_argument("--hilos", type=int, default=4)
    p.add_argument("--carpeta", type=Path, default=RESULTADOS)
    a = p.parse_args()
    regla = reglas_elegidas(RESULTADOS / "e2_ajuste.csv")["completo"]
    cuentas, prediccion = defaultdict(lambda: np.zeros(4, dtype=np.int64)), []
    inicios = range(a.inicios[0], a.inicios[1] + 1)
    for torneo in TORNEOS:
        with tempfile.TemporaryDirectory() as carpeta:
            muestras = [Path(carpeta) / f"{i}.csv" for i in inicios]
            for _ in correr([dict(torneo=archivo_inicial(torneo, i), semilla=i, pasos=a.pasos, castigo=CASTIGO,
                                  movimientos=tuple(REPARTO.values()), muestra=m, cada=CADA, regla=regla)
                             for i, m in zip(inicios, muestras)], a.hilos):
                pass
            leidas = [leer_muestra(m, leer_torneo(torneo).turnos) for m in muestras]
        for m in leidas:
            contar(torneo, m, cuentas)
        # El modelo se ajusta con la primera mitad de las corridas y se prueba con la otra.
        mitad = len(leidas) // 2
        x, y = (np.concatenate(v) for v in zip(*((rasgos(m), (m["diferencia"] < 0).astype(float)) for m in leidas[:mitad])))
        b = ajustar_logistica(x, y)
        xp, yp = (np.concatenate(v) for v in zip(*((rasgos(m), (m["diferencia"] < 0).astype(float)) for m in leidas[mitad:])))
        prediccion.append([torneo, len(yp), int(yp.sum()), round(area_bajo_la_curva(xp @ b, yp), 4),
                           *(round(float(area_bajo_la_curva(-xp[:, k], yp)), 4) for k in range(3)),
                           *(round(float(v), 4) for v in b[:3])])
        print(prediccion[-1], flush=True)
    a.carpeta.mkdir(parents=True, exist_ok=True)
    with open(a.carpeta / "e8_cambios.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["torneo", "movimiento", "mitad", "rasgo", "desde", "medidos", "mejoran", "aceptados", "neutros"])
        w.writerows([t, tipo, h, rasgo, TRAMOS[rasgo][k], *map(int, c)] for (t, tipo, h, rasgo, k), c in cuentas.items())
    with open(a.carpeta / "e8_prediccion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["torneo", "cambios_de_prueba", "mejoran", "area_con_todo", "area_series", "area_turnos_entre",
                    "area_lejos", "peso_ln_series", "peso_ln_turnos_entre", "peso_lejos"])
        w.writerows(prediccion)


if __name__ == "__main__":
    main()
