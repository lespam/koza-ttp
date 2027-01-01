"""E17. Recetas que hacen la misma cantidad de movimientos, según de dónde parte cada generación.

E3, E7 y E14 prueban recetas que hacen los movimientos que quieran. E15 prueba recetas que hacen
la misma cantidad, siempre desde el calendario de inicio (``fijo``). Falta la cuarta combinación:
la misma cantidad, desde el último calendario (``ultimo``). En el problema del viajante (E16), la
PG ganó ahí al principio de la corrida.

    pypy3 -m experimentos.e17_recetas_seguidas --semillas 2001 2010
    pypy3 -m experimentos.e17_recetas_seguidas --poblacion 100 --puntos ultimo --hitos 200 500 1000 \
        --salida experimentos/resultados/e17_poblacion_100.csv

Los métodos son los de E15. El mejor calendario se anota en cuanto la corrida gasta los movimientos de
208, 512 y 1,024 recetas: 13, 32 y 64 generaciones de 16. La segunda orden repite la prueba con la
población de E16, que es de 100 programas: 2, 5 y 10 generaciones. Una receta al azar puede no hacer ningún
movimiento, así que el azar prueba algunas más. Solo usa Python, y con PyPy tarda menos.
"""

from __future__ import annotations

import argparse
import csv
import multiprocessing
from pathlib import Path

from experimentos.e3_recetas import MOVIMIENTOS_POR_SERIE, POBLACION, RESULTADOS, TORNEOS, calendario, medir_aparte
from programa_genetico.motor_turnos_pg import Cal, evolucionar

PUNTOS = ("ultimo", "fijo")
METODOS = ("pg", "azar")
HITOS = (208, 512, 1024)
CAMPOS = ("torneo", "punto", "metodo", "semilla", "hito", "recetas", "movimientos", "reglas", "km")


def una_corrida(trabajo: tuple) -> list:
    """Una fila por cada punto de control."""
    torneo, punto, metodo, semilla, hitos, poblacion = trabajo
    cal, evoluciona = calendario(torneo, semilla), metodo == "pg"
    por_receta = MOVIMIENTOS_POR_SERIE * len(cal.turno)
    mejor, movimientos, filas = Cal(cal), [], []

    def anotar(gen, recetas, _):
        nonlocal mejor
        for receta in recetas:
            movimientos.append(receta.resultado.movimientos)
            mejor = min(mejor, receta.resultado, key=lambda c: c.total)
            while len(filas) < len(hitos) and sum(movimientos) >= hitos[len(filas)] * por_receta:
                reglas, km = mejor.evaluar()
                filas.append(dict(torneo=torneo, punto=punto, metodo=metodo, semilla=semilla, hito=hitos[len(filas)],
                                  recetas=len(movimientos), movimientos=sum(movimientos), reglas=reglas, km=round(km, 1)))

    r = evolucionar(cal, generaciones=10 ** 9, max_movimientos=hitos[-1] * por_receta, tam_poblacion=poblacion,
                    repeticiones=0, semilla=semilla + (0 if evoluciona else 50_000), heredar=evoluciona,
                    acumular=punto == "ultimo", gasto_fijo=por_receta, al_evaluar=anotar)
    medir_aparte(torneo, r.mejor_calendario, *r.fitness)
    if (filas[-1]["reglas"], filas[-1]["km"]) != (r.fitness[0], round(r.fitness[1], 1)):
        raise RuntimeError("el último punto de control no es el final de la corrida")
    return filas


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--semillas", type=int, nargs=2, default=(2001, 2010), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--torneos", nargs="+", default=("MODELO2023", "DIV2"), choices=TORNEOS)
    p.add_argument("--puntos", nargs="+", default=PUNTOS, choices=PUNTOS)
    p.add_argument("--hitos", type=int, nargs="+", default=HITOS)
    p.add_argument("--poblacion", type=int, default=POBLACION)
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--salida", type=Path, default=RESULTADOS / "e17_recetas_seguidas.csv")
    a = p.parse_args()
    nuevo, hechas = not a.salida.exists(), set()
    if not nuevo:
        with open(a.salida, newline="", encoding="utf-8") as f:
            hechas = {(x["torneo"], x["punto"], x["metodo"], int(x["semilla"])) for x in csv.DictReader(f)}
    trabajos = [(*t, tuple(a.hitos), a.poblacion) for s in range(a.semillas[0], a.semillas[1] + 1) for p in a.puntos for m in METODOS
                for x in a.torneos if (t := (x, p, m, s)) not in hechas]
    trabajos.sort(key=lambda t: a.puntos.index(t[1]))  # primero, todas las corridas que deciden
    with open(a.salida, "a", newline="", encoding="utf-8") as f, \
            multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        if nuevo:
            w.writeheader()
        for filas in grupo.imap_unordered(una_corrida, trabajos):
            w.writerows(filas)
            f.flush()


if __name__ == "__main__":
    main()
