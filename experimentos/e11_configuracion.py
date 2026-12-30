"""E11. ¿La PG de recetas pierde porque sus números no son los mejores?

En E3, la PG usa los valores del repositorio: 16 recetas por generación, cruce de
0.8, mutación de 0.3 y torneos de 3. Aquí un barrido elige esos números. Las
recetas al azar reciben el mismo trato con los dos números que usan, así que los
dos métodos gastan lo mismo.

1. ``barrer``: 36 configuraciones por método, la del repositorio y 35 al azar. Se
   prueban en un calendario de DIV4 y uno de MLB2016. Las 9 mejores siguen con
   tres calendarios más de cada torneo, y las 3 mejores con otros seis.
2. ``probar``: la mejor configuración de cada método, con los calendarios de E3 en
   los tres torneos de 30 equipos. Nadie practicó en ellos.

    python -m experimentos.e11_configuracion barrer
    python -m experimentos.e11_configuracion probar

Solo usa Python. Con PyPy tarda entre 3 y 7 veces menos que con CPython.
"""

from __future__ import annotations

import argparse
import csv
import math
import multiprocessing
import random
import time
from pathlib import Path
from statistics import mean

from experimentos.e3_recetas import MOVIMIENTOS, RESULTADOS, TORNEOS, calendario, medir_aparte
from experimentos.rapido import CASTIGO, leer_filas
from experimentos.torneos import KM_POR_MILLA
from programa_genetico.motor_turnos_pg import evolucionar

METODOS = ("pg_ajustada", "recetas_al_azar_ajustadas")
PRACTICA = ("DIV4", "MLB2016")
DECIDEN = ("MODELO2023", "DIV5", "MLB2023")
CALENDARIO = 9101  # el primero del barrido
ETAPAS = ((36, 1), (9, 3), (3, 6))  # (cuántas configuraciones siguen, calendarios nuevos de cada torneo)
# Las recetas al azar solo usan los dos primeros números.
REPOSITORIO = dict(tam_poblacion=16, repeticiones=16, prob_cruce=0.8, prob_mutacion=0.3, tam_torneo=3, elite=2,
                   altura_max=6)
NUMEROS = tuple(REPOSITORIO)
CAMPOS = ("metodo", "configuracion", "torneo", "semilla", *NUMEROS, "movimientos", "reglas", "km", "generaciones",
          "segundos")
TOPE = 20_000  # generaciones: si todas las recetas dejan de hacer movimientos, la corrida termina


def al_azar(rng: random.Random) -> dict:
    return dict(tam_poblacion=round(2 ** rng.uniform(2, 7)), repeticiones=round(2 ** rng.uniform(0, 6)),
                prob_cruce=round(rng.random(), 2), prob_mutacion=round(rng.random(), 2), tam_torneo=rng.randint(1, 8),
                elite=rng.randint(0, 3), altura_max=rng.randint(3, 8))


def configuraciones(metodo: str) -> list:
    """La del repositorio y otras al azar. Los dos métodos prueban los mismos dos primeros números."""
    rng = random.Random(11)
    usa = NUMEROS if metodo == "pg_ajustada" else NUMEROS[:2]
    return [{n: c[n] for n in usa} for c in (REPOSITORIO, *(al_azar(rng) for _ in range(ETAPAS[0][0] - 1)))]


def una_corrida(trabajo: tuple) -> dict:
    fila, numeros, presupuesto = trabajo
    evoluciona, semilla = fila["metodo"] == "pg_ajustada", fila["semilla"]
    inicio = time.process_time()
    r = evolucionar(calendario(fila["torneo"], semilla), generaciones=TOPE, max_movimientos=presupuesto,
                    semilla=semilla + (0 if evoluciona else 50_000), heredar=evoluciona, **numeros)
    reglas, km = r.fitness
    medir_aparte(fila["torneo"], r.mejor_calendario, reglas, km)
    return {**fila, **numeros, "movimientos": r.movimientos, "reglas": reglas, "km": round(km, 1),
            "generaciones": len(r.historial), "segundos": round(time.process_time() - inicio, 1)}


def correr_lo_que_falta(ruta: Path, trabajos: list, grupo) -> dict:
    """Agrega cada corrida al CSV. Devuelve ``{(método, configuración, torneo, semilla): ln(costo)}`` de todas."""
    def clave(f):
        return f["metodo"], int(f["configuracion"]), f["torneo"], int(f["semilla"])

    filas = leer_filas(ruta)
    hechas = {clave(f) for f in filas}
    with open(ruta, "a", newline="", encoding="utf-8") as archivo:
        w = csv.DictWriter(archivo, CAMPOS, lineterminator="\n")
        if not filas:
            w.writeheader()
        for fila in grupo.imap_unordered(una_corrida, [t for t in trabajos if clave(t[0]) not in hechas]):
            filas.append(fila)
            w.writerow(fila)
            archivo.flush()
    return {clave(f): math.log(float(f["km"]) + CASTIGO * KM_POR_MILLA * int(f["reglas"])) for f in filas}


def barrer(metodo: str, ruta: Path, presupuesto: int, grupo) -> int:
    """El número de la mejor configuración del método."""
    todas = configuraciones(metodo)
    siguen, calendarios, costos = range(len(todas)), [], {}

    def promedio(c):
        return mean(costos[metodo, c, t, s] for t, s in calendarios)

    for cuantas, nuevos in ETAPAS:
        if costos:
            siguen = sorted(siguen, key=promedio)[:cuantas]
        primero = CALENDARIO + len(calendarios) // len(PRACTICA)
        calendarios += [(t, s) for s in range(primero, primero + nuevos) for t in PRACTICA]
        costos = correr_lo_que_falta(ruta, [
            (dict(metodo=metodo, configuracion=c, torneo=t, semilla=s), todas[c], presupuesto)
            for t, s in calendarios for c in siguen], grupo)
    return min(siguen, key=promedio)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etapa", choices=("barrer", "probar"))
    p.add_argument("--semillas", type=int, nargs=2, default=(1001, 1030), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--torneos", nargs="+", default=DECIDEN, choices=TORNEOS)
    p.add_argument("--movimientos", type=int, default=MOVIMIENTOS)
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--carpeta", type=Path, default=RESULTADOS)
    a = p.parse_args()
    with multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        mejores = {m: barrer(m, a.carpeta / "e11_barrido.csv", a.movimientos, grupo) for m in METODOS}
        for metodo, c in mejores.items():
            print(metodo, c, configuraciones(metodo)[c], flush=True)
        if a.etapa == "probar":
            correr_lo_que_falta(a.carpeta / "e11_configuracion.csv", [
                (dict(metodo=m, configuracion=c, torneo=t, semilla=s), configuraciones(m)[c], a.movimientos)
                for s in range(a.semillas[0], a.semillas[1] + 1) for t in a.torneos for m, c in mejores.items()], grupo)


if __name__ == "__main__":
    main()
