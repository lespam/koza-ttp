"""Pruebas de los experimentos.

Necesitan los paquetes de ``experimentos/requisitos.txt``. Las del programa
rápido necesitan además un compilador de C++. Sin ellos, se saltan.
"""

import csv
import itertools
import random
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path
from statistics import mean
from unittest import mock
from xml.etree import ElementTree

from django.test import SimpleTestCase

try:
    import networkx  # noqa: F401
    import scipy  # noqa: F401
except ImportError as error:
    raise unittest.SkipTest(f"Falta un paquete de experimentos/requisitos.txt: {error.name}")

from experimentos import (analisis, cota, e1_operadores, e2_piezas, e3_recetas, e3_temperatura, extras, figuras,
                          rapido, soluciones)
from experimentos.torneos import (DATOS, KM_POR_MILLA, OFICIAL, PUBLICADO, TORNEOS, Torneo, calendario_inicial,
                                  como_solucion, comprobar, escribir_entrada, leer_solucion, leer_torneo, revisar)


class TorneosTests(SimpleTestCase):
    def test_soluciones_publicadas(self):
        """El revisor obtiene el valor publicado por Moody y ninguna regla rota."""
        for nombre, valor in PUBLICADO.items():
            solucion = leer_solucion(DATOS / "moody" / f"{nombre}-Solution.txt")
            self.assertEqual(revisar(leer_torneo(nombre), solucion), (valor, []))
            comprobar(leer_torneo(nombre), solucion, 0, valor)
            for reglas, distancia in ((1, valor), (0, valor - 1)):
                with self.assertRaises(RuntimeError):
                    comprobar(leer_torneo(nombre), solucion, reglas, distancia)

    def test_calendario_inicial(self):
        """Respeta las series de cada pareja, no tiene choques y depende solo de la semilla."""
        for nombre in TORNEOS:
            torneo = leer_torneo(nombre)
            calendario = calendario_inicial(torneo, 7)
            self.assertEqual(calendario, calendario_inicial(torneo, 7))
            _, problemas = revisar(torneo, como_solucion(torneo, calendario))
            permitidos = ("seguidas", "repite rival")  # el recocido corrige estas dos reglas
            self.assertTrue(all(any(p in problema for p in permitidos) for problema in problemas), problemas[:3])


class SolucionesTests(SimpleTestCase):
    def test_mejores_soluciones_guardadas(self):
        """No rompen reglas y viajan más que la cota inferior y menos que la referencia."""
        cotas = {f["torneo"]: float(f["millas"]) for f in rapido.leer_filas(cota.RESULTADOS / "cota.csv")}
        for nombre, referencia in {**PUBLICADO, **OFICIAL}.items():
            millas, problemas = soluciones.medir(nombre)
            self.assertEqual(problemas, [], nombre)
            self.assertTrue(cotas[nombre] < millas < referencia, f"{nombre}: {millas}")

    def test_formato_de_robinx(self):
        """El XML, leído de vuelta, es la misma solución y dice el mismo viaje."""
        for nombre in PUBLICADO:
            raiz = ElementTree.fromstring(soluciones.solucion_en_robinx(nombre).encode())
            torneo = leer_torneo(nombre)
            leida = como_solucion(torneo, [(int(s.get("home")), int(s.get("away")), int(s.get("slot")))
                                           for s in raiz.iter("ScheduledMatch")])
            self.assertEqual(leida, leer_solucion(soluciones.MEJORES / f"{nombre}.csv"))
            millas = float(raiz.find("MetaData/ObjectiveValue").get("objective"))
            self.assertEqual(millas, soluciones.medir(nombre)[0])
            minimo = ElementTree.fromstring(soluciones.cota_en_robinx(nombre).encode())
            self.assertLess(float(minimo.findtext("LowerBound/Objective")), millas)


class CotaTests(SimpleTestCase):
    def test_contra_todas_las_giras_posibles(self):
        rng = random.Random(1)
        for _ in range(5):
            distancia, series = ([[0 if i == j else rng.randint(*rango) for j in range(4)] for i in range(4)]
                                 for rango in ((10, 99), (1, 2)))
            torneo = Torneo("prueba", distancia, series)
            fuera = [j for j in range(1, 4) for _ in range(series[j][0])]
            minimo = min(self.viaje([0, *orden, 0], cortes, distancia) for orden in itertools.permutations(fuera)
                         for cortes in itertools.product((False, True), repeat=len(fuera) - 1))
            self.assertAlmostEqual(cota.viaje_minimo(torneo, 0), minimo, places=3)

    def viaje(self, ruta, cortes, distancia):
        """Millas de la ruta si el equipo pasa por casa en cada corte. Infinito si rompe una regla."""
        seguidas, millas = 1, distancia[ruta[0]][ruta[1]] + distancia[ruta[-2]][ruta[-1]]
        for a, b, por_casa in zip(ruta[1:], ruta[2:-1], cortes):
            seguidas = 1 if por_casa else seguidas + 1
            if seguidas > 3 or (a == b and not por_casa):
                return float("inf")
            millas += distancia[a][0] + distancia[0][b] if por_casa else distancia[a][b]
        return millas

    def test_contra_programacion_dinamica(self):
        """Otro método exacto obtiene la misma cota: elige la mejor gira que incluye la primera sede pendiente."""
        for nombre in ("DIV1", "DIV2"):
            torneo = leer_torneo(nombre)
            minimo = sum(self.por_dinamica(torneo, equipo) for equipo in range(torneo.equipos))
            self.assertAlmostEqual(cota.cota(torneo), minimo, places=2)

    def por_dinamica(self, torneo, casa):
        sedes = [j for j in range(torneo.equipos) if torneo.en_casa[j][casa]]

        @lru_cache(None)
        def gira(paradas):  # millas de la mejor gira con esas paradas, sin repetir rival en series seguidas
            rutas = [(casa, *orden, casa) for orden in itertools.permutations(paradas)
                     if all(a != b for a, b in itertools.pairwise(orden))]
            return min((sum(torneo.distancia[a][b] for a, b in itertools.pairwise(ruta)) for ruta in rutas),
                       default=float("inf"))

        @lru_cache(None)
        def minimo(faltan):
            pendientes = [j for j, veces in zip(sedes, faltan) for _ in range(veces)]
            if not pendientes:
                return 0.0
            grupos = {(pendientes[0], *otras) for k in range(3) for otras in itertools.combinations(pendientes[1:], k)}
            return min(gira(g) + minimo(tuple(veces - g.count(j) for j, veces in zip(sedes, faltan))) for g in grupos)

        return minimo(tuple(torneo.en_casa[j][casa] for j in sedes))


@unittest.skipUnless(rapido.compilador(), "Falta un compilador de C++")
class RapidoTests(SimpleTestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        parche = mock.patch.object(rapido, "ENTRADAS", self.carpeta)
        parche.start()
        self.addCleanup(parche.stop)

    def corrida(self, torneo, regla, **opciones):
        return dict(torneo=rapido.archivo_inicial(torneo, 1), semilla=1, pasos=50_000, castigo=rapido.CASTIGO,
                    movimientos=e2_piezas.sin(), regla=regla) | opciones

    def test_soluciones_contra_el_revisor(self):
        reglas = ("geometrica 600 100", "fija 0", "arbol avance aceptados suma 400 por")
        corridas = [self.corrida(t, regla, salida=self.carpeta / f"{t}_{k}.csv")
                    for t in ("DIV1", "DIV4", "MLB2023") for k, regla in enumerate(reglas)]
        for k, r in rapido.correr(corridas):
            torneo = leer_torneo(("DIV1", "DIV4", "MLB2023")[k // len(reglas)])
            distancia, problemas = revisar(torneo, leer_solucion(corridas[k]["salida"]))
            self.assertAlmostEqual(r["distancia"], distancia, places=3)
            self.assertEqual(r["reglas"], len(problemas))

    def test_misma_semilla_mismo_resultado(self):
        """También con otro número de hilos. Un árbol constante equivale a la temperatura fija."""
        self.assertEqual(rapido.regla_de_arbol("por(avance, suma(aceptados, 0.5))"),
                         "arbol avance aceptados 0.5 suma por")
        corridas = [self.corrida("DIV2", regla) for regla in ("fija 300", "arbol 300", "fija 300")]
        a, b = ([r["curva"] for _, r in sorted(rapido.correr(corridas, hilos), key=lambda x: x[0])] for hilos in (1, 3))
        self.assertEqual(a, b)
        self.assertTrue(a[0] == a[1] == a[2])

    def test_completar_continua_donde_se_quedo(self):
        ruta = self.carpeta / "r.csv"
        corridas = [dict(torneo="DIV1", variante=v, inicio=i, pasos=2000, movimientos=e2_piezas.sin(), regla="fija 50")
                    for v in ("a", "b") for i in (1, 2)]
        rapido.completar(ruta, corridas[:3])
        antes = rapido.leer_filas(ruta)
        rapido.completar(ruta, corridas)
        self.assertEqual(rapido.leer_filas(ruta)[:3], antes)
        self.assertEqual(len(rapido.leer_filas(ruta)), 4)

    def test_entrenar_reglas_con_el_mismo_esfuerzo(self):
        filas = e3_temperatura.entrenar(1, pasos=2000, hilos=4, generaciones=2, poblacion=6)
        self.assertEqual([f["metodo"] for f in filas], list(e3_temperatura.METODOS))
        self.assertEqual(len({f["evaluaciones"] for f in filas}), 1)
        self.assertEqual(filas, e3_temperatura.entrenar(1, pasos=2000, hilos=2, generaciones=2, poblacion=6))
        pruebas = e3_temperatura.corridas_de_prueba(filas, range(1, 3))
        self.assertEqual(len(pruebas), (3 + 2) * 2 * len(TORNEOS))


class OperadoresTests(SimpleTestCase):
    """E1: las fórmulas y el conteo rápido contra el cruce real de la tesis."""

    def test_conteo_contra_el_cruce_de_la_tesis(self):
        from deap import gp

        _, tesis = e1_operadores._preparar()
        rng = random.Random(5)
        for n, dias in ((4, 3), (6, 2)):
            pset = gp.PrimitiveSet("PRUEBA", 0)
            pset.addPrimitive(lambda *x: x, 4, name="crear_juego")
            pset.addPrimitive(lambda *x: x, 2, name="obtener_calendario")
            for equipo in range(n):
                pset.addTerminal(f"E{equipo}")

            def arbol(parejas):
                partidos = [("'2024-03-20'", f"E{a}", f"E{b}") for a, b in parejas]
                return tesis.juegos_str_a_arbol(lambda: partidos, pset)

            independientes = [e1_operadores.calendario_independiente(n, dias, rng) for _ in range(6)]
            for p1, p2 in [*itertools.pairwise(independientes), (independientes[0],) * 2]:
                nodos = n * dias - 1  # nodos internos sin la raíz: 2m - 1, con m = n·días/2 juegos
                validos = 0
                for cortes in itertools.product(range(nodos), repeat=2):
                    elecciones = iter((0, *cortes))
                    with mock.patch.object(tesis.random, "choice", lambda x: x[next(elecciones)]):
                        hijo, _ = tesis.cruce_un_punto_sesgado(arbol(p1), arbol(p2), termpb=0)
                    juegan = [e for _, *equipos in e1_operadores.juegos(hijo) for e in equipos]
                    validos += all(juegan.count(f"E{e}") == dias for e in range(n))
                self.assertAlmostEqual(e1_operadores.proporcion_exacta(p1, p2, dias), validos / nodos ** 2)
            self.assertAlmostEqual(validos / nodos ** 2, e1_operadores.prob_padres_iguales(n, dias))

    def test_formula_de_padres_independientes(self):
        """El promedio de todos los pares posibles es la fórmula."""
        dias = 3
        todos = [[(a, b), (c, d)] * dias for a, b, c, d in itertools.permutations(range(4))]
        proporcion = mean(e1_operadores.proporcion_exacta(p1, p2, dias) for p1 in todos for p2 in todos)
        self.assertAlmostEqual(proporcion, e1_operadores.prob_padres_independientes(4, dias))

    def test_observar_no_cambia_la_corrida(self):
        """Lee los mismos juegos que la tesis y el control gasta lo mismo."""
        fila = e1_operadores.observar(4, 2, 1)
        self.assertEqual(set(fila), set(e1_operadores.CAMPOS))
        self.assertGreater(fila["evaluaciones"], 1000)
        self.assertLessEqual(fila["km_final"], fila["km_generacion_0"])
        self.assertEqual(fila["mutaciones_validas_con_otra_distancia"], 0)


class RecetasTests(SimpleTestCase):
    def test_mismo_calendario_y_mismo_esfuerzo(self):
        torneo = leer_torneo("DIV2")
        distancia, problemas = revisar(torneo, como_solucion(torneo, calendario_inicial(torneo, 3)))
        reglas, km = e3_recetas.calendario("DIV2", 3).evaluar()
        self.assertEqual(reglas, len(problemas))
        self.assertAlmostEqual(km, distancia * KM_POR_MILLA, places=3)
        for metodo in e3_recetas.METODOS:
            fila = e3_recetas.una_corrida(("DIV2", metodo, 3, 800))
            self.assertGreaterEqual(fila["movimientos"], 800)
            self.assertLess(fila["movimientos"], 800 * 5)
            self.assertLessEqual(fila["reglas"], reglas)

    def test_cada_pareja_conserva_sus_sedes(self):
        """``una_corrida`` falla si el revisor no mide lo mismo que el algoritmo."""
        for metodo in ("recocido", "movimientos_al_azar"):
            e3_recetas.una_corrida(("DIV2", metodo, 7, 20_000))


class AnalisisTests(SimpleTestCase):
    def costos(self, efecto, ruido=0.002, repeticiones=30):
        """Costos inventados: «sin» cuesta ``efecto`` veces más que «con»."""
        rng = random.Random(1)
        datos = []
        for r in range(repeticiones):
            for t, base in (("chico", 1e4), ("grande", 1e6)):
                inicio = rng.gauss(1, 0.05)  # lo comparten los dos métodos
                datos += [("con", r, t, base * inicio), ("sin", r, t, base * inicio * efecto * rng.gauss(1, ruido))]
        return analisis.agrupar(datos)

    def test_encuentra_el_efecto(self):
        for efecto, esperado in ((1.05, "ayuda"), (1.002, "no ayuda"), (0.95, "no ayuda"), (1.0101, "sin conclusión")):
            d = analisis.diferencias(self.costos(efecto), "sin", "con", ("chico", "grande"))
            media, bajo, alto = analisis.intervalo(d.values(), 9)
            self.assertAlmostEqual(media, 100 * (efecto - 1), delta=0.2)
            self.assertTrue(bajo < media < alto)
            self.assertEqual(analisis.conclusion(bajo, alto), esperado)

    def test_ignora_repeticiones_incompletas(self):
        costos = self.costos(1.05)
        del costos["sin"][4]["grande"]
        self.assertEqual(len(analisis.diferencias(costos, "sin", "con", ("chico", "grande"))), 29)

    def test_reparto_y_ajuste(self):
        for movimientos, _ in e2_piezas.VARIANTES.values():
            self.assertAlmostEqual(sum(movimientos), 1)
        self.assertEqual({len(x) for x in e2_piezas.OPCIONES.values()}, {30})
        filas = [dict(torneo=t, variante=f"completo|{regla}", inicio=101, reglas=0,
                      distancia=1e5 if regla == "geometrica 600 100" else 2e5)
                 for t in e2_piezas.TORNEOS_AJUSTE for regla in e2_piezas.OPCIONES[e2_piezas.AJUSTADA]]
        with mock.patch.object(e2_piezas, "leer_filas", return_value=filas):
            self.assertEqual(e2_piezas.reglas_elegidas("x"), {"completo": "geometrica 600 100"})

    def test_pasos_en_el_mismo_tiempo(self):
        """Una variante que tarda la mitad por paso recibe el doble de pasos."""
        filas = [dict(variante=v, torneo="DIV1", segundos=s) for v, tiempos in
                 {"completo": (2, 4), "sin_kempe": (1, 2), "sin_sede": (5, 5)}.items() for s in tiempos]
        self.assertEqual(extras.pasos_en_el_mismo_tiempo(filas),
                         {("completo", "DIV1"): 20_000_000, ("sin_kempe", "DIV1"): 40_000_000,
                          ("sin_sede", "DIV1"): 12_000_000})

    def test_figura_con_los_numeros_de_las_tablas(self):
        rng = random.Random(1)

        def escribir(nombre, filas):
            with open(Path(carpeta) / nombre, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, filas[0])
                w.writeheader()
                w.writerows(filas)

        with tempfile.TemporaryDirectory() as carpeta:
            escribir("e1_corridas.csv", [
                {**dict.fromkeys(("generacion_del_mejor", "iguales_hijos", "iguales_validos", "distintos_hijos",
                                  "distintos_validos", "hijos_que_mejoran", "mutaciones", "mutaciones_validas",
                                  "mutaciones_validas_con_otra_distancia"), 0),
                 "equipos": n, "dias": 10, "semilla": r, "km_final": rng.gauss(100, 1), "km_azar": rng.gauss(103, 1)}
                for n in (4, 10, 20) for r in range(5)])
            escribir("e2.csv", [{"variante": v, "inicio": r, "torneo": t, "pasos": 1000, "reglas": 0, "segundos": 1,
                                 "distancia": rng.gauss(100, 1)}
                                for v in e2_piezas.VARIANTES for r in range(5) for t in TORNEOS])
            escribir("e3_recetas.csv", [{"metodo": m, "semilla": r, "torneo": t, "km": rng.gauss(100, 1), "reglas": 0}
                                        for m in ("pg", "recetas_al_azar") for r in range(5)
                                        for t in e3_recetas.TORNEOS])
            escribir("e3_temperatura.csv", [{"variante": f"{m}_{r}", "inicio": i, "torneo": t, "reglas": 0,
                                             "distancia": rng.gauss(100, 1)}
                                            for m in ("pg", "arboles_al_azar") for r in range(5) for i in range(2)
                                            for t in TORNEOS])
            tablas = "".join(f(Path(carpeta)) for f in (analisis.e1, analisis.e2, analisis.e3))
            efectos = figuras.efectos(Path(carpeta), 1000)
            figuras.dibujar(efectos, "en", [Path(carpeta) / "figura.pdf"])
        numeros = [x for grupo in efectos.values() for x in grupo.values()]
        self.assertEqual(len(numeros), 12)
        for media, bajo, alto, _ in numeros:
            self.assertIn(f"{media:+.2f} % ({bajo:+.2f} a {alto:+.2f})", tablas)
