"""Compila y ejecuta la versión rápida del recocido (``cpp/recocido.cpp``)."""

from __future__ import annotations

import csv
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path
from typing import Iterator

from experimentos.torneos import calendario_inicial, comprobar, escribir_entrada, leer_solucion, leer_torneo

AQUI = Path(__file__).resolve().parent
FUENTE = AQUI / "cpp" / "recocido.cpp"
PROGRAMA = AQUI / "cpp" / "recocido"
ENTRADAS = AQUI / "entradas"  # calendarios iniciales; se crean al necesitarlos

MOVIMIENTOS = ("kempe", "turnos", "sede", "equipos")


def compilador() -> str | None:
    return next((c for c in (os.environ.get("CXX"), "g++", "clang++") if c and shutil.which(c)), None)


def compilar() -> Path:
    """Compila el programa si falta o si el código cambió."""
    if not PROGRAMA.exists() or PROGRAMA.stat().st_mtime < FUENTE.stat().st_mtime:
        if compilador() is None:
            raise RuntimeError("Falta un compilador de C++ (g++ o clang++). En Windows, usa WSL.")
        # Sin -march=native ni operaciones combinadas: así los resultados no
        # dependen del modelo de procesador.
        opciones = ["-O3", "-std=c++20", "-pthread", "-ffp-contract=off"]
        if platform.machine().lower() in ("x86_64", "amd64"):
            opciones.append("-march=x86-64-v2")
        subprocess.run([compilador(), *opciones, "-o", str(PROGRAMA), str(FUENTE)], check=True)
    return PROGRAMA


def _piezas(texto: str) -> list:
    """Un árbol de PG, como ``por(avance, 0.5)``, en el orden en que se calcula."""
    salida, pendientes = [], []
    for pieza in re.findall(r"[A-Za-z_]+\(|[A-Za-z_]+|-?\d+\.?\d*(?:e[-+]?\d+)?|[(),]", texto):
        if pieza.endswith("("):
            pendientes.append(pieza[:-1])
        elif pieza == ")":
            salida.append(pendientes.pop())
        elif pieza != ",":
            salida.append(pieza)
    return salida


def regla_de_arbol(texto: str) -> str:
    """Regla de temperatura escrita como árbol, en la notación del programa."""
    return "arbol " + " ".join(_piezas(texto))


def nodos_de_arboles(textos) -> str:
    """Las cuatro calificaciones, en el orden de ``MOVIMIENTOS``, en la notación del programa."""
    return ";".join(",".join(_piezas(t)) for t in textos)


def correr(corridas: list, hilos: int = 4) -> Iterator[tuple]:
    """Ejecuta las corridas y entrega ``(índice, resultado)`` conforme terminan.

    Cada corrida es un diccionario con torneo (archivo), semilla, pasos,
    castigo, movimientos (4 fracciones, o el texto de los nodos), regla y, si se
    quiere, salida.
    """
    renglones = []
    for c in corridas:
        campos = dict(c)
        movimientos, regla = campos.pop("movimientos"), campos.pop("regla")
        if isinstance(movimientos, str):
            campos["nodos"] = movimientos
        else:
            campos["movimientos"] = ",".join(repr(float(x)) for x in movimientos)
        renglones.append(" ".join(f"{k}={v}" for k, v in campos.items()) + f" regla={regla}\n")
    proceso = subprocess.Popen([str(compilar()), str(hilos)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        proceso.stdin.writelines(renglones)
        proceso.stdin.close()
        for renglon in proceso.stdout:
            indice, _, resto = renglon.strip().partition(" ")
            if resto.startswith("error="):
                raise RuntimeError(resto)
            r = dict(par.split("=", 1) for par in resto.split())
            yield int(indice.partition("=")[2]), {
                "reglas": int(r["reglas"]), "distancia": float(r["distancia"]), "segundos": float(r["segundos"]),
                **{k: [int(x) for x in r[k].split(",")] for k in ("propuestos", "evaluados", "aceptados", "mejoras")},
                "curva": [float(x) for x in r["curva"].split(",")]}
        if proceso.wait() != 0:
            raise RuntimeError(f"El programa rápido terminó con el código {proceso.returncode}.")
    finally:
        if proceso.poll() is None:
            proceso.kill()


# ----------------------------------------------------------------------
# Corridas que se pueden interrumpir y continuar
# ----------------------------------------------------------------------
CLAVE = ("torneo", "variante", "inicio", "pasos")
MEDIDAS = ("reglas", "distancia", "segundos", "evaluados", "aceptados", "mejoras", "curva")
CASTIGO = 5_000.0  # millas por cada regla rota


def archivo_inicial(torneo: str, inicio: int) -> Path:
    """Archivo de entrada con el calendario inicial número ``inicio`` del torneo."""
    ruta = ENTRADAS / f"{torneo}_{inicio}.txt"
    if not ruta.exists():
        ENTRADAS.mkdir(exist_ok=True)
        datos = leer_torneo(torneo)
        escribir_entrada(datos, calendario_inicial(datos, inicio), ruta)
    return ruta


def leer_filas(ruta) -> list:
    if not Path(ruta).exists():
        return []
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def completar(ruta, corridas: list, hilos: int = 4) -> None:
    """Ejecuta las corridas que faltan en el CSV y agrega cada una al terminar.

    Cada corrida tiene torneo, variante, inicio, pasos, movimientos y regla. El
    calendario inicial y la semilla dependen solo de ``inicio``, así que todas
    las variantes empiezan igual. Si el proceso se corta, basta repetirlo.

    Las soluciones quedan en una carpeta con el nombre del CSV. El revisor de
    ``torneos.py`` mide cada una antes de anotarla.
    """
    hechas = {tuple(fila[k] for k in CLAVE) for fila in leer_filas(ruta)}
    faltan = [c for c in corridas if tuple(str(c[k]) for k in CLAVE) not in hechas]
    if not faltan:
        return
    carpeta = Path(ruta).with_suffix("")
    carpeta.mkdir(parents=True, exist_ok=True)
    nuevo = not Path(ruta).exists()
    salidas = [carpeta / (re.sub(r"[^\w.]+", "-", "_".join(str(c[k]) for k in CLAVE)) + ".csv") for c in faltan]
    entradas = [{"torneo": archivo_inicial(c["torneo"], c["inicio"]), "semilla": c["inicio"], "pasos": c["pasos"],
                 "castigo": CASTIGO, "movimientos": c["movimientos"], "regla": c["regla"], "salida": salida}
                for c, salida in zip(faltan, salidas)]
    with open(ruta, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if nuevo:
            w.writerow([*CLAVE, *MEDIDAS])
        for k, r in correr(entradas, hilos):
            comprobar(leer_torneo(faltan[k]["torneo"]), leer_solucion(salidas[k]), r["reglas"], r["distancia"])
            w.writerow([*(faltan[k][x] for x in CLAVE),
                        *(" ".join(str(round(v)) for v in r[m]) if isinstance(r[m], list) else r[m] for m in MEDIDAS)])
            f.flush()
