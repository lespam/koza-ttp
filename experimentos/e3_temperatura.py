"""E3, regla de temperatura. ¿Evolucionar la regla ayuda más que elegirla al azar?

Tres métodos aprenden una regla con el mismo número de evaluaciones:

- ``pg``: el ciclo evolutivo del repositorio (``evolucionar_regla``);
- ``arboles_al_azar``: el mejor de N árboles de la generación 0;
- ``ajuste``: el mejor de N pares al azar (temperatura inicial y final).

En el entrenamiento ``r`` los tres practican con los mismos dos calendarios, que
son distintos en cada entrenamiento. Después, cada regla se prueba en los 7
torneos con calendarios nuevos y corridas de la misma duración.

    python -m experimentos.e3_temperatura entrenar --entrenamientos 101 140
    python -m experimentos.e3_temperatura probar
"""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

from experimentos.e2_piezas import RESULTADOS, VARIANTES, costo
from experimentos.rapido import CASTIGO, archivo_inicial, completar, correr, leer_filas, regla_de_arbol
from experimentos.torneos import PUBLICADO, TORNEOS
from programa_genetico.motor_turnos_temperatura import arbol_al_azar, evolucionar_regla

MOVIMIENTOS = VARIANTES["completo"][0]
PRACTICA = ("DIV2", "DIV4")
METODOS = ("pg", "arboles_al_azar", "ajuste")
CAMPOS = ("metodo", "entrenamiento", "pasos", "evaluaciones", "costo", "regla", "historial")


def evaluar(reglas: list, inicio: int, pasos: int, hilos: int) -> list:
    """Costo de cada regla: promedio en los torneos de práctica, relativo al valor publicado."""
    corridas = [dict(torneo=archivo_inicial(t, inicio), semilla=inicio, pasos=pasos, castigo=CASTIGO,
                     movimientos=MOVIMIENTOS, regla=regla) for regla in reglas for t in PRACTICA]
    suma = [0.0] * len(reglas)
    for k, r in correr(corridas, hilos):
        torneo = PRACTICA[k % len(PRACTICA)]
        suma[k // len(PRACTICA)] += costo(r) / PUBLICADO[torneo] / len(PRACTICA)
    return suma


def mejor_de(reglas: list, costos: list) -> tuple:
    i = min(range(len(reglas)), key=costos.__getitem__)
    return costos[i], reglas[i]


def entrenar(r: int, pasos: int, hilos: int, generaciones: int = 12, poblacion: int = 24) -> list:
    """Una fila por método. ``r`` fija los calendarios de práctica y las semillas."""
    inicio = 2000 + r

    def evaluar_arboles(textos):
        return evaluar([regla_de_arbol(t) for t in textos], inicio, pasos, hilos)

    pg = evolucionar_regla(evaluar_arboles, generaciones=generaciones, tam_poblacion=poblacion, semilla=r)
    n = pg.evaluaciones
    filas = [("pg", pg.fitness, regla_de_arbol(str(pg.mejor)))]

    random.seed(10_000 + r)
    arboles = set()
    while len(arboles) < n:  # distintos entre sí, como los que evalúa la PG
        arboles.add(str(arbol_al_azar()))
    arboles = sorted(arboles)
    filas.append(("arboles_al_azar", *mejor_de([regla_de_arbol(a) for a in arboles], evaluar_arboles(arboles))))

    rng = random.Random(20_000 + r)
    pares = []
    for _ in range(n):
        a, b = 10 ** rng.uniform(1, 4.5), 10 ** rng.uniform(0.5, 3)
        pares.append(f"geometrica {max(a, b):.4g} {min(a, b):.4g}")
    filas.append(("ajuste", *mejor_de(pares, evaluar(pares, inicio, pasos, hilos))))

    historial = " ".join(f"{f:.5f}" for _, f, _ in pg.historial)
    return [dict(metodo=m, entrenamiento=r, pasos=pasos, evaluaciones=n, costo=round(c, 6), regla=regla,
                 historial=historial if m == "pg" else "") for m, c, regla in filas]


def corridas_de_prueba(reglas: list, inicios) -> list:
    fijas = [(v, VARIANTES[v][1]) for v in ("enfriamiento_original", "regla_pg_del_repositorio")]
    pasos = {int(f["pasos"]) for f in reglas}
    todas = [(f"{f['metodo']}_{f['entrenamiento']}", f["regla"], int(f["pasos"])) for f in reglas]
    todas += [(v, regla, p) for v, regla in fijas for p in sorted(pasos)]
    return [dict(torneo=t, variante=v, inicio=i, pasos=p, movimientos=MOVIMIENTOS, regla=regla)
            for i in inicios for v, regla, p in todas for t in TORNEOS]


def main(entrenar=entrenar, nombre="e3_temperatura", descripcion=__doc__) -> None:
    p = argparse.ArgumentParser(description=descripcion, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etapa", choices=("entrenar", "probar"))
    p.add_argument("--entrenamientos", type=int, nargs=2, default=(101, 140), metavar=("PRIMERO", "ÚLTIMO"))
    p.add_argument("--pasos", type=int, default=1_000_000)
    p.add_argument("--generaciones", type=int, default=12)
    p.add_argument("--poblacion", type=int, default=24)
    p.add_argument("--inicios", type=int, nargs=2, default=(4001, 4010), metavar=("PRIMERO", "ÚLTIMO"))
    p.add_argument("--hilos", type=int, default=4)
    p.add_argument("--nombre", default=nombre, help="nombre de los archivos de resultados")
    p.add_argument("--carpeta", type=Path, default=RESULTADOS)
    a = p.parse_args()
    archivo = a.carpeta / f"{a.nombre}_reglas.csv"
    if a.etapa == "probar":
        completar(a.carpeta / f"{a.nombre}.csv",
                  corridas_de_prueba(leer_filas(archivo), range(a.inicios[0], a.inicios[1] + 1)), a.hilos)
        return
    hechos = {int(f["entrenamiento"]) for f in leer_filas(archivo)}
    nuevo = not archivo.exists()
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with open(archivo, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        if nuevo:
            w.writeheader()
        for r in range(a.entrenamientos[0], a.entrenamientos[1] + 1):
            if r not in hechos:
                w.writerows(entrenar(r, a.pasos, a.hilos, a.generaciones, a.poblacion))
                f.flush()


if __name__ == "__main__":
    main()
