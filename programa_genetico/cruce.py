"""Cruce de un punto que respeta la semilla.

``deap.gp.cxOnePoint`` elige el tipo del corte desde un ``set`` de clases. El
orden de ese conjunto depende de la memoria, así que dos corridas con la misma
semilla podían dar resultados distintos. Aquí los tipos comunes van en una
lista, en el orden en que aparecen en el primer árbol.

No depende de Django.
"""

from __future__ import annotations

import random


def cruce_un_punto(ind1, ind2):
    """Intercambia un subárbol del mismo tipo entre dos árboles con tipos."""
    if len(ind1) < 2 or len(ind2) < 2:
        return ind1, ind2
    tipos1, tipos2 = {}, {}
    for tipos, ind in ((tipos1, ind1), (tipos2, ind2)):
        for i, nodo in enumerate(ind[1:], 1):  # la raíz no se corta
            tipos.setdefault(nodo.ret, []).append(i)
    comunes = [tipo for tipo in tipos1 if tipo in tipos2]
    if comunes:
        tipo = random.choice(comunes)
        corte1 = ind1.searchSubtree(random.choice(tipos1[tipo]))
        corte2 = ind2.searchSubtree(random.choice(tipos2[tipo]))
        ind1[corte1], ind2[corte2] = ind2[corte2], ind1[corte1]
    return ind1, ind2
