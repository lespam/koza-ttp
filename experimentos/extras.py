"""Comprobaciones agregadas el 30 de diciembre de 2026, después de ver los resultados de E2.

    python -m experimentos.extras correr     (A y B)
    python -m experimentos.extras tablas > experimentos/resultados/EXTRA.md

A. El mismo tiempo. En E2 todas las variantes dan los mismos pasos, pero no tardan lo
   mismo: sin cadenas de Kempe, cada paso es más rápido. Aquí cada variante recibe los
   pasos que caben en el tiempo del algoritmo completo, según las 30 corridas de E2. El
   algoritmo completo se corre otra vez con ellas, para comparar los tiempos reales.
B. Diez veces más pasos, con 5 calendarios iniciales.
C. Sin los torneos que sirvieron para ajustar la temperatura. No necesita corridas nuevas.

La sección 11 del plan las explica. Se reportan aparte, porque no estaban en el plan.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean

from experimentos import analisis, e2_piezas
from experimentos.rapido import completar, leer_filas
from experimentos.torneos import TORNEOS

PASOS = 20_000_000
PIEZAS = ("sin_kempe", "sin_equipos", "sin_turnos", "sin_sede")  # las que quitan un movimiento
MISMO_TIEMPO, LARGAS = "extra_mismo_tiempo.csv", "extra_200_millones.csv"


def filas_de_e2(carpeta: Path) -> list:
    return [f for f in leer_filas(carpeta / "e2.csv") if int(f["pasos"]) == PASOS]


def pasos_en_el_mismo_tiempo(filas: list) -> dict:
    """``{(variante, torneo): pasos}`` que caben en el tiempo de ``PASOS`` pasos del algoritmo completo."""
    segundos = defaultdict(list)
    for f in filas:
        segundos[f["variante"], f["torneo"]].append(float(f["segundos"]))
    return {(v, t): int(round(PASOS * mean(segundos["completo", t]) / mean(s), -5)) for (v, t), s in segundos.items()}


def corridas_mismo_tiempo(filas: list, elegidas: dict) -> list:
    pasos = pasos_en_el_mismo_tiempo(filas)
    return [{**c, "pasos": pasos[c["variante"], c["torneo"]]}
            for c in e2_piezas.corridas(PASOS, range(1001, 1031), elegidas, ("completo", *PIEZAS))]


def tabla(filas: list, torneos, titulo: str) -> str:
    """Cuánto empeora el costo contra el algoritmo completo, con los intervalos de E2."""
    costos, segundos = (analisis.agrupar((f["variante"], f["inicio"], f["torneo"], medida(f)) for f in filas)
                        for medida in (e2_piezas.costo, lambda f: float(f["segundos"])))
    comparaciones = len(e2_piezas.VARIANTES) - 1
    return analisis.tabla(
        ["Variante", "Repeticiones", titulo, "La pieza", *TORNEOS, "Tiempo contra el completo"],
        [[v, *analisis.efecto(costos, v, "completo", torneos, comparaciones),
          *(analisis.porcentaje(analisis.en_un_torneo(costos, v, "completo", t)) for t in TORNEOS),
          analisis.porcentaje(mean(analisis.diferencias(segundos, v, "completo", torneos).values()))]
         for v in e2_piezas.VARIANTES if v in costos and v != "completo"])


def mejora_con_mas_pasos(cortas: list, largas: list, cotas: dict) -> str:
    """El algoritmo completo con 20 y con 200 millones de pasos, desde los mismos calendarios."""
    def medias(filas, inicios=None):
        por_torneo = defaultdict(dict)
        for f in filas:
            if f["variante"] == "completo" and (inicios is None or f["inicio"] in inicios):
                por_torneo[f["torneo"]][f["inicio"]] = e2_piezas.costo(f)
        return {t: mean(x.values()) for t, x in por_torneo.items()}
    despues = medias(largas)
    antes = medias(cortas, {f["inicio"] for f in largas})
    return analisis.tabla(
        ["Torneo", "20 millones de pasos", "200 millones de pasos", "Cambio", "Contra la cota inferior"],
        [[t, f"{antes[t]:,.0f}", f"{despues[t]:,.0f}", f"{100 * (despues[t] / antes[t] - 1):+.1f} %",
          f"{100 * (despues[t] / cotas[t] - 1):+.1f} %"] for t in TORNEOS if t in despues])


def tablas(carpeta: Path) -> str:
    e2, tiempo, largas = filas_de_e2(carpeta), leer_filas(carpeta / MISMO_TIEMPO), leer_filas(carpeta / LARGAS)
    cotas = {f["torneo"]: float(f["millas"]) for f in leer_filas(carpeta / "cota.csv")}
    partes = ["# Comprobaciones agregadas después de ver resultados",
              "La sección 11 de [PLAN.md](../PLAN.md) las explica. Se reportan aparte, porque no estaban en el plan. "
              "Las tablas muestran cuánto empeora el costo contra el algoritmo completo."]
    if tiempo:
        partes += ["## A. El mismo tiempo de cálculo",
                   "Los tiempos son de la versión de `recocido.cpp` del commit `8f43fe5`. La versión actual da los mismos "
                   "resultados y es cerca de dos veces más rápida.",
                   tabla(tiempo, analisis.GRANDES, "10 equipos o más")]
    if largas:
        partes += ["## B. 200 millones de pasos", tabla(largas, analisis.GRANDES, "10 equipos o más"),
                   "Costo promedio del algoritmo completo, en millas:", mejora_con_mas_pasos(e2, largas, cotas)]
    partes += ["## C. Sin los torneos de ajuste (DIV2 y DIV4)",
               tabla(e2, analisis.NUEVOS, "DIV5 y las temporadas de MLB")]
    return "\n\n".join(partes)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etapa", choices=("correr", "tablas"))
    p.add_argument("--hilos", type=int, default=4)
    p.add_argument("--carpeta", type=Path, default=e2_piezas.RESULTADOS)
    a = p.parse_args()
    if a.etapa == "tablas":
        print(tablas(a.carpeta))
        return
    elegidas = e2_piezas.reglas_elegidas(a.carpeta / "e2_ajuste.csv")
    completar(a.carpeta / MISMO_TIEMPO, corridas_mismo_tiempo(filas_de_e2(a.carpeta), elegidas), a.hilos)
    completar(a.carpeta / LARGAS, e2_piezas.corridas(10 * PASOS, range(1001, 1006), elegidas), a.hilos)


if __name__ == "__main__":
    main()
