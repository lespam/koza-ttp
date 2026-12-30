"""E3, recetas de movimientos. ¿Evolucionar recetas ayuda más que probarlas al azar?

Cuatro métodos parten del mismo calendario y evalúan el mismo número de
movimientos. Los cuatro son los del repositorio, sin cambios:

- ``pg``: recetas evolucionadas, con ``ADF_turno`` en cada turno y ``AJUSTE`` al final;
- ``recetas_al_azar``: el mismo ciclo, con recetas nuevas en cada generación;
- ``movimientos_al_azar``: movimientos sueltos que se aceptan solo si mejoran;
- ``recocido``: movimientos sueltos con recocido simulado.

Los torneos son el modelo de MLB 2023 del sitio (series de 2, 3 y 4 juegos, con
descansos) y torneos compactos de 10, 20 y 30 equipos, con distancias en km.

    python -m experimentos.e3_recetas --semillas 1001 1030

Solo usa Python. Con PyPy tarda entre 3 y 7 veces menos que con CPython.
"""

from __future__ import annotations

import argparse
import csv
import multiprocessing
import random
import time
from pathlib import Path

from experimentos.torneos import KM_POR_MILLA, MAXIMO_SEGUIDAS, calendario_inicial, leer_torneo
from programa_genetico.motor_turnos import CalendarioTurnos, recocido
from programa_genetico.motor_turnos_pg import busqueda_aleatoria, evolucionar

RESULTADOS = Path(__file__).resolve().parent / "resultados"
MODELO_SITIO = "MODELO2023"
TORNEOS = (MODELO_SITIO, "DIV2", "DIV4", "DIV5", "MLB2023")
METODOS = ("pg", "recetas_al_azar", "movimientos_al_azar", "recocido")
MOVIMIENTOS = 1_000_000  # lo que gasta comparar_turnos_pg.py con sus valores por defecto
POBLACION = REPETICIONES = 16  # los valores de comparar_turnos_pg.py
CAMPOS = ("torneo", "metodo", "semilla", "movimientos", "reglas", "km", "generaciones", "segundos")


def calendario(torneo: str, semilla: int) -> CalendarioTurnos:
    if torneo == MODELO_SITIO:
        from programa_genetico.comparar_series import cargar_equipos
        from programa_genetico.motor_turnos_temperatura import nuevo_calendario

        return nuevo_calendario(cargar_equipos(30), semilla)[0]
    datos = leer_torneo(torneo)
    inicio = calendario_inicial(datos, semilla)
    cal = CalendarioTurnos(
        [(local, visita, 1) for local, visita, _ in inicio], range(datos.equipos),
        lambda a, b: datos.distancia[a][b] * KM_POR_MILLA, turnos=datos.turnos, dias=datos.turnos,
        max_seguidos=MAXIMO_SEGUIDAS, max_dias_seguidos=datos.turnos, casa=sum(datos.en_casa[0]), tolerancia_casa=0,
        semana=False)
    for k, (_, _, turno) in enumerate(inicio):
        cal._poner(k, turno)
    return cal


def una_corrida(trabajo: tuple) -> dict:
    torneo, metodo, semilla, presupuesto = trabajo
    cal = calendario(torneo, semilla)
    inicio, usados, generaciones = time.process_time(), presupuesto, ""
    if metodo in ("pg", "recetas_al_azar"):
        r = evolucionar(cal, generaciones=10 ** 9, tam_poblacion=POBLACION, repeticiones=REPETICIONES,
                        semilla=semilla + (50_000 if metodo == "recetas_al_azar" else 0),
                        max_movimientos=presupuesto, heredar=metodo == "pg")
        (reglas, km), usados, generaciones = r.fitness, r.movimientos, len(r.historial)
    elif metodo == "movimientos_al_azar":
        _, (reglas, km) = busqueda_aleatoria(cal, presupuesto, random.Random(10_000 + semilla))
    else:
        reglas, km = recocido(cal, random.Random(20_000 + semilla), pasos=presupuesto)
    return dict(torneo=torneo, metodo=metodo, semilla=semilla, movimientos=usados, reglas=reglas, km=round(km, 1),
                generaciones=generaciones, segundos=round(time.process_time() - inicio, 1))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--semillas", type=int, nargs=2, default=(1001, 1030), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--torneos", nargs="+", default=TORNEOS, choices=TORNEOS)
    p.add_argument("--metodos", nargs="+", default=METODOS, choices=METODOS)
    p.add_argument("--movimientos", type=int, default=MOVIMIENTOS)
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--salida", type=Path, default=RESULTADOS / "e3_recetas.csv")
    a = p.parse_args()
    hechas = set()
    if a.salida.exists():
        with open(a.salida, newline="", encoding="utf-8") as f:
            hechas = {(x["torneo"], x["metodo"], int(x["semilla"])) for x in csv.DictReader(f)}
    trabajos = [(t, m, s, a.movimientos) for s in range(a.semillas[0], a.semillas[1] + 1) for t in a.torneos
                for m in a.metodos if (t, m, s) not in hechas]
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not a.salida.exists()
    with open(a.salida, "a", newline="", encoding="utf-8") as f, \
            multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        if nuevo:
            w.writeheader()
        for fila in grupo.imap_unordered(una_corrida, trabajos):
            w.writerow(fila)
            f.flush()


if __name__ == "__main__":
    main()
