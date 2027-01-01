"""El problema del viajante para E16: instancias, piezas de los programas y cómo se aplican.

Un programa transforma una ruta. Tiene la misma forma que una receta de
``motor_turnos_pg.py``, con las ciudades en el lugar de los turnos::

    para cada ciudad c:  ruta = ADF_ciudad(ruta, c)
    ruta = AJUSTE(ruta)

Las piezas son las de las recetas, con los cambios conocidos del viajante:

| Receta de béisbol | Programa del viajante |
| --- | --- |
| ``kempe_si_mejora`` | ``dos_opt``: une a con b y voltea lo que queda en medio |
| ``kempe_tolerante`` | ``dos_opt_tolerante``: también acepta alargar la ruta menos de 0.3 % |
| ``mejor_kempe`` | ``mejor_dos_opt``: prueba todas las b y usa la mejor |
| ``turnos_si_mejora`` | ``intercambiar``: a y b cambian de lugar |
| ``invertir_si_mejora`` | ``insertar``: a pasa a estar entre b y la que sigue de b |
| ``siguiente``, ``anterior`` | ``siguiente``, ``anterior``: las vecinas en la ruta |
| ``rival_en``, ``mas`` | ``cercana(c, k)``: la k-ésima ciudad más cercana a c |
| ``otro_desfase`` | ``mas(k)``: k + 1 |
| ``mas_viaja`` | ``tramo_largo``: donde empieza el tramo más largo |

Un movimiento es medir una vez cuánto cambia la ruta. Un cambio que deja la misma
ruta no se cuenta.

Aquí cada pieza está escrita de forma lenta y directa: arma la ruta nueva y vuelve a
sumar sus tramos. Los experimentos usan ``cpp/viajante.cpp``, que da lo mismo. Las
instancias son las de TSPLIB (Reinelt, 1991). Se descargan de su página oficial y se
comprueban con SHA-256. Las distancias son enteras, como pide TSPLIB (``EUC_2D``).
"""

from __future__ import annotations

import ctypes
import functools
import gzip
import hashlib
import math
import platform
import random
import re
import subprocess
import urllib.request
from array import array
from pathlib import Path

from deap import gp

from experimentos.rapido import compilador

AQUI = Path(__file__).resolve().parent
FUENTE, PROGRAMA = AQUI / "cpp" / "viajante.cpp", AQUI / "cpp" / "viajante.so"
CARPETA = AQUI / "entradas" / "tsplib"
PAGINA = "https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/"

# Largo de la ruta óptima, publicado en la página de TSPLIB, y SHA-256 del archivo sin comprimir.
DE_PRUEBA = {  # las EUC_2D de 50 a 99 ciudades: solo para probar el programa
    "eil51": (426, "66c05ad077ffd64d5778e358bbd16be049f8c8ae880cbd24f034487331d1ccce"),
    "berlin52": (7_542, "8496a5838133e3c3eb25a9fa8893b1ac302593fc8dc325350643a0cabd8abadc"),
    "st70": (675, "60c09e8886609bf22d6dc699fe7d7aa1924207d084578aad1a377ec65cf15b1b"),
    "eil76": (538, "74a81d109969e0e46ecc62ff9bd051bfce36b508326bfcd22168e58d03af2447"),
    "pr76": (108_159, "5746518c9358041835e887663ad6c8b65432ff4b21eabf69e46417b4324ddcec"),
    "rat99": (1_211, "f880e9afe0b655b5b0deae0b8835a5b48622172e28a1c1fc9bf70100cb97b46a"),
}
DECIDEN = {  # todas las EUC_2D de 100 a 200 ciudades
    "kroA100": (21_282, "e103100c1cf31dfc06be95a9d04011b5a8753bb65a3339594ca34404e574bdf5"),
    "kroB100": (22_141, "283d8c912e3334deea76cc9fe95e915d09111979e7753d0affaf14d9aa21cdbe"),
    "kroC100": (20_749, "aef750b8051e011df3b0fae21f4d71273cf129bcf7f2a9b697c2406bcaec68d2"),
    "kroD100": (21_294, "e2297d9c40abc8341792e7b785e7a9c04ed21dfda0c667d9388888b4ba8cb52d"),
    "kroE100": (22_068, "de5a20663b3903407150d1798c9be517d2df2030d7a910ddc9fc3c024a5c3bb4"),
    "rd100": (7_910, "6f62863c4f5d9fe1d7226077923716b8d0ba76d58bae7eb65fdaff127c5cdf5c"),
    "eil101": (629, "537eb4836839ec6e4ff02fb9ca6833fa083a398b5fbb076b05954f0cbb7053c4"),
    "lin105": (14_379, "8d34cafef4279bf6ab077a5c5c75bc4757a509f9cbbfd42f7e3170a5e280e1cb"),
    "pr107": (44_303, "e0d774d2e853fbb1a507f06e8aa83e625690edc29866268e970471ea6febf65b"),
    "pr124": (59_030, "88d68985ef106d22d1f71ed596dbb19d044b4ef6c848015ed42be5f36bb95f45"),
    "bier127": (118_282, "a4c944ca4b32fc9facd00ab664e47ebc37853f4349b971e5094cea4215ff71da"),
    "ch130": (6_110, "b9304715dff0085925598a51f36c24b7cf390cb991bd8262f061dd7497bd8742"),
    "pr136": (96_772, "15b7b21610bcc291167d380367f9e2f220a9ba1ad8216567c899e9382f9952c4"),
    "pr144": (58_537, "b392bffad739740403404e3c7d4d2d8918fb6bd39f585ed18c5c42b62d96c0ad"),
    "ch150": (6_528, "05abd424f773269b13477d367e534797aac080fb536a28074a72a9c0ba8064f5"),
    "kroA150": (26_524, "acfeddc0cf4dd78ae69dd0c379b52b4031a4a8daa61a0cab3f46c1e3e2a616ba"),
    "kroB150": (26_130, "f6c573fc55f60d90573f09cee01c0c6e09eef87f1315ac8fb6cd2719a1cfd468"),
    "pr152": (73_682, "3448615f2e08f5f1d5a0f6114893c0c0a3e6faae426bb245b8c64a89ff4d032b"),
    "u159": (42_080, "1659117da1c9b76e2d63a2a622a3991660a1df655c03f31bb9b2e95f5c7e0365"),
    "rat195": (2_323, "8218a9ebc7b7af2044cf8a27929513eb6975e75af2a87ddae8510c6f275796a5"),
    "d198": (15_780, "d4383f7a91eabb83f8b1be9b4b7bf98bf15f8c87851ad99e6aa6719046d414df"),
    "kroA200": (29_368, "fd1f7640e823286826796bfccd103787c25f0b52e7275fae7eabf286303c0cbe"),
    "kroB200": (29_437, "baa5fbfda220b226623cad864e30feb180889d4fff430332667eae0e726799d2"),
}


# ----------------------------------------------------------------------
# Instancias
# ----------------------------------------------------------------------
def leer_coordenadas(nombre: str) -> list:
    """Las coordenadas de una instancia. La descarga si falta."""
    ruta = CARPETA / f"{nombre}.tsp"
    if not ruta.exists():
        with urllib.request.urlopen(f"{PAGINA}{nombre}.tsp.gz", timeout=60) as r:
            texto = gzip.decompress(r.read())
        CARPETA.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(texto)
    texto = ruta.read_bytes()
    if hashlib.sha256(texto).hexdigest() != {**DE_PRUEBA, **DECIDEN}[nombre][1]:
        raise RuntimeError(f"{ruta} no es el archivo que se usó en E16.")
    encabezado, _, resto = texto.decode("latin-1").partition("NODE_COORD_SECTION")
    if not re.search(r"EDGE_WEIGHT_TYPE\s*:\s*EUC_2D", encabezado):
        raise RuntimeError(f"{nombre} no usa distancias EUC_2D.")
    puntos = []
    for renglon in resto.split("\n"):
        campos = renglon.split()
        if len(campos) != 3:
            if puntos:
                break
            continue
        puntos.append((float(campos[1]), float(campos[2])))
    if len(puntos) != int(re.search(r"DIMENSION\s*:\s*(\d+)", encabezado)[1]):
        raise RuntimeError(f"{nombre}: faltan ciudades.")
    return puntos


def largo_de(puntos: list, ruta) -> int:
    """El revisor: mide una ruta con las coordenadas. Falla si no pasa una vez por cada ciudad."""
    if sorted(ruta) != list(range(len(puntos))):
        raise RuntimeError("La ruta no pasa una vez por cada ciudad.")
    return sum(int(math.dist(puntos[a], puntos[b]) + 0.5) for a, b in zip(ruta, [*ruta[1:], ruta[0]]))


class Instancia:
    def __init__(self, nombre: str, puntos: list | None = None):
        self.nombre, self.puntos = nombre, puntos or leer_coordenadas(nombre)
        self.n = n = len(self.puntos)
        self.d = [[int(math.hypot(a[0] - b[0], a[1] - b[1]) + 0.5) for b in self.puntos] for a in self.puntos]
        self.cercanas = [sorted((b for b in range(n) if b != a), key=lambda b: (self.d[a][b], b)) for a in range(n)]
        self._d = array("i", [x for fila in self.d for x in fila])
        self._cercanas = array("i", [x for fila in self.cercanas for x in fila])
        self._final = array("i", bytes(4 * n))

    def inicio(self, semilla: int) -> array:
        """Una ruta al azar. Solo depende de la instancia y de la semilla."""
        ruta = list(range(self.n))
        random.Random(f"{self.nombre} {semilla}").shuffle(ruta)
        return array("i", ruta)

    def aplicar(self, programa: tuple, inicio: array, limite: int | None = None) -> tuple:
        """(largo, movimientos, ruta) que deja el programa, ya en números. ``inicio`` no cambia."""
        movimientos = ctypes.c_int64()
        largo = biblioteca().aplicar(
            self.n, _puntero(self._d), _puntero(self._cercanas), *map(_puntero, programa), _puntero(inicio),
            -1 if limite is None else limite, _puntero(self._final), ctypes.byref(movimientos))
        return largo, movimientos.value, self._final[:]

    def sueltos(self, inicio: array, cuantos: int, semilla: int) -> tuple:
        """(largo, ruta) después de ``cuantos`` cambios al azar que solo se aceptan si acortan la ruta."""
        largo = biblioteca().sueltos(self.n, _puntero(self._d), _puntero(self._cercanas), _puntero(inicio), cuantos,
                                     semilla, _puntero(self._final))
        return largo, self._final[:]


def _puntero(numeros: array):
    return (ctypes.c_int32 * len(numeros)).from_buffer(numeros)


@functools.lru_cache(maxsize=1)
def biblioteca() -> ctypes.CDLL:
    """Compila ``viajante.cpp`` si falta o si cambió, y la carga."""
    if not PROGRAMA.exists() or PROGRAMA.stat().st_mtime < FUENTE.stat().st_mtime:
        if compilador() is None:
            raise RuntimeError("Falta un compilador de C++ (g++ o clang++). En Windows, usa WSL.")
        opciones = ["-O3", "-std=c++20", "-shared", "-fPIC"]
        if platform.machine().lower() in ("x86_64", "amd64"):
            opciones.append("-march=x86-64-v2")
        subprocess.run([compilador(), *opciones, "-o", str(PROGRAMA), str(FUENTE)], check=True)
    b, numeros, entero = ctypes.CDLL(str(PROGRAMA)), ctypes.POINTER(ctypes.c_int32), ctypes.c_int64
    b.aplicar.argtypes = [ctypes.c_int32, *[numeros] * 5, entero, numeros, ctypes.POINTER(entero)]
    b.sueltos.argtypes = [ctypes.c_int32, *[numeros] * 3, entero, ctypes.c_uint64, numeros]
    b.aplicar.restype = b.sueltos.restype = entero
    return b


# ----------------------------------------------------------------------
# Piezas, escritas de forma lenta y directa
# ----------------------------------------------------------------------
class Ruta:
    def __init__(self, instancia: Instancia, orden, limite: float = math.inf):
        self.instancia, self.orden, self.limite, self.movimientos = instancia, list(orden), limite, 0

    def medir(self, orden) -> int:
        d = self.instancia.d
        return sum(d[a][b] for a, b in zip(orden, [*orden[1:], orden[0]]))

    def probar(self, orden) -> float:
        """Cuánto se alarga la ruta con ese orden. Infinito si es la misma o si ya no quedan movimientos."""
        def tramos(x):
            return {frozenset(t) for t in zip(x, [*x[1:], x[0]])}

        if self.movimientos >= self.limite or tramos(orden) == tramos(self.orden):
            return math.inf
        self.movimientos += 1
        return self.medir(orden) - self.medir(self.orden)


class Ciudad(int):
    pass


class Lugar(int):
    pass


def _volteada(ruta, a, b) -> list:
    i, j = sorted((ruta.orden.index(a), ruta.orden.index(b)))
    return [*ruta.orden[:i + 1], *reversed(ruta.orden[i + 1:j + 1]), *ruta.orden[j + 1:]]


def _si(ruta, nueva, milesimas: int = 0):
    """Acepta la ruta nueva si es más corta, o si se alarga menos de esas milésimas."""
    if 1000 * ruta.probar(nueva) < milesimas * ruta.medir(ruta.orden):
        ruta.orden = nueva
    return ruta


def dos_opt(ruta, a, b):
    return _si(ruta, _volteada(ruta, a, b))


def dos_opt_tolerante(ruta, a, b):
    """0.3 % de la ruta es lo que 5,000 km son de una temporada de MLB."""
    return _si(ruta, _volteada(ruta, a, b), milesimas=3)


def mejor_dos_opt(ruta, a):
    opciones = [_volteada(ruta, a, b) for b in range(len(ruta.orden))]
    difs = [ruta.probar(x) for x in opciones]
    if min(difs) < 0:
        ruta.orden = opciones[difs.index(min(difs))]
    return ruta


def intercambiar(ruta, a, b):
    return _si(ruta, [b if c == a else a if c == b else c for c in ruta.orden])


def insertar(ruta, a, b):
    if a == b:
        return ruta
    nueva = [c for c in ruta.orden if c != a]
    nueva.insert(nueva.index(b) + 1, a)
    return _si(ruta, nueva)


def siguiente(ruta, c):
    return Ciudad(ruta.orden[(ruta.orden.index(c) + 1) % len(ruta.orden)])


def anterior(ruta, c):
    return Ciudad(ruta.orden[ruta.orden.index(c) - 1])


def tramo_largo(ruta):
    d = ruta.instancia.d
    return Ciudad(max(ruta.orden, key=lambda c: d[c][siguiente(ruta, c)]))


def mas(k):
    return Lugar(k + 1)


# El número de cada pieza en viajante.cpp.
NUMEROS = {nombre: i for i, nombre in enumerate((
    "ruta", "dos_opt", "dos_opt_tolerante", "mejor_dos_opt", "intercambiar", "insertar", "ciudad", "otra_ciudad",
    "siguiente", "anterior", "cercana", "tramo_largo", "lugar", "mas"))}


def _ciudad_al_azar(n):
    return Ciudad(random.randrange(n))


def _lugar_al_azar(n):
    return Lugar(random.randrange(1, n))


def crear_psets(instancia: Instancia) -> tuple:
    """(ADF_ciudad, AJUSTE)."""
    n = instancia.n

    def cercana(c, k):
        return Ciudad(instancia.cercanas[c][(k - 1) % (n - 1)])

    adf = gp.PrimitiveSetTyped("ADF_ciudad", [Ruta, Ciudad], Ruta)
    ajuste = gp.PrimitiveSetTyped("AJUSTE", [Ruta], Ruta)
    for ps in (adf, ajuste):
        for pieza in (dos_opt, dos_opt_tolerante, intercambiar, insertar):
            ps.addPrimitive(pieza, [Ruta, Ciudad, Ciudad], Ruta)
        ps.addPrimitive(mejor_dos_opt, [Ruta, Ciudad], Ruta)
        ps.addPrimitive(siguiente, [Ruta, Ciudad], Ciudad)
        ps.addPrimitive(anterior, [Ruta, Ciudad], Ciudad)
        ps.addPrimitive(cercana, [Ciudad, Lugar], Ciudad)
        ps.addPrimitive(tramo_largo, [Ruta], Ciudad)
        ps.addPrimitive(mas, [Lugar], Lugar)
        ps.addEphemeralConstant(f"ciudad_{n}", functools.partial(_ciudad_al_azar, n), Ciudad)
        ps.addEphemeralConstant(f"lugar_{n}", functools.partial(_lugar_al_azar, n), Lugar)
    adf.renameArguments(ARG0="ruta", ARG1="ciudad")
    ajuste.renameArguments(ARG0="ruta")
    return adf, ajuste


def en_numeros(arbol) -> array:
    """El árbol en la notación de ``viajante.cpp``."""
    numeros = []
    for x in arbol:
        if isinstance(x, gp.Primitive):
            numeros.append(NUMEROS[x.name])
        elif isinstance(x.value, (Ciudad, Lugar)):
            numeros += (NUMEROS["otra_ciudad" if isinstance(x.value, Ciudad) else "lugar"], int(x.value))
        else:
            numeros.append(NUMEROS[x.value])
    return array("i", numeros)


def aplicar_lento(instancia: Instancia, arboles, psets, inicio, limite: int | None = None) -> tuple:
    """Lo mismo que ``Instancia.aplicar``, con las piezas de este archivo."""
    adf, ajuste = (gp.compile(arbol, ps) for arbol, ps in zip(arboles, psets))
    ruta, antes = Ruta(instancia, inicio, math.inf if limite is None else limite), -1
    while antes < ruta.movimientos < ruta.limite:
        antes = ruta.movimientos
        for c in range(instancia.n):
            adf(ruta, Ciudad(c))
        ajuste(ruta)
        if limite is None:
            break
    return ruta.medir(ruta.orden), ruta.movimientos, array("i", ruta.orden)
