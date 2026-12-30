"""E10. ¿Ayuda que la regla de temperatura vea más datos?

En E3 la regla solo ve cuánto va de la corrida y cuántos cambios se aceptan. Aquí
ve seis datos más:

- ``sin_mejorar``: parte de la corrida que ha pasado desde el último mejor calendario;
- ``lejos_del_mejor``: cuántas millas cuesta de más el calendario actual que el mejor;
- ``exito_kempe``, ``exito_turnos``, ``exito_sede`` y ``exito_equipos``: fracción
  reciente de aceptados de cada movimiento.

Son los tres métodos de E3 con esos datos:

- ``pg_mas_datos``: la misma evolución;
- ``arboles_al_azar_mas_datos``: el mejor de N árboles de la generación 0;
- ``ajuste_mas_datos``: el mejor de N juegos de cuatro números en una fórmula
  escrita a mano. La temperatura baja como en ``ajuste``, sube si la corrida lleva
  mucho sin mejorar y baja si el calendario se aleja del mejor:
  T = T0 · (T1 / T0)^avance · e^(sube · sin_mejorar − baja · lejos_del_mejor).

El entrenamiento ``r`` usa los calendarios de práctica, las semillas y el número de
evaluaciones del entrenamiento ``r`` de E3. Las pruebas también son las mismas. Así
cada regla se compara con la de E3.

    python -m experimentos.e10_terminales entrenar
    python -m experimentos.e10_terminales probar
"""

from __future__ import annotations

import math
import random

from experimentos.e2_piezas import RESULTADOS
from experimentos.e3_temperatura import evaluar, main, mejor_de
from experimentos.rapido import leer_filas, regla_de_arbol
from programa_genetico.motor_turnos_temperatura import arbol_al_azar, crear_pset, evolucionar_regla

DATOS_NUEVOS = ("sin_mejorar", "lejos_del_mejor", "exito_kempe", "exito_turnos", "exito_sede", "exito_equipos")
PSET = crear_pset(("avance", "aceptados", *DATOS_NUEVOS))
METODOS = ("pg_mas_datos", "arboles_al_azar_mas_datos", "ajuste_mas_datos")


def evaluaciones_de_e3(r: int) -> int:
    return next(int(f["evaluaciones"]) for f in leer_filas(RESULTADOS / "e3_temperatura_reglas.csv")
                if int(f["entrenamiento"]) == r)


def formula(t0: float, t1: float, sube: float, baja: float) -> str:
    """La fórmula del barrido, con las primitivas de la PG."""
    return (f"por(por({t0:.4g}, decae(por({math.log(t0 / t1):.4g}, avance))), "
            f"decae(resta(por({baja:.4g}, lejos_del_mejor), por({sube:.4g}, sin_mejorar))))")


def formulas_al_azar(r: int, n: int) -> list:
    """Las dos temperaturas son las que probó ``ajuste`` en el mismo entrenamiento de E3."""
    e3, otros = random.Random(20_000 + r), random.Random(30_000 + r)
    formulas = []
    for _ in range(n):
        a, b = 10 ** e3.uniform(1, 4.5), 10 ** e3.uniform(0.5, 3)
        formulas.append(formula(max(a, b), min(a, b), 10 ** otros.uniform(-1, 3), 10 ** otros.uniform(-6, -2.5)))
    return formulas


def entrenar(r: int, pasos: int, hilos: int, _generaciones: int, poblacion: int) -> list:
    """Una fila por método. El número de evaluaciones, y no el de generaciones, fija el gasto."""
    inicio, n = 2000 + r, evaluaciones_de_e3(r)

    def medir(arboles):
        return evaluar([regla_de_arbol(a) for a in arboles], inicio, pasos, hilos)

    pg = evolucionar_regla(medir, generaciones=10 ** 9, tam_poblacion=poblacion, semilla=r, pset=PSET, max_evaluaciones=n)
    random.seed(10_000 + r)
    arboles = set()
    while len(arboles) < n:
        arboles.add(str(arbol_al_azar(PSET)))
    arboles, formulas = sorted(arboles), formulas_al_azar(r, n)
    ganadores = ((pg.fitness, str(pg.mejor)), mejor_de(arboles, medir(arboles)), mejor_de(formulas, medir(formulas)))
    return [dict(metodo=m, entrenamiento=r, pasos=pasos, evaluaciones=n, costo=round(c, 6), regla=regla_de_arbol(arbol),
                 historial=" ".join(f"{f:.5f}" for _, f, _ in pg.historial) if m == METODOS[0] else "")
            for m, (c, arbol) in zip(METODOS, ganadores)]


if __name__ == "__main__":
    main(entrenar, "e10_terminales", __doc__)
