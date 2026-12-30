"""Comprobación agregada el 30 de diciembre de 2026, después de ver los resultados de E2.

En E2 todas las variantes dan el mismo número de pasos, pero sus pasos no tardan lo
mismo: sin cadenas de Kempe son más rápidos. Aquí cada variante recibe los pasos que
caben en el tiempo del algoritmo completo. No cambia las conclusiones del plan.

    python -m experimentos.extra_mismo_tiempo medir     (con la computadora libre)
    python -m experimentos.extra_mismo_tiempo correr
    python -m experimentos.extra_mismo_tiempo tabla

El algoritmo completo no se vuelve a correr: se usan sus corridas de E2.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from experimentos import analisis, e2_piezas
from experimentos.rapido import completar, leer_filas
from experimentos.torneos import TORNEOS

PIEZAS = ("sin_kempe", "sin_equipos", "sin_turnos", "sin_sede")
PASOS = 20_000_000
INICIOS = range(1001, 1031)
PASOS_MEDIR, INICIOS_MEDIR = 5_000_000, range(101, 109)


def pasos_en_el_mismo_tiempo(tiempos: list) -> dict:
    """``{(variante, torneo): pasos}`` que caben en el tiempo de ``PASOS`` pasos del algoritmo completo."""
    segundos = defaultdict(float)
    for f in tiempos:
        segundos[f["variante"], f["torneo"]] += float(f["segundos"])
    return {(v, t): round(PASOS * segundos["completo", t] / s, -5) for (v, t), s in segundos.items() if v != "completo"}


def corridas(carpeta: Path) -> list:
    pasos = pasos_en_el_mismo_tiempo(leer_filas(carpeta / "extra_tiempos.csv"))
    elegidas = e2_piezas.reglas_elegidas(carpeta / "e2_ajuste.csv")
    return [dict(torneo=t, variante=v, inicio=i, pasos=int(pasos[v, t]), movimientos=e2_piezas.VARIANTES[v][0],
                 regla=elegidas[v]) for i in INICIOS for t in TORNEOS for v in PIEZAS]


def tabla(carpeta: Path) -> str:
    completas = [f for f in leer_filas(carpeta / "e2.csv") if f["variante"] == "completo" and int(f["pasos"]) == PASOS]
    filas = leer_filas(carpeta / "extra_mismo_tiempo.csv")
    costos = analisis.agrupar((f["variante"], f["inicio"], f["torneo"], e2_piezas.costo(f)) for f in completas + filas)
    comparaciones = len(e2_piezas.VARIANTES) - 1  # las mismas que en E2
    pasos = {(f["variante"], f["torneo"]): int(f["pasos"]) for f in filas}
    return analisis.tabla(
        ["Variante", "Repeticiones", "10 equipos o más", "La pieza", *TORNEOS, "Millones de pasos"],
        [[v, *analisis.efecto(costos, v, "completo", analisis.GRANDES, comparaciones),
          *(analisis.porcentaje(analisis.en_un_torneo(costos, v, "completo", t)) for t in TORNEOS),
          " a ".join(f"{x(pasos[v, t] for t in TORNEOS) / 1e6:.1f}" for x in (min, max))]
         for v in PIEZAS if v in costos])


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etapa", choices=("medir", "correr", "tabla"))
    p.add_argument("--hilos", type=int, default=4)
    p.add_argument("--carpeta", type=Path, default=e2_piezas.RESULTADOS)
    a = p.parse_args()
    if a.etapa == "medir":
        elegidas = e2_piezas.reglas_elegidas(a.carpeta / "e2_ajuste.csv")
        completar(a.carpeta / "extra_tiempos.csv", [
            dict(torneo=t, variante=v, inicio=i, pasos=PASOS_MEDIR, movimientos=e2_piezas.VARIANTES[v][0],
                 regla=elegidas[v]) for i in INICIOS_MEDIR for t in TORNEOS for v in ("completo", *PIEZAS)], a.hilos)
        for (v, t), pasos in sorted(pasos_en_el_mismo_tiempo(leer_filas(a.carpeta / "extra_tiempos.csv")).items()):
            print(f"{v} {t}: {pasos / 1e6:.1f} millones de pasos")
    elif a.etapa == "correr":
        completar(a.carpeta / "extra_mismo_tiempo.csv", corridas(a.carpeta), a.hilos)
    else:
        print(tabla(a.carpeta))


if __name__ == "__main__":
    main()
