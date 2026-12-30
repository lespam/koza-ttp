"""Análisis de E6 a E9: variantes de ADF, herencia, cambios de turnos y diversidad.

    python -m experimentos.analisis_adf > experimentos/resultados/ADF.md

Se escribió antes de correr los experimentos finales. La regla es la misma de
``analisis.py``: cuánto más cuesta un método sin la pieza que con la pieza, desde
los mismos calendarios, contra un margen de 1 %.
"""

from __future__ import annotations

import argparse
import itertools
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from experimentos import e2_piezas, e3_recetas
from experimentos.analisis import agrupar, efecto, en_un_torneo, porcentaje, tabla
from experimentos.e6_nodos import PRACTICA
from experimentos.e8_cambios import TRAMOS
from experimentos.rapido import CASTIGO, MOVIMIENTOS, leer_filas
from experimentos.torneos import KM_POR_MILLA, TORNEOS
from programa_genetico.motor_turnos_nodos import MOVIMIENTO

# Torneos grandes en los que los programas de E6 no practicaron.
DECIDEN_E6 = tuple(t for t in ("DIV5", "MLB2016", "MLB2019", "MLB2023") if t not in PRACTICA)

# (pieza, método sin la pieza, método con la pieza)
PIEZAS_E6 = (
    ("Evolucionar los programas", "azar", "una_por_nodo"),
    ("Una población aparte por nodo", "juntas", "una_por_nodo"),
    ("Un programa distinto por movimiento", "compartida", "una_por_nodo"),
    ("Ver el cambio antes de calificarlo", "sin_informacion", "una_por_nodo"),
    ("Programas en lugar de seis números", "ajuste", "una_por_nodo"),
    ("Evolucionar en lugar de ajustar una fórmula escrita a mano", "ajuste_con_informacion", "una_por_nodo"),
)
OTRAS_E6 = (
    ("Evolucionar, contra el algoritmo de E2", "a_mano", "una_por_nodo"),
    ("La fórmula con información, contra el algoritmo de E2", "a_mano", "ajuste_con_informacion"),
    ("Descartar los cambios que no cambian nada", "a_mano", "a_mano_en_nodos"),
)
PROGRAMAS_E7 = (
    ("Evolucionar, con una ADF por serie", "series programas_al_azar", "series pg"),
    ("Evolucionar, con dos ADF", "series_dos_adf programas_al_azar", "series_dos_adf pg"),
    ("Evolucionar, con una ADF por nivel", "bloques programas_al_azar", "bloques pg"),
    ("La segunda ADF", "series pg", "series_dos_adf pg"),
    ("La PG contra sus movimientos sueltos, por serie", "series movimientos_sueltos", "series pg"),
    ("La PG contra sus movimientos sueltos, por nivel", "bloques movimientos_sueltos", "bloques pg"),
)
OTROS_PROGRAMAS_E7 = (  # agregados cuando E7 ya corría
    ("Una población aparte por ADF", "bloques juntas", "bloques una_por_nodo"),
    ("Evolucionar, con una población por ADF", "bloques programas_al_azar", "bloques una_por_nodo"),
    ("Una población por ADF, contra la PG del repositorio", "bloques pg", "bloques una_por_nodo"),
)
RECETAS_E7 = (
    ("La ADF de los turnos", "pg_sin_adf", "pg"),
    ("Que los turnos compartan la ADF", "pg_por_turno", "pg"),
    ("Heredar el calendario", "pg_desde_el_inicio", "pg"),
    ("Evolucionar, sin ADF", "recetas_al_azar_sin_adf", "pg_sin_adf"),
    ("Evolucionar, con una ADF por turno", "recetas_al_azar_por_turno", "pg_por_turno"),
    ("Evolucionar, sin heredar el calendario", "recetas_al_azar_desde_el_inicio", "pg_desde_el_inicio"),
)
OTRAS_E7 = (("Evolucionar, con una ADF compartida (E3)", "recetas_al_azar", "pg"),
            ("Heredar el calendario, sin evolucionar", "recetas_al_azar_desde_el_inicio", "recetas_al_azar"))


def comparar(costos: dict, piezas, deciden, torneos, comparaciones: int) -> str:
    """Una fila por pieza: cuánto más cuesta quitarla, en el promedio de los torneos que deciden."""
    return tabla(
        ["Pieza", "Sin ella", "Con ella", "Repeticiones", "Cuánto más cuesta quitarla", "La pieza", *torneos],
        [[pieza, f"`{sin}`", f"`{con}`", *efecto(costos, sin, con, deciden, comparaciones),
          *(porcentaje(en_un_torneo(costos, sin, con, t)) for t in torneos)]
         for pieza, sin, con in piezas if sin in costos and con in costos])


def por_entrenamiento(filas) -> list:
    """(método, entrenamiento, torneo, costo). Lo escrito a mano es igual en todos los entrenamientos."""
    separadas = [(f["variante"].rpartition("_"), f) for f in filas]
    entrenamientos = sorted({r for (_, _, r), _ in separadas if r.isdigit()}, key=int)
    datos = []
    for (metodo, _, r), f in separadas:
        nombre, repeticiones = (metodo, [r]) if r.isdigit() else (f["variante"], entrenamientos)
        datos += [(nombre, x, f["torneo"], e2_piezas.costo(f)) for x in repeticiones]
    return datos


# Valores bajo, medio y alto de cada dato que ve un nodo.
VALORES = {"avance": (0.1, 0.5, 0.9), "exito": (0.01, 0.05, 0.2), "separacion": (0.05, 0.3, 0.7),
           "lejos": (0.3, 1, 2), "series": (2, 6, 20)}


def calificacion(piezas: list, datos: dict) -> float:
    """Lo que un programa califica. El recocido toma como cero las negativas."""
    pila = []
    for x in piezas:
        if x in MOVIMIENTO.mapping and x not in datos:
            n = MOVIMIENTO.mapping[x].arity
            pila[-n:] = [MOVIMIENTO.context[x](*pila[-n:])]
        else:
            pila.append(datos[x] if x in datos else float(x))
    return max(0.0, pila[0])


def respuesta(programa: str, dato: str) -> str:
    """Qué hace la calificación cuando ``dato`` pasa de su valor bajo al alto."""
    piezas, otros = programa.split(","), [d for d in VALORES if d != dato]
    cambios = []
    for combinacion in itertools.product(*(VALORES[d] for d in otros)):
        bajo, alto = (calificacion(piezas, {**dict(zip(otros, combinacion)), dato: VALORES[dato][k]}) for k in (0, 2))
        cambios.append((alto > bajo + 1e-9) - (alto < bajo - 1e-9))
    if not any(cambios):
        return "igual"
    return "sube" if cambios.count(-1) <= len(cambios) / 10 else "baja" if cambios.count(1) <= len(cambios) / 10 else "depende"


def que_aprendieron(reglas: list, metodo: str) -> str:
    """Cuántos programas ganadores suben o bajan la calificación con cada dato."""
    programas = [f["movimientos"].split(";") for f in reglas if f["metodo"] == metodo]
    filas = []
    for dato in VALORES:
        fila = [f"`{dato}`"]
        for k in range(len(MOVIMIENTOS)):
            c = Counter(respuesta(p[k], dato) for p in programas)
            fila.append(f"baja en {c['baja']}, sube en {c['sube']}")
        filas.append(fila)
    return tabla(["Si aumenta", *(m.upper() for m in MOVIMIENTOS)], filas)


def e6(carpeta: Path) -> str:
    todas, partes = leer_filas(carpeta / "e6_nodos.csv"), []
    for pasos in sorted({int(f["pasos"]) for f in todas}):
        filas = [f for f in todas if int(f["pasos"]) == pasos]
        torneos = [t for t in TORNEOS if any(f["torneo"] == t for f in filas)]
        costos = agrupar(por_entrenamiento(filas))
        segundos = defaultdict(list)
        for f in filas:
            segundos[f["variante"].rpartition("_")[0] if f["variante"][-1].isdigit() else f["variante"]].append(
                float(f["segundos"]))
        base = sum(segundos["a_mano"]) / len(segundos["a_mano"])
        partes += [f"### {pasos:,} pasos\n\nDecide el promedio de {', '.join(DECIDEN_E6)}.\n\n"
                   + comparar(costos, PIEZAS_E6, DECIDEN_E6, torneos, len(PIEZAS_E6)),
                   "Comparaciones secundarias:\n\n" + comparar(costos, OTRAS_E6, DECIDEN_E6, torneos, 1),
                   "Tiempo contra el algoritmo de E2, con los mismos pasos:\n\n" + tabla(
                       ["Método", "Tiempo"], [[f"`{m}`", f"{sum(s) / len(s) / base:.2f}"] for m, s in segundos.items()])]
    reglas = leer_filas(carpeta / "e6_nodos_reglas.csv")
    for metodo in ("una_por_nodo", "azar") if todas and reglas else ():
        n = sum(f["metodo"] == metodo for f in reglas)
        partes.append(f"Qué hace la calificación en los {n} programas de `{metodo}` (en los demás no cambia, o depende "
                      f"de los otros datos):\n\n" + que_aprendieron(reglas, metodo))
    return "\n\n".join(partes)


def costo_en_km(f: dict) -> float:
    return float(f["km"]) + CASTIGO * KM_POR_MILLA * int(f["reglas"])


def e7(carpeta: Path) -> str:
    partes = []
    programas = leer_filas(carpeta / "e7_programas.csv")
    if programas:
        costos = agrupar((f"{f['variante']} {f['metodo']}", f["semilla"], "", costo_en_km(f)) for f in programas)
        grupos = defaultdict(list)
        for f in programas:
            grupos[f["variante"], f["metodo"]].append(f)
        partes += ["### Programas que siempre empiezan del mismo calendario\n\n"
                   + comparar(costos, PROGRAMAS_E7, [""], [], len(PROGRAMAS_E7)),
                   "Comparaciones secundarias:\n\n" + comparar(costos, OTROS_PROGRAMAS_E7, [""], [], 1),
                   tabla(["Variante", "Método", "Km, en promedio", "Corridas sin reglas rotas", "Movimientos", "Segundos"],
                         [[f"`{v}`", f"`{m}`", f"{mean(float(f['km']) for f in g):,.0f}",
                           f"{sum(f['reglas'] == '0' for f in g)} de {len(g)}",
                           *(f"{mean(float(f[c]) for f in g):,.0f}" for c in ("movimientos", "segundos"))]
                          for (v, m), g in grupos.items()])]
    nuevas = leer_filas(carpeta / "e7_recetas.csv")
    if nuevas:
        semillas = {f["semilla"] for f in nuevas}  # las recetas de E3 con esas semillas ya están corridas
        filas = nuevas + [f for f in leer_filas(carpeta / "e3_recetas.csv") if f["semilla"] in semillas]
        costos = agrupar((f["metodo"], f["semilla"], f["torneo"], costo_en_km(f)) for f in filas)
        torneos = [t for t in e3_recetas.TORNEOS if any(f["torneo"] == t for f in nuevas)]
        partes += [f"### Recetas\n\nDecide el promedio de {', '.join(torneos)}.\n\n"
                   + comparar(costos, RECETAS_E7, torneos, torneos, len(RECETAS_E7)),
                   "Comparaciones secundarias, con las mismas semillas:\n\n"
                   + comparar(costos, OTRAS_E7, torneos, torneos, 1)]
    return "\n\n".join(partes)


def e8(carpeta: Path) -> str:
    cuentas, partes = defaultdict(lambda: [0, 0]), []
    for f in leer_filas(carpeta / "e8_cambios.csv"):
        if f["torneo"] != "DIV1":
            for tipo in (f["movimiento"], "todos"):
                for k, campo in enumerate(("medidos", "mejoran")):
                    cuentas[f["rasgo"], tipo, float(f["desde"])][k] += int(f[campo])
    nombres = {"series": "Series que cambian", "turnos_entre": "Turnos entre los dos",
               "lejos": "Distancia entre los lugares (1 es la media)"}
    for rasgo, limites in TRAMOS.items() if cuentas else ():
        def chance(tipo, desde):
            medidos, mejoran = cuentas[rasgo, tipo, float(desde)]
            return f"{100 * mejoran / medidos:.2f} %" if medidos else ""
        cortes = [f"{a} o más" if b is None else f"{a} a menos de {b}" for a, b in zip(limites, (*limites[1:], None))]
        partes.append(tabla([nombres[rasgo], *MOVIMIENTOS, "todos"],
                            [[corte, *(chance(tipo, desde) for tipo in (*MOVIMIENTOS, "todos"))]
                             for corte, desde in zip(cortes, limites)]))
    if partes:
        partes.insert(0, "Cuántos cambios mejoran el calendario, de cada 100 medidos (torneos de 10 equipos o más):")
    prediccion = leer_filas(carpeta / "e8_prediccion.csv")
    if prediccion:
        partes.append("Qué tan bien se distinguen los cambios que mejoran (área bajo la curva: 0.5 es adivinar y 1 es "
                      "acertar siempre):\n\n" + tabla(
                          ["Torneo", "Cambios de prueba", "Mejoran", "Con todo", "Solo series", "Solo turnos entre los dos",
                           "Solo distancia"],
                          [[f["torneo"], f"{int(f['cambios_de_prueba']):,}", f"{int(f['mejoran']):,}",
                            *(f"{float(f[c]):.2f}" for c in ("area_con_todo", "area_series", "area_turnos_entre",
                                                             "area_lejos"))] for f in prediccion]))
    return "\n\n".join(partes)


def e9(carpeta: Path) -> str:
    grupos = defaultdict(list)
    for f in leer_filas(carpeta / "e9_diversidad.csv"):
        g, n = int(f["generacion"]), int(f["recetas"])
        tramo = "La primera" if g == 0 else "2 a 5" if g < 5 else "6 a 10" if g < 10 else "11 en adelante"
        distintas, resultados, mejoran = (int(f[c]) for c in ("distintas", "resultados", "mejoran"))
        grupos[tramo, f["metodo"]].append((distintas / n, resultados / n, mejoran / n, resultados == 1,
                                           float(f["movimientos"]) / 100))
    if not grupos:
        return ""
    return "De cada 100 recetas de una generación, en promedio:\n\n" + tabla(
        ["Generación", "Método", "Programas distintos", "Resultados distintos", "Mejoran el calendario",
         "Generaciones en que todas dan lo mismo, de cada 100", "Movimientos por receta"],
        [[tramo, f"`{metodo}`", *(f"{100 * mean(x):,.0f}" for x in zip(*grupos[tramo, metodo]))]
         for tramo, metodo in sorted(grupos, key=lambda c: ("La primera", "2 a 5", "6 a 10", "11 en adelante").index(c[0]))])


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--carpeta", type=Path, default=e2_piezas.RESULTADOS)
    a = p.parse_args()
    for titulo, analizar in (("E6. Una ADF por nodo del recocido", e6), ("E7. Qué ADF y qué se hereda", e7),
                             ("E8. Qué tienen los cambios que mejoran", e8),
                             ("E9. Cuánta diversidad conserva la PG de recetas", e9)):
        texto = analizar(a.carpeta)
        if texto:
            print(f"## {titulo}\n\n{texto}\n")


if __name__ == "__main__":
    main()
