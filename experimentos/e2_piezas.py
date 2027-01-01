"""E2. ¿Qué movimientos y qué regla de aceptación producen la mejora?

Cada variante quita o cambia una pieza del algoritmo completo. Todas empiezan
de los mismos calendarios y reciben el mismo número de pasos.

    python -m experimentos.e2_piezas ajustar              (temperatura de cada variante)
    python -m experimentos.e2_piezas correr --pasos 20000000 --inicios 1001 1030

Las variantes AJUSTADA y FIJA eligen su temperatura con el mismo presupuesto: 30
opciones, con inicios que solo se usan para ajustar.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from experimentos.rapido import CASTIGO, MOVIMIENTOS, completar, leer_filas, regla_de_arbol
from experimentos.torneos import KM_POR_MILLA, TORNEOS
from programa_genetico.motor_turnos_temperatura import REGLA_PG_APRENDIDA

RESULTADOS = Path(__file__).resolve().parent / "resultados"

# Reparto del repositorio (60 % Kempe, 15 % turnos, 25 % sede) más 30 % de intercambio de equipos.
REPARTO = {"kempe": 0.42, "turnos": 0.105, "sede": 0.175, "equipos": 0.30}


def sin(*quitar: str) -> tuple:
    """Reparto sin esos movimientos. Los demás conservan su proporción."""
    total = sum(p for m, p in REPARTO.items() if m not in quitar)
    return tuple(0.0 if m in quitar else REPARTO[m] / total for m in MOVIMIENTOS)


AJUSTADA, FIJA = "ajustada", "fija"
VARIANTES = {
    "completo": (sin(), AJUSTADA),
    # Movimientos
    "sin_kempe": (sin("kempe"), AJUSTADA),
    "sin_turnos": (sin("turnos"), AJUSTADA),
    "sin_sede": (sin("sede"), AJUSTADA),
    "sin_equipos": (sin("equipos"), AJUSTADA),  # los tres movimientos del repositorio
    "sin_kempe_ni_equipos": (sin("kempe", "equipos"), AJUSTADA),
    # Regla de aceptación
    "solo_si_no_empeora": (sin(), "fija 0"),
    "temperatura_fija": (sin(), FIJA),
    # Las dos reglas del repositorio están en km y estos torneos en millas.
    "enfriamiento_original": (sin(), f"geometrica {20_000 / KM_POR_MILLA} {50 / KM_POR_MILLA}"),
    "regla_pg_del_repositorio": (sin(), regla_de_arbol(f"entre({REGLA_PG_APRENDIDA}, {KM_POR_MILLA})")),
}

# Ajuste: 30 opciones por variante, en dos torneos y cuatro inicios.
TORNEOS_AJUSTE = ("DIV2", "DIV4")
INICIOS_AJUSTE = range(101, 105)
PASOS_AJUSTE = 5_000_000
OPCIONES = {
    AJUSTADA: [f"geometrica {t0} {t1}" for t0 in (150, 300, 600, 1200, 2400, 4800)
               for t1 in (15, 40, 100, 200, 400, 800) if t1 <= t0],
    FIJA: [f"fija {round(20 * 1.25 ** k)}" for k in range(30)],
}


def costo(fila: dict) -> float:
    return float(fila["distancia"]) + CASTIGO * int(fila["reglas"])


def corridas_de_ajuste() -> list:
    return [dict(torneo=t, variante=f"{v}|{regla}", inicio=i, pasos=PASOS_AJUSTE, movimientos=mov, regla=regla)
            for v, (mov, tipo) in VARIANTES.items() if tipo in OPCIONES for regla in OPCIONES[tipo]
            for t in TORNEOS_AJUSTE for i in INICIOS_AJUSTE]


def reglas_elegidas(ruta) -> dict:
    """La opción con menor costo relativo promedio en los torneos de ajuste."""
    costos = defaultdict(lambda: defaultdict(list))  # variante -> (opción, torneo) -> costos
    for fila in leer_filas(ruta):
        v, regla = fila["variante"].split("|")
        costos[v][regla, fila["torneo"]].append(costo(fila))
    elegidas = {}
    for v, c in costos.items():
        medias = {k: sum(x) / len(x) for k, x in c.items()}
        mejor = {t: min(m for (_, tt), m in medias.items() if tt == t) for t in TORNEOS_AJUSTE}
        elegidas[v] = min(OPCIONES[VARIANTES[v][1]], key=lambda r: sum(medias[r, t] / mejor[t] for t in TORNEOS_AJUSTE))
    return elegidas


def corridas(pasos: int, inicios, elegidas: dict, variantes=tuple(VARIANTES)) -> list:
    return [dict(torneo=t, variante=v, inicio=i, pasos=pasos, movimientos=VARIANTES[v][0],
                 regla=elegidas.get(v, VARIANTES[v][1])) for i in inicios for t in TORNEOS for v in variantes]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etapa", choices=("ajustar", "correr"))
    p.add_argument("--pasos", type=int, default=20_000_000)
    p.add_argument("--inicios", type=int, nargs=2, default=(1001, 1030), metavar=("PRIMERO", "ÚLTIMO"))
    p.add_argument("--hilos", type=int, default=4)
    p.add_argument("--carpeta", type=Path, default=RESULTADOS)
    a = p.parse_args()
    if a.etapa == "ajustar":
        completar(a.carpeta / "e2_ajuste.csv", corridas_de_ajuste(), a.hilos)
        for v, regla in reglas_elegidas(a.carpeta / "e2_ajuste.csv").items():
            print(f"{v}: {regla}")
    else:
        elegidas = reglas_elegidas(a.carpeta / "e2_ajuste.csv")
        completar(a.carpeta / "e2.csv", corridas(a.pasos, range(a.inicios[0], a.inicios[1] + 1), elegidas), a.hilos)


if __name__ == "__main__":
    main()
