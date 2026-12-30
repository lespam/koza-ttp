"""E1. ¿Cuánta validez pierden el cruce y la mutación cuando el árbol es el calendario?

Usa el algoritmo de la tesis (``ProgramaGenetico``) sin cambiar su código. Solo
observa lo que hacen sus operadores y evita que dibuje y guarde archivos.

    python -m experimentos.e1_operadores corridas   (el algoritmo completo)
    python -m experimentos.e1_operadores formula    (padres independientes)

Un calendario es válido si cada equipo juega el número de juegos pedido: es la
regla que revisa la tesis.

Fórmulas (n equipos, D días, m = n·D/2 juegos). El árbol tiene 2m nodos internos
y el cruce corta en cualquiera de los 2m - 1 que no son la raíz. Los nodos del
juego k abarcan los juegos k a m, así que un hijo solo conserva el número de
juegos si los dos cortes caen en el mismo juego. Con padres independientes, los
primeros j juegos de ese día deben tener además a los mismos 2j equipos.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import datetime
import io
import math
import multiprocessing
import random
import re
import statistics
import sys
import time
from pathlib import Path
from unittest import mock

RESULTADOS = Path(__file__).resolve().parent / "resultados"
TAMANOS = ((4, 6), (6, 10), (10, 20), (20, 20), (30, 30), (30, 163))  # equipos, días
_JUEGO = re.compile(r"'(\d{4}-\d{2}-\d{2})', '(\w+)', '(\w+)'")
CAMPOS = ("equipos", "dias", "semilla", "evaluaciones", "km_generacion_0", "km_final", "generacion_del_mejor",
          "km_azar", "iguales_hijos", "iguales_validos", "distintos_hijos", "distintos_validos", "hijos_que_mejoran",
          "mutaciones", "mutaciones_validas", "mutaciones_validas_con_otra_distancia", "segundos")


# ----------------------------------------------------------------------
# Fórmulas
# ----------------------------------------------------------------------
def prob_padres_iguales(n: int, dias: int) -> float:
    """Un hijo es válido solo si los dos cortes caen en el mismo juego."""
    m = n * dias // 2
    return (4 * m - 3) / (2 * m - 1) ** 2


def prob_padres_independientes(n: int, dias: int) -> float:
    m = n * dias // 2
    mismo_grupo = sum(1 / math.comb(n, 2 * j) for j in range(n // 2))
    return (4 * dias * mismo_grupo - 3) / (2 * m - 1) ** 2


def proporcion_exacta(padre1: list, padre2: list, juegos_por_equipo: int) -> float:
    """Proporción de hijos válidos entre todos los pares de cortes de dos calendarios.

    Cada padre es una lista de parejas de equipos. El hijo toma los juegos antes
    del corte del primer padre y los demás del segundo.
    """
    m = len(padre1)
    cuenta: dict = {}
    for a, b in padre2:
        cuenta[a] = cuenta.get(a, 0) + 1
        cuenta[b] = cuenta.get(b, 0) + 1
    faltas = {e for e, c in cuenta.items() if c != juegos_por_equipo}
    validos = 0
    for k in range(m):
        if not faltas:
            validos += 1 if k == 0 else 4  # el juego 1 aporta un nodo de corte; los demás, dos
        for (a, b), d in ((padre1[k], 1), (padre2[k], -1)):
            for e in (a, b):
                cuenta[e] = cuenta.get(e, 0) + d
                (faltas.discard if cuenta[e] == juegos_por_equipo else faltas.add)(e)
    return validos / (2 * m - 1) ** 2


def calendario_independiente(n: int, dias: int, rng: random.Random) -> list:
    """Parejas de cada día, como ``crear_calendario_inicial``: cambian cada 5 días."""
    equipos, juegos = list(range(n)), []
    for dia in range(dias):
        if dia % 5 == 0:
            rng.shuffle(equipos)
            parejas = list(zip(equipos[::2], equipos[1::2]))
        juegos += parejas
    return juegos


# ----------------------------------------------------------------------
# El algoritmo de la tesis, observado
# ----------------------------------------------------------------------
def _preparar():
    """Configura Django (lo pide el planificador) y devuelve los módulos de la tesis."""
    from django.conf import settings

    if not settings.configured:
        settings.configure(TIME_ZONE="America/Mexico_City", USE_TZ=True, BASE_DIR="/nonexistent")
    import programa_genetico.planificador as planificador
    import programa_genetico.programagenetico as tesis

    return planificador, tesis


def crear_planificador(n: int, dias: int, semilla: int):
    import pandas as pd

    from programa_genetico.comparar_series import cargar_equipos

    planificador, _ = _preparar()
    coords = cargar_equipos(30)
    equipos = sorted(coords) if n == 30 else random.Random(1000 + semilla).sample(sorted(coords), n)
    p = planificador.ModuloPlanificador()
    p.establecer_equipos(equipos)
    # El planificador usa 5 días por semana; se le dan fechas de sobra.
    primera = datetime.date(2024, 3, 20)
    p.establecer_fechas([(primera + datetime.timedelta(d)).isoformat() for d in range(dias * 7 // 5 + 14)])
    p.establecer_numero_de_juegos_por_equipo(dias)
    p.setNumeroDeSeriesPorEquipo(1)
    p.establecer_coordenadas_equipos(pd.DataFrame([(e, *coords[e]) for e in equipos], columns=["equipo", "lat", "lon"]))
    return p


def juegos(arbol) -> list:
    """Juegos que la tesis lee del árbol, en orden: como ``parse_games``, sin imprimir el árbol.

    Dos árboles distintos pueden ser el mismo calendario.
    """
    textos = (", ".join(x.format() for x in arbol[i + 1:i + 4]) for i, x in enumerate(arbol) if x.name == "crear_juego")
    return [juego.groups() for juego in map(_JUEGO.fullmatch, textos) if juego]


@contextlib.contextmanager
def sin_efectos(tesis):
    """Sin dibujos, archivos ni mensajes. La distancia entre dos equipos se calcula una sola vez."""
    distancias, original = {}, tesis.Calculadora.calcula_distancia

    def distancia(self, a, b):
        clave = (str(a), str(b))
        if clave not in distancias:
            distancias[clave] = original(self, a, b)
        return distancias[clave]

    silencio = io.StringIO()
    with mock.patch.object(tesis.Calculadora, "calcula_distancia", distancia), \
            mock.patch.object(tesis.ProgramaGenetico, "genera_grafica"), \
            mock.patch.object(tesis.gp, "graph", return_value=([], [], {})), \
            mock.patch.object(tesis, "plt", **{"subplots.return_value": (mock.MagicMock(), mock.MagicMock())}), \
            mock.patch.object(tesis.os, "makedirs"), \
            mock.patch.object(tesis, "open", lambda *a, **k: io.StringIO(), create=True), \
            mock.patch.object(tesis.pd.DataFrame, "to_csv"), \
            mock.patch.object(sys, "stdout", silencio), mock.patch.object(sys, "__stdout__", silencio):
        yield


def observar(n: int, dias: int, semilla: int) -> dict:
    """Corre el algoritmo de la tesis una vez y cuenta qué producen sus operadores."""
    import numpy as np

    planificador, tesis = _preparar()
    p = crear_planificador(n, dias, semilla)
    pg = p.get_programa_genetico()
    fila = dict.fromkeys(CAMPOS, 0) | {"equipos": n, "dias": dias, "semilla": semilla}
    mejores, evaluaciones = [], [0]
    cruce, mutacion = tesis.cruce_un_punto_sesgado, tesis.gp.mutNodeReplacement
    evaluar, actualizar = tesis.ProgramaGenetico.eval_calendario, tesis.tools.HallOfFame.update

    def medir(arbol):
        """(0 si cada equipo juega lo pedido, distancia). No cuenta como evaluación de la PG."""
        return arbol.fitness.values if arbol.fitness.valid else evaluar(pg, arbol)

    def cruce_observado(a, b, termpb):
        padres, iguales = (medir(a), medir(b)), juegos(a) == juegos(b)
        a, b = cruce(a, b, termpb)
        del a.fitness.values, b.fitness.values  # la tesis también las borra, justo después
        if padres[0][0] == padres[1][0] == 0:  # los dos padres son válidos
            grupo = "iguales" if iguales else "distintos"
            for hijo in (medir(a), medir(b)):
                fila[f"{grupo}_hijos"] += 1
                fila[f"{grupo}_validos"] += hijo[0] == 0
                fila["hijos_que_mejoran"] += hijo[0] == 0 and hijo[1] < min(padres[0][1], padres[1][1]) - 1e-6
        return a, b

    def mutacion_observada(individual, pset):
        antes = medir(individual)
        resultado = mutacion(individual, pset)
        del individual.fitness.values
        if antes[0] == 0:
            despues = medir(resultado[0])
            fila["mutaciones"] += 1
            fila["mutaciones_validas"] += despues[0] == 0
            fila["mutaciones_validas_con_otra_distancia"] += despues[0] == 0 and abs(despues[1] - antes[1]) > 1e-6
        return resultado

    def evaluar_contando(self, arbol):
        evaluaciones[0] += 1
        return evaluar(self, arbol)

    def actualizar_observado(self, poblacion):
        actualizar(self, poblacion)
        mejores.append(self[0].fitness.values)

    random.seed(semilla)
    np.random.seed(semilla)
    inicio = time.process_time()
    with sin_efectos(tesis), mock.patch.object(tesis, "cruce_un_punto_sesgado", cruce_observado), \
            mock.patch.object(tesis.gp, "mutNodeReplacement", mutacion_observada), \
            mock.patch.object(tesis.ProgramaGenetico, "eval_calendario", evaluar_contando), \
            mock.patch.object(tesis.tools.HallOfFame, "update", actualizar_observado):
        try:
            p.ejecutar_programa_genetico()
        except TypeError:
            pass  # run() no devuelve nada y el planificador lee result[0]: defecto conocido, ya terminó la corrida
        # Control: el mejor de tantos calendarios al azar como evaluó la PG, con el mismo generador.
        distancias = [sum(pg.calculadora.calcula_distancia(juego["equipo1"], juego["equipo2"])
                          for juego in p.crear_calendario_inicial()) for _ in range(evaluaciones[0])]
    fila.update(evaluaciones=evaluaciones[0], km_generacion_0=round(mejores[0][1], 3),
                km_final=round(mejores[-1][1], 3),
                generacion_del_mejor=next(g for g, m in enumerate(mejores) if m[0] == mejores[-1][0]
                                          and abs(m[1] - mejores[-1][1]) < 1e-6), km_azar=round(min(distancias), 3),
                segundos=round(time.process_time() - inicio, 1))
    return fila


def _observar(trabajo):
    return observar(*trabajo)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etapa", choices=("corridas", "formula"))
    p.add_argument("--semillas", type=int, nargs=2, default=(1001, 1030), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--pares", type=int, default=2000, help="pares de calendarios independientes por tamaño")
    p.add_argument("--tamanos", type=int, default=len(TAMANOS), help="cuántos tamaños usar, desde el más chico")
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--carpeta", type=Path, default=RESULTADOS)
    a = p.parse_args()
    a.carpeta.mkdir(parents=True, exist_ok=True)
    if a.etapa == "formula":
        with open(a.carpeta / "e1_formula.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(("equipos", "dias", "pares", "proporcion", "error_estandar", "formula_independientes",
                        "formula_iguales"))
            for n, dias in TAMANOS[:a.tamanos]:
                rng = random.Random(n * 1000 + dias)
                x = [proporcion_exacta(*(calendario_independiente(n, dias, rng) for _ in range(2)), dias)
                     for _ in range(a.pares)]
                w.writerow((n, dias, a.pares, statistics.mean(x), statistics.stdev(x) / len(x) ** 0.5,
                            prob_padres_independientes(n, dias), prob_padres_iguales(n, dias)))
        return
    ruta = a.carpeta / "e1_corridas.csv"
    hechas = set()
    if ruta.exists():
        with open(ruta, newline="", encoding="utf-8") as f:
            hechas = {(int(x["equipos"]), int(x["dias"]), int(x["semilla"])) for x in csv.DictReader(f)}
    trabajos = [(n, dias, s) for n, dias in reversed(TAMANOS[:a.tamanos])
                for s in range(a.semillas[0], a.semillas[1] + 1) if (n, dias, s) not in hechas]
    nuevo = not ruta.exists()
    with open(ruta, "a", newline="", encoding="utf-8") as f, \
            multiprocessing.get_context("fork").Pool(a.procesos, maxtasksperchild=4) as grupo:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        if nuevo:
            w.writeheader()
        for fila in grupo.imap_unordered(_observar, trabajos):
            w.writerow(fila)
            f.flush()


if __name__ == "__main__":
    main()
