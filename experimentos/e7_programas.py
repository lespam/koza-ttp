"""E7, programas. ¿Evolucionar ayuda en las variantes de ADF que ya existían?

En ``motor_series.py`` y ``motor_bloques.py``, un individuo es un programa que
transforma un calendario. Cada programa empieza de nuevo desde el mismo calendario
de inicio. Los dos motores se usan sin cambios:

- ``series``: ADF0 se aplica a cada serie de la temporada y MAIN al final;
- ``series_dos_adf``: además, ADF1 combina dos calendarios;
- ``bloques``: ADF_liga, ADF_division y ADF_interliga arman el calendario,
  ADF_serie se aplica a cada serie y AJUSTE al final.

Los métodos parten de lo mismo y hacen el mismo número de movimientos. Un
movimiento es usar una vez una primitiva que cambia el calendario:

- ``pg``: la evolución del repositorio, con sus valores por defecto. Fija el gasto;
- ``programas_al_azar``: programas nuevos de cualquier tamaño permitido. Queda el
  mejor;
- ``movimientos_sueltos``: las primitivas «si mejora» de la variante, una tras otra
  y con argumentos al azar, siempre sobre el último calendario;
- ``una_por_nodo`` y ``juntas``: la PG de ``motor_turnos_nodos`` con la estructura
  fija de ``bloques``. En la primera, cada ADF es su propia PG, con su propia
  población. En la segunda, un individuo lleva las cinco ADF.

    python -m experimentos.e7_programas --semillas 1001 1010

Con ``--generaciones``, la PG prueba menos programas y los demás métodos gastan
menos. Con ``--metodos`` se corren solo algunos.

Solo usa Python. Con PyPy tarda menos.
"""

from __future__ import annotations

import argparse
import csv
import math
import multiprocessing
import random
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from deap import gp
from haversine import haversine

from programa_genetico import motor_bloques, motor_series
from programa_genetico.comparar_series import cargar_equipos
from programa_genetico.motor_series import MLB_DIVISIONES, Calendario, Instancia, Serie
from programa_genetico.motor_turnos_nodos import Variante, evolucionar

RESULTADOS = Path(__file__).resolve().parent / "resultados"
METODOS = {"series": ("pg", "programas_al_azar", "movimientos_sueltos"),
           "series_dos_adf": ("pg", "programas_al_azar"),  # los movimientos sueltos serían los de «series»
           "bloques": ("pg", "programas_al_azar", "movimientos_sueltos", "una_por_nodo", "juntas")}
CAMPOS = ("variante", "metodo", "semilla", "movimientos", "programas", "reglas", "km", "segundos")
SERIES, DIAS, CASA, TOLERANCIA = 54, 3, 81, 3
POBLACION = 100  # la de los dos motores


@contextmanager
def contar_movimientos(modulo, nombre: str):
    """Cuenta los movimientos sin cambiar el motor: envuelve sus primitivas cuando las crea."""
    original, cuenta = getattr(modulo, nombre), [0]

    def contada(funcion):
        def llamar(*argumentos):
            cuenta[0] += 1
            return funcion(*argumentos)
        return llamar

    def crear(*a, **k):
        psets = original(*a, **k)
        for ps in psets:
            for p in {p.name for lista in ps.primitives.values() for p in lista
                      if Serie in p.args and p.ret is not Serie and p.name in ps.context}:
                ps.context[p] = contada(ps.context[p])
        return psets

    setattr(modulo, nombre, crear)
    try:
        yield cuenta
    finally:
        setattr(modulo, nombre, original)


class Problema:
    """Lo que comparten los tres métodos en una variante: las reglas y el punto de partida."""

    def __init__(self, variante: str, semilla: int, coords: dict | None = None):
        coords = coords or cargar_equipos(30)  # {equipo: (latitud, longitud)}
        # Series de una pareja: las que tocan si todas juegan lo mismo, y dos más. Con 30 equipos son 4.
        self.maximo = math.ceil(SERIES / (len(coords) - 1)) + 2
        self.bloques = variante == "bloques"
        self.combinar = variante == "series_dos_adf"
        reglas = dict(divisiones=MLB_DIVISIONES, reglas_nivel=motor_bloques.REGLAS_BLOQUES) if self.bloques else {}
        self.instancia = Instancia(list(coords), lambda a, b: haversine(coords[a], coords[b]),
                                   num_series=SERIES, dias_por_serie=DIAS, max_series_pareja=self.maximo, **reglas)
        rng = random.Random(semilla)
        if self.bloques:
            self.modulo, self.nombre, self.altura_max = motor_bloques, "crear_psets_bloques", 8
            self.inicio = motor_bloques.Bloques.aleatorios(motor_bloques.Jerarquia(MLB_DIVISIONES), rng)
            self.calendario = self.inicio.ensamblar_simple()
        else:
            self.modulo, self.nombre, self.altura_max = motor_series, "crear_psets", 10
            self.inicio = self.calendario = self.instancia.calendario_aleatorio(rng)

    def evolucionar(self, semilla: int, **opciones):
        extra = {} if self.bloques else {"combinar": self.combinar}
        return self.modulo.evolucionar(self.instancia, self.inicio, semilla=semilla, **extra, **opciones)

    def psets(self) -> tuple:
        crear = getattr(self.modulo, self.nombre)
        return crear(self.instancia) if self.bloques else crear(self.instancia, combinar=self.combinar)

    def ejecutar(self, programa, psets) -> Calendario:
        """Lo mismo que hace el motor con un individuo."""
        if self.bloques:
            *arman, por_serie, final = (gp.compile(arbol, ps) for arbol, ps in zip(programa, psets))
            liga, division, interliga = (f(*b) for f, b in zip(
                arman, (self.inicio.liga, self.inicio.division, self.inicio.interliga)))
            cal = Calendario((*liga, *division, *interliga))
        else:
            por_serie, final, cal = gp.compile(programa[1], psets[1]), gp.compileADF(programa, psets), self.inicio
        for s in range(len(cal)):
            cal = por_serie(cal, Serie(s))
        return final(cal)


def costo(calificacion) -> tuple:
    """(juegos que rompen reglas, km), para que menos sea mejor."""
    return -calificacion[0], calificacion[1]


def programa_al_azar(psets, altura_max: int) -> list:
    alturas = [random.randint(1, altura_max) for _ in psets]
    return [gp.PrimitiveTree(gp.genHalfAndHalf(ps, h, h)) for ps, h in zip(psets, alturas)]


def programas_al_azar(p: Problema, presupuesto: int, cuenta: list) -> tuple:
    """El mejor de los programas al azar que caben en el presupuesto."""
    psets, mejor, n = p.psets(), None, 0
    while cuenta[0] < presupuesto:
        cal = p.ejecutar(programa_al_azar(psets, p.altura_max), psets)
        n += 1
        c = costo(p.instancia.evaluar(cal))
        if mejor is None or c < mejor[0]:
            mejor = c, cal
    return mejor[1], n


class Agotado(Exception):
    """Se gastó el presupuesto de movimientos."""


def con_nodos(p: Problema, presupuesto: int, cuenta: list, semilla: int, separadas: bool) -> tuple:
    """La estructura no cambia: cada ADF es un nodo, con su población o todas en un individuo."""
    psets, mejor, n = p.psets(), None, 0

    def evaluar(programas, _g):
        nonlocal mejor, n
        costos = []
        for programa in programas:
            if cuenta[0] >= presupuesto:
                raise Agotado
            cal = p.ejecutar(programa, psets)
            n += 1
            costos.append(costo(p.instancia.evaluar(cal)))
            if mejor is None or costos[-1] < mejor[0]:
                mejor = costos[-1], cal
        return costos

    try:
        evolucionar(Variante(psets, tuple(range(len(psets))), separadas), evaluar, generaciones=10 ** 9,
                    evaluaciones=POBLACION, semilla=semilla, altura_max=p.altura_max)
    except Agotado:
        return mejor[1], n


def movimientos_sueltos(p: Problema, presupuesto: int) -> Calendario:
    """Las mismas primitivas «si mejora», sin programa. En los bloques nadie cambia de rival."""
    cruzar, invertir, intercambiar = motor_series.crear_primitivas_si_mejora(p.instancia)
    cal, parejas = p.calendario, p.instancia.parejas_por_serie
    opciones = [lambda c, s: invertir(c, s, random.randrange(parejas)),
                lambda c, s: intercambiar(c, s, random.randrange(SERIES))]
    if not p.bloques:
        opciones.append(lambda c, s: cruzar(c, s, random.randrange(parejas), random.randrange(parejas)))
    for _ in range(presupuesto):
        cal = random.choice(opciones)(cal, random.randrange(SERIES))
    return cal


def medir_aparte(p: Problema, cal) -> tuple:
    """(juegos que rompen reglas, km) sin usar los motores."""
    distancia, donde = p.instancia.distancia, {e: e for e in p.instancia.equipos}
    km, casa, parejas = 0.0, Counter(), Counter()
    for serie in cal:
        if sorted(e for juego in serie for e in juego) != sorted(donde):
            raise RuntimeError("Un equipo no juega una vez en cada serie.")
        for local, visita in serie:
            km += distancia(donde[local], local) + distancia(donde[visita], local)
            donde[local] = donde[visita] = local
            casa[local] += DIAS
            parejas[frozenset((local, visita))] += 1
    km += sum(distancia(lugar, e) for e, lugar in donde.items())
    division = {e: d for d, equipos in MLB_DIVISIONES.items() for e in equipos}
    reglas = sum(max(0, abs(casa[e] - CASA) - TOLERANCIA) for e in donde)
    for i, a in enumerate(sorted(donde)):
        for b in sorted(donde)[i + 1:]:
            minimo, maximo = 0, p.maximo
            if p.bloques:
                misma_liga = division[a][:2] == division[b][:2]
                minimo, maximo = (4, 4) if division[a] == division[b] else (2, 2) if misma_liga else (0, 5)
            n = parejas[frozenset((a, b))]
            reglas += DIAS * (max(0, minimo - n) + max(0, n - maximo))
    return reglas, km


def una_corrida(trabajo: tuple) -> list:
    """Los métodos que faltan de una variante, desde el mismo inicio. Los hechos dan el presupuesto."""
    variante, semilla, hechos, faltan, opciones, *coords = trabajo
    p, filas, presupuesto = Problema(variante, semilla, *coords), [], hechos.get("pg")
    for k, metodo in enumerate(METODOS[variante]):
        if metodo not in faltan:
            continue
        inicio, programas = time.process_time(), ""
        with contar_movimientos(p.modulo, p.nombre) as cuenta:
            if metodo == "pg":
                r = p.evolucionar(semilla, **opciones)
                cal, programas, presupuesto = r.mejor_calendario, r.evaluaciones, cuenta[0]
            else:
                random.seed(50_000 * k + semilla)
                if metodo == "programas_al_azar":
                    cal, programas = programas_al_azar(p, presupuesto, cuenta)
                elif metodo in ("una_por_nodo", "juntas"):
                    cal, programas = con_nodos(p, presupuesto, cuenta, semilla, metodo == "una_por_nodo")
                else:
                    cal, cuenta[0] = movimientos_sueltos(p, presupuesto), presupuesto
        reglas, km = costo(p.instancia.evaluar(cal))
        aparte = medir_aparte(p, cal)
        if aparte[0] != reglas or abs(aparte[1] - km) > 1:
            raise RuntimeError(f"{variante}, {metodo}: el motor midió {reglas, km} y el revisor {aparte}.")
        filas.append(dict(variante=variante, metodo=metodo, semilla=semilla, movimientos=cuenta[0], programas=programas,
                          reglas=int(reglas), km=round(km, 1), segundos=round(time.process_time() - inicio, 1)))
    return filas


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--semillas", type=int, nargs=2, default=(1001, 1010), metavar=("PRIMERA", "ÚLTIMA"))
    a.add_argument("--variantes", nargs="+", default=tuple(METODOS), choices=METODOS)
    a.add_argument("--metodos", nargs="+", default=METODOS["bloques"], choices=METODOS["bloques"])
    a.add_argument("--generaciones", type=int, default=50, help="de la PG del repositorio, con 100 programas cada una")
    a.add_argument("--procesos", type=int, default=4)
    a.add_argument("--salida", type=Path, default=RESULTADOS / "e7_programas.csv")
    a = a.parse_args()
    hechas = {}  # {(variante, semilla): {método: movimientos}}
    if a.salida.exists():
        with open(a.salida, newline="", encoding="utf-8") as f:
            for x in csv.DictReader(f):
                hechas.setdefault((x["variante"], int(x["semilla"])), {})[x["metodo"]] = int(x["movimientos"])
    trabajos = []
    for s in range(a.semillas[0], a.semillas[1] + 1):
        for v in a.variantes:
            hechos = hechas.get((v, s), {})
            faltan = [m for m in METODOS[v] if m in a.metodos and m not in hechos]
            if faltan:
                trabajos.append((v, s, hechos, faltan, dict(generaciones=a.generaciones)))
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not a.salida.exists()
    with open(a.salida, "a", newline="", encoding="utf-8") as f, \
            multiprocessing.get_context("fork").Pool(a.procesos) as grupo:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        if nuevo:
            w.writeheader()
        for filas in grupo.imap_unordered(una_corrida, trabajos):
            w.writerows(filas)
            f.flush()


if __name__ == "__main__":
    main()
