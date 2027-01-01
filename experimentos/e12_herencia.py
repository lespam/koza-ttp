"""E12. ¿Lo bueno de un programa pasa a sus hijos?

Evolucionar solo ayuda si los hijos salen mejores que un programa nuevo al azar.
Aquí se repiten corridas de la PG de E3 y E7, con las mismas semillas. En cada
generación, los programas que cambiaron por cruce o mutación se comparan con
programas nuevos, hechos como los del método al azar de ese experimento. Entre todos
los nuevos gastan los mismos movimientos que todos los hijos:

- ``gana``: en qué fracción de las parejas (un hijo y un nuevo) cuesta menos el
  hijo. Un empate cuenta la mitad. Si nada se hereda, es 0.5;
- ``mejor``: 1 si el mejor hijo le gana al mejor nuevo, 0.5 si empatan, 0 si pierde;
- ``movimientos_hijos`` y ``movimientos_nuevos``: cuántos hace cada uno, en promedio;
- ``empatan`` y ``sin_cambio``: en qué fracción de las parejas cuestan lo mismo, y en
  cuál ninguna de las dos cambió el costo del calendario del que partieron. Solo se
  guardan con ``--empates``, para las recetas y en otro archivo. Se agregaron después de
  ver los demás resultados.

Cada hijo se mide en el calendario donde se eligió a sus padres (``padres``). La
mejor receta de una generación cambia el calendario del que parte la siguiente. Por
eso las hijas de ``recetas`` se miden también en ese (``siguiente``). En los demás
grupos, todas las generaciones parten del mismo calendario. Las recetas se miden
además en un calendario de inicio que la corrida nunca usa (``otro``): dice si lo que
se hereda sirve en general o solo donde se eligió.

    python -m experimentos.e12_herencia
    python -m experimentos.e12_herencia --empates

Falla si alguna corrida no termina en el mismo costo que en E3 o E7. Solo usa
Python. Con PyPy tarda menos.
"""

from __future__ import annotations

import argparse
import csv
import multiprocessing
import random
from pathlib import Path
from statistics import mean
from typing import Callable

from deap import gp

from experimentos import e7_programas
from experimentos.e3_recetas import MOVIMIENTOS, POBLACION, REPETICIONES, RESULTADOS, TORNEOS, calendario
from experimentos.rapido import leer_filas
from programa_genetico.motor_turnos_pg import Cal, aplicar_receta, arboles_de_la_receta, evolucionar

RECETAS, PROGRAMAS = ("recetas", "recetas_desde_el_inicio"), tuple(e7_programas.METODOS)
GENERACIONES = 12  # de los programas, como en e7_programas_12.csv
OTRO = 10_000  # la corrida de la semilla 1001 mide a las hijas en el calendario de inicio 11001
# (grupo, calendario en el que se miden los hijos)
DECIDEN = (*((g, "padres") for g in (*PROGRAMAS, RECETAS[1])), (RECETAS[0], "siguiente"))
CAMPOS = ("grupo", "torneo", "semilla", "generacion", "calendario", "hijos", "nuevos", "gana", "mejor",
          "movimientos_hijos", "movimientos_nuevos")


def con_el_mismo_gasto(hijos: list, nuevo: Callable[[], tuple], semilla: str) -> list:
    """Programas nuevos hasta gastar lo que gastaron los hijos. Todos son (costo, movimientos).

    Sus números al azar no cambian los de la corrida.
    """
    estado = random.getstate()
    random.seed(semilla)
    nuevos, falta = [nuevo()], sum(m for _, m in hijos)
    while sum(m for _, m in nuevos) < falta:
        nuevos.append(nuevo())
    random.setstate(estado)
    return nuevos


def comparar(hijos: list, nuevos: list, antes: float | None = None) -> dict:
    """Las dos listas son de (costo, movimientos). ``antes`` es el costo del calendario del que parten."""
    def puntos(a, b):
        return (a < b) + (a == b) / 2

    de_hijos, de_nuevos = [c for c, _ in hijos], [c for c, _ in nuevos]
    return dict(hijos=len(hijos), nuevos=len(nuevos),
                gana=round(mean(puntos(h, n) for h in de_hijos for n in de_nuevos), 5),
                empatan=round(mean(h == n for h in de_hijos for n in de_nuevos), 5),
                sin_cambio=round(mean(h == n == antes for h in de_hijos for n in de_nuevos), 5),
                mejor=puntos(min(de_hijos), min(de_nuevos)),
                movimientos_hijos=round(mean(m for _, m in hijos), 1),
                movimientos_nuevos=round(mean(m for _, m in nuevos), 1))


def con_recetas(grupo: str, torneo: str, semilla: int, presupuesto: int) -> tuple:
    """(filas, km del final) de una corrida de la PG de recetas."""
    inicio, acumular = calendario(torneo, semilla), grupo == "recetas"
    psets = arboles_de_la_receta("compartida", inicio.T, len(inicio.equipos))
    filas, conocidas, anterior, otro = [], set(), None, Cal(calendario(torneo, semilla + OTRO))

    def medir(receta, desde):
        cal = aplicar_receta(receta, psets, desde)
        return round(cal.total, 3), cal.movimientos

    def anotar(gen, recetas, punto):
        nonlocal conocidas, anterior
        textos = [tuple(map(str, r)) for r in recetas]
        hijas = [r for r, texto in zip(recetas, textos) if texto not in conocidas]
        if gen and hijas:
            for donde, desde in (("padres", anterior), ("otro", otro), ("siguiente", punto))[:2 + acumular]:
                medidas = [medir(h, desde) for h in hijas]
                nuevas = con_el_mismo_gasto(medidas, lambda: medir(
                    [gp.PrimitiveTree(gp.genHalfAndHalf(ps, 1, 3)) for ps in psets], desde), f"{semilla} {gen}")
                filas.append(dict(generacion=gen, calendario=donde, **comparar(medidas, nuevas, round(desde.total, 3))))
        conocidas, anterior = set(textos), punto

    r = evolucionar(inicio, generaciones=10 ** 9, tam_poblacion=POBLACION, repeticiones=REPETICIONES, semilla=semilla,
                    max_movimientos=presupuesto, acumular=acumular, al_evaluar=anotar)
    return filas, r.fitness[1]


def con_programas(variante: str, semilla: int, generaciones: int, **opciones) -> tuple:
    """(filas, km del final) de una corrida de la PG de programas."""
    p, filas, medidos, antes = e7_programas.Problema(variante, semilla), [], [], 0
    calificar = p.instancia.evaluar

    with e7_programas.contar_movimientos(p.modulo, p.nombre) as cuenta:
        psets = p.psets()

        def anotar(cal):
            """Mide como el motor y guarda (costo, movimientos)."""
            nonlocal antes
            calificacion = calificar(cal)
            reglas, km = e7_programas.costo(calificacion)
            medidos.append(((reglas, round(km, 3)), cuenta[0] - antes))
            antes = cuenta[0]
            return calificacion

        def nuevo():
            anotar(p.ejecutar(e7_programas.programa_al_azar(psets, p.altura_max), psets))
            return medidos.pop()

        def al_terminar(gen, *_):
            if gen and medidos:
                nuevos = con_el_mismo_gasto(medidos, nuevo, f"{semilla} {gen}")
                filas.append(dict(generacion=gen, calendario="padres", **comparar(medidos, nuevos)))
            medidos.clear()

        p.instancia.evaluar = anotar
        r = p.evolucionar(semilla, generaciones=generaciones, on_generation=al_terminar, **opciones)
    return filas, r.fitness[1]


def una_corrida(trabajo: tuple) -> list:
    grupo, torneo, semilla, gasto, km = trabajo
    filas, final = (con_recetas(grupo, torneo, semilla, gasto) if grupo in RECETAS
                    else con_programas(grupo, semilla, gasto))
    if km is not None and abs(final - km) > 0.1:
        raise RuntimeError(f"{grupo}, {torneo}, {semilla}: aquí {final} km y antes {km} km.")
    return [dict(grupo=grupo, torneo=torneo, semilla=semilla, **f) for f in filas]


def como_antes() -> dict:
    """{(grupo, torneo, semilla): km de esa corrida en E3 o E7}."""
    km = {}
    for grupo, archivo, metodo in ((RECETAS[0], "e3_recetas.csv", "pg"),
                                   (RECETAS[1], "e7_recetas.csv", "pg_desde_el_inicio")):
        km |= {(grupo, f["torneo"], f["semilla"]): float(f["km"])
               for f in leer_filas(RESULTADOS / archivo) if f["metodo"] == metodo}
    return km | {(f["variante"], "MLB2023", f["semilla"]): float(f["km"])
                 for f in leer_filas(RESULTADOS / f"e7_programas_{GENERACIONES}.csv") if f["metodo"] == "pg"}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--semillas", type=int, nargs=2, default=(1001, 1010), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--grupos", nargs="+", default=(*PROGRAMAS, *RECETAS), choices=(*PROGRAMAS, *RECETAS))
    p.add_argument("--torneos", nargs="+", default=TORNEOS, choices=TORNEOS, help="de las recetas")
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--empates", action="store_true", help="solo las recetas: guarda también cuántas parejas empatan")
    p.add_argument("--salida", type=Path, help="e12_herencia.csv, o e12_empates.csv con --empates")
    a = p.parse_args()
    a.salida = a.salida or RESULTADOS / ("e12_empates.csv" if a.empates else "e12_herencia.csv")
    a.grupos = RECETAS[:1] if a.empates else a.grupos
    previas = leer_filas(a.salida)
    hechas, km = {(f["grupo"], f["torneo"], f["semilla"]) for f in previas}, como_antes()
    casos = [(g, t, s) for g in a.grupos for s in range(a.semillas[0], a.semillas[1] + 1)
             for t in (a.torneos if g in RECETAS else ("MLB2023",))]
    trabajos = [(g, t, s, MOVIMIENTOS if g in RECETAS else GENERACIONES, km.get((g, t, str(s))))
                for g, t, s in casos if (g, t, str(s)) not in hechas]
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    with open(a.salida, "a", newline="", encoding="utf-8") as f, \
            multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        campos = CAMPOS + ("empatan", "sin_cambio") * a.empates
        w = csv.DictWriter(f, campos, lineterminator="\n", extrasaction="ignore")
        if not previas:
            w.writeheader()
        for filas in grupo.imap_unordered(una_corrida, trabajos):
            w.writerows(filas)
            f.flush()


if __name__ == "__main__":
    main()
