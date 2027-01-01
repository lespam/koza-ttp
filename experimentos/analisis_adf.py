"""Análisis de E6 a E15: variantes de ADF, herencia, cambios de turnos, diversidad y configuración de la PG.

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

from experimentos import e2_piezas, e3_recetas, e10_terminales, e11_configuracion, e12_herencia, e13_ligas
from experimentos.analisis import (NUEVOS, agrupar, diferencias, efecto, en_un_torneo, media_con_intervalo, porcentaje,
                                   tabla)
from experimentos.e6_nodos import PRACTICA, con_el_tiempo_de, metodo_de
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
            ("Heredar el calendario, sin evolucionar", "recetas_al_azar_desde_el_inicio", "recetas_al_azar"),
            ("Heredar la receta y el calendario", "recetas_al_azar_desde_el_inicio", "pg"))
PIEZAS_E10 = (
    ("Evolucionar, con más datos", "arboles_al_azar_mas_datos", "pg_mas_datos"),
    ("Los datos nuevos, en la PG", "pg", "pg_mas_datos"),
    ("Los datos nuevos, en los árboles al azar", "arboles_al_azar", "arboles_al_azar_mas_datos"),
    ("Los datos nuevos, en el barrido", "ajuste", "ajuste_mas_datos"),
    ("Evolucionar en lugar de ajustar la fórmula, con más datos", "ajuste_mas_datos", "pg_mas_datos"),
    ("La PG con más datos, contra el barrido de dos números", "ajuste", "pg_mas_datos"),
)
PIEZAS_E11 = (
    ("Evolucionar, con los números ajustados", "recetas_al_azar_ajustadas", "pg_ajustada"),
    ("Ajustar los números de la PG", "pg", "pg_ajustada"),
    ("Ajustar los números de las recetas al azar", "recetas_al_azar", "recetas_al_azar_ajustadas"),
    ("La PG ajustada, contra recetas al azar sin ajustar", "recetas_al_azar", "pg_ajustada"),
)

PIEZAS_E13 = (
    ("Evolucionar, con una ADF por serie", "programas_al_azar", "pg"),
    ("La PG contra sus movimientos sueltos", "movimientos_sueltos", "pg"),
)
PIEZAS_E14 = (
    ("Evolucionar, siempre desde el inicio", "recetas_al_azar_desde_el_inicio", "pg_desde_el_inicio"),
    ("Evolucionar, desde el último calendario", "recetas_al_azar", "pg"),
)
PIEZAS_E15 = (
    ("Evolucionar, con la misma cantidad de movimientos en cada receta", "recetas_al_azar_mismo_gasto", "pg_mismo_gasto"),
)
OTRAS_E15 = (("La PG, contra el recocido de E3", "recocido", "pg_mismo_gasto"),)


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
    mismo_tiempo = leer_filas(carpeta / "e6_nodos_mismo_tiempo.csv")
    for pasos in sorted({int(f["pasos"]) for f in todas}):
        filas = [f for f in todas if int(f["pasos"]) == pasos]
        torneos = [t for t in TORNEOS if any(f["torneo"] == t for f in filas)]
        costos = agrupar(por_entrenamiento(filas + mismo_tiempo))
        segundos = defaultdict(list)
        for f in filas:
            segundos[metodo_de(f["variante"])].append(float(f["segundos"]))
        base = sum(segundos["a_mano"]) / len(segundos["a_mano"])
        partes += [f"### {pasos:,} pasos\n\nDecide el promedio de {', '.join(DECIDEN_E6)}.\n\n"
                   + comparar(costos, PIEZAS_E6, DECIDEN_E6, torneos, len(PIEZAS_E6)),
                   "Comparaciones secundarias:\n\n" + comparar(costos, OTRAS_E6, DECIDEN_E6, torneos, 1),
                   "Tiempo contra el algoritmo de E2, con los mismos pasos:\n\n" + tabla(
                       ["Método", "Tiempo"], [[f"`{m}`", f"{sum(s) / len(s) / base:.2f}"] for m, s in segundos.items()])]
        if mismo_tiempo:
            partes.append("Con el mismo tiempo (comprobación agregada después de ver los resultados):\n\n" + comparar(
                costos, [(pieza, con_el_tiempo_de(m, pasos), m) for pieza, _, m in OTRAS_E6[:2]], DECIDEN_E6, torneos, 1))
    repeticion = leer_filas(carpeta / "e6_repeticion.csv")
    if repeticion:
        partes.append("### Repetición de H8\n\nOtros entrenamientos y otros calendarios de prueba (agregada después de "
                      "ver los resultados).\n\n"
                      + comparar(agrupar(por_entrenamiento(repeticion)), PIEZAS_E6[:1], DECIDEN_E6, TORNEOS, 1))
    reglas = leer_filas(carpeta / "e6_nodos_reglas.csv")
    for metodo in ("una_por_nodo", "azar") if todas and reglas else ():
        n = sum(f["metodo"] == metodo for f in reglas)
        partes.append(f"Qué hace la calificación en los {n} programas de `{metodo}` (en los demás no cambia, o depende "
                      f"de los otros datos):\n\n" + que_aprendieron(reglas, metodo))
    return "\n\n".join(partes)


def costo_en_km(f: dict) -> float:
    return float(f["km"]) + CASTIGO * KM_POR_MILLA * int(f["reglas"])


def costos_de_programas(filas: list) -> dict:
    return agrupar((f"{f['variante']} {f['metodo']}", f["semilla"], "", costo_en_km(f)) for f in filas)


def con_menos_programas(carpeta: Path) -> str:
    """Cuánto más cuestan los programas al azar, según cuántos programas prueba la PG."""
    renglones = []
    for ruta in (*carpeta.glob("e7_programas_*.csv"), carpeta / "e7_programas.csv"):
        filas = leer_filas(ruta)
        costos = costos_de_programas(filas)
        renglones.append((mean(int(f["programas"]) for f in filas if f["metodo"] == "pg"),
                          [efecto(costos, sin, con, [""])[1] for _, sin, con in PROGRAMAS_E7[:3]]))
    return tabla(["Programas que prueba la PG", *(pieza for pieza, *_ in PROGRAMAS_E7[:3])],
                 [[f"{n:,.0f}", *efectos] for n, efectos in sorted(renglones)])


def e7(carpeta: Path) -> str:
    partes = []
    programas = leer_filas(carpeta / "e7_programas.csv")
    if programas:
        costos = costos_de_programas(programas)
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
                          for (v, m), g in grupos.items()]),
                   "Cuánto más cuestan los programas al azar si la PG prueba menos programas (comprobación agregada "
                   "después de ver los resultados):\n\n" + con_menos_programas(carpeta)]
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


def e10(carpeta: Path) -> str:
    nuevas = leer_filas(carpeta / "e10_terminales.csv")
    if not nuevas:
        return ""
    # Cada entrenamiento de E10 se compara con el mismo entrenamiento de E3.
    reglas = {r for f in nuevas if (r := f["variante"].rpartition("_")[2]).isdigit()}
    costos = agrupar(por_entrenamiento([f for f in leer_filas(carpeta / "e3_temperatura.csv") + nuevas
                                        if f["variante"].rpartition("_")[2] in reglas]))
    ganadoras = leer_filas(carpeta / "e10_terminales_reglas.csv")
    metodos = e10_terminales.METODOS[:2]
    return "\n\n".join((
        f"Decide el promedio de {', '.join(NUEVOS)}.\n\n" + comparar(costos, PIEZAS_E10, NUEVOS, TORNEOS, len(PIEZAS_E10)),
        "Cuántas reglas ganadoras usan cada dato:\n\n" + tabla(
            ["Dato", *(f"`{m}`" for m in metodos)],
            [[f"`{dato}`", *(f"{sum(dato in f['regla'].split() for f in g)} de {len(g)}"
                             for g in ([f for f in ganadoras if f["metodo"] == m] for m in metodos))]
             for dato in e10_terminales.PSET.arguments])))


def e11(carpeta: Path) -> str:
    nuevas, barrido = (leer_filas(carpeta / f"e11_{x}.csv") for x in ("configuracion", "barrido"))
    if not nuevas:
        return ""
    # Cada corrida se compara con la de E3 que empieza del mismo calendario.
    costos = agrupar((f["metodo"], f["semilla"], f["torneo"], costo_en_km(f))
                     for f in nuevas + leer_filas(carpeta / "e3_recetas.csv"))
    deciden, numeros = e11_configuracion.DECIDEN, e11_configuracion.NUMEROS
    elegidas = [("pg", e11_configuracion.REPOSITORIO)] + [
        (m, next(f for f in nuevas if f["metodo"] == m)) for m in e11_configuracion.METODOS]
    primera = agrupar((f"{f['metodo']} {f['configuracion']}", f["torneo"], "", costo_en_km(f)) for f in barrido
                      if int(f["semilla"]) == e11_configuracion.CALENDARIO)
    renglones = []
    for m in e11_configuracion.METODOS:
        contra = sorted(mean(diferencias(primera, c, f"{m} 0", [""]).values()) for c in primera if c.split()[0] == m)
        renglones.append([f"`{m}`", len(contra), *(porcentaje(contra[k]) for k in (0, len(contra) // 2, -1))])
    return "\n\n".join((
        f"Decide el promedio de {', '.join(deciden)}.\n\n" + comparar(costos, PIEZAS_E11, deciden, deciden, len(PIEZAS_E11)),
        "Los números que eligió el barrido:\n\n" + tabla(
            ["Método", *(f"`{n}`" for n in numeros)],
            [[f"`{m}`", *(f.get(n) or "no lo usa" for n in numeros)] for m, f in elegidas]),
        "Cuánto cambia el costo con otros números, en los dos primeros calendarios del barrido, contra los del "
        "repositorio:\n\n" + tabla(["Método", "Configuraciones", "La mejor", "La de en medio", "La peor"], renglones)))


def mitades(ruta: Path) -> dict:
    """{(grupo, calendario): {semilla: [(filas de la primera mitad, filas de la segunda) de cada corrida]}}."""
    corridas, grupos = defaultdict(list), defaultdict(lambda: defaultdict(list))
    for f in leer_filas(ruta):
        corridas[f["grupo"], f["calendario"], f["semilla"], f["torneo"]].append(f)
    for (grupo, donde, semilla, _), filas in corridas.items():
        a_la_mitad = max(int(f["generacion"]) for f in filas) / 2
        grupos[grupo, donde][semilla].append(
            [[f for f in filas if (int(f["generacion"]) > a_la_mitad) == x] for x in (False, True)])
    return grupos


def e12(carpeta: Path) -> str:
    grupos, empates = mitades(carpeta / "e12_herencia.csv"), mitades(carpeta / "e12_empates.csv")
    if not grupos:
        return ""

    def por_semilla(corridas, datos):
        """Una fila por semilla: el promedio de sus corridas. ``datos`` son (mitad, dato)."""
        return [[mean(mean(float(f[dato]) for f in c[mitad]) for c in una) for mitad, dato in datos]
                for una in corridas.values()]

    def de_cada_100(valores):
        return "{:.0f} ({:.0f} a {:.0f})".format(
            *(min(max(100 * v, 0), 100) for v in media_con_intervalo(valores, len(deciden))))

    renglones, deciden = [], e12_herencia.DECIDEN
    for clave in (*(c for c in deciden if c in grupos), *(c for c in grupos if c not in deciden)):
        primera, segunda, mejor, *movimientos = zip(*por_semilla(grupos[clave], (
            (0, "gana"), (1, "gana"), (1, "mejor"), (1, "movimientos_hijos"), (1, "movimientos_nuevos"))))
        renglones.append([f"`{clave[0]}`", clave[1], len(primera), *map(de_cada_100, (primera, segunda, mejor)),
                          *(f"{mean(m):,.0f}" for m in movimientos)])
    texto = ("De cada 100 parejas de un hijo y un programa nuevo al azar, cuántas gana el hijo. Sin herencia serían 50. El "
             "que gana un torneo de tres le gana a 75 de cada 100 programas de su generación. Los intervalos se cortan "
             "en 0 y en 100.\n\n" + tabla(
                 ["Grupo", "Calendario", "Semillas", "Primera mitad de la corrida", "Segunda mitad",
                  "Segunda mitad: el mejor hijo contra el mejor nuevo, con el mismo gasto", "Movimientos por hijo",
                  "Por programa nuevo"], renglones))
    if empates:
        partes = {clave: [(e, s, g - e / 2, 1 - g - e / 2) for e, s, g in por_semilla(
            c, ((1, "empatan"), (1, "sin_cambio"), (1, "gana")))] for clave, c in empates.items()}
        texto += ("\n\nEn la tabla de arriba, un empate cuenta la mitad. Aquí está aparte, en la segunda mitad de la corrida. "
                  "Se agregó después de ver esa tabla.\n\n" + tabla(
                      ["Grupo", "Calendario", "Semillas", "Empatan", "Empatan porque ninguno cambia el calendario",
                       "Gana el hijo", "Gana el nuevo"],
                      [[f"`{g}`", donde, len(p), *map(de_cada_100, zip(*p))] for (g, donde), p in partes.items()]))
        por_torneo = defaultdict(list)
        for primera, segunda in (c for una in empates["recetas", "siguiente"].values() for c in una):
            e, s, g = (mean(float(f[x]) for f in segunda) for x in ("empatan", "sin_cambio", "gana"))
            por_torneo[segunda[0]["torneo"]].append((mean(float(f["gana"]) for f in primera), g, e, s, g - e / 2, 1 - g - e / 2))
        texto += "\n\nLas recetas en el calendario que sigue, por torneo (promedios):\n\n" + tabla(
            ["Torneo", "Semillas", "Primera mitad", "Segunda mitad", "Empatan", "Empatan porque ninguno cambia el calendario",
             "Gana el hijo", "Gana el nuevo"],
            [[t, len(p), *(f"{100 * mean(x):.0f}" for x in zip(*p))] for t, p in sorted(por_torneo.items())])
    return texto


def e13(carpeta: Path) -> str:
    filas, ligas, rotas = leer_filas(carpeta / "e13_ligas.csv"), tuple(e13_ligas.LIGAS), defaultdict(list)
    if not filas:
        return ""
    for f in filas:
        rotas[f["metodo"], f["liga"]].append(int(f["reglas"]))
    costos = agrupar((f["metodo"], f["semilla"], f["liga"], float(f["km"]) + int(f["reglas"]) * float(f["multa"]))
                     for f in filas)
    return "\n\n".join((
        "Decide el promedio de las cinco ligas.\n\n" + comparar(costos, PIEZAS_E13, ligas, ligas, len(PIEZAS_E13)),
        "Juegos que rompen una regla, en promedio:\n\n" + tabla(
            ["Método", *ligas], [[f"`{m}`", *(f"{mean(rotas[m, x]):.1f}" for x in ligas)] for m in costos])))


def promedios(filas: list) -> str:
    """Una fila por torneo y método de E3."""
    grupos = defaultdict(list)
    for f in filas:
        grupos[f["torneo"], f["metodo"]].append(f)
    return tabla(
        ["Torneo", "Método", "Recetas que prueba", "Juegos que rompen una regla", "Km"],
        [[t, f"`{m}`",
          f"{mean(int(f['generaciones']) for f in g) * e3_recetas.POBLACION:,.0f}" if g[0]["generaciones"] else "",
          f"{mean(int(f['reglas']) for f in g):.1f}", f"{mean(float(f['km']) for f in g):,.0f}"]
         for (t, m), g in sorted(grupos.items())])


def e14(carpeta: Path) -> str:
    nuevas, largas, cortas, desde_el_inicio = (leer_filas(carpeta / f"{x}.csv") for x in (
        "e14_recetas_largas", "e3_recetas_larga", "e3_recetas", "e7_recetas"))
    if not nuevas:
        return ""
    torneos, partes = ("MODELO2023", "DIV2"), []
    for titulo, filas in (("Con 10 millones de movimientos. Decide el promedio de los dos torneos.", nuevas + largas),
                          ("Con un millón de movimientos, en los mismos torneos (E3 y E7).", cortas + desde_el_inicio)):
        costos = agrupar((f["metodo"], f["semilla"], f["torneo"], costo_en_km(f)) for f in filas)
        ventaja = {con: {r: {"": v} for r, v in diferencias(costos, sin, con, torneos).items()}
                   for _, sin, con in PIEZAS_E14 if sin in costos and con in costos}
        partes.append(f"{titulo}\n\n" + comparar(costos, PIEZAS_E14, torneos, torneos, len(PIEZAS_E14)))
        if len(ventaja) == 2:
            partes.append("Cuánto crece la ventaja de evolucionar si cada generación parte del inicio: "
                          f"{efecto(ventaja, *ventaja, [''])[1]}.")
    return "\n\n".join((*partes, "Con 10 millones de movimientos, en promedio:\n\n" + promedios(nuevas + largas)))


def e15(carpeta: Path) -> str:
    corridas, muestras = (leer_filas(carpeta / f"{x}.csv") for x in ("e15_mismo_gasto", "e15_gasto"))
    torneos, partes, grupos = ("MODELO2023", "DIV2"), [], defaultdict(list)
    if corridas:
        costos = agrupar((f["metodo"], f["semilla"], f["torneo"], costo_en_km(f)) for f in corridas)
        partes += ["Siempre desde el inicio. Cada receta hace la misma cantidad de movimientos. Decide el promedio "
                   "de los dos torneos.\n\n" + comparar(costos, PIEZAS_E15, torneos, torneos, len(PIEZAS_E15)),
                   "Aparte, sin predicción, con los mismos 4 millones de movimientos:\n\n"
                   + comparar(costos, OTRAS_E15, torneos, torneos, 1),
                   "En promedio:\n\n" + promedios(corridas)]
    for f in muestras:
        grupos[f["grupo"], f["torneo"]].append(f)
    if grupos:
        partes.append(
            "Programas nuevos al azar, sin evolucionar. Si la correlación de rangos se acerca a −1, casi todo depende de "
            "hacer más movimientos:\n\n" + tabla(
                ["Grupo", "Torneo", "Muestras", "Movimientos por programa", "Correlación entre movimientos y costo",
                 "Movimientos de la mejor décima parte, entre el promedio"],
                [[f"`{g}`", t, len(x), f"{mean(float(f['movimientos']) for f in x):,.0f}",
                  "{:.2f} ({:.2f} a {:.2f})".format(*media_con_intervalo(float(f["correlacion"]) for f in x)),
                  f"{mean(float(f['veces']) for f in x):.1f}"] for (g, t), x in sorted(grupos.items())]))
    return "\n\n".join(partes)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--carpeta", type=Path, default=e2_piezas.RESULTADOS)
    a = p.parse_args()
    for titulo, analizar in (("E6. Una ADF por nodo del recocido", e6), ("E7. Qué ADF y qué se hereda", e7),
                             ("E8. Qué tienen los cambios que mejoran", e8),
                             ("E9. Cuánta diversidad conserva la PG de recetas", e9),
                             ("E10. Terminales nuevos para la regla de temperatura", e10),
                             ("E11. Los números de la PG de recetas", e11),
                             ("E12. ¿Lo bueno de un programa pasa a sus hijos?", e12),
                             ("E13. ¿Evolucionar gana también en otras ligas?", e13),
                             ("E14. ¿Las recetas ganan si parten del inicio y se prueban más?", e14),
                             ("E15. ¿La PG de recetas aprende a escoger o a hacer más?", e15)):
        texto = analizar(a.carpeta)
        if texto:
            print(f"## {titulo}\n\n{texto}\n")


if __name__ == "__main__":
    main()
