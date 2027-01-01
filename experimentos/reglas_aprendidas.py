"""Qué hacen las reglas de temperatura que ganaron su entrenamiento en E3, y las mejores de E6.

    python -m experimentos.reglas_aprendidas > experimentos/resultados/REGLAS.md

Se agregó después de ver los resultados y no corre nada nuevo. Cada regla ve dos datos: ``avance``, de 0 a 1, y
``aceptados``, la fracción de cambios aceptados hace poco. Aquí se evalúa con la fracción que aceptó, en promedio,
en sus corridas de prueba.
"""

from __future__ import annotations

from collections import defaultdict
from statistics import mean, median

from experimentos.analisis import tabla
from experimentos.analisis_adf import calificacion
from experimentos.rapido import leer_filas
from experimentos.e2_piezas import RESULTADOS

METODOS = {"pg": "Evolucionadas", "arboles_al_azar": "Al azar"}
GRUPOS = (
    ("Casi constante", lambda avance, aceptados: (avance, aceptados) == ("igual", "igual")),
    ("Sube si se aceptan más cambios, sin mirar el avance", lambda avance, aceptados: (avance, aceptados) == ("igual", "sube")),
    ("Baja si se aceptan más cambios, sin mirar el avance", lambda avance, aceptados: (avance, aceptados) == ("igual", "baja")),
    ("Enfría: baja conforme avanza la corrida", lambda avance, _: avance == "baja"),
    ("Sube conforme avanza la corrida", lambda avance, _: avance == "sube"),
)
# Cómo se escribe cada operación, su nivel (1, producto; 2, suma) y desde qué nivel lleva paréntesis cada dato.
ESCRITURA = {"suma": ("{} + {}", 2, (3, 3)), "resta": ("{} − {}", 2, (3, 2)), "por": ("{} × {}", 1, (2, 2)),
             "entre": ("{} ÷ {}", 1, (2, 1)), "minimo": ("mín({}, {})", 0, (3, 3)), "maximo": ("máx({}, {})", 0, (3, 3)),
             "decae": ("e^(−{})", 0, (1,))}


def temperatura(regla: str, avance: float, aceptados: float) -> float:
    return calificacion(regla.split()[1:], {"avance": avance, "aceptados": aceptados})


def cambia(antes: float, despues: float) -> str:
    return "baja" if despues < 0.8 * antes else "sube" if despues > 1.25 * antes else "igual"


def que_hace(regla: str, aceptados: float) -> tuple:
    """Cómo cambia la temperatura de 10 a 90 % de la corrida, y de la mitad al doble de cambios aceptados."""
    return (cambia(temperatura(regla, 0.1, aceptados), temperatura(regla, 0.9, aceptados)),
            cambia(temperatura(regla, 0.5, aceptados / 2), temperatura(regla, 0.5, aceptados * 2)))


def formula(regla: str) -> str:
    """La regla en notación común: ``arbol 0.3 aceptados 900 suma por`` es ``0.3 × (aceptados + 900)``."""
    pila = []
    for x in regla.split()[1:]:
        if x in ESCRITURA:
            texto, nivel, desde = ESCRITURA[x]
            datos = [f"({t})" if n >= limite else t for (t, n), limite in zip(pila[-len(desde):], desde)]
            pila[-len(desde):] = [(texto.format(*datos), nivel)]
        else:
            pila.append((x if x in ("avance", "aceptados") else f"{float(x):,g}", 0))
    return pila[0][0]


def aceptados_en_prueba(filas: list) -> dict:
    """Fracción media de cambios aceptados de cada regla: (método, entrenamiento) -> fracción."""
    fracciones = defaultdict(list)
    for f in filas:
        metodo, _, entrenamiento = f["variante"].rpartition("_")
        fracciones[metodo, entrenamiento].append(sum(map(int, f["aceptados"].split())) / sum(map(int, f["evaluados"].split())))
    return {k: mean(v) for k, v in fracciones.items()}


def main() -> None:
    reglas = defaultdict(list)
    aceptados = aceptados_en_prueba(leer_filas(RESULTADOS / "e3_temperatura.csv"))
    for f in leer_filas(RESULTADOS / "e3_temperatura_reglas.csv"):
        if f["metodo"] in METODOS:
            reglas[f["metodo"]].append((f["regla"], aceptados[f["metodo"], f["entrenamiento"]]))
    hacen = {m: [que_hace(*x) for x in r] for m, r in reglas.items()}
    print("# Qué hacen las reglas de temperatura\n\nLo escribe `python -m experimentos.reglas_aprendidas`. Se agregó después "
          "de ver los resultados. Una regla cambia si su temperatura baja a menos de 80 % o sube a más de 125 %.\n\n"
          f"## E3: {len(reglas['pg'])} entrenamientos por método\n")
    print(tabla(["La temperatura", *METODOS.values()],
                [[nombre, *(sum(cumple(*h) for h in hacen[m]) for m in METODOS)] for nombre, cumple in GRUPOS]
                + [["Símbolos de la regla (mediana)", *(f"{median(len(r.split()) - 1 for r, _ in reglas[m]):g}" for m in METODOS)]]))
    for m, nombre in METODOS.items():
        cortas = sorted(reglas[m], key=lambda x: (len(x[0].split()), x[0]))
        for grupo in GRUPOS[:2]:
            print(f"\n{nombre}, las más cortas. {grupo[0]}:\n")
            print("\n".join(f"- `{formula(r)}`: {temperatura(r, 0.5, a):,.0f} millas a media corrida"
                            for r, a in [x for x in cortas if grupo[1](*que_hace(*x))][:3]))
    print("\n## E6: la temperatura en los tres mejores grupos de fórmulas de la repetición\n")
    mejores = sorted((f for f in leer_filas(RESULTADOS / "e6_repeticion_reglas.csv") if f["metodo"] == "una_por_nodo"),
                     key=lambda f: float(f["costo"]))[:3]
    aceptados = aceptados_en_prueba(leer_filas(RESULTADOS / "e6_repeticion.csv"))
    print(tabla(["Entrenamiento", "Temperatura", "Cambios aceptados", "Al 10 % de la corrida", "Al 90 %"],
                [[f["entrenamiento"], f"`{formula(f['regla'])}`", f"{100 * a:.1f} %",
                  *(f"{temperatura(f['regla'], p, a):,.0f} millas" for p in (0.1, 0.9))]
                 for f in mejores for a in [aceptados["una_por_nodo", f["entrenamiento"]]]]))
    print("\nEl barrido de E2 escogió, para el algoritmo completo, una temperatura que baja de 600 a 200 millas: 538 al 10 % de "
          "la corrida y 223 al 90 %.")


if __name__ == "__main__":
    main()
