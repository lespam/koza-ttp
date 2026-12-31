"""E15. ¿Un programa es bueno por lo que hace o por cuánto hace?

En E12, una receta hija hace de 3 a 5 veces más movimientos que una nueva. Aquí no se
evoluciona nada: se prueban programas nuevos al azar, hechos como los del método al azar
de E3 y E7, desde el mismo calendario de inicio. De cada uno se anota cuántos
movimientos hizo y cuánto cuesta el calendario que dejó. El resumen de cada muestra es:

- ``correlacion``: la correlación de rangos (Spearman) entre los dos. Cerca de −1, casi
  todo depende de hacer más. Cerca de 0, depende de otra cosa;
- ``veces``: los movimientos de la mejor décima parte, entre los del promedio.

    python -m experimentos.e15_gasto

La otra parte de E15 está en ``e3_recetas.py``: los métodos ``_mismo_gasto``, donde cada
receta hace la misma cantidad de movimientos. Solo usa Python. Con PyPy tarda menos.
"""

from __future__ import annotations

import argparse
import csv
import multiprocessing
import random
from pathlib import Path
from statistics import mean

from deap import gp

from experimentos import e7_programas
from experimentos.e3_recetas import RESULTADOS, TORNEOS, calendario
from experimentos.rapido import leer_filas
from programa_genetico.motor_turnos_pg import Cal, aplicar_receta, arboles_de_la_receta

RECETAS, PROGRAMAS = "recetas", tuple(e7_programas.METODOS)
CUANTOS = 300
CAMPOS = ("grupo", "torneo", "semilla", "programas", "movimientos", "correlacion", "veces")


def rangos(valores: list) -> list:
    """El lugar de cada valor, de menor a mayor. Los empatados comparten el lugar de en medio."""
    orden, lugar = sorted(valores), {}
    for i, v in enumerate(orden):
        lugar.setdefault(v, []).append(i)
    return [mean(lugar[v]) for v in valores]


def spearman(a: list, b: list) -> float:
    a, b = rangos(a), rangos(b)
    ma, mb = mean(a), mean(b)
    return (sum((x - ma) * (y - mb) for x, y in zip(a, b))
            / (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5)


def resumir(medidos: list) -> dict:
    """``medidos`` es una lista de (movimientos, costo)."""
    movimientos, costos = zip(*medidos)
    mejores = sorted(medidos, key=lambda x: x[1])[:max(1, len(medidos) // 10)]
    return dict(programas=len(medidos), movimientos=round(mean(movimientos), 1),
                correlacion=round(spearman(movimientos, costos), 4),
                veces=round(mean(m for m, _ in mejores) / mean(movimientos), 3))


def con_recetas(torneo: str, semilla: int, cuantos: int) -> list:
    inicio = Cal(calendario(torneo, semilla))
    psets = arboles_de_la_receta("compartida", inicio.cal.T, len(inicio.cal.equipos))
    finales = (aplicar_receta([gp.PrimitiveTree(gp.genHalfAndHalf(ps, 1, 3)) for ps in psets], psets, inicio)
               for _ in range(cuantos))
    return [(cal.movimientos, round(cal.total, 3)) for cal in finales]


def con_programas(variante: str, semilla: int, cuantos: int) -> list:
    p, medidos = e7_programas.Problema(variante, semilla), []
    with e7_programas.contar_movimientos(p.modulo, p.nombre) as cuenta:
        psets = p.psets()
        for _ in range(cuantos):
            cuenta[0] = 0
            reglas, km = e7_programas.costo(p.instancia.evaluar(
                p.ejecutar(e7_programas.programa_al_azar(psets, p.altura_max), psets)))
            medidos.append((cuenta[0], (reglas, round(km, 3))))
    return medidos


def una_muestra(trabajo: tuple) -> dict:
    grupo, torneo, semilla, cuantos = trabajo
    random.seed(f"{grupo} {torneo} {semilla}")
    medidos = con_recetas(torneo, semilla, cuantos) if grupo == RECETAS else con_programas(grupo, semilla, cuantos)
    return dict(grupo=grupo, torneo=torneo, semilla=semilla, **resumir(medidos))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--semillas", type=int, nargs=2, default=(1001, 1010), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--programas", type=int, default=CUANTOS)
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--salida", type=Path, default=RESULTADOS / "e15_gasto.csv")
    a = p.parse_args()
    previas = leer_filas(a.salida)
    hechas = {(f["grupo"], f["torneo"], f["semilla"]) for f in previas}
    trabajos = [(g, t, s, a.programas) for s in range(a.semillas[0], a.semillas[1] + 1)
                for g, t in (*((g, "MLB2023") for g in PROGRAMAS), *((RECETAS, t) for t in TORNEOS))
                if (g, t, str(s)) not in hechas]
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    with open(a.salida, "a", newline="", encoding="utf-8") as f, \
            multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        if not previas:
            w.writeheader()
        for fila in grupo.imap_unordered(una_muestra, trabajos):
            w.writerow(fila)
            f.flush()


if __name__ == "__main__":
    main()
