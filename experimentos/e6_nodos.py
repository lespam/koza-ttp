"""E6. PG de estructura fija: cada nodo del recocido es su propia ADF.

La estructura es el algoritmo completo de E2. La PG escribe cinco programas: la
temperatura y una calificación para cada movimiento
(``programa_genetico/motor_turnos_nodos.py``). Los métodos gastan lo mismo:

- ``una_por_nodo``, ``juntas``, ``compartida`` y ``sin_informacion``: las
  variantes de ADF;
- ``azar``: programas de la generación 0 de ``una_por_nodo``, sin evolucionar;
- ``ajuste``: barrido de seis números, un peso por movimiento y la temperatura
  inicial y final;
- ``ajuste_con_informacion``: barrido de los números de una fórmula escrita a
  mano, peso · e^(−a · series − b · lejos).

En el entrenamiento ``r`` todos practican con los mismos calendarios, distintos en
cada entrenamiento. Al final, los 10 mejores programas de cada método se prueban
en 10 calendarios nuevos y queda el de mejor promedio.

    python -m experimentos.e6_nodos entrenar --entrenamientos 301 312
    python -m experimentos.e6_nodos probar

Agregado después de ver los resultados. Un paso con programas tarda más que uno del
algoritmo de E2, y ``mismo_tiempo`` corre ese algoritmo con todos los pasos que caben
en el tiempo de la PG y de la fórmula. La repetición de H8 usa otros calendarios:

    python -m experimentos.e6_nodos mismo_tiempo
    python -m experimentos.e6_nodos entrenar --nombre e6_repeticion --metodos una_por_nodo azar --entrenamientos 313 336
    python -m experimentos.e6_nodos probar --nombre e6_repeticion --inicios 5011 5020
"""

from __future__ import annotations

import argparse
import csv
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from experimentos.e2_piezas import REPARTO, RESULTADOS, costo, reglas_elegidas
from experimentos.rapido import CASTIGO, archivo_inicial, completar, correr, leer_filas, nodos_de_arboles, regla_de_arbol
from experimentos.torneos import OFICIAL, PUBLICADO, TORNEOS
from programa_genetico.motor_turnos_nodos import VARIANTES, al_azar, evolucionar, textos

PRACTICA = ("DIV4", "MLB2016")
REFERENCIA = {**PUBLICADO, **OFICIAL}
FINALISTAS, PRUEBAS_FINALES = 10, 10
CAMPOS = ("metodo", "entrenamiento", "pasos", "evaluaciones", "costo", "movimientos", "regla")


def como_corrida(programa) -> tuple:
    """(movimientos, regla) de los cinco programas de la PG."""
    temperatura, *nodos = programa
    return nodos_de_arboles(nodos), regla_de_arbol(temperatura)


def evaluar(candidatos: list, inicios, pasos: int, hilos: int) -> list:
    """Costo de cada (movimientos, regla): promedio de ln(costo / referencia) en los torneos de práctica."""
    casos = [(t, i) for i in inicios for t in PRACTICA]
    corridas = [dict(torneo=archivo_inicial(t, i), semilla=i, pasos=pasos, castigo=CASTIGO, movimientos=m, regla=regla)
                for m, regla in candidatos for t, i in casos]
    valores = [[0.0] * len(casos) for _ in candidatos]
    for k, r in correr(corridas, hilos):  # llegan conforme terminan
        candidato, caso = divmod(k, len(casos))
        valores[candidato][caso] = math.log(costo(r) / REFERENCIA[casos[caso][0]])
    return [math.fsum(v) / len(v) for v in valores]


def mejores(candidatos: list, costos: list, cuantos: int) -> list:
    return [candidatos[i] for i in sorted(range(len(candidatos)), key=costos.__getitem__)[:cuantos]]


# ----------------------------------------------------------------------
# Controles: candidatos al azar, sin evolución
# ----------------------------------------------------------------------
def programa_al_azar(_rng) -> tuple:
    variante = VARIANTES["una_por_nodo"]
    return como_corrida(textos(variante, al_azar(variante.adf)))


def _numeros(rng) -> tuple:
    """Cuatro pesos que suman 1 y una regla de temperatura, como en E3."""
    pesos = [rng.expovariate(1) for _ in range(4)]
    a, b = 10 ** rng.uniform(1, 4.5), 10 ** rng.uniform(0.5, 3)
    return [f"{p / sum(pesos):.4g}" for p in pesos], f"geometrica {max(a, b):.4g} {min(a, b):.4g}"


def numeros_al_azar(rng) -> tuple:
    pesos, regla = _numeros(rng)
    return nodos_de_arboles(pesos), regla


def formula_al_azar(rng) -> tuple:
    pesos, regla = _numeros(rng)
    a, b = 10 ** rng.uniform(-2, 0), 10 ** rng.uniform(-1, 1)
    return nodos_de_arboles(f"por({p}, decae(suma(por({a:.4g}, series), por({b:.4g}, lejos))))" for p in pesos), regla


CONTROLES = {"azar": programa_al_azar, "ajuste": numeros_al_azar, "ajuste_con_informacion": formula_al_azar}
METODOS = (*VARIANTES, *CONTROLES)
CON_SU_TIEMPO = ("una_por_nodo", "ajuste_con_informacion")  # el algoritmo de E2 corre lo que tardan estos


def entrenar(metodo: str, r: int, pasos: int, hilos: int, generaciones: int, por_generacion: int) -> dict:
    """``r`` fija los calendarios de práctica y las semillas."""
    base = 100 * r
    if metodo in VARIANTES:
        def medir(programas, g):
            return evaluar([como_corrida(p) for p in programas], [base + g], pasos, hilos)
        finalistas = [como_corrida(p) for p in evolucionar(VARIANTES[metodo], medir, generaciones, por_generacion,
                                                           FINALISTAS, semilla=r)]
    else:
        random.seed(r)  # la generación 0 de la PG son los primeros programas al azar
        rng = random.Random(r)
        n = generaciones * por_generacion
        # Dos tercios son candidatos nuevos. La sexta parte mejor de ellos se mide dos veces más.
        todos = [CONTROLES[metodo](rng) for _ in range(2 * n // 3)]
        costos = evaluar(todos, [base], pasos, hilos)
        buenos = mejores(todos, costos, n // 6)
        primera = dict(zip(todos, costos))
        otras = evaluar(buenos, [base + 1, base + 2], pasos, hilos)
        finalistas = mejores(buenos, [primera[b] + 2 * o for b, o in zip(buenos, otras)], FINALISTAS)
    finales = evaluar(finalistas, range(base + 50, base + 50 + PRUEBAS_FINALES), pasos, hilos)
    (movimientos, regla), = mejores(finalistas, finales, 1)
    return dict(metodo=metodo, entrenamiento=r, pasos=pasos,
                evaluaciones=generaciones * por_generacion + len(finalistas) * PRUEBAS_FINALES,
                costo=round(min(finales), 6), movimientos=movimientos, regla=regla)


def metodo_de(variante: str) -> str:
    """``azar_301`` es del método ``azar``. Lo escrito a mano no tiene entrenamientos."""
    metodo, _, r = variante.rpartition("_")
    return metodo if r.isdigit() else variante


def corridas_de_prueba(reglas: list, torneos, inicios, pasos: int) -> list:
    todas = [(f"{f['metodo']}_{f['entrenamiento']}", f["movimientos"], f["regla"]) for f in reglas]
    # El algoritmo completo de E2, con su reparto fijo y con el mismo reparto escrito en los nodos.
    regla = reglas_elegidas(RESULTADOS / "e2_ajuste.csv")["completo"]
    todas += [("a_mano", tuple(REPARTO.values()), regla),
              ("a_mano_en_nodos", nodos_de_arboles(map(str, REPARTO.values())), regla)]
    return [dict(torneo=t, variante=v, inicio=i, pasos=pasos, movimientos=m, regla=regla)
            for i in inicios for v, m, regla in todas for t in torneos]


def con_el_tiempo_de(metodo: str, pasos: int) -> str:
    """Nombre del algoritmo de E2 cuando corre lo que ``metodo`` tarda en ``pasos`` pasos."""
    return f"a_mano con el tiempo de {metodo} en {pasos} pasos"


def corridas_en_el_mismo_tiempo(filas: list) -> list:
    """El algoritmo de E2 con los pasos que caben en el tiempo de cada método de ``CON_SU_TIEMPO``."""
    segundos, inicios = defaultdict(list), defaultdict(set)
    for f in filas:
        caso = metodo_de(f["variante"]), f["torneo"], int(f["pasos"])
        segundos[caso].append(float(f["segundos"]))
        inicios[caso].add(int(f["inicio"]))
    regla = reglas_elegidas(RESULTADOS / "e2_ajuste.csv")["completo"]
    return [dict(torneo=t, variante=con_el_tiempo_de(m, pasos), inicio=i, movimientos=tuple(REPARTO.values()),
                 regla=regla, pasos=round(pasos * mean(segundos[m, t, pasos]) / mean(segundos["a_mano", t, pasos])))
            for m in CON_SU_TIEMPO for base, t, pasos in inicios if base == "a_mano"
            for i in sorted(inicios["a_mano", t, pasos] & inicios[m, t, pasos])]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etapa", choices=("entrenar", "probar", "mismo_tiempo"))
    p.add_argument("--entrenamientos", type=int, nargs=2, default=(301, 312), metavar=("PRIMERO", "ÚLTIMO"))
    p.add_argument("--metodos", nargs="+", choices=METODOS, default=METODOS)
    p.add_argument("--pasos", type=int, default=300_000)
    p.add_argument("--generaciones", type=int, default=15)
    p.add_argument("--por-generacion", type=int, default=60)
    p.add_argument("--torneos", nargs="+", choices=TORNEOS, default=TORNEOS)
    p.add_argument("--inicios", type=int, nargs=2, default=(5001, 5010), metavar=("PRIMERO", "ÚLTIMO"))
    p.add_argument("--hilos", type=int, default=4)
    p.add_argument("--nombre", default="e6_nodos", help="nombre de los archivos de resultados")
    p.add_argument("--carpeta", type=Path, default=RESULTADOS)
    a = p.parse_args()
    archivo = a.carpeta / f"{a.nombre}_reglas.csv"
    filas = leer_filas(archivo)
    pruebas = a.carpeta / f"{a.nombre}.csv"
    if a.etapa == "probar":
        completar(pruebas, corridas_de_prueba([f for f in filas if f["metodo"] in a.metodos], a.torneos,
                                              range(a.inicios[0], a.inicios[1] + 1), a.pasos), a.hilos)
        return
    if a.etapa == "mismo_tiempo":
        completar(a.carpeta / f"{a.nombre}_mismo_tiempo.csv", corridas_en_el_mismo_tiempo(leer_filas(pruebas)), a.hilos)
        return
    hechos = {(f["metodo"], int(f["entrenamiento"])) for f in filas}
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with open(archivo, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        if not filas:
            w.writeheader()
        for r in range(a.entrenamientos[0], a.entrenamientos[1] + 1):
            for metodo in a.metodos:
                if (metodo, r) not in hechos:
                    w.writerow(entrenar(metodo, r, a.pasos, a.hilos, a.generaciones, a.por_generacion))
                    f.flush()


if __name__ == "__main__":
    main()
