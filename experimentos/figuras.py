"""Figura principal del artículo: ¿cuánto empeora el resultado al quitar cada pieza?

    python -m experimentos.figuras --idioma en
    python -m experimentos.figuras --idioma en --grupos Movimientos Aceptación --destino <carpeta>

Usa los mismos cálculos que ``analisis.py``. Cada renglón es una pieza: el punto
grande es el promedio con su intervalo de confianza, y los puntos chicos de abajo
son los torneos. La línea punteada es el margen de 1 %.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from experimentos import e2_piezas, e3_recetas
from experimentos.analisis import GRANDES, MARGEN, NUEVOS, agrupar, conclusion, diferencias, en_un_torneo, intervalo
from experimentos.rapido import CASTIGO, leer_filas
from experimentos.torneos import KM_POR_MILLA

ANCHO, ALTO = 4.8, 3.05  # pulgadas. El ancho es el del texto en la plantilla de MISTA (LNCS)
GRUPOS = ("Movimientos", "Aceptación", "Evolución")
TINTA, SUAVE, GRIS, AZUL = "#191919", "#666666", "#b5b5b5", "#2370cd"
TEXTOS = {
    "es": {
        "Movimientos": ("Movimientos", {
            "sin_kempe": "Cadenas de Kempe", "sin_equipos": "Intercambio parcial de equipos",
            "sin_kempe_ni_equipos": "Los dos anteriores", "sin_turnos": "Intercambio de rondas",
            "sin_sede": "Cambio de sede"}),
        "Aceptación": ("Regla de aceptación", {
            "solo_si_no_empeora": "Aceptar empeoramientos", "temperatura_fija": "Bajar la temperatura",
            "enfriamiento_original": "Ajustar la temperatura",
            "regla_pg_del_repositorio": "Ajuste contra regla de la PG"}),
        "Evolución": ("Evolución", {
            "calendarios": "Evolucionar calendarios", "recetas": "Evolucionar recetas",
            "temperatura": "Evolucionar la temperatura"}),
        "eje": "Aumento del costo al quitar la pieza (%)", "margen": "margen de 1 %",
        "ayuda": "ayuda", "no ayuda": "no ayuda", "sin conclusión": "sin conclusión", "torneo": "un torneo"},
    "en": {
        "Movimientos": ("Moves", {
            "sin_kempe": "Kempe chains", "sin_equipos": "Partial team swap",
            "sin_kempe_ni_equipos": "Both of the above", "sin_turnos": "Round swap", "sin_sede": "Home-away swap"}),
        "Aceptación": ("Acceptance rule", {
            "solo_si_no_empeora": "Accepting worse schedules", "temperatura_fija": "Cooling",
            "enfriamiento_original": "Tuning (vs. earlier cooling)",
            "regla_pg_del_repositorio": "Tuning (vs. earlier GP rule)"}),
        "Evolución": ("Evolution", {
            "calendarios": "Evolving schedules", "recetas": "Evolving move recipes",
            "temperatura": "Evolving the temperature rule"}),
        "eje": "Increase in cost without the component (%)", "margen": "1% margin",
        "ayuda": "helps", "no ayuda": "does not help", "sin conclusión": "inconclusive", "torneo": "one instance"},
}


def efectos(carpeta: Path, pasos: int) -> dict:
    """``{grupo: {pieza: (media, bajo, alto, [efecto en cada torneo])}}``, en %."""
    def efecto(costos, sin, con, torneos, comparaciones):
        d = diferencias(costos, sin, con, torneos)
        por_torneo = [100 * math.expm1(en_un_torneo(costos, sin, con, t)) for t in torneos]
        return *intervalo(d.values(), comparaciones), por_torneo

    e2 = agrupar((f["variante"], f["inicio"], f["torneo"], e2_piezas.costo(f))
                 for f in leer_filas(carpeta / "e2.csv") if int(f["pasos"]) == pasos)
    piezas = [v for v in e2_piezas.VARIANTES if v != "completo"]
    filas = [f for f in leer_filas(carpeta / "e1_corridas.csv") if int(f["equipos"]) >= 10]
    e1 = agrupar((m, f["semilla"], f"{f['equipos']} × {f['dias']}", float(f[c])) for f in filas
                 for m, c in (("pg", "km_final"), ("azar", "km_azar")))
    recetas = agrupar((f["metodo"], f["semilla"], f["torneo"],
                       float(f["km"]) + CASTIGO * KM_POR_MILLA * int(f["reglas"]))
                      for f in leer_filas(carpeta / "e3_recetas.csv"))
    reglas = agrupar((metodo, semilla, f["torneo"], e2_piezas.costo(f))
                     for f in leer_filas(carpeta / "e3_temperatura.csv")
                     for metodo, _, semilla in [f["variante"].rpartition("_")] if semilla.isdigit())
    return {
        "e2": {v: efecto(e2, v, "completo", GRANDES, len(piezas)) for v in piezas},
        "Evolución": {
            "calendarios": efecto(e1, "azar", "pg", sorted({f"{f['equipos']} × {f['dias']}" for f in filas}), 3),
            "recetas": efecto(recetas, "recetas_al_azar", "pg", e3_recetas.TORNEOS, 3),
            "temperatura": efecto(reglas, "arboles_al_azar", "pg", NUEVOS, 3)}}


def dibujar(datos: dict, idioma: str, rutas: list, grupos: tuple = GRUPOS) -> None:
    textos = TEXTOS[idioma]
    numero = (lambda x: f"{x:+.1f}".replace("-", "−"))
    plt.rcParams.update({"font.size": 7.5, "font.family": "sans-serif", "pdf.fonttype": 42, "axes.linewidth": 0.6})
    renglones = (lambda cuales: sum(len(textos[g][1]) + 1.4 for g in cuales))
    alto = 0.635 + (ALTO - 0.635) * renglones(grupos) / renglones(GRUPOS)  # 0.635: el eje y la leyenda
    figura = plt.figure(figsize=(ANCHO, alto))
    abajo, arriba = 0.385 / alto, 0.25 / alto  # espacio para el eje y para la leyenda
    eje = figura.add_axes((0.365, abajo, 0.355, 1 - abajo - arriba))  # izquierda: nombres; derecha: números
    al_margen = {"textcoords": "offset points", "va": "center_baseline"}
    y, marcas, vistos = 0.0, [], set()
    for grupo in grupos:
        titulo, nombres = textos[grupo]
        eje.annotate(titulo, (0, y), xycoords=("figure fraction", "data"), xytext=(2, 0), **al_margen,
                     weight="bold", color=TINTA)
        for clave, nombre in nombres.items():
            y -= 1
            media, bajo, alto, torneos = datos["e2" if grupo != "Evolución" else grupo][clave]
            resultado = conclusion(bajo, alto)
            vistos.add(resultado)
            color = AZUL if resultado == "ayuda" else SUAVE
            eje.scatter(torneos, [y - 0.33] * len(torneos), s=6, color=GRIS, linewidths=0, zorder=2)
            eje.plot([bajo, alto], [y, y], color=color, linewidth=1.5, solid_capstyle="round", zorder=3)
            eje.scatter([media], [y], s=26, zorder=4, linewidths=1.2, edgecolors=color,
                        color="white" if resultado == "sin conclusión" else color)
            eje.annotate(f"{numero(media)} [{numero(bajo)}, {numero(alto)}]", (1, y), xytext=(-2, 0), ha="right",
                         xycoords=("figure fraction", "data"), **al_margen, color=TINTA)
            marcas.append((y, nombre))
        y -= 1.4
    eje.axvline(0, color=SUAVE, linewidth=0.6, zorder=1)
    eje.axvline(MARGEN, color=SUAVE, linewidth=1, linestyle=(0, (5, 3)), zorder=1)
    eje.annotate(textos["margen"], (MARGEN, 0), xytext=(3, 0), **al_margen, color=SUAVE)
    eje.set_yticks([m[0] for m in marcas], [m[1] for m in marcas])
    eje.set_ylim(y + 0.9, 0.7)
    eje.tick_params(axis="y", length=0, pad=3)
    eje.tick_params(axis="x", length=2, width=0.6, color=SUAVE)
    eje.set_xlabel(textos["eje"])
    eje.grid(axis="x", color="#ececec", linewidth=0.6, zorder=0)
    eje.set_axisbelow(True)
    for lado in ("top", "right", "left"):
        eje.spines[lado].set_visible(False)
    eje.spines["bottom"].set_color(SUAVE)
    estilos = {"ayuda": {"color": AZUL}, "no ayuda": {"color": SUAVE},
               "sin conclusión": {"facecolors": "white", "edgecolors": SUAVE, "linewidths": 1.2}}
    leyenda = [eje.scatter([], [], s=26, label=textos[r], **estilo) for r, estilo in estilos.items() if r in vistos]
    leyenda.append(eje.scatter([], [], s=6, color=GRIS, label=textos["torneo"]))
    figura.legend(handles=leyenda, loc="upper center", ncols=4, frameon=False, handletextpad=0.2, columnspacing=1.2,
                  borderaxespad=0, bbox_to_anchor=(0.5, 1))
    for ruta in rutas:
        figura.savefig(ruta, dpi=300)
    plt.close(figura)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--idioma", choices=TEXTOS, default="en")
    p.add_argument("--pasos", type=int, default=20_000_000)
    p.add_argument("--carpeta", type=Path, default=e2_piezas.RESULTADOS)
    p.add_argument("--destino", type=Path, default=e2_piezas.RESULTADOS)
    p.add_argument("--grupos", nargs="+", choices=GRUPOS, default=GRUPOS)
    a = p.parse_args()
    nombre = a.destino / f"figura_piezas_{a.idioma}"
    dibujar(efectos(a.carpeta, a.pasos), a.idioma, [f"{nombre}.pdf", f"{nombre}.png"], tuple(a.grupos))


if __name__ == "__main__":
    main()
