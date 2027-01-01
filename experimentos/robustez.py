"""¿Las conclusiones dependen de que los promedios sigan una distribución normal?

    python -m experimentos.robustez > experimentos/resultados/ROBUSTEZ.md

La regla del plan usa un intervalo con la t de Student. Esta comprobación, agregada después de ver
los resultados, no supone una distribución normal. Es la prueba exacta de cambio de signos: si el
efecto verdadero fuera igual al margen, cada diferencia tendría la misma probabilidad de quedar
arriba que abajo. Se cuenta en qué parte de los cambios de signo el promedio queda igual de lejos.

Usa el mismo margen y el mismo número de comparaciones que cada experimento. «Gana el azar» quiere
decir que todo el intervalo queda abajo de −1 %.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from experimentos.analisis import MARGEN, conclusion, diferencias, intervalo, tabla
from experimentos.analisis_viajante import A_LA_VEZ, COMBINACIONES, DECIDEN_E17, costos_de, costos_e17, instancias_de
from experimentos.e16_viajante import RESULTADOS
from experimentos.figuras_articulo import TEXTOS, comparaciones
from experimentos.rapido import leer_filas

EXACTA, MUESTRAS = 16, 400_000  # hasta 16 repeticiones se prueban todos los signos; con más, una muestra al azar


def probabilidad(valores, margen: float) -> float:
    """De dos lados. ``valores`` son logaritmos y ``margen`` está en %."""
    d = np.array(list(valores)) - math.log1p(margen / 100)
    n, observado = len(d), abs(d.mean()) * len(d) - 1e-12
    if n <= EXACTA:
        signos = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
        return float(np.mean(np.abs(signos @ d) >= observado))
    signos = np.random.default_rng(1).choice((1, -1), size=(MUESTRAS, n)).astype(np.int8)
    return float((np.sum(np.abs(signos @ d) >= observado) + 1) / (MUESTRAS + 1))


def con_signos(valores, cuantas: int) -> str:
    """La conclusión de ``analisis.conclusion``, con la prueba de signos."""
    media, arriba, abajo = np.mean(valores), *(probabilidad(valores, m) <= 0.05 / cuantas for m in (MARGEN, -MARGEN))
    if arriba and media > math.log1p(MARGEN / 100):
        return "ayuda"
    if abajo and media < math.log1p(-MARGEN / 100):
        return "gana el azar"
    return "no ayuda" if arriba else "sin conclusión"


def con_t(bajo: float, alto: float) -> str:
    return "gana el azar" if alto < -MARGEN else conclusion(bajo, alto)


def filas_de(casos: list) -> list:
    filas = []
    for nombre, valores, cuantas in casos:
        media, bajo, alto = intervalo(valores, cuantas)
        filas.append([nombre, len(valores), f"{media:+.2f} % ({bajo:+.2f} a {alto:+.2f})", con_t(bajo, alto),
                      f"{probabilidad(valores, MARGEN):.4f}", f"{0.05 / cuantas:.4f}", con_signos(valores, cuantas)])
    return filas


def main() -> None:
    textos = TEXTOS["es"]
    torneos = [(f"{textos['grupos'][g]}: {textos['filas'][k]}", *v) for g, filas in
               comparaciones(RESULTADOS, lambda valores, cuantas: (list(valores), cuantas)).items() for k, v in filas.items()]
    del_viajante, a_la_vez = [], []
    for archivo, ritmo in (("e16_viajante.csv", "e16_mismo_ritmo.csv"), ("e16_poblacion_16.csv", "e16_mismo_ritmo_16.csv")):
        filas = leer_filas(RESULTADOS / archivo)
        costos, instancias = costos_de(filas + leer_filas(RESULTADOS / ritmo)), instancias_de(filas)
        for casos, control, cuales in ((del_viajante, "azar", COMBINACIONES), (a_la_vez, "azar_ritmo", A_LA_VEZ)):
            casos.append([(" · ".join((punto, gasto, f"{hito:,}")), list(diferencias(
                costos, (control, punto, gasto, hito), ("pg", punto, gasto, hito), instancias).values()), len(cuales))
                for punto, gasto, hito in cuales])
    seguidas = []
    for archivo, deciden in DECIDEN_E17.items():
        costos, juntos = costos_e17(leer_filas(RESULTADOS / archivo))
        seguidas += [(f"{cual}: {punto} · {hito:,} recetas", list(diferencias(
            costos, ("azar", punto, hito), ("pg", punto, hito), juntos).values()), 2) for (punto, hito), cual in deciden.items()]
    columnas = ["Comparación", "Repeticiones", "Cuánto más cuesta el azar", "Con la t", "Probabilidad", "Límite", "Con los signos"]
    print("# Las conclusiones sin suponer una distribución normal\n\n" + __doc__.split("\n\n", 2)[2].strip())
    for titulo, casos in (
            ("Las 18 comparaciones de los torneos", torneos), ("Las ocho combinaciones del viajante (E16)", del_viajante[0]),
            ("Las mismas ocho, con 16 programas por generación", del_viajante[1]),
            ("El viajante, si el azar avanza a la vez que la PG", a_la_vez[0]),
            ("Lo mismo, con 16 programas por generación", a_la_vez[1]),
            ("Las recetas que hacen la misma cantidad de movimientos (E17)", seguidas)):
        filas = filas_de(casos)
        print(f"\n## {titulo}\n\nCoinciden {sum(f[3] == f[6] for f in filas)} de {len(filas)}.\n\n{tabla(columnas, filas)}")


if __name__ == "__main__":
    main()
