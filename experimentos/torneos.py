"""Torneos de los experimentos: leerlos, crear calendarios iniciales y revisar soluciones.

Todos son torneos compactos: cada equipo juega en todos los turnos y cada serie
ocupa un turno. El torneo fija cuántas series recibe cada equipo a cada rival.

Reglas (las mismas de Moody, 2010):
- máximo 3 series seguidas en casa y 3 seguidas fuera;
- no jugar dos series seguidas contra el mismo rival.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from pathlib import Path

DATOS = Path(__file__).resolve().parent / "datos"
MAXIMO_SEGUIDAS = 3
KM_POR_MILLA = 1.609344

# Mejor valor publicado por Moody (2010), en millas.
PUBLICADO = {"DIV1": 54_801, "DIV2": 168_429, "DIV4": 381_066, "DIV5": 959_944}
# Viaje del calendario oficial con las mismas distancias (Retrosheet), en millas.
OFICIAL = {"MLB2016": 1_004_277, "MLB2019": 1_037_831, "MLB2023": 1_080_107}
TORNEOS = (*PUBLICADO, *OFICIAL)


@dataclass(frozen=True)
class Torneo:
    nombre: str
    distancia: list  # distancia[i][j], en millas
    en_casa: list    # en_casa[i][j]: series que el equipo i recibe al equipo j

    @property
    def equipos(self) -> int:
        return len(self.distancia)

    @property
    def turnos(self) -> int:
        return sum(self.en_casa[0]) + sum(fila[0] for fila in self.en_casa)


def leer_torneo(nombre: str) -> Torneo:
    if nombre in PUBLICADO:
        def leer(parte):
            texto = (DATOS / "moody" / f"{nombre}-{parte}.txt").read_text(encoding="utf-8")
            return [renglon.split() for renglon in texto.splitlines() if renglon.strip()]
        distancia = [[float(x) for x in fila] for fila in leer("Distance")]
        n = len(distancia)
        return Torneo(nombre, distancia, [[int(x) for x in fila[-n:]] for fila in leer("Matchups")])
    if nombre in OFICIAL:
        def leer(archivo):  # quita el encabezado y la columna de nombres
            with open(DATOS / "mlb" / archivo, newline="", encoding="utf-8") as f:
                return [fila[1:] for fila in list(csv.reader(f))[1:]]
        return Torneo(nombre, [[float(x) for x in fila] for fila in leer("distancias_millas.csv")],
                      [[int(x) for x in fila] for fila in leer(f"series_{nombre[3:]}.csv")])
    raise ValueError(f"No existe el torneo {nombre!r}. Opciones: {', '.join(TORNEOS)}")


def calendario_inicial(torneo: Torneo, semilla: int, intentos: int = 200) -> list:
    """Calendario al azar sin choques: ``[(local, visita, turno)]``.

    Llena un turno a la vez con un emparejamiento perfecto. Las parejas con más
    series pendientes pesan más, para no quedarse sin salida al final.
    """
    import networkx as nx

    rng = random.Random(semilla)
    n = torneo.equipos
    for _ in range(intentos):
        faltan = {(i, j): [(i, j)] * torneo.en_casa[i][j] + [(j, i)] * torneo.en_casa[j][i]
                  for i in range(n) for j in range(i + 1, n)}
        calendario = []
        for turno in range(torneo.turnos):
            grafo = nx.Graph()
            for (i, j), series in faltan.items():
                if series:
                    grafo.add_edge(i, j, weight=1000 * len(series) + rng.random() * 1500)
            parejas = nx.max_weight_matching(grafo, maxcardinality=True)
            if 2 * len(parejas) < n:
                break
            for i, j in sorted((min(p), max(p)) for p in parejas):
                series = faltan[i, j]
                calendario.append((*series.pop(rng.randrange(len(series))), turno))
        else:
            orden = list(range(torneo.turnos))
            rng.shuffle(orden)
            return [(local, visita, orden[turno]) for local, visita, turno in calendario]
    raise RuntimeError(f"No se pudo crear un calendario inicial para {torneo.nombre}.")


def escribir_entrada(torneo: Torneo, calendario: list, ruta) -> None:
    """Archivo de entrada del programa en C++."""
    renglones = [f"{torneo.equipos} {torneo.turnos} {MAXIMO_SEGUIDAS}"]
    renglones += [" ".join(repr(float(x)) for x in fila) for fila in torneo.distancia]
    renglones += [f"{local} {visita} {turno}" for local, visita, turno in calendario]
    Path(ruta).write_text("\n".join(renglones) + "\n", encoding="utf-8")


def leer_solucion(ruta) -> list:
    """Un renglón por equipo y una columna por turno.

    El número es el rival (1 es el primer equipo). Positivo: viaja a la casa del
    rival. Negativo: juega en casa. Se salta el renglón «Distance is» de Moody.
    """
    with open(ruta, newline="", encoding="utf-8") as f:
        return [[int(x) for x in fila if x.strip()] for fila in csv.reader(f) if fila and "Distance" not in fila[0]]


def como_solucion(torneo: Torneo, calendario) -> list:
    """Pasa ``[(local, visita, turno)]`` al formato de ``leer_solucion``."""
    solucion = [[0] * torneo.turnos for _ in range(torneo.equipos)]
    for local, visita, turno in calendario:
        solucion[visita][turno] = local + 1
        solucion[local][turno] = -(visita + 1)
    return solucion


def comprobar(torneo: Torneo, solucion: list, reglas: int, distancia: float, tolerancia: float = 0.01) -> None:
    """Falla si ``revisar`` no obtiene la distancia y las reglas rotas que midió el algoritmo."""
    total, problemas = revisar(torneo, solucion)
    if abs(total - distancia) > tolerancia or len(problemas) != reglas:
        raise RuntimeError(f"{torneo.nombre}: el algoritmo midió {distancia} millas y {reglas} reglas rotas, "
                           f"y el revisor {total} y {len(problemas)}.")


def revisar(torneo: Torneo, solucion: list) -> tuple:
    """(viaje total, lista de reglas rotas). No usa nada de los algoritmos."""
    n = torneo.equipos
    problemas, total = [], 0.0
    if len(solucion) != n or any(len(fila) != torneo.turnos for fila in solucion):
        return total, ["el número de equipos o de turnos no es el del torneo"]
    recibe = [[0] * n for _ in range(n)]
    for equipo, fila in enumerate(solucion):
        lugar, seguidas, antes_viaja, antes_rival = equipo, 0, None, None
        for t, valor in enumerate(fila, 1):
            rival, viaja = abs(valor) - 1, valor > 0
            if solucion[rival][t - 1] != (-(equipo + 1) if viaja else equipo + 1):
                problemas.append(f"turno {t}: el equipo {equipo + 1} y su rival no coinciden")
            if not viaja:
                recibe[equipo][rival] += 1
            sede = rival if viaja else equipo
            total += torneo.distancia[lugar][sede]
            lugar = sede
            seguidas = seguidas + 1 if viaja == antes_viaja else 1
            if seguidas > MAXIMO_SEGUIDAS:
                problemas.append(f"turno {t}: el equipo {equipo + 1} pasa de {MAXIMO_SEGUIDAS} seguidas")
            if rival == antes_rival:
                problemas.append(f"turno {t}: el equipo {equipo + 1} repite rival")
            antes_viaja, antes_rival = viaja, rival
        total += torneo.distancia[lugar][equipo]
    if recibe != torneo.en_casa:
        problemas.append("las series por pareja no son las del torneo")
    return total, problemas
