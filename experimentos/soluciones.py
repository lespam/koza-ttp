"""Mide otra vez la mejor solución de cada torneo, guardada en ``mejores/``.

    python -m experimentos.soluciones

Usa ``revisar``, que no comparte código con los algoritmos. Cada archivo tiene un
renglón por equipo y una columna por turno, con el formato de Moody (2010).
"""

from __future__ import annotations

from pathlib import Path

from experimentos.torneos import TORNEOS, leer_solucion, leer_torneo, revisar

MEJORES = Path(__file__).resolve().parent / "mejores"


def medir(nombre: str) -> tuple:
    """(viaje en millas, lista de reglas rotas) de la solución guardada."""
    return revisar(leer_torneo(nombre), leer_solucion(MEJORES / f"{nombre}.csv"))


def main() -> None:
    for nombre in TORNEOS:
        millas, problemas = medir(nombre)
        print(f"{nombre}: {millas:,.0f} millas y {len(problemas)} reglas rotas")


if __name__ == "__main__":
    main()
