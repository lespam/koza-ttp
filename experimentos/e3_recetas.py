"""E3, recetas de movimientos. ¿Evolucionar recetas ayuda más que probarlas al azar?

Cuatro métodos parten del mismo calendario y evalúan el mismo número de
movimientos. Los cuatro son los del repositorio:

- ``pg``: recetas evolucionadas, con ``ADF_turno`` en cada turno y ``AJUSTE`` al final;
- ``recetas_al_azar``: el mismo ciclo, con recetas nuevas en cada generación;
- ``movimientos_al_azar``: movimientos sueltos que se aceptan solo si mejoran;
- ``recocido``: movimientos sueltos con recocido simulado.

Variantes para E7. ``pg`` y ``recetas_al_azar`` usan la misma ADF en todos los
turnos y cada generación empieza del calendario de la anterior:

- ``_por_turno``: una ADF distinta para cada turno;
- ``_sin_adf``: solo ``AJUSTE``;
- ``_desde_el_inicio``: cada generación empieza otra vez del calendario de inicio;
- ``_mismo_gasto`` (E15): además, cada receta se repite hasta hacer 5 movimientos por
  serie del torneo, y queda la mejor. Ninguna le gana a otra por hacer más.

Los torneos son el modelo de MLB 2023 del sitio (series de 2, 3 y 4 juegos, con
descansos) y torneos compactos de 10, 20 y 30 equipos, con distancias en km. En
los compactos, cada pareja conserva cuántas series juega en cada sede.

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

from experimentos.torneos import (KM_POR_MILLA, MAXIMO_SEGUIDAS, calendario_inicial, como_solucion, comprobar,
                                  leer_torneo)
from programa_genetico.motor_turnos import CalendarioTurnos, medir_juegos, recocido
from programa_genetico.motor_turnos_pg import busqueda_aleatoria, evolucionar

RESULTADOS = Path(__file__).resolve().parent / "resultados"
MODELO_SITIO = "MODELO2023"
TORNEOS = (MODELO_SITIO, "DIV2", "DIV4", "DIV5", "MLB2023")
METODOS = ("pg", "recetas_al_azar", "movimientos_al_azar", "recocido")
VARIANTES = tuple(m + v for v in ("_sin_adf", "_por_turno", "_desde_el_inicio", "_mismo_gasto") for m in METODOS[:2])
MOVIMIENTOS = 1_000_000  # lo que gasta comparar_turnos_pg.py con sus valores por defecto
POBLACION = REPETICIONES = 16  # los valores de comparar_turnos_pg.py
MOVIMIENTOS_POR_SERIE = 5  # lo que hace cada receta en _mismo_gasto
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
        semana=False, casa_por_pareja=True)
    for k, (_, _, turno) in enumerate(inicio):
        cal._poner(k, turno)
    return cal


def medir_aparte(torneo: str, final: CalendarioTurnos, reglas: int, km: float) -> None:
    """Falla si un revisor que no usa los algoritmos no obtiene lo mismo."""
    if torneo != MODELO_SITIO:
        datos = leer_torneo(torneo)
        solucion = como_solucion(datos, zip(final.local, final.visita, final.turno))
        comprobar(datos, solucion, reglas, km / KM_POR_MILLA)
        return
    from programa_genetico.comparar_series import cargar_equipos

    m = medir_juegos(final.juegos_por_fecha(), cargar_equipos(30))
    cumple = (m["temporada_dias"] <= final.dias and max(m["max_visita"], m["max_casa"]) <= final.max_seguidos
              and m["max_series_seguidas_mismo_rival"] == 1 and m["max_dias_seguidos"] <= final.max_dias_seguidos
              and all(abs(x - final.casa) <= final.tolerancia_casa for x in m["en_casa"]))
    if abs(m["km"] - km) > 1 or m["juegos"] != (162, 162) or cumple != (reglas == 0):
        raise RuntimeError(f"{torneo}: el algoritmo midió {km} km y {reglas} reglas rotas, y el revisor {m}.")


def una_corrida(trabajo: tuple) -> dict:
    torneo, metodo, semilla, presupuesto = trabajo
    cal = calendario(torneo, semilla)
    inicio, usados, generaciones = time.process_time(), presupuesto, ""
    if metodo.startswith(("pg", "recetas_al_azar")):
        evoluciona, mismo_gasto = metodo.startswith("pg"), metodo.endswith("_mismo_gasto")
        r = evolucionar(cal, generaciones=10 ** 9, tam_poblacion=POBLACION,
                        repeticiones=0 if mismo_gasto else REPETICIONES,
                        semilla=semilla + (0 if evoluciona else 50_000), max_movimientos=presupuesto,
                        heredar=evoluciona, acumular=not metodo.endswith(("_desde_el_inicio", "_mismo_gasto")),
                        gasto_fijo=MOVIMIENTOS_POR_SERIE * len(cal.turno) if mismo_gasto else None,
                        adf=next((a for a in ("sin_adf", "por_turno") if metodo.endswith(a)), "compartida"))
        final, (reglas, km), usados, generaciones = r.mejor_calendario, r.fitness, r.movimientos, len(r.historial)
    elif metodo == "movimientos_al_azar":
        final, (reglas, km) = busqueda_aleatoria(cal, presupuesto, random.Random(10_000 + semilla))
    else:
        final, (reglas, km) = cal, recocido(cal, random.Random(20_000 + semilla), pasos=presupuesto)
    segundos = round(time.process_time() - inicio, 1)
    medir_aparte(torneo, final, reglas, km)
    return dict(torneo=torneo, metodo=metodo, semilla=semilla, movimientos=usados, reglas=reglas, km=round(km, 1),
                generaciones=generaciones, segundos=segundos)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--semillas", type=int, nargs=2, default=(1001, 1030), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--torneos", nargs="+", default=TORNEOS, choices=TORNEOS)
    p.add_argument("--metodos", nargs="+", default=METODOS, choices=(*METODOS, *VARIANTES))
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
