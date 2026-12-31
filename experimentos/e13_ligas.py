"""E13. ¿Evolucionar gana también en otras ligas?

E7 prueba las ADF por serie en una sola liga: los 30 equipos de MLB. Aquí se repite la
variante ``series``, con sus tres métodos, en las ligas de ``tesis/torneos.py`` que
tienen un número par de equipos:

- ``LMP`` (México, 10), ``LVBP`` (Venezuela, 8) y ``NPB_PACIFICO`` (Japón, 6), que
  analiza la tesis;
- ``KBO`` (Corea, 10);
- ``MLB_10``: 10 equipos de MLB, de costa a costa.

La temporada es la de E7: 54 series de 3 juegos, la mitad en casa. Con menos rivales,
cada pareja juega más series: el máximo son las que tocan si todas juegan lo mismo, y dos
más. ``multa`` son los km de cada juego que rompe una regla: los de E7, en proporción a la
distancia media entre los equipos de la liga.

    python -m experimentos.e13_ligas

Solo usa Python. Con PyPy tarda menos.
"""

from __future__ import annotations

import argparse
import ast
import csv
import itertools
import multiprocessing
from pathlib import Path
from statistics import mean

from haversine import haversine

from experimentos import e7_programas
from experimentos.rapido import CASTIGO, leer_filas
from experimentos.torneos import KM_POR_MILLA
from programa_genetico.comparar_series import RAIZ, cargar_equipos

LIGAS = {"MLB_10": "PRESELECCION_MLB", "LMP": "LMP", "KBO": "KBO", "LVBP": "LVBP", "NPB_PACIFICO": "NPB_PACIFICO"}
VARIANTE = "series"
CAMPOS = ("liga", "equipos", "multa", *e7_programas.CAMPOS[1:])


def cargar_liga(liga: str) -> dict:
    """{equipo: (latitud, longitud)}. Lee las tablas del sitio sin cargar Django."""
    codigo = ast.parse((RAIZ / "tesis" / "torneos.py").read_text(encoding="utf-8"))
    equipos = next(ast.literal_eval(x.value) for x in codigo.body
                   if isinstance(x, ast.Assign) and x.targets[0].id == LIGAS[liga])
    if liga == "MLB_10":
        return {e: lugar for e, lugar in cargar_equipos(30).items() if e in equipos}
    return {e: (lat, lon) for e, _, _, lat, lon in equipos}


def multa(coords: dict) -> float:
    """Km de cada juego que rompe una regla."""
    liga, mlb = (mean(itertools.starmap(haversine, itertools.combinations(c.values(), 2)))
                 for c in (coords, cargar_equipos(30)))
    return round(CASTIGO * KM_POR_MILLA * liga / mlb, 1)


def una_corrida(trabajo: tuple) -> list:
    """Los tres métodos, desde el mismo inicio y con los mismos movimientos."""
    liga, semilla, opciones = trabajo
    coords = cargar_liga(liga)
    filas = e7_programas.una_corrida((VARIANTE, semilla, {}, e7_programas.METODOS[VARIANTE], opciones, coords))
    return [dict(liga=liga, equipos=len(coords), multa=multa(coords), **f) for f in filas]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--semillas", type=int, nargs=2, default=(1001, 1010), metavar=("PRIMERA", "ÚLTIMA"))
    p.add_argument("--ligas", nargs="+", default=tuple(LIGAS), choices=LIGAS)
    p.add_argument("--generaciones", type=int, default=50, help="como en E7, con 100 programas cada una")
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--salida", type=Path, default=e7_programas.RESULTADOS / "e13_ligas.csv")
    a = p.parse_args()
    previas = leer_filas(a.salida)
    hechas = {(f["liga"], int(f["semilla"])) for f in previas}
    trabajos = [(liga, s, dict(generaciones=a.generaciones)) for s in range(a.semillas[0], a.semillas[1] + 1)
                for liga in a.ligas if (liga, s) not in hechas]
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    with open(a.salida, "a", newline="", encoding="utf-8") as f, \
            multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        w = csv.DictWriter(f, CAMPOS, extrasaction="ignore", lineterminator="\n")
        if not previas:
            w.writeheader()
        for filas in grupo.imap_unordered(una_corrida, trabajos):
            w.writerows(filas)
            f.flush()


if __name__ == "__main__":
    main()
