"""E9. ¿Cuánta diversidad conserva la PG de recetas?

Es una medición, sin hipótesis. Repite corridas de E3 con las mismas semillas y
anota estos datos en cada generación:

- ``recetas``: cuántas se midieron;
- ``distintas``: cuántas son diferentes entre sí (el genotipo);
- ``resultados``: cuántos costos diferentes dan (el fenotipo). Todas parten del
  mismo calendario;
- ``mejoran``: cuántas bajan el costo de ese calendario;
- ``baja``: cuánto lo baja la mejor, en porcentaje;
- ``movimientos``: cuántos cambios mide cada receta, en promedio.

    python -m experimentos.e9_diversidad

Falla si alguna corrida no termina en el mismo costo que en ``e3_recetas.csv``.
"""

from __future__ import annotations

import argparse
import csv
import multiprocessing
from pathlib import Path
from statistics import mean

from experimentos.e3_recetas import MOVIMIENTOS, POBLACION, REPETICIONES, RESULTADOS, TORNEOS, calendario
from programa_genetico.motor_turnos_pg import evolucionar

METODOS = ("pg", "recetas_al_azar")
CAMPOS = ("torneo", "metodo", "semilla", "generacion", "recetas", "distintas", "resultados", "mejoran", "baja",
          "movimientos")


def una_corrida(trabajo: tuple) -> list:
    torneo, metodo, semilla, presupuesto, km = trabajo
    filas = []

    def anotar(gen, recetas, punto):
        costo, costos = punto.total, [i.fitness.values[0] for i in recetas]
        filas.append(dict(torneo=torneo, metodo=metodo, semilla=semilla, generacion=gen, recetas=len(recetas),
                          distintas=len({tuple(map(str, i)) for i in recetas}),
                          resultados=len({round(c, 3) for c in costos}), mejoran=sum(c < costo - 1e-6 for c in costos),
                          baja=round(100 * (1 - min(costos) / costo), 4),
                          movimientos=round(mean(i.resultado.movimientos for i in recetas), 1)))

    evoluciona = metodo == "pg"
    r = evolucionar(calendario(torneo, semilla), generaciones=10 ** 9, tam_poblacion=POBLACION,
                    repeticiones=REPETICIONES, semilla=semilla + (0 if evoluciona else 50_000),
                    max_movimientos=presupuesto, heredar=evoluciona, al_evaluar=anotar)
    if km is not None and abs(r.fitness[1] - km) > 0.1:
        raise RuntimeError(f"{torneo}, {metodo}, {semilla}: aquí {r.fitness[1]} km y en E3 {km} km.")
    return filas


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--semillas", type=int, nargs=2, default=(1001, 1005), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--torneos", nargs="+", default=TORNEOS, choices=TORNEOS)
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--salida", type=Path, default=RESULTADOS / "e9_diversidad.csv")
    a = p.parse_args()
    with open(RESULTADOS / "e3_recetas.csv", newline="", encoding="utf-8") as f:
        e3 = {(x["torneo"], x["metodo"], int(x["semilla"])): float(x["km"]) for x in csv.DictReader(f)}
    trabajos = [(t, m, s, MOVIMIENTOS, e3[t, m, s]) for s in range(a.semillas[0], a.semillas[1] + 1)
                for t in a.torneos for m in METODOS]
    with open(a.salida, "w", newline="", encoding="utf-8") as f, \
            multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        w.writeheader()
        for filas in grupo.imap(una_corrida, trabajos):
            w.writerows(filas)
            f.flush()


if __name__ == "__main__":
    main()
