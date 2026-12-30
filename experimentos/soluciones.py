"""Mide otra vez la mejor solución de cada torneo, guardada en ``mejores/``.

    python -m experimentos.soluciones
    python -m experimentos.soluciones robinx <carpeta>

Usa ``revisar``, que no comparte código con los algoritmos. Cada archivo tiene un
renglón por equipo y una columna por turno, con el formato de Moody (2010).
La opción ``robinx`` guarda la solución y la cota inferior de los cuatro torneos de Moody
con el formato XML del repositorio RobinX (Van Bulck et al., 2020), donde se llaman
``MLB_DIV1`` a ``MLB_DIV5``.
"""

from __future__ import annotations

import sys
from pathlib import Path

from experimentos.rapido import leer_filas
from experimentos.torneos import PUBLICADO, TORNEOS, leer_solucion, leer_torneo, revisar

MEJORES = Path(__file__).resolve().parent / "mejores"
COTAS = Path(__file__).resolve().parent / "resultados" / "cota.csv"
AUTOR = "Brenes Valencia"
INICIO = '<?xml version="1.0" encoding="UTF-8" standalone="no" ?>'


def medir(nombre: str) -> tuple:
    """(viaje en millas, lista de reglas rotas) de la solución guardada."""
    return revisar(leer_torneo(nombre), leer_solucion(MEJORES / f"{nombre}.csv"))


def instancia(nombre: str) -> str:
    return f"<InstanceName>./Repository/TravelOptimization/Instances/MLB_{nombre}.xml</InstanceName>"


def solucion_en_robinx(nombre: str) -> str:
    """La solución guardada, en el XML de RobinX: equipos y turnos empiezan en 0."""
    millas, problemas = medir(nombre)
    if problemas:
        raise ValueError(f"{nombre} rompe {len(problemas)} reglas")
    series = sorted((equipo, valor - 1, turno)  # un número positivo es un viaje a la casa del rival
                    for equipo, fila in enumerate(leer_solucion(MEJORES / f"{nombre}.csv"))
                    for turno, valor in enumerate(fila) if valor > 0)
    return "\n".join([
        INICIO, "<Solution>", "",
        "  <MetaData>",
        f"    <SolutionName>MLB_{nombre}_{AUTOR.replace(' ', '')}</SolutionName>",
        f"    {instancia(nombre)}",
        f"    <Contributor>{AUTOR}</Contributor>",
        f'    <ObjectiveValue infeasibility="0" objective="{millas:.0f}"/>',
        "    <Remarks/>", "  </MetaData>", "", "  <Games>",
        *(f'    <ScheduledMatch away="{visita}" home="{local}" slot="{turno}"/>' for visita, local, turno in series),
        "  </Games>", "", "</Solution>", ""])


def cota_en_robinx(nombre: str) -> str:
    """La cota inferior de ``cota.py``, en el XML de RobinX."""
    millas, = (f["millas"] for f in leer_filas(COTAS) if f["torneo"] == nombre)
    return "\n".join([
        INICIO, "<Bound>", "  <MetaData>", f"    {instancia(nombre)}",
        "    <BoundName>Independent lower bound</BoundName>",
        f"    <Contributor>{AUTOR}</Contributor>",
        '    <Date day="30" month="12" year="2026"/>',
        "    <Remarks>Sum over teams of the cheapest trips of one to three stops that cover the away series,"
        " solved to optimality</Remarks>",
        "  </MetaData>", "  <LowerBound>", "    <Infeasibility>0</Infeasibility>",
        f"    <Objective>{float(millas):.0f}</Objective>", "  </LowerBound>", "</Bound>", ""])


def main() -> None:
    if sys.argv[1:2] == ["robinx"]:
        carpeta = Path(sys.argv[2])
        carpeta.mkdir(parents=True, exist_ok=True)
        for nombre in PUBLICADO:
            for tipo, texto in (("Sol", solucion_en_robinx(nombre)), ("Bound", cota_en_robinx(nombre))):
                ruta = carpeta / f"MLB_{nombre}_{tipo}_{AUTOR.replace(' ', '')}.xml"
                ruta.write_text(texto, encoding="utf-8")
                print(ruta)
        return
    for nombre in TORNEOS:
        millas, problemas = medir(nombre)
        print(f"{nombre}: {millas:,.0f} millas y {len(problemas)} reglas rotas")


if __name__ == "__main__":
    main()
