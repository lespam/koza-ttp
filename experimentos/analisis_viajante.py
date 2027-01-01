"""Análisis de E16 y E17: las tres condiciones en el problema del viajante, y la combinación que faltaba en los torneos.

    python -m experimentos.analisis_viajante > experimentos/resultados/VIAJANTE.md

Se escribió antes de correr los experimentos finales. La regla es la misma de
``analisis.py``: cuánto más cuesta el azar que la PG, con el mismo gasto y desde la misma
ruta, contra un margen de 1 %. Cada semilla aporta un solo número: el promedio de las
instancias.
"""

from __future__ import annotations

import argparse
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

from experimentos.analisis import (agrupar, conclusion, diferencias, efecto, en_un_torneo, intervalo, media_con_intervalo,
                                   porcentaje, tabla)
from experimentos.analisis_adf import costo_en_km
from experimentos.e16_viajante import GASTOS, HITOS, PUNTOS
from experimentos.rapido import leer_filas
from experimentos.viajante import DE_PRUEBA, DECIDEN

OPTIMO = {x: optimo for x, (optimo, _) in {**DE_PRUEBA, **DECIDEN}.items()}
DECISIVOS = (HITOS[0], HITOS[-1])
NOMBRES = {"fijo": "Siempre de la misma ruta", "ultimo": "De la última ruta", "libre": "Los que quiera",
           "igual": "5 por ciudad"}
COMBINACIONES = [(punto, gasto, hito) for hito in reversed(DECISIVOS) for punto in PUNTOS for gasto in reversed(GASTOS)]
NOMBRES_E17 = {"fijo": "Siempre del mismo calendario", "ultimo": "Del último calendario"}
PATRON = ("fijo", "igual", HITOS[-1])  # la única combinación con las tres condiciones
A_LA_VEZ = [("ultimo", gasto, hito) for gasto in reversed(GASTOS) for hito in HITOS]

# E17: qué combinaciones de inicio y recetas deciden una hipótesis, en cada archivo
DECIDEN_E17 = {"e17_recetas_seguidas.csv": {("ultimo", 208): "H30"},
               "e17_poblacion_100.csv": {("ultimo", 200): "H32", ("fijo", 1000): "H33"}}


def costos_de(filas: list) -> dict:
    """{(método, punto, gasto, hito): {semilla: {instancia: ln(largo)}}}"""
    return agrupar(((f["metodo"], f["punto"], f["gasto"], int(f["hito"])), f["semilla"], f["instancia"], float(f["largo"]))
                   for f in filas)


def instancias_de(filas: list) -> tuple:
    return tuple(x for x in OPTIMO if x in {f["instancia"] for f in filas})


def comparar(costos: dict, control: str, combinaciones, instancias, comparaciones: int) -> str:
    """Una fila por combinación: cuánto más cuesta el control que la PG."""
    filas = []
    for punto, gasto, hito in combinaciones:
        sin, con = (control, punto, gasto, hito), ("pg", punto, gasto, hito)
        repeticiones, cuanto, decide = efecto(costos, sin, con, instancias, comparaciones)
        gana = sum(en_un_torneo(costos, sin, con, x) > 0 for x in instancias)
        filas.append([NOMBRES[punto], NOMBRES[gasto], f"{hito:,}", repeticiones, cuanto, decide,
                      f"{gana} de {len(instancias)}"])
    return tabla(["Cada generación parte", "Movimientos por programa", "Programas", "Semillas", "Cuánto más cuesta el control",
                  "Evolucionar", "Instancias donde gana la PG"], filas)


def sin_una_condicion(costos: dict, instancias) -> str:
    """Cuánto baja la ventaja de evolucionar al quitar una sola condición, con las mismas semillas."""
    def ventaja(combinacion) -> dict:
        return diferencias(costos, ("azar", *combinacion), ("pg", *combinacion), instancias)

    punto, gasto, hito = PATRON
    filas = []
    for falta, otra in (("Partir siempre de la misma ruta", ("ultimo", gasto, hito)),
                        ("La misma cantidad de movimientos", (punto, "libre", hito)),
                        (f"Probar {hito:,} programas y no {DECISIVOS[0]:,}", (punto, gasto, DECISIVOS[0]))):
        con, sin = ventaja(PATRON), ventaja(otra)
        media, bajo, alto = intervalo([con[r] - sin[r] for r in con if r in sin], 3)
        filas.append([falta, f"{media:+.2f} % ({bajo:+.2f} a {alto:+.2f})"])
    return tabla(["Condición que se quita", "Cuánto baja la ventaja"], filas)


def por_instancia(costos: dict, instancias) -> str:
    """Otra forma de contar: cada instancia aporta un número, el promedio de sus semillas."""
    filas = []
    for punto, gasto, hito in COMBINACIONES:
        valores = [en_un_torneo(costos, ("azar", punto, gasto, hito), ("pg", punto, gasto, hito), x) for x in instancias]
        media, bajo, alto = intervalo(valores, len(COMBINACIONES))
        filas.append([NOMBRES[punto], NOMBRES[gasto], f"{hito:,}", f"{media:+.2f} % ({bajo:+.2f} a {alto:+.2f})",
                      conclusion(bajo, alto)])
    return tabla(["Cada generación parte", "Movimientos por programa", "Programas", "Cuánto más cuesta el azar", "Evolucionar"],
                 filas)


def curva(costos: dict, instancias) -> str:
    return tabla(["Programas que prueba la PG", *(f"{NOMBRES[p]}; {NOMBRES[g].lower()}" for p in PUNTOS for g in GASTOS)],
                 [[f"{hito:,}", *(efecto(costos, ("azar", p, g, hito), ("pg", p, g, hito), instancias)[1]
                                  for p in PUNTOS for g in GASTOS)] for hito in HITOS])


def heredar_la_ruta(costos: dict, instancias) -> str:
    """Cuánto más cuesta la PG si cada generación parte otra vez de la misma ruta."""
    hito = HITOS[-1]
    return tabla(["Método", "Movimientos por programa", "Cuánto más cuesta partir siempre de la misma ruta"],
                 [[f"`{m}`", NOMBRES[g], efecto(costos, (m, "fijo", g, hito), (m, "ultimo", g, hito), instancias)[1]]
                  for m in ("pg", "azar") for g in GASTOS])


def arriba_del_optimo(costos: dict, instancias) -> str:
    filas = []
    for punto in PUNTOS:
        for gasto in GASTOS:
            celdas = []
            for metodo in ("pg", "azar", "sueltos"):
                por_semilla = costos[metodo, punto, gasto, HITOS[-1]]
                celdas.append(porcentaje(mean(r[x] - math.log(OPTIMO[x]) for r in por_semilla.values() for x in r)))
            filas.append([NOMBRES[punto], NOMBRES[gasto], *celdas])
    return tabla(["Cada generación parte", "Movimientos por programa", "PG", "Azar", "Movimientos sueltos"], filas)


def gastos(filas: list) -> str:
    """Cuántos programas y movimientos gasta cada método, en promedio."""
    suma = defaultdict(list)
    for f in filas:
        if int(f["hito"]) == HITOS[-1] and f["metodo"] != "sueltos":
            suma[f["punto"], f["gasto"], f["metodo"]].append((int(f["programas"]), int(f["movimientos"])))
    salida = []
    for p in PUNTOS:
        for g in GASTOS:
            for m in ("pg", "azar"):
                programas, movimientos = (mean(x) for x in zip(*suma[p, g, m]))
                salida.append([NOMBRES[p], NOMBRES[g], f"`{m}`", f"{programas:,.0f}", f"{movimientos / programas:,.0f}"])
    return tabla(["Cada generación parte", "Movimientos por programa", "Método", "Programas que prueba",
                  "Movimientos de cada uno"], salida)


def hijos(filas: list, comparaciones: int = 4) -> str:
    """De cada 100 parejas de un hijo y un programa nuevo, cuántas gana el hijo."""
    datos = defaultdict(lambda: defaultdict(list))
    for f in filas:
        datos[f["punto"], f["gasto"], f["mitad"]][f["semilla"]].append(f)
    salida = []
    for p in PUNTOS:
        for g in GASTOS:
            def de_cada_100(mitad, campo):
                por_semilla = [100 * mean(float(f[campo]) for f in r) for r in datos[p, g, mitad].values()]
                media, bajo, alto = media_con_intervalo(por_semilla, comparaciones)
                return f"{media:.1f} ({max(bajo, 0):.1f} a {min(alto, 100):.1f})"

            todas = [f for r in datos[p, g, "2"].values() for f in r]
            salida.append([NOMBRES[p], NOMBRES[g], de_cada_100("1", "gana"), de_cada_100("2", "gana"),
                           de_cada_100("2", "empatan"),
                           *(f"{mean(float(f[k]) for f in todas):,.0f}" for k in ("movimientos_hijos", "movimientos_nuevos"))])
    return tabla(["Cada generación parte", "Movimientos por programa", "Primera mitad", "Segunda mitad",
                  "Empatan en la segunda mitad", "Movimientos por hijo", "Por programa nuevo"], salida)


def correlacion(filas: list) -> str:
    por_semilla = defaultdict(list)
    for f in filas:
        por_semilla[f["semilla"]].append(f)
    media, bajo, alto = media_con_intervalo([mean(float(f["correlacion"]) for f in r) for r in por_semilla.values()])
    return (f"Con 300 programas al azar por muestra, la correlación de rangos entre movimientos y largo es "
            f"{media:.2f} ({bajo:.2f} a {alto:.2f}). La mejor décima parte hace {mean(float(f['veces']) for f in filas):.1f} "
            f"veces los movimientos del promedio.")


def costos_e17(filas: list) -> tuple:
    """Los costos de cada combinación de método, inicio y recetas, y los torneos."""
    return (agrupar(((f["metodo"], f["punto"], int(f["hito"])), f["semilla"], f["torneo"], costo_en_km(f)) for f in filas),
            tuple(sorted({f["torneo"] for f in filas})))


def recetas_seguidas(filas: list, hipotesis: dict, comparaciones: int = 2) -> str:
    """E17: cuánto más cuestan las recetas al azar, con la misma cantidad de movimientos cada una.

    ``hipotesis`` dice qué combinaciones de inicio y recetas deciden. Las demás no llevan conclusión.
    """
    (costos, torneos), hitos = costos_e17(filas), sorted({int(f["hito"]) for f in filas})
    salida = []
    for punto in PUNTOS[::-1]:
        for hito in hitos:
            sin, con = ("azar", punto, hito), ("pg", punto, hito)
            if con in costos:
                cual = hipotesis.get((punto, hito))
                repeticiones, cuanto, resultado = efecto(costos, sin, con, torneos, comparaciones if cual else 1)
                salida.append([NOMBRES_E17[punto], f"{hito:,}", repeticiones, cuanto, f"{resultado} ({cual})" if cual else "",
                               *(porcentaje(en_un_torneo(costos, sin, con, t)) for t in torneos)])
    al_inicio, al_final = (diferencias(costos, ("azar", "ultimo", h), ("pg", "ultimo", h), torneos)
                           for h in (hitos[0], hitos[-1]))
    media, bajo, alto = intervalo([al_inicio[r] - al_final[r] for r in al_inicio if r in al_final], comparaciones)
    return "\n\n".join((
        tabla(["Cada generación parte", "Recetas", "Semillas", "Cuánto más cuesta el azar", "Evolucionar", *torneos], salida),
        f"La ventaja con {hitos[0]:,} recetas menos la ventaja con {hitos[-1]:,}, desde el último calendario: "
        f"{media:+.2f} % ({bajo:+.2f} a {alto:+.2f})."))


def escribir(carpeta: Path) -> str:
    filas = leer_filas(carpeta / "e16_viajante.csv")
    costos, instancias = costos_de(filas), instancias_de(filas)
    repetidas = [f["repetido"] == "1" for f in filas if f["metodo"] != "sueltos" and int(f["hito"]) == HITOS[-1]]
    partes = [
        "# E16. Las tres condiciones en el problema del viajante",
        "La sección 13 de [PLAN.md](../PLAN.md) explica el experimento y sus hipótesis (H26 a H29).",
        f"Son {len(instancias)} instancias de TSPLIB, todas las de tipo `EUC_2D` con 100 a 200 ciudades, y "
        f"{len({f['semilla'] for f in filas})} semillas. El mejor programa se repitió con las piezas lentas en "
        f"{sum(repetidas):,} de {len(repetidas):,} corridas de la PG y del azar, y dio lo mismo.",
        "## Cuánto más cuesta el azar que la PG",
        "El patrón predice que la PG gana solo en el primer renglón.",
        comparar(costos, "azar", COMBINACIONES, instancias, len(COMBINACIONES)),
        "## Un hijo contra un programa nuevo",
        "De cada 100 parejas que parten de la misma ruta, cuántas gana el hijo. Un empate cuenta la mitad.",
        hijos(leer_filas(carpeta / "e16_viajante_hijos.csv")),
        "## Cuánto más cuestan los movimientos sueltos que la PG",
        comparar(costos, "sueltos", [c for c in COMBINACIONES if c[2] == HITOS[-1]], instancias, 4),
        "# Análisis secundarios",
        "## Qué aporta cada condición",
        "La ventaja con las tres condiciones, menos la ventaja sin una de ellas.",
        sin_una_condicion(costos, instancias),
        "## Según cuántos programas prueba la PG",
        "Cuánto más cuesta el azar. Cada intervalo es de 95 %, sin corregir.",
        curva(costos, instancias),
        "## Contra la ruta óptima",
        f"Promedios con {HITOS[-1]:,} programas.",
        arriba_del_optimo(costos, instancias),
        "## Heredar la ruta",
        heredar_la_ruta(costos, instancias),
        "## Cuánto gasta cada método",
        gastos(filas),
    ]
    muestra = leer_filas(carpeta / "e16_gasto.csv")
    if muestra:
        partes += ["Si cada programa hace los movimientos que quiera:", correlacion(muestra)]
    ritmo = leer_filas(carpeta / "e16_mismo_ritmo.csv")
    if ritmo:
        partes += [
            "## Si el azar avanza a la vez que la PG",
            "Esta comprobación no estaba en el plan. Desde la última ruta, cada generación que termina acorta la ruta de la "
            "que parte la siguiente. Los dos métodos no terminan sus generaciones con los mismos movimientos: la PG no "
            "cuenta los programas repetidos, y con los movimientos que quiera, sus programas hacen más. Aquí el azar las "
            "termina cuando la PG termina las suyas.",
            comparar(costos_de(filas + ritmo), "azar_ritmo", A_LA_VEZ, instancias, len(A_LA_VEZ))]
    partes += ["## Con las instancias como repeticiones", por_instancia(costos, instancias)]
    chica = leer_filas(carpeta / "e16_poblacion_16.csv")
    if chica:
        partes += ["## Con la población de las recetas (16)",
                   comparar(costos_de(chica), "azar", COMBINACIONES, instancias_de(chica), len(COMBINACIONES))]
    ritmo = leer_filas(carpeta / "e16_mismo_ritmo_16.csv")
    if ritmo:
        partes += ["Si el azar avanza a la vez que la PG:",
                   comparar(costos_de(chica + ritmo), "azar_ritmo", A_LA_VEZ, instancias_de(chica), len(A_LA_VEZ))]
    con, sin = ("pg", *PATRON), ("azar", *PATRON)
    partes += ["## En cada instancia, con las tres condiciones", tabla(
        ["Instancia", "Óptimo", "Cuánto más cuesta el azar", "PG, arriba del óptimo"],
        [[x, f"{OPTIMO[x]:,}", porcentaje(mean(diferencias(costos, sin, con, [x]).values())),
          porcentaje(mean(r[x] for r in costos[con].values()) - math.log(OPTIMO[x]))] for x in instancias])]
    torneos = leer_filas(carpeta / "e17_recetas_seguidas.csv")
    if torneos:
        partes += ["# E17. La combinación que faltaba en los torneos",
                   "Cada receta hace 5 movimientos por serie. La sección 14 del plan explica el experimento (H30 y H31).",
                   "La resta de abajo decide la H31.",
                   recetas_seguidas(torneos, DECIDEN_E17["e17_recetas_seguidas.csv"])]
    grande = leer_filas(carpeta / "e17_poblacion_100.csv")
    if grande:
        partes += ["## Con la población de E16 (100 recetas por generación)",
                   "La sección 15 del plan explica esta parte (H32 y H33). La resta de abajo no tiene predicción.",
                   recetas_seguidas(grande, DECIDEN_E17["e17_poblacion_100.csv"])]
    return "\n\n".join(partes)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--carpeta", type=Path, default=Path(__file__).resolve().parent / "resultados")
    print(escribir(p.parse_args().carpeta))


if __name__ == "__main__":
    main()
