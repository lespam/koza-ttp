"""Análisis de E1, E2 y E3. Se escribió antes de correr los experimentos finales.

    python -m experimentos.analisis > experimentos/resultados/RESUMEN.md

Siempre es la misma pregunta: ¿cuánto empeora el resultado al quitar una pieza?
En E1 y E3 la pieza es la evolución, y el control gasta lo mismo sin evolucionar.

1. En cada torneo se compara el costo sin la pieza con el costo con la pieza,
   desde el mismo calendario inicial. Se usa el logaritmo del cociente.
2. Cada repetición aporta un solo número: el promedio de sus torneos.
3. El intervalo de confianza de esos números usa la t de Student. Con varias
   comparaciones se corrige con Bonferroni: 95 % de confianza para todas a la vez.
4. Si todo el intervalo está arriba de 1 %, la pieza ayuda. Si todo está debajo
   de 1 %, no ayuda. Si el intervalo contiene 1 %, no hay conclusión.
"""

from __future__ import annotations

import argparse
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, stdev

from scipy import stats

from experimentos import e1_operadores, e2_piezas, e3_recetas, e3_temperatura
from experimentos.rapido import CASTIGO, leer_filas
from experimentos.torneos import KM_POR_MILLA, OFICIAL, PUBLICADO, TORNEOS

MARGEN = 1.0  # en %: una diferencia menor no cambia una decisión práctica
GRANDES = tuple(t for t in TORNEOS if t != "DIV1")  # 10 equipos o más
NUEVOS = tuple(t for t in GRANDES if t not in e3_temperatura.PRACTICA)  # la regla no practicó en ellos


# ----------------------------------------------------------------------
# Cálculos
# ----------------------------------------------------------------------
def agrupar(datos) -> dict:
    """``{método: {repetición: {torneo: promedio de ln(costo)}}}``"""
    listas = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for metodo, repeticion, torneo, costo in datos:
        listas[metodo][repeticion][torneo].append(math.log(costo))
    return {m: {r: {t: mean(x) for t, x in por_torneo.items()} for r, por_torneo in reps.items()}
            for m, reps in listas.items()}


def diferencias(costos: dict, sin: str, con: str, torneos) -> dict:
    """``{repetición: promedio en los torneos de ln(costo sin la pieza / costo con la pieza)}``

    Solo usa las repeticiones completas. La tabla muestra cuántas son.
    """
    return {r: mean(costos[sin][r][t] - costos[con][r][t] for t in torneos) for r in costos[con]
            if torneos and all(t in costos[m].get(r, {}) for m in (sin, con) for t in torneos)}


def media_con_intervalo(valores, comparaciones: int = 1) -> tuple:
    """(media, límite bajo, límite alto)"""
    x = list(valores)
    m = mean(x)
    ancho = stats.t.ppf(1 - 0.05 / comparaciones / 2, len(x) - 1) * stdev(x) / math.sqrt(len(x))
    return m, m - ancho, m + ancho


def intervalo(valores, comparaciones: int = 1) -> tuple:
    """(media, límite bajo, límite alto) en %, a partir de diferencias de logaritmos."""
    return tuple(100 * math.expm1(v) for v in media_con_intervalo(valores, comparaciones))


def conclusion(bajo: float, alto: float) -> str:
    return "ayuda" if bajo > MARGEN else "no ayuda" if alto < MARGEN else "sin conclusión"


# ----------------------------------------------------------------------
# Tablas
# ----------------------------------------------------------------------
def tabla(encabezado, filas) -> str:
    renglones = [encabezado, ["---"] * len(encabezado), *filas]
    return "\n".join("| " + " | ".join(str(x) for x in r) + " |" for r in renglones)


def efecto(costos: dict, sin: str, con: str, torneos, comparaciones: int = 1) -> list:
    """Columnas: repeticiones, efecto con su intervalo y conclusión."""
    d = diferencias(costos, sin, con, torneos)
    if len(d) < 2:
        return [len(d), "faltan corridas", ""]
    media, bajo, alto = intervalo(d.values(), comparaciones)
    return [len(d), f"{media:+.2f} % ({bajo:+.2f} a {alto:+.2f})", conclusion(bajo, alto)]


def en_un_torneo(costos: dict, sin: str, con: str, torneo: str) -> float:
    """Promedio de ln(costo sin la pieza / costo con la pieza) en ese torneo."""
    d = diferencias(costos, sin, con, [torneo])
    return mean(d.values()) if d else math.nan


def porcentaje(logaritmo: float) -> str:
    return "" if math.isnan(logaritmo) else f"{100 * math.expm1(logaritmo):+.1f} %"


def comparar_pg(costos: dict, principal: str, deciden, torneos, comparaciones: int = 3) -> str:
    """¿Cuánto cuesta cada control contra la PG? Decide el promedio de los torneos ``deciden``.

    El control principal se corrige por los tres niveles de la PG: calendario, receta y temperatura.
    """
    controles = [principal, *(m for m in costos if m not in ("pg", principal))]
    return f"Decide el promedio de {', '.join(deciden)}.\n\n" + tabla(
        ["Control", "Repeticiones", "Control contra PG", "La PG", *torneos],
        [[m, *efecto(costos, m, "pg", deciden, comparaciones if m == principal else 1),
          *(porcentaje(en_un_torneo(costos, m, "pg", t)) for t in torneos)] for m in controles])


def e1(carpeta: Path) -> str:
    filas, partes = leer_filas(carpeta / "e1_corridas.csv"), []
    formula = leer_filas(carpeta / "e1_formula.csv")
    if formula:
        partes.append("Hijos válidos de dos calendarios independientes, contados en todos los cortes:\n\n" + tabla(
            ["Equipos × días", "Pares", "Contados", "Error estándar", "Fórmula"],
            [[f"{f['equipos']} × {f['dias']}", f["pares"], f"{float(f['proporcion']):.6f}",
              f"{float(f['error_estandar']):.6f}", f"{float(f['formula_independientes']):.6f}"] for f in formula]))
    if filas:
        grupos = defaultdict(list)
        for f in filas:
            grupos[int(f["equipos"]), int(f["dias"])].append(f)

        def total(grupo, campo):
            return sum(int(f[campo]) for f in grupo)

        renglones = []
        for (n, dias), g in sorted(grupos.items()):
            iguales, independientes = (f(n, dias) for f in (e1_operadores.prob_padres_iguales,
                                                            e1_operadores.prob_padres_independientes))
            distintos = total(g, "distintos_hijos")
            renglones.append([
                f"{n} × {dias}", len(g), sum(int(f["generacion_del_mejor"]) == 0 for f in g),
                f"{total(g, 'iguales_validos')} de {total(g, 'iguales_hijos')} "
                f"({total(g, 'iguales_hijos') * iguales:.0f} según la fórmula)",
                f"{total(g, 'distintos_validos')} de {distintos} (entre {distintos * independientes:.0f} "
                f"y {distintos * iguales:.0f} según las fórmulas)", total(g, "hijos_que_mejoran"),
                f"{total(g, 'mutaciones_validas')} de {total(g, 'mutaciones')}",
                total(g, "mutaciones_validas_con_otra_distancia")])
        partes.append("Corridas completas del algoritmo de la tesis:\n\n" + tabla(
            ["Equipos × días", "Corridas", "Mejor en la generación 0", "Hijos válidos, padres iguales",
             "Hijos válidos, padres distintos", "Hijos que mejoran", "Mutaciones válidas", "Con otra distancia"],
            renglones))
        costos = agrupar((m, f["semilla"], f"{f['equipos']} × {f['dias']}", float(f[c])) for f in filas
                         for m, c in (("pg", "km_final"), ("calendarios_al_azar", "km_azar")))
        tamanos = {f"{n} × {d}": n for n, d in sorted(grupos)}
        partes.append("### Valor de evolucionar calendarios\n\n" + comparar_pg(
            costos, "calendarios_al_azar", [t for t, n in tamanos.items() if n >= 10], tamanos))
    return "\n\n".join(partes)


def e2(carpeta: Path) -> str:
    todas, partes = leer_filas(carpeta / "e2.csv"), []
    piezas = [v for v in e2_piezas.VARIANTES if v != "completo"]
    for pasos in sorted({int(f["pasos"]) for f in todas}, reverse=True):
        filas = [f for f in todas if int(f["pasos"]) == pasos]
        costos = agrupar((f["variante"], f["inicio"], f["torneo"], e2_piezas.costo(f)) for f in filas)
        medias = {(v, t): en_un_torneo(costos, v, "completo", t) for v in piezas for t in TORNEOS}
        partes.append(f"### {pasos:,} pasos\n\nCuánto empeora el costo contra el algoritmo completo:\n\n" + tabla(
            ["Variante", "Repeticiones", "10 equipos o más", "La pieza", *TORNEOS],
            [[v, *efecto(costos, v, "completo", GRANDES, len(piezas)), *(porcentaje(medias[v, t]) for t in TORNEOS)]
             for v in piezas]))

        juntas, kempe, equipos = (diferencias(costos, v, "completo", GRANDES)
                                  for v in ("sin_kempe_ni_equipos", "sin_kempe", "sin_equipos"))
        extra = [juntas[r] - kempe[r] - equipos[r] for r in juntas if r in kempe and r in equipos]
        if len(extra) > 1:
            media, bajo, alto = intervalo(extra)
            partes.append(f"Quitar Kempe y equipos a la vez empeora {media:+.2f} % ({bajo:+.2f} a {alto:+.2f}) más "
                          "que la suma de quitar cada uno.")
        publicos, reales = ([mean(medias[v, t] for t in grupo) for v in piezas]
                            for grupo in ([t for t in GRANDES if t in PUBLICADO], OFICIAL))
        partes.append("Orden de las piezas en torneos públicos contra torneos de MLB: tau de Kendall = "
                      f"{stats.kendalltau(publicos, reales).statistic:.2f}.")

        segundos, validas, corridas = Counter(), Counter(), Counter()
        for f in filas:
            segundos[f["variante"]] += float(f["segundos"])
            validas[f["variante"]] += f["reglas"] == "0"
            corridas[f["variante"]] += 1
        partes.append(tabla(["Variante", "Corridas sin reglas rotas", "Tiempo contra el completo"],
                            [[v, f"{validas[v]} de {corridas[v]}",
                              f"{segundos[v] / corridas[v] / (segundos['completo'] / corridas['completo']):.2f}"]
                             for v in e2_piezas.VARIANTES if corridas[v]]))

        renglones = []
        for t, referencia in {**PUBLICADO, **OFICIAL}.items():
            x = [float(f["distancia"]) for f in filas
                 if (f["variante"], f["torneo"], f["reglas"]) == ("completo", t, "0")]
            if x:
                renglones.append([t, len(x), f"{mean(x):,.0f}", f"{min(x):,.0f}", f"{referencia:,}",
                                  f"{100 * (mean(x) / referencia - 1):+.1f} %"])
        partes.append("Algoritmo completo contra Moody (2010) o el calendario oficial, en millas:\n\n" + tabla(
            ["Torneo", "Corridas válidas", "Media", "Mejor", "Referencia", "Media contra referencia"], renglones))
    return "\n\n".join(partes)


def e3(carpeta: Path) -> str:
    partes = []
    for ruta in sorted(carpeta.glob("e3_recetas*.csv")):
        filas = leer_filas(ruta)
        costos = agrupar((f["metodo"], f["semilla"], f["torneo"],
                          float(f["km"]) + CASTIGO * KM_POR_MILLA * int(f["reglas"])) for f in filas)
        torneos = [t for t in e3_recetas.TORNEOS if any(f["torneo"] == t for f in filas)]
        partes.append(f"### Recetas ({ruta.stem})\n\n"
                      + comparar_pg(costos, "recetas_al_azar", torneos, torneos, comparaciones(ruta)))
    for ruta in sorted(carpeta.glob("e3_temperatura*.csv")):
        if ruta.stem.endswith("_reglas"):
            continue
        datos = []
        filas = leer_filas(ruta)
        separadas = [(f["variante"].rpartition("_"), f) for f in filas]
        entrenamientos = sorted({r for (_, _, r), _ in separadas if r.isdigit()}, key=int)
        for (metodo, _, r), f in separadas:
            if r.isdigit():
                datos.append((metodo, r, f["torneo"], e2_piezas.costo(f)))
            else:  # las reglas del repositorio no se entrenan: son las mismas en cada repetición
                datos += [(f["variante"], x, f["torneo"], e2_piezas.costo(f)) for x in entrenamientos]
        partes.append(f"### Regla de temperatura ({ruta.stem})\n\n"
                      + comparar_pg(agrupar(datos), "arboles_al_azar", NUEVOS, TORNEOS, comparaciones(ruta)))
    return "\n\n".join(partes)


def comparaciones(ruta: Path) -> int:
    """Los tres niveles de la PG comparten la corrección. Los archivos con más presupuesto son secundarios."""
    return 3 if ruta.stem in ("e3_recetas", "e3_temperatura") else 1


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--carpeta", type=Path, default=e2_piezas.RESULTADOS)
    a = p.parse_args()
    for titulo, analizar in (("E1. Operadores de la tesis", e1), ("E2. Piezas del recocido", e2),
                             ("E3. Valor de la evolución", e3)):
        texto = analizar(a.carpeta)
        if texto:
            print(f"## {titulo}\n\n{texto}\n")


if __name__ == "__main__":
    main()
