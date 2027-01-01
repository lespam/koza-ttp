"""E16. ¿Las tres condiciones predicen cuándo ayuda evolucionar en otro problema?

En los calendarios, la PG le ganó al azar con claridad donde se cumplían tres cosas.
Aquí cada una se cambia por separado en el problema del viajante:

- de dónde parte cada generación: siempre de la misma ruta (``fijo``) o de la mejor
  que dejaron las anteriores (``ultimo``);
- cuántos movimientos hace un programa: los que quiera en una vuelta (``libre``) o
  exactamente 5 por ciudad (``igual``);
- cuántos programas prueba la PG: 200 o 2,000. También se anotan 500 y 1,000.

Los métodos parten de la misma ruta al azar y gastan los mismos movimientos:

- ``pg``: evolución, con la población de E7 y los operadores de las recetas de E3;
- ``azar``: el mismo ciclo con programas nuevos en cada generación, sin selección,
  cruce ni mutación. Los primeros 100 programas son los mismos en los dos;
- ``sueltos``: dos_opt, intercambiar e insertar con ciudades al azar, solo si acortan la
  ruta, siempre sobre la última ruta.

Como en E12, en cada generación de la PG se mide en qué fracción de las parejas un hijo
le gana a un programa nuevo al azar que parte de la misma ruta.

Con ``--ritmo`` se mide otra cosa, que no estaba en el plan. La PG no cuenta los programas
repetidos, así que cierra antes sus generaciones. Si cada una parte de la última ruta, también
avanza antes que el azar. El método ``azar_ritmo`` cierra las suyas al mismo tiempo que la PG.

    python -m experimentos.e16_viajante
    python -m experimentos.e16_viajante --poblacion 16 --semillas 1 10 --salida experimentos/resultados/e16_poblacion_16.csv
    python -m experimentos.e16_viajante --ritmo
    python -m experimentos.e16_viajante --gasto

El último comando no evoluciona nada. Como en E15, prueba 300 programas al azar por muestra
y mide cuánto depende el costo de hacer más movimientos.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import multiprocessing
import random
import time
from array import array
from pathlib import Path
from statistics import mean

from deap import gp

from experimentos.e12_herencia import comparar
from experimentos.e15_gasto import CUANTOS, resumir
from experimentos.rapido import leer_filas
from experimentos.viajante import DE_PRUEBA, DECIDEN, Instancia, aplicar_lento, biblioteca, crear_psets, en_numeros, largo_de
from programa_genetico.cruce import cruce_un_punto

RESULTADOS = Path(__file__).resolve().parent / "resultados"
PUNTOS, GASTOS, METODOS = ("fijo", "ultimo"), ("libre", "igual"), ("pg", "azar", "sueltos")
HITOS = (200, 500, 1_000, 2_000)  # cuántos programas distintos ha probado la PG
MOVIMIENTOS_POR_CIUDAD = 5
POBLACION, ELITE, TORNEO, CRUCE, MUTACION, ALTURA = 100, 2, 3, 0.8, 0.3, 6
NUEVOS = 30  # programas nuevos por generación para medir a los hijos
REVISAR = 5_000  # si el mejor programa hace más movimientos, no se repite con las piezas lentas
CAMPOS = ("instancia", "semilla", "punto", "gasto", "metodo", "hito", "programas", "movimientos", "largo", "repetido",
          "segundos")
CAMPOS_HIJOS = ("instancia", "semilla", "punto", "gasto", "mitad", "generaciones", "gana", "empatan",
                "movimientos_hijos", "movimientos_nuevos")
CAMPOS_GASTO = ("instancia", "semilla", "programas", "movimientos", "correlacion", "veces")


class Programa:
    """Los dos árboles, sus números para ``viajante.cpp`` y lo que hicieron la última vez."""

    def __init__(self, arboles):
        self.arboles = arboles
        self.numeros = tuple(map(en_numeros, arboles))
        self.clave = tuple(x.tobytes() for x in self.numeros)
        self.largo = self.movimientos = 0


def al_azar(psets) -> Programa:
    return Programa([gp.PrimitiveTree(gp.genHalfAndHalf(ps, 1, ALTURA)) for ps in psets])


class Busqueda:
    """Lo que comparten la PG y el azar: de dónde parte cada generación y cuánto se ha gastado."""

    def __init__(self, x: Instancia, inicio: array, punto: str, gasto: str):
        self.x, self.acumular = x, punto == "ultimo"
        self.limite = MOVIMIENTOS_POR_CIUDAD * x.n if gasto == "igual" else None
        self.inicio = self.ruta = inicio
        self.largo = largo_de(x.puntos, inicio)
        self.mejor = None  # (programa, de dónde partió, movimientos)
        self.programas = self.movimientos = 0
        self.vistos = {}  # lo que dio cada programa desde ``inicio``
        self.cierres = []  # cuántos movimientos llevaba al terminar cada generación

    def aplicar(self, p: Programa) -> tuple:
        return self.x.aplicar(p.numeros, self.inicio, self.limite)

    def probar(self, p: Programa) -> bool:
        """Mide un programa. Repetir uno desde la misma ruta da lo mismo: no se gasta otra vez."""
        nuevo = p.clave not in self.vistos
        if nuevo:
            largo, movimientos, ruta = self.aplicar(p)
            self.vistos[p.clave] = largo, movimientos
            self.programas += 1
            self.movimientos += movimientos
            if largo < self.largo:
                self.largo, self.ruta, self.mejor = largo, ruta, (p, self.inicio, movimientos)
        p.largo, p.movimientos = self.vistos[p.clave]
        return nuevo

    def cerrar_generacion(self) -> None:
        self.cierres.append(self.movimientos)
        if self.acumular and self.ruta is not self.inicio:
            self.inicio, self.vistos = self.ruta, {}


def siguiente_generacion(poblacion: list, psets) -> list:
    """La de ``motor_turnos_pg.evolucionar``: élite, torneo, cruce árbol por árbol y mutación de uno."""
    def torneo():
        return min((random.choice(poblacion) for _ in range(TORNEO)), key=lambda p: p.largo)

    def si_cabe(arboles, padre):
        return Programa(arboles) if all(a.height <= ALTURA for a in arboles) else padre

    hijos = [torneo() for _ in range(len(poblacion) - ELITE)]
    for i in range(1, len(hijos), 2):
        if random.random() < CRUCE:
            a, b = ([gp.PrimitiveTree(x) for x in p.arboles] for p in hijos[i - 1:i + 1])
            for t in range(len(a)):
                a[t], b[t] = cruce_un_punto(a[t], b[t])
            hijos[i - 1], hijos[i] = si_cabe(a, hijos[i - 1]), si_cabe(b, hijos[i])
    for i, p in enumerate(hijos):
        if random.random() < MUTACION:
            arboles = [gp.PrimitiveTree(x) for x in p.arboles]
            t = random.randrange(len(arboles))
            gp.mutUniform(arboles[t], lambda pset, type_: gp.genHalfAndHalf(pset, 1, 3, type_), psets[t])
            hijos[i] = si_cabe(arboles, p)
    return sorted(poblacion, key=lambda p: p.largo)[:ELITE] + hijos


class Aparte:
    """Números al azar que no cambian los de la corrida (DEAP usa los del módulo ``random``)."""

    def __init__(self, semilla: str):
        self.otro = random.Random(semilla).getstate()

    def cambiar(self, *_):
        aqui = random.getstate()
        random.setstate(self.otro)
        self.otro = aqui

    __enter__ = __exit__ = cambiar


def evolucionar(b: Busqueda, poblacion: list, psets, aparte: Aparte, hitos: tuple) -> tuple:
    """(una anotación por hito, una comparación de hijos y nuevos por generación)."""
    notas, parejas, conocidos = [], [], set()
    while True:
        hijos = []
        for p in poblacion:
            if b.probar(p) and conocidos and p.clave not in conocidos:
                hijos.append((p.largo, p.movimientos))
            if b.programas == hitos[len(notas)]:
                notas.append((b.programas, b.movimientos, b.largo, b.ruta))
                if len(notas) == len(hitos):
                    break
        if hijos:
            with aparte:
                nuevos = [b.aplicar(al_azar(psets))[:2] for _ in range(NUEVOS)]
            parejas.append((b.programas, comparar(hijos, nuevos)))
        if len(notas) == len(hitos):
            return notas, parejas
        conocidos = {p.clave for p in poblacion}
        poblacion = siguiente_generacion(poblacion, psets)
        b.cerrar_generacion()


def sin_evolucionar(b: Busqueda, poblacion: list, psets, gastos: list) -> list:
    """El mismo ciclo con programas nuevos. Una anotación al gastar lo que llevaba la PG en cada hito."""
    notas = []
    while True:
        for p in poblacion:
            b.probar(p)
            while b.movimientos >= gastos[len(notas)]:
                notas.append((b.programas, b.movimientos, b.largo, b.ruta))
                if len(notas) == len(gastos):
                    return notas
        b.cerrar_generacion()
        poblacion = [al_azar(psets) for _ in range(len(poblacion))]


def al_ritmo_de_la_pg(b: Busqueda, primeros: list, psets, gastos: list, cierres: list) -> list:
    """Programas nuevos. Cada generación termina al gastar lo que llevaba la PG cuando terminó la suya."""
    notas, cierres = [], list(cierres)
    for p in itertools.chain(primeros, iter(lambda: al_azar(psets), None)):
        b.probar(p)
        while b.movimientos >= gastos[len(notas)]:
            notas.append((b.programas, b.movimientos, b.largo, b.ruta))
            if len(notas) == len(gastos):
                return notas
        while cierres and b.movimientos >= cierres[0]:
            del cierres[0]
            b.cerrar_generacion()


def repetir(b: Busqueda, psets) -> bool:
    """Repite el mejor programa con las piezas lentas. Falla si no da lo mismo."""
    if b.mejor is None or b.mejor[2] > REVISAR:
        return False
    p, inicio, movimientos = b.mejor
    if aplicar_lento(b.x, p.arboles, psets, inicio, b.limite) != (b.largo, movimientos, b.ruta):
        raise RuntimeError(f"{b.x.nombre}: las dos versiones no dan lo mismo.")
    return True


def una_corrida(trabajo: tuple) -> tuple:
    """(filas de los métodos, filas de los hijos) de una instancia, una semilla y dos condiciones."""
    nombre, semilla, punto, gasto, tamano, ritmo = trabajo
    x = Instancia(nombre)
    psets, inicio, todas = crear_psets(x), x.inicio(semilla), []
    que = dict(instancia=nombre, semilla=semilla, punto=punto, gasto=gasto)

    def anotar(metodo, notas, repetido, desde):
        for hito, (programas, movimientos, largo, ruta) in zip(HITOS, notas):
            if largo_de(x.puntos, ruta) != largo:
                raise RuntimeError(f"{que}, {metodo}: el revisor no obtiene el mismo largo.")
            todas.append(dict(que, metodo=metodo, hito=hito, programas=programas, movimientos=movimientos, largo=largo,
                              repetido=int(repetido), segundos=round(time.process_time() - desde, 2)))

    random.seed(f"primeros {nombre} {semilla}")
    primeros = [al_azar(psets) for _ in range(tamano)]
    desde = time.process_time()
    random.seed(f"pg {nombre} {semilla} {punto} {gasto}")
    b = Busqueda(x, inicio, punto, gasto)
    de_la_pg, parejas = evolucionar(b, primeros, psets, Aparte(f"nuevos {nombre} {semilla} {punto} {gasto}"),
                                   HITOS)
    cierres, gastos = b.cierres, [movimientos for _, movimientos, *_ in de_la_pg]
    if not ritmo:
        anotar("pg", de_la_pg, repetir(b, psets), desde)
    desde = time.process_time()
    random.seed(f"azar {nombre} {semilla} {punto} {gasto}")
    b = Busqueda(x, inicio, punto, gasto)
    if ritmo:
        anotar("azar_ritmo", al_ritmo_de_la_pg(b, primeros, psets, gastos, cierres), repetir(b, psets), desde)
        return todas, []
    anotar("azar", sin_evolucionar(b, primeros, psets, gastos), repetir(b, psets), desde)
    desde = time.process_time()
    anotar("sueltos", [("", m, *x.sueltos(inicio, m, semilla)) for m in gastos], False, desde)
    de_hijos = []
    for mitad in (1, 2):
        medidas = [c for programas, c in parejas if (programas > HITOS[-1] // 2) == (mitad == 2)]
        de_hijos.append(dict(que, mitad=mitad, generaciones=len(medidas), **{
            k: round(mean(c[k] for c in medidas), 5) for k in CAMPOS_HIJOS[6:]}))
    return todas, de_hijos


def completar(grupo, clave, trabajos: list, funcion, archivos: dict) -> None:
    """Corre lo que falta. Cada archivo recibe sus filas al terminar cada trabajo; el último dice qué está hecho."""
    hechos = {clave(f) for f in leer_filas(list(archivos)[-1])}
    abiertos = []
    for ruta, (campos, filas) in archivos.items():
        nuevo = not ruta.exists()
        f = open(ruta, "a", newline="", encoding="utf-8")
        w = csv.DictWriter(f, campos, lineterminator="\n")
        if nuevo:
            w.writeheader()
        abiertos.append((f, w, filas))
    largo = len(clave({k: "" for campos, _ in archivos.values() for k in campos}))
    faltan = [t for t in trabajos if tuple(map(str, t[:largo])) not in hechos]
    for resultado in grupo.imap_unordered(funcion, faltan):
        for f, w, filas in abiertos:
            w.writerows(filas(resultado))
            f.flush()
    for f, *_ in abiertos:
        f.close()


def una_muestra(trabajo: tuple) -> dict:
    """Programas al azar, sin evolucionar: ¿los mejores son los que hacen más movimientos?"""
    nombre, semilla = trabajo
    x = Instancia(nombre)
    psets, inicio = crear_psets(x), x.inicio(semilla)
    random.seed(f"gasto {nombre} {semilla}")
    medidos = [x.aplicar(al_azar(psets).numeros, inicio)[:2] for _ in range(CUANTOS)]
    return dict(instancia=nombre, semilla=semilla, **resumir([(m, largo) for largo, m in medidos]))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--semillas", type=int, nargs=2, metavar=("PRIMERA", "ÚLTIMA"), help="1 30, o 1 10 con --gasto")
    p.add_argument("--instancias", nargs="+", default=tuple(DECIDEN), choices=(*DE_PRUEBA, *DECIDEN))
    p.add_argument("--poblacion", type=int, default=POBLACION)
    p.add_argument("--procesos", type=int, default=4)
    p.add_argument("--gasto", action="store_true", help="solo mide programas al azar, sin evolucionar")
    p.add_argument("--ritmo", action="store_true", help="solo el azar que avanza a la vez que la PG, desde la última ruta")
    p.add_argument("--salida", type=Path, help="e16_viajante.csv, e16_gasto.csv con --gasto o e16_mismo_ritmo.csv con --ritmo")
    a = p.parse_args()
    a.salida = a.salida or RESULTADOS / ("e16_gasto.csv" if a.gasto else "e16_mismo_ritmo.csv" if a.ritmo else "e16_viajante.csv")
    primera, ultima = a.semillas or (1, 10 if a.gasto else 30)
    casos = [(x, s) for s in range(primera, ultima + 1) for x in a.instancias]
    biblioteca()  # se compila una vez, antes de repartir el trabajo
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    with multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        if a.gasto:
            completar(grupo, lambda f: (f["instancia"], f["semilla"]), casos, una_muestra,
                      {a.salida: (CAMPOS_GASTO, lambda r: [r])})
        else:
            trabajos = [(x, s, punto, gasto, a.poblacion, a.ritmo) for x, s in casos
                        for punto in (PUNTOS[1:] if a.ritmo else PUNTOS) for gasto in GASTOS]
            archivos = {a.salida: (CAMPOS, lambda r: r[0])}
            if not a.ritmo:
                archivos[a.salida.with_name(f"{a.salida.stem}_hijos.csv")] = CAMPOS_HIJOS, lambda r: r[1]
            completar(grupo, lambda f: tuple(f[k] for k in CAMPOS[:4]), trabajos, una_corrida, archivos)


if __name__ == "__main__":
    main()
