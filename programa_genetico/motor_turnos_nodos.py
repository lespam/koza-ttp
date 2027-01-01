"""PG de estructura fija: cada nodo es su propia ADF.

La estructura es el recocido y no cambia. La PG escribe el programa de cada uno
de sus cinco nodos:

- ``TEMPERATURA(avance, aceptados)``: cuántas millas de empeoramiento se toleran.
- ``KEMPE``, ``TURNOS``, ``SEDE`` y ``EQUIPOS``: la calificación de un cambio de
  ese tipo. En cada paso se sortea un cambio de cada tipo, cada nodo califica el
  suyo y una ruleta elige uno según las calificaciones.

Lo que ve el nodo de un movimiento (terminales):

- ``avance``: de 0 (inicio) a 1 (fin de la corrida);
- ``exito``: fracción reciente de aceptados de ese movimiento;
- ``separacion``: turnos entre los dos que cambian, entre los turnos del torneo;
- ``lejos``: distancia entre los lugares que se intercambian, entre la distancia
  media del torneo;
- ``series``: series del calendario que cambian.

Variantes de ADF:

- ``una_por_nodo``: cada nodo es su propia PG, con su propia población. Los
  programas de un nodo se prueban junto con los mejores de los otros nodos.
- ``juntas``: un individuo lleva las cinco ADF y se evalúan juntas. Un hijo
  hereda ADF completas de sus dos padres.
- ``compartida``: los cuatro movimientos usan la misma ADF.
- ``sin_informacion``: como ``una_por_nodo``, pero los nodos no ven el cambio que
  califican. Solo ven ``avance`` y ``exito``.

El motor no sabe correr el recocido: recibe una función que mide los programas.
Por eso sirve también con otra estructura fija, como la de ``motor_bloques``.
No depende de Django.
"""

from __future__ import annotations

import math
import operator
import random
from dataclasses import dataclass
from typing import Callable, Optional

from deap import gp

from programa_genetico.cruce import cruce_un_punto
from programa_genetico.motor_turnos_temperatura import PSET as TEMPERATURA
from programa_genetico.motor_turnos_temperatura import decae, div_protegida

NODOS = ("TEMPERATURA", "KEMPE", "TURNOS", "SEDE", "EQUIPOS")


def _constante():
    return round(random.random(), 3)


def crear_pset(nombre: str, terminales) -> gp.PrimitiveSet:
    ps = gp.PrimitiveSet(nombre, len(terminales))
    ps.renameArguments(**{f"ARG{i}": t for i, t in enumerate(terminales)})
    for funcion, argumentos, texto in ((operator.add, 2, "suma"), (operator.sub, 2, "resta"),
                                       (operator.mul, 2, "por"), (div_protegida, 2, "entre"),
                                       (min, 2, "minimo"), (max, 2, "maximo"), (decae, 1, "decae")):
        ps.addPrimitive(funcion, argumentos, name=texto)
    ps.addEphemeralConstant(f"constante_{nombre}", _constante)
    return ps


MOVIMIENTO = crear_pset("MOVIMIENTO", ("avance", "exito", "separacion", "lejos", "series"))
SIN_INFORMACION = crear_pset("SIN_INFORMACION", ("avance", "exito"))


@dataclass(frozen=True)
class Variante:
    adf: tuple               # el conjunto de primitivas de cada ADF
    usa: tuple               # qué ADF usa cada nodo, en el orden de NODOS
    separadas: bool = False  # una población por ADF


VARIANTES = {
    "una_por_nodo": Variante((TEMPERATURA, *[MOVIMIENTO] * 4), (0, 1, 2, 3, 4), separadas=True),
    "juntas": Variante((TEMPERATURA, *[MOVIMIENTO] * 4), (0, 1, 2, 3, 4)),
    "compartida": Variante((TEMPERATURA, MOVIMIENTO), (0, 1, 1, 1, 1)),
    "sin_informacion": Variante((TEMPERATURA, *[SIN_INFORMACION] * 4), (0, 1, 2, 3, 4), separadas=True),
}


def textos(variante: Variante, individuo) -> tuple:
    """Los cinco programas, escritos como texto, en el orden de ``NODOS``."""
    return tuple(str(individuo[k]) for k in variante.usa)


# ----------------------------------------------------------------------
# Operadores. Un individuo es una lista de árboles, uno por ADF.
# ----------------------------------------------------------------------
def arbol_al_azar(ps) -> gp.PrimitiveTree:
    return gp.PrimitiveTree(gp.genHalfAndHalf(pset=ps, min_=1, max_=3))


def al_azar(psets) -> list:
    return [arbol_al_azar(ps) for ps in psets]


def cruzar(a, b, altura_max: int) -> list:
    """Hereda cada ADF completa de uno de los padres y mezcla una de ellas."""
    hijo = [gp.PrimitiveTree(random.choice(par)) for par in zip(a, b)]
    k = random.randrange(len(hijo))
    mezcla, _ = cruce_un_punto(gp.PrimitiveTree(a[k]), gp.PrimitiveTree(b[k]))
    if mezcla.height <= altura_max:
        hijo[k] = mezcla
    return hijo


def mutar(individuo, psets, altura_max: int) -> list:
    """Cambia una ADF: un subárbol nuevo o, con la misma probabilidad, sus constantes."""
    hijo = [gp.PrimitiveTree(x) for x in individuo]
    k = random.randrange(len(hijo))
    arbol = hijo[k]
    constantes = [i for i, x in enumerate(arbol) if isinstance(getattr(x, "value", None), float)]
    if constantes and random.random() < 0.5:
        for i in constantes:
            valor = arbol[i].value * math.exp(random.gauss(0, 0.5))
            arbol[i] = gp.Terminal(float(f"{valor:.4g}"), False, arbol[i].ret)
        return hijo
    # La raíz de una ADF con tipos puede no tener terminales: ahí la altura mínima es 1.
    gp.mutUniform(arbol, expr=lambda pset, type_: gp.genFull(pset, 0 if pset.terminals.get(type_) else 1, 2, type_),
                  pset=psets[k])
    return hijo if arbol.height <= altura_max else [gp.PrimitiveTree(x) for x in individuo]


def siguiente_generacion(poblacion, costos, tamano: int, psets, prob_cruce: float = 0.8, prob_mutacion: float = 0.5,
                         tam_torneo: int = 3, elite: int = 2, altura_max: int = 5) -> list:
    """Los mejores pasan igual. El resto son hijos distintos entre sí."""
    orden = sorted(range(len(poblacion)), key=costos.__getitem__)

    def torneo():
        return poblacion[min(random.sample(range(len(poblacion)), tam_torneo), key=costos.__getitem__)]

    nueva, vistos = [], set()

    def agregar(individuo):
        clave = tuple(map(str, individuo))
        if clave not in vistos:
            vistos.add(clave)
            nueva.append(individuo)

    for i in orden:
        if len(nueva) < elite:
            agregar(poblacion[i])
    intentos = 0
    while len(nueva) < tamano:
        intentos += 1
        if intentos > 20 * tamano:  # población muy repetida: entra material nuevo
            agregar(al_azar(psets))
            continue
        hijo = cruzar(torneo(), torneo(), altura_max) if random.random() < prob_cruce else torneo()
        agregar(mutar(hijo, psets, altura_max) if random.random() < prob_mutacion else hijo)
    return nueva


# ----------------------------------------------------------------------
# Evolución
# ----------------------------------------------------------------------
def evolucionar(variante: Variante, evaluar: Callable[[list, int], list], generaciones: int = 15,
                evaluaciones: int = 60, finalistas: int = 10, semilla: Optional[int] = None,
                altura_max: int = 5) -> list:
    """Gasta ``generaciones × evaluaciones`` y devuelve los programas finalistas.

    ``evaluar(programas, g)`` devuelve el costo de cada programa (los cinco textos)
    con los calendarios de práctica de la generación ``g``. Los calendarios cambian
    en cada generación: un programa no puede sobrevivir por suerte.
    """
    random.seed(semilla)
    psets = variante.adf
    poblacion = [al_azar(psets) for _ in range(evaluaciones)]
    costos = evaluar([textos(variante, i) for i in poblacion], 0)
    if variante.separadas:
        return _una_poblacion_por_adf(variante, evaluar, poblacion, costos, generaciones, finalistas, altura_max)
    for g in range(1, generaciones):
        poblacion = siguiente_generacion(poblacion, costos, evaluaciones, psets, altura_max=altura_max)
        costos = evaluar([textos(variante, i) for i in poblacion], g)
    mejores = sorted(range(len(poblacion)), key=costos.__getitem__)[:finalistas]
    return [textos(variante, poblacion[i]) for i in mejores]


def _una_poblacion_por_adf(variante, evaluar, inicial, costos, generaciones, finalistas, altura_max) -> list:
    """Coevolución cooperativa (Potter y De Jong, 1994): cada ADF evoluciona aparte.

    Todas las poblaciones salen de los mismos programas completos. Después, cada
    árbol se mide dentro del mejor programa conocido, en el lugar de su nodo.
    """
    psets = variante.adf
    tamano = len(inicial) // len(psets)
    equipo = list(inicial[min(range(len(inicial)), key=costos.__getitem__)])
    poblaciones = [siguiente_generacion([[i[k]] for i in inicial], costos, tamano, [ps], altura_max=altura_max)
                   for k, ps in enumerate(psets)]
    for g in range(1, generaciones):
        medidos = []  # (lugar en su población, programa)
        for k, ps in enumerate(psets):
            programas = [[*equipo[:k], arbol, *equipo[k + 1:]] for arbol, in poblaciones[k]]
            medidas = evaluar([textos(variante, p) for p in programas], g)
            orden = sorted(range(len(programas)), key=medidas.__getitem__)
            medidos += [(lugar, textos(variante, programas[i])) for lugar, i in enumerate(orden)]
            equipo = programas[orden[0]]
            poblaciones[k] = siguiente_generacion(poblaciones[k], medidas, tamano, [ps], altura_max=altura_max)
    return list(dict.fromkeys(p for _, p in sorted(medidos, key=lambda x: x[0])))[:finalistas]
