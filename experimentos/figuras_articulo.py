"""Las otras figuras del artículo: cómo empieza cada generación, cuándo gana la PG y cuánto ganan los hijos.

    python -m experimentos.figuras_articulo --idioma en --destino experimentos/resultados

La figura de las piezas sale de ``figuras.py``. Aquí se usan los mismos cálculos que en las
tablas: cada comparación lleva el número de comparaciones de su experimento.
"""

from __future__ import annotations

import argparse
import itertools
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib.patches import FancyBboxPatch

from experimentos import e2_piezas, e3_recetas, e11_configuracion, e13_ligas
from experimentos.analisis import MARGEN, NUEVOS, agrupar, diferencias, intervalo, media_con_intervalo
from experimentos.analisis_adf import (DECIDEN_E6, PIEZAS_E6, PIEZAS_E10, PIEZAS_E11, PIEZAS_E13, PIEZAS_E14, PIEZAS_E15,
                                       PROGRAMAS_E7, RECETAS_E7, costo_en_km, costos_de_programas, mitades,
                                       por_entrenamiento)
from experimentos.analisis_viajante import OPTIMO
from experimentos.e12_herencia import DECIDEN
from experimentos.figuras import AZUL, SUAVE, TINTA
from experimentos.rapido import leer_filas

ANCHO = 5.15  # pulgadas: el ancho del texto en la plantilla de la revista
NARANJA = "#c2560c"
PASOS_E6 = 300_000  # los pasos con los que se decide H8
TEXTOS = {
    "es": {
        "grupos": {
            "calendario": "El árbol es el calendario", "temperatura": "Regla de temperatura", "nodos": "Nodos del recocido",
            "recetas": "Recetas, desde el último calendario", "recetas_fijo": "Recetas, desde el mismo calendario",
            "temporada": "Programas de temporada, desde el mismo calendario"},
        "filas": {
            "e1": "4 tamaños de torneo", "e3t": "Con 2 datos", "e10": "Con 8 datos", "e6": "12 entrenamientos",
            "e6r": "Repetición, otros 24", "e3r": "Una ADF compartida", "e7_sin": "Sin ADF", "e7_turno": "Una ADF por ronda",
            "e11": "Con la PG ajustada", "e14": "10 veces más movimientos", "e7_fijo": "Una ADF compartida",
            "e14_fijo": "10 veces más movimientos", "e15": "Mismos movimientos por receta", "e7_serie": "Una ADF por serie",
            "e7_dos": "Dos ADF por serie", "e7_nivel": "Una ADF por nivel", "e7_nodos": "Por nivel, poblaciones aparte",
            "e13": "Por serie, otras cinco ligas"},
        "eje": "Cuánto más cuestan los programas al azar (%)", "pg": "gana la evolución", "azar": "gana el azar",
        "nada": "sin una ganancia clara", "margen": "margen de 1 %",
        "hijos": {("series", "padres"): "Temporada, una ADF por serie", ("series_dos_adf", "padres"): "Temporada, dos ADF",
                  ("bloques", "padres"): "Temporada, una ADF por nivel", ("recetas_desde_el_inicio", "padres"): "Recetas",
                  ("recetas", "siguiente"): "Recetas", ("recetas", "otro"): "Recetas, medidas en un calendario\nque la corrida no usó"},
        "fijo": "Inicio fijo", "ultimo": "Inicio que avanza", "eje_hijos": "De cada 100 parejas, cuántas gana el hijo",
        "mitades": ("primera mitad de la corrida", "segunda mitad"), "sin_herencia": "sin herencia",
        "generacion": "generación", "programas": "medir programas", "mejor": "la mejor solución",
        "gasto": {"igual": "Mismos movimientos", "libre": "Movimientos libres"},
        "punto": {"fijo": "inicio fijo", "ultimo": "inicio que avanza"},
        "metodos": {"pg": "programas evolucionados", "azar": "programas al azar", "sueltos": "movimientos sin programa"},
        "eje_viajante": "Largo arriba del óptimo (%)", "programas_probados": "Programas que prueba la PG"},
    "en": {
        "grupos": {
            "calendario": "The tree is the schedule", "temperatura": "Temperature rule", "nodos": "Annealing nodes",
            "recetas": "Recipes, moving start", "recetas_fijo": "Recipes, fixed start",
            "temporada": "Season programs, fixed start"},
        "filas": {
            "e1": "4 tournament sizes", "e3t": "2 inputs", "e10": "8 inputs", "e6": "12 trainings",
            "e6r": "Replication, 24 others", "e3r": "One shared ADF", "e7_sin": "No ADF", "e7_turno": "One ADF per round",
            "e11": "Tuned settings", "e14": "10 times more moves", "e7_fijo": "One shared ADF",
            "e14_fijo": "10 times more moves", "e15": "Same moves per recipe", "e7_serie": "One ADF per series",
            "e7_dos": "Two ADFs per series", "e7_nivel": "One ADF per level", "e7_nodos": "Per level, separate populations",
            "e13": "Per series, five other leagues"},
        "eje": "Extra cost of the random programs (%)", "pg": "evolution wins", "azar": "random wins",
        "nada": "no clear win", "margen": "1% margin",
        "hijos": {("series", "padres"): "Season, one ADF per series", ("series_dos_adf", "padres"): "Season, two ADFs",
                  ("bloques", "padres"): "Season, one ADF per level", ("recetas_desde_el_inicio", "padres"): "Recipes",
                  ("recetas", "siguiente"): "Recipes", ("recetas", "otro"): "Recipes, measured on a\nschedule not used in the run"},
        "fijo": "Fixed start", "ultimo": "Moving start", "eje_hijos": "Pairs out of 100 that the child wins",
        "mitades": ("first half of the run", "second half"), "sin_herencia": "no inheritance",
        "generacion": "generation", "programas": "measure programs", "mejor": "best solution",
        "gasto": {"igual": "Same moves", "libre": "Free moves"},
        "punto": {"fijo": "fixed start", "ultimo": "moving start"},
        "metodos": {"pg": "evolved programs", "azar": "random programs", "sueltos": "moves without a program"},
        "eje_viajante": "Length above the optimum (%)", "programas_probados": "Programs tested by GP"},
}


def comparaciones(carpeta: Path) -> dict:
    """``{grupo: {fila: (media, bajo, alto)}}``: cuánto más cuesta el azar que la PG, en %."""
    def leer(nombre):
        return leer_filas(carpeta / f"{nombre}.csv")

    def efecto(costos, pieza, torneos, cuantas):
        _, sin, con = pieza
        return intervalo(diferencias(costos, sin, con, torneos).values(), cuantas)

    def recetas(filas):
        return agrupar((f["metodo"], f["semilla"], f["torneo"], costo_en_km(f)) for f in filas)

    filas = [f for f in leer("e1_corridas") if int(f["equipos"]) >= 10]
    e1 = agrupar((m, f["semilla"], f"{f['equipos']} × {f['dias']}", float(f[c])) for f in filas
                 for m, c in (("pg", "km_final"), ("azar", "km_azar")))
    e3, e7, e10 = leer("e3_recetas"), leer("e7_recetas"), leer("e10_terminales")
    temperatura = leer("e3_temperatura")
    entrenamientos = {r for f in e10 if (r := f["variante"].rpartition("_")[2]).isdigit()}
    con_datos = [f for f in temperatura + e10 if f["variante"].rpartition("_")[2] in entrenamientos]
    largas, programas = leer("e14_recetas_largas") + leer("e3_recetas_larga"), costos_de_programas(leer("e7_programas"))
    ligas = agrupar((f["metodo"], f["semilla"], f["liga"], float(f["km"]) + int(f["reglas"]) * float(f["multa"]))
                    for f in leer("e13_ligas"))
    dos = ("MODELO2023", "DIV2")
    al_azar = (None, "arboles_al_azar", "pg")
    return {
        "calendario": {"e1": efecto(e1, (None, "azar", "pg"), sorted({f"{f['equipos']} × {f['dias']}" for f in filas}), 3)},
        "temperatura": {"e3t": efecto(agrupar(por_entrenamiento(temperatura)), al_azar, NUEVOS, 3),
                        "e10": efecto(agrupar(por_entrenamiento(con_datos)), PIEZAS_E10[0], NUEVOS, len(PIEZAS_E10))},
        "nodos": {"e6": efecto(agrupar(por_entrenamiento([f for f in leer("e6_nodos") if int(f["pasos"]) == PASOS_E6])),
                               PIEZAS_E6[0], DECIDEN_E6, len(PIEZAS_E6)),
                  "e6r": efecto(agrupar(por_entrenamiento(leer("e6_repeticion"))), PIEZAS_E6[0], DECIDEN_E6, 1)},
        "recetas": {"e3r": efecto(recetas(e3), (None, "recetas_al_azar", "pg"), e3_recetas.TORNEOS, 3),
                    "e7_sin": efecto(recetas(e7), RECETAS_E7[3], e3_recetas.TORNEOS, len(RECETAS_E7)),
                    "e7_turno": efecto(recetas(e7), RECETAS_E7[4], e3_recetas.TORNEOS, len(RECETAS_E7)),
                    "e11": efecto(recetas(leer("e11_configuracion")), PIEZAS_E11[0], e11_configuracion.DECIDEN,
                                  len(PIEZAS_E11)),
                    "e14": efecto(recetas(largas), PIEZAS_E14[1], dos, len(PIEZAS_E14))},
        "recetas_fijo": {"e7_fijo": efecto(recetas(e7), RECETAS_E7[5], e3_recetas.TORNEOS, len(RECETAS_E7)),
                         "e14_fijo": efecto(recetas(largas), PIEZAS_E14[0], dos, len(PIEZAS_E14)),
                         "e15": efecto(recetas(leer("e15_mismo_gasto")), PIEZAS_E15[0], dos, len(PIEZAS_E15))},
        "temporada": {"e7_serie": efecto(programas, PROGRAMAS_E7[0], [""], len(PROGRAMAS_E7)),
                      "e7_dos": efecto(programas, PROGRAMAS_E7[1], [""], len(PROGRAMAS_E7)),
                      "e7_nivel": efecto(programas, PROGRAMAS_E7[2], [""], len(PROGRAMAS_E7)),
                      "e7_nodos": efecto(programas, (None, "bloques programas_al_azar", "bloques una_por_nodo"), [""], 1),
                      "e13": efecto(ligas, PIEZAS_E13[0], tuple(e13_ligas.LIGAS), len(PIEZAS_E13))}}


def quien_gana(bajo: float, alto: float) -> str:
    return "pg" if bajo > MARGEN else "azar" if alto < -MARGEN else "nada"


ESTILOS = {"pg": {"color": AZUL, "marker": "o"}, "azar": {"color": NARANJA, "marker": "s"},
           "nada": {"facecolors": "white", "edgecolors": SUAVE, "linewidths": 1.2, "marker": "o"}}


def numero(x: float) -> str:
    return f"{x:+.1f}".replace("-", "−")


def preparar(alto: float, izquierda: float, ancho: float, abajo: float, arriba: float):
    plt.rcParams.update({"font.size": 7.5, "font.family": "sans-serif", "pdf.fonttype": 42, "axes.linewidth": 0.6})
    figura = plt.figure(figsize=(ANCHO, alto))
    eje = figura.add_axes((izquierda, abajo / alto, ancho, 1 - (abajo + arriba) / alto))
    for lado in ("top", "right", "left"):
        eje.spines[lado].set_visible(False)
    eje.spines["bottom"].set_color(SUAVE)
    eje.tick_params(axis="y", length=0, pad=3)
    eje.tick_params(axis="x", length=2, width=0.6, color=SUAVE)
    eje.grid(axis="x", color="#ececec", linewidth=0.6, zorder=0)
    eje.set_axisbelow(True)
    return figura, eje


AL_MARGEN = {"textcoords": "offset points", "va": "center_baseline"}


def dibujar_comparaciones(grupos: list, textos: dict, rutas: list, izquierda: float = 0.36, ancho: float = 0.38) -> None:
    """Una fila por comparación. ``grupos`` son (título, [(nombre, (media, bajo, alto))])."""
    renglones = sum(len(filas) for _, filas in grupos) + 1.35 * len(grupos)
    figura, eje = preparar(0.66 + 0.178 * renglones, izquierda, ancho, 0.385, 0.25)
    y, marcas, vistos = 0.0, [], set()
    for titulo, filas in grupos:
        eje.annotate(titulo, (0, y), xycoords=("figure fraction", "data"), xytext=(2, 0), **AL_MARGEN, weight="bold",
                     color=TINTA)
        for nombre, (media, bajo, alto) in filas:
            y -= 1
            gana = quien_gana(bajo, alto)
            vistos.add(gana)
            color = {"pg": AZUL, "azar": NARANJA, "nada": SUAVE}[gana]
            eje.plot([bajo, alto], [y, y], color=color, linewidth=1.5, solid_capstyle="round", zorder=3)
            eje.scatter([media], [y], s=26, zorder=4, **ESTILOS[gana])
            eje.annotate(f"{numero(media)} [{numero(bajo)}, {numero(alto)}]", (1, y), xytext=(-2, 0), ha="right",
                         xycoords=("figure fraction", "data"), **AL_MARGEN, color=TINTA)
            marcas.append((y, nombre))
        y -= 1.35
    eje.axvline(0, color=SUAVE, linewidth=0.6, zorder=1)
    for x in (MARGEN, -MARGEN):
        eje.axvline(x, color=SUAVE, linewidth=0.8, linestyle=(0, (4, 3)), zorder=1)
    eje.set_yticks([m[0] for m in marcas], [m[1] for m in marcas])
    eje.set_ylim(y + 0.85, 0.6)
    eje.set_xlabel(textos["eje"])
    leyenda = [eje.scatter([], [], s=26, label=textos[g], **ESTILOS[g]) for g in ("pg", "azar", "nada") if g in vistos]
    leyenda += eje.plot([], [], color=SUAVE, linewidth=0.8, linestyle=(0, (4, 3)), label=textos["margen"])
    figura.legend(handles=leyenda, loc="upper center", ncols=4, frameon=False, handletextpad=0.4, columnspacing=1.4,
                  borderaxespad=0, bbox_to_anchor=(0.5, 1))
    guardar(figura, rutas)


def hijos(carpeta: Path) -> dict:
    """``{(grupo, calendario): ((media, bajo, alto) de la primera mitad, … de la segunda)}``, de cada 100 parejas."""
    grupos = mitades(carpeta / "e12_herencia.csv")
    return {clave: [[min(max(100 * v, 0), 100) for v in media_con_intervalo(
        [mean(mean(float(f["gana"]) for f in corrida[mitad]) for corrida in una) for una in semillas.values()],
        len(DECIDEN))] for mitad in (0, 1)] for clave, semillas in grupos.items()}


def dibujar_hijos(datos: dict, textos: dict, rutas: list) -> None:
    grupos = (("fijo", [("series", "padres"), ("series_dos_adf", "padres"), ("bloques", "padres"), ("recetas_desde_el_inicio", "padres")]),
              ("ultimo", [("recetas", "siguiente"), ("recetas", "otro")]))
    figura, eje = preparar(2.55, 0.33, 0.645, 0.385, 0.25)
    y, marcas = 0.0, []
    for titulo, claves in grupos:
        eje.annotate(textos[titulo], (0, y), xycoords=("figure fraction", "data"), xytext=(2, 0), **AL_MARGEN,
                     weight="bold", color=TINTA)
        for clave in claves:
            y -= 1.15
            for k, (media, bajo, alto) in enumerate(datos[clave]):
                donde = y + (0.17 if k == 0 else -0.17)
                eje.plot([bajo, alto], [donde, donde], color=(SUAVE, AZUL)[k], linewidth=1.5, solid_capstyle="round", zorder=3)
                eje.scatter([media], [donde], s=22, zorder=4, **(ESTILOS["nada"], ESTILOS["pg"])[k])
            marcas.append((y, textos["hijos"][clave]))
        y -= 1.3
    eje.axvline(50, color=SUAVE, linewidth=1, linestyle=(0, (5, 3)), zorder=1)
    eje.annotate(textos["sin_herencia"], (50, 0), xytext=(3, 0), **AL_MARGEN, color=SUAVE)
    eje.set_yticks([m[0] for m in marcas], [m[1] for m in marcas])
    eje.set_ylim(y + 0.65, 0.5)
    eje.set_xlim(44, 101)
    eje.set_xlabel(textos["eje_hijos"])
    leyenda = [eje.scatter([], [], s=22, label=textos["mitades"][k], **(ESTILOS["nada"], ESTILOS["pg"])[k]) for k in (0, 1)]
    figura.legend(handles=leyenda, loc="upper center", ncols=2, frameon=False, handletextpad=0.2, columnspacing=1.4,
                  borderaxespad=0, bbox_to_anchor=(0.5, 1))
    guardar(figura, rutas)


def viajante(carpeta: Path) -> dict:
    """``{(punto, gasto): {método: [(programas, media, bajo, alto)]}}``: cuánto mide la ruta arriba de la óptima, en %."""
    por_semilla = defaultdict(lambda: defaultdict(list))
    for f in leer_filas(carpeta / "e16_viajante.csv"):
        clave = f["punto"], f["gasto"], f["metodo"], int(f["hito"])
        por_semilla[clave][f["semilla"]].append(math.log(float(f["largo"]) / OPTIMO[f["instancia"]]))
    datos = defaultdict(lambda: defaultdict(list))
    for (punto, gasto, metodo, hito), semillas in sorted(por_semilla.items()):
        datos[punto, gasto][metodo].append((hito, *intervalo([mean(x) for x in semillas.values()])))
    return datos


def dibujar_viajante(datos: dict, textos: dict, rutas: list) -> None:
    """Cuatro cuadros, uno por combinación, con la misma escala."""
    plt.rcParams.update({"font.size": 7.5, "font.family": "sans-serif", "pdf.fonttype": 42, "axes.linewidth": 0.6})
    figura, ejes = plt.subplots(1, 4, figsize=(ANCHO, 2.35), sharey=True)
    figura.subplots_adjust(left=0.088, right=0.995, bottom=0.165, top=0.765, wspace=0.14)
    estilos = {"sueltos": {"color": SUAVE, "linestyle": (0, (4, 3)), "linewidth": 1},
               "azar": {"color": NARANJA, "marker": "s", "markersize": 4, "linewidth": 1.5},
               "pg": {"color": AZUL, "marker": "o", "markersize": 4.5, "linewidth": 1.5}}
    for k, (eje, (gasto, punto)) in enumerate(zip(ejes, itertools.product(("igual", "libre"), ("fijo", "ultimo")))):
        for metodo, estilo in estilos.items():
            x, media, bajo, alto = zip(*datos[punto, gasto][metodo])
            eje.plot(x, media, label=textos["metodos"][metodo], solid_capstyle="round", zorder=3, **estilo)
            if metodo != "sueltos":
                eje.vlines(x, bajo, alto, color=estilo["color"], linewidth=1, zorder=2)
        eje.set_title(f"{textos['gasto'][gasto]}\n{textos['punto'][punto]}", fontsize=7.5, color=TINTA, pad=4)
        eje.set_xscale("log")
        eje.set_yscale("log")
        eje.set_xticks([200, 500, 1000, 2000], ["200", "500", "", "2,000"], fontsize=7)
        eje.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        eje.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        eje.set_yticks([2, 5, 10, 20, 50, 100, 200], ["2", "5", "10", "20", "50", "100", "200"])
        eje.set_xlim(150, 2900)
        eje.set_ylim(1.5, 270)
        eje.tick_params(length=2, width=0.6, color=SUAVE)
        eje.tick_params(axis="y", length=0 if k else 2)
        eje.grid(axis="y", color="#ececec", linewidth=0.6, zorder=0)
        eje.set_axisbelow(True)
        for lado in ("top", "right", *(("left",) if k else ())):
            eje.spines[lado].set_visible(False)
        for lado in ("left", "bottom"):
            eje.spines[lado].set_color(SUAVE)
    ejes[0].set_ylabel(textos["eje_viajante"])
    figura.text(0.54, 0.012, textos["programas_probados"], ha="center", va="bottom")
    marcas, nombres = ejes[0].get_legend_handles_labels()
    figura.legend(marcas[::-1], nombres[::-1], loc="upper center", ncols=3, frameon=False, handletextpad=0.5,
                  columnspacing=1.6, borderaxespad=0, bbox_to_anchor=(0.54, 1))
    guardar(figura, rutas)


def dibujar_inicio(textos: dict, rutas: list) -> None:
    """Esquema, sin datos: de dónde parte cada generación."""
    plt.rcParams.update({"font.size": 7.5, "font.family": "sans-serif", "mathtext.fontset": "dejavusans", "pdf.fonttype": 42})
    alto, radio, mitad, paso = 1.72, 0.14, 0.44, 1.58  # pulgadas
    figura = plt.figure(figsize=(ANCHO, alto))
    eje = figura.add_axes((0, 0, 1, 1))
    eje.set_xlim(0, ANCHO)
    eje.set_ylim(0, alto)
    eje.axis("off")

    def solucion(x, y, n, color):
        eje.add_patch(plt.Circle((x, y), radio, facecolor="white", edgecolor=color, linewidth=1.3, zorder=3))
        eje.text(x, y, f"$S_{n}$", ha="center", va="center_baseline", color=TINTA, zorder=4)

    def flecha(desde, hasta, y, color):
        eje.annotate("", (hasta, y), (desde, y), arrowprops={
            "arrowstyle": "-|>,head_width=0.18,head_length=0.35", "linewidth": 1, "shrinkA": 0, "shrinkB": 0, "color": color})

    for titulo, y, avanza in ((textos["fijo"], 1.25, False), (textos["ultimo"], 0.42, True)):
        eje.text(0.05, y + 0.35, titulo, weight="bold", color=TINTA, va="center_baseline")
        for k in range(3):
            x = 0.22 + paso * k
            color = NARANJA if avanza and k else AZUL
            solucion(x, y, k if avanza else 0, color)
            caja = x + radio + 0.23 + mitad
            flecha(x + radio, caja - mitad, y, color)
            eje.add_patch(FancyBboxPatch((caja - mitad, y - 0.16), 2 * mitad, 0.32, facecolor="#f1f1f1", edgecolor=SUAVE,
                                         boxstyle="round,pad=0,rounding_size=0.05", linewidth=0.8, zorder=3))
            eje.text(caja, y + 0.06, f"{textos['generacion']} {k + 1}", ha="center", va="center_baseline", color=TINTA, zorder=4)
            eje.text(caja, y - 0.085, textos["programas"], ha="center", va="center_baseline", color=SUAVE, fontsize=6, zorder=4)
            if avanza:
                siguiente = x + paso
                flecha(caja + mitad, siguiente - radio, y, NARANJA)
                ultima = k == 2
                eje.text(siguiente + (radio if ultima else 0), y - 0.27, textos["mejor"], ha="right" if ultima else "center",
                         va="center_baseline", color=SUAVE, fontsize=6)
                if ultima:
                    solucion(siguiente, y, 3, NARANJA)
    guardar(figura, rutas)


def guardar(figura, rutas: list) -> None:
    for ruta in rutas:
        figura.savefig(ruta, dpi=300)
    plt.close(figura)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--idioma", choices=TEXTOS, default="en")
    p.add_argument("--carpeta", type=Path, default=e2_piezas.RESULTADOS)
    p.add_argument("--destino", type=Path, default=e2_piezas.RESULTADOS)
    a = p.parse_args()
    textos = TEXTOS[a.idioma]

    def rutas(nombre):
        return [a.destino / f"figura_{nombre}_{a.idioma}.{x}" for x in ("pdf", "png")]

    dibujar_inicio(textos, rutas("inicio"))
    dibujar_hijos(hijos(a.carpeta), textos, rutas("hijos"))
    dibujar_viajante(viajante(a.carpeta), textos, rutas("viajante"))
    datos = comparaciones(a.carpeta)
    dibujar_comparaciones([(textos["grupos"][g], [(textos["filas"][f], v) for f, v in filas.items()])
                           for g, filas in datos.items()], textos, rutas("comparaciones"))


if __name__ == "__main__":
    main()
