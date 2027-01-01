"""Pruebas de los experimentos.

Necesitan los paquetes de ``experimentos/requisitos.txt``. Las del programa
rápido necesitan además un compilador de C++. Sin ellos, se saltan.
"""

import csv
import itertools
import math
import random
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path
from statistics import mean
from unittest import mock
from xml.etree import ElementTree

from deap import gp
from django.test import SimpleTestCase

try:
    import numpy as np
    import networkx  # noqa: F401
    import scipy  # noqa: F401
except ImportError as error:
    raise unittest.SkipTest(f"Falta un paquete de experimentos/requisitos.txt: {error.name}")

from experimentos import (analisis, analisis_adf, analisis_viajante, cota, e1_operadores, e2_piezas, e3_recetas,
                          e3_temperatura, e6_nodos, e7_programas, e8_cambios, e9_diversidad, e10_terminales,
                          e11_configuracion, e12_herencia, e13_ligas, e15_gasto, e16_viajante, e17_recetas_seguidas, extras,
                          figuras, figuras_articulo, rapido, reglas_aprendidas, robustez, soluciones, viajante)
from experimentos.torneos import (DATOS, KM_POR_MILLA, OFICIAL, PUBLICADO, TORNEOS, Torneo, calendario_inicial,
                                  como_solucion, comprobar, escribir_entrada, leer_solucion, leer_torneo, revisar)
from programa_genetico.motor_turnos_pg import Cal, aplicar_receta, arboles_de_la_receta, evolucionar


def escribir_csv(ruta, filas) -> None:
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, filas[0])
        w.writeheader()
        w.writerows(filas)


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

    def test_nodos_contra_el_revisor(self):
        nodos = rapido.nodos_de_arboles(("decae(por(0.2, series))", "0.01", "por(exito, decae(lejos))",
                                         "resta(avance, separacion)"))
        self.assertEqual(nodos, "0.2,series,por,decae;0.01;exito,lejos,decae,por;avance,separacion,resta")
        torneos = ("DIV1", "DIV4", "MLB2023")
        corridas = [self.corrida(t, "geometrica 600 100", movimientos=nodos, salida=self.carpeta / f"{t}.csv")
                    for t in torneos]
        for k, r in rapido.correr(corridas):
            distancia, problemas = revisar(leer_torneo(torneos[k]), leer_solucion(corridas[k]["salida"]))
            self.assertAlmostEqual(r["distancia"], distancia, places=3)
            self.assertEqual(r["reglas"], len(problemas))
            self.assertTrue(all(n > 0 for n in r["evaluados"]))

    def test_muestra_de_cambios(self):
        ruta = self.carpeta / "muestra.csv"
        (_, r), = rapido.correr([self.corrida("DIV2", "geometrica 600 100", muestra=ruta, cada=10)])
        filas = rapido.leer_filas(ruta)
        self.assertAlmostEqual(10 * len(filas), sum(r["evaluados"]), delta=0.1 * sum(r["evaluados"]))
        for f in filas:
            self.assertTrue(f["aceptado"] == "1" or float(f["diferencia"]) > 0)
            self.assertTrue(f["vacio"] == "0" or (f["tipo"], f["series"], f["diferencia"]) == ("kempe", "2", "0"))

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

    def test_terminales_nuevos_con_el_esfuerzo_de_e3(self):
        with mock.patch.object(e10_terminales, "evaluaciones_de_e3", return_value=15):
            filas = [e10_terminales.entrenar(1, 2000, hilos, 0, poblacion=6) for hilos in (4, 2)]
        self.assertEqual(filas[0], filas[1])
        self.assertEqual([f["metodo"] for f in filas[0]], list(e10_terminales.METODOS))
        self.assertEqual({f["evaluaciones"] for f in filas[0]}, {15})
        rapido.completar(self.carpeta / "e10.csv", e3_temperatura.corridas_de_prueba(filas[0], (1,)))

    def test_los_datos_nuevos_cambian_la_temperatura(self):
        """Sin lo que agregan los datos nuevos, la fórmula del barrido es el enfriamiento de E3."""
        def curva(regla):
            (_, r), = rapido.correr([dict(torneo=rapido.archivo_inicial("DIV2", 1), semilla=1, pasos=20_000,
                                          castigo=rapido.CASTIGO, movimientos=e3_temperatura.MOVIMIENTOS, regla=regla)])
            return r["curva"]
        simple = curva(f"geometrica 1000 {1000 * math.exp(-1.5)!r}")
        for sube, baja, igual in ((0, 0, True), (50, 0, False), (0, 0.001, False)):
            regla = rapido.regla_de_arbol(e10_terminales.formula(1000, 1000 * math.exp(-1.5), sube, baja))
            self.assertEqual(curva(regla) == simple, igual)

    def test_nodos_con_el_mismo_esfuerzo(self):
        with mock.patch.multiple(e6_nodos, PRACTICA=("DIV1", "DIV2"), PRUEBAS_FINALES=2):
            filas = [[e6_nodos.entrenar(m, 1, pasos=1000, hilos=hilos, generaciones=2, por_generacion=30)
                      for m in e6_nodos.METODOS] for hilos in (4, 2)]
        self.assertEqual(filas[0], filas[1])
        self.assertEqual({f["evaluaciones"] for f in filas[0]}, {2 * 30 + e6_nodos.FINALISTAS * 2})
        pruebas = e6_nodos.corridas_de_prueba(filas[0], ("DIV1",), (1, 2), 1000)
        self.assertEqual(len(pruebas), (len(e6_nodos.METODOS) + 2) * 2)
        rapido.completar(self.carpeta / "e6.csv", pruebas)  # el revisor mide cada solución

    def test_nodos_con_el_mismo_tiempo(self):
        """El algoritmo de E2 recibe el triple de pasos cuando el otro método tarda el triple por paso."""
        filas = [dict(variante=v, torneo="DIV1", inicio=i, pasos=1000, segundos=s) for i in (1, 2) for v, s in
                 {"a_mano": 1, "una_por_nodo_301": 2, "una_por_nodo_302": 4, "ajuste_con_informacion_301": 1.5}.items()]
        corridas = e6_nodos.corridas_en_el_mismo_tiempo(filas)
        self.assertEqual(sorted((c["pasos"], c["inicio"]) for c in corridas), [(1500, 1), (1500, 2), (3000, 1), (3000, 2)])
        rapido.completar(self.carpeta / "e6_mismo_tiempo.csv", corridas)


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
        for metodo in (*e3_recetas.METODOS, *e3_recetas.VARIANTES):
            fila = e3_recetas.una_corrida(("DIV2", metodo, 3, 800))
            self.assertGreaterEqual(fila["movimientos"], 800)
            self.assertLess(fila["movimientos"], 800 * 5)
            self.assertLessEqual(fila["reglas"], reglas)

    def test_cada_pareja_conserva_sus_sedes(self):
        """``una_corrida`` falla si el revisor no mide lo mismo que el algoritmo."""
        for metodo in ("recocido", "movimientos_al_azar"):
            e3_recetas.una_corrida(("DIV2", metodo, 7, 20_000))


    def test_mismos_movimientos_en_cada_receta(self):
        """E15: ninguna receta pasa del límite y el costo final es el de la mejor."""
        cal, medidas = e3_recetas.calendario("DIV2", 3), []

        def anotar(_, recetas, punto):
            self.assertEqual(punto.evaluar(), cal.evaluar())
            medidas.extend((i.resultado.movimientos, i.resultado.total) for i in recetas)

        for heredar in (True, False):
            medidas.clear()
            r = evolucionar(cal, generaciones=3, tam_poblacion=6, repeticiones=0, semilla=2, heredar=heredar,
                            acumular=False, gasto_fijo=200, al_evaluar=anotar)
            self.assertEqual(len(medidas), 18)
            self.assertLessEqual({m for m, _ in medidas}, {0, 200})
            self.assertEqual(r.movimientos, sum(m for m, _ in medidas))
            self.assertAlmostEqual(min(c for _, c in medidas), Cal(r.mejor_calendario).total, places=3)

    def test_recetas_seguidas(self):
        """E17: los dos métodos gastan lo mismo en cada punto de control, y con más recetas el costo no sube."""
        for punto in e17_recetas_seguidas.PUNTOS:
            for metodo in e17_recetas_seguidas.METODOS:
                for poblacion in (16, 24):
                    filas = e17_recetas_seguidas.una_corrida(("DIV2", punto, metodo, 3, (16, 32, 48), poblacion))
                    self.assertEqual([f["hito"] for f in filas], [16, 32, 48])
                    for f in filas:  # 5 movimientos por cada una de las 130 series
                        self.assertGreaterEqual(f["movimientos"], f["hito"] * 650)
                        self.assertLess(f["movimientos"], (f["hito"] + 1) * 650)
                    costos = [analisis_adf.costo_en_km(f) for f in filas]
                    self.assertEqual(costos, sorted(costos, reverse=True))

    def test_contar_las_vueltas_repetidas_da_lo_mismo(self):
        """E15: saltarse las vueltas que ya no cambian nada deja el mismo calendario que hacerlas todas."""
        random.seed(11)
        punto = Cal(e3_recetas.calendario("DIV2", 3))
        psets = arboles_de_la_receta("compartida", punto.cal.T, len(punto.cal.equipos))
        recetas = [[gp.PrimitiveTree(gp.genHalfAndHalf(ps, 1, 3)) for ps in psets] for _ in range(40)]

        def medir():
            return [(c.foto(), c.total, c.movimientos) for c in (aplicar_receta(r, psets, punto, 300) for r in recetas)]

        rapidas = medir()
        foto = Cal.foto
        with mock.patch.object(Cal, "foto", lambda self: object()):  # ningún calendario parece repetido
            lentas = [(foto(c), c.total, c.movimientos) for c in (aplicar_receta(r, psets, punto, 300) for r in recetas)]
        self.assertEqual(rapidas, lentas)
        self.assertGreater(len({f for f, _, _ in rapidas}), 5)


class GastoTests(SimpleTestCase):
    """E15: cuánto depende el costo de hacer más movimientos."""

    def test_correlacion_y_mejores(self):
        self.assertEqual(e15_gasto.rangos([5, 1, 5, 9]), [1.5, 0, 1.5, 3])
        self.assertAlmostEqual(e15_gasto.spearman([1, 2, 3, 4], [8, 7, 7, 1]), -0.9486832980505138)
        r = e15_gasto.resumir([(10, 5.0)] * 9 + [(110, 1.0)])
        self.assertEqual((r["programas"], r["movimientos"], r["correlacion"], r["veces"]), (10, 20, -1, 5.5))

    def test_mide_los_mismos_programas_dos_veces(self):
        for trabajo in ((e15_gasto.RECETAS, "DIV2", 5, 12), *((v, "MLB2023", 5, 12) for v in e15_gasto.PROGRAMAS)):
            fila = e15_gasto.una_muestra(trabajo)
            self.assertEqual(set(fila), set(e15_gasto.CAMPOS))
            self.assertEqual(fila, e15_gasto.una_muestra(trabajo))
            self.assertTrue(fila["movimientos"] > 0 and -1 <= fila["correlacion"] <= 1)


class ProgramasTests(SimpleTestCase):
    """Los motores con ADF por serie y por nivel, contra sus controles."""

    def test_mismo_inicio_y_mismo_esfuerzo(self):
        for variante, metodos in e7_programas.METODOS.items():
            filas = e7_programas.una_corrida((variante, 7, {}, metodos, dict(generaciones=2, tam_poblacion=6)))
            self.assertEqual([f["metodo"] for f in filas], list(metodos))
            presupuesto = filas[0]["movimientos"]
            for f in filas[1:]:  # el último programa al azar puede pasarse un poco
                self.assertTrue(presupuesto <= f["movimientos"] < 2 * presupuesto)

    def test_ejecuta_los_programas_como_el_motor(self):
        for variante in e7_programas.METODOS:
            p = e7_programas.Problema(variante, 7)
            r = p.evolucionar(1, generaciones=2, tam_poblacion=6)
            cal = p.ejecutar(r.mejor_individuo, p.psets())
            self.assertEqual(p.instancia.evaluar(cal), r.fitness)
            self.assertEqual(tuple(cal), tuple(r.mejor_calendario))

    def test_una_pg_por_nivel(self):
        """Las ADF con tipos también evolucionan por separado, y los programas siguen siendo válidos."""
        p = e7_programas.Problema("bloques", 7)
        psets = p.psets()
        for separadas in (True, False):
            finalistas = e7_programas.evolucionar(
                e7_programas.Variante(psets, tuple(range(len(psets))), separadas),
                lambda programas, g: [-sum(map(len, x)) for x in programas],  # prefiere programas largos
                generaciones=6, evaluaciones=40, semilla=1, altura_max=p.altura_max)
            for programa in finalistas[:3]:
                self.assertEqual(len(p.ejecutar(programa, psets)), e7_programas.SERIES)

    def test_el_revisor_nota_las_reglas_rotas(self):
        """En un calendario al azar, el revisor cuenta lo mismo que el motor."""
        for variante in e7_programas.METODOS:
            p = e7_programas.Problema(variante, 7)
            reglas, km = e7_programas.costo(p.instancia.evaluar(p.calendario))
            aparte = e7_programas.medir_aparte(p, p.calendario)
            self.assertGreater(reglas, 0)
            self.assertEqual(aparte[0], reglas)
            self.assertAlmostEqual(aparte[1], km, delta=1)


class CambiosTests(SimpleTestCase):
    def test_area_bajo_la_curva(self):
        y = np.array([0, 0, 1, 1])
        for puntos, area in (((1, 2, 3, 4), 1), ((4, 3, 2, 1), 0), ((1, 1, 1, 1), 0.5), ((1, 3, 2, 4), 0.75)):
            self.assertAlmostEqual(e8_cambios.area_bajo_la_curva(np.array(puntos), y), area)

    def test_regresion_logistica(self):
        """Recupera los pesos con los que se crearon los datos."""
        rng = np.random.default_rng(1)
        x = np.column_stack([rng.normal(size=20_000), np.ones(20_000)])
        y = (rng.random(20_000) < 1 / (1 + np.exp(-(2 * x[:, 0] - 1)))).astype(float)
        self.assertTrue(np.allclose(e8_cambios.ajustar_logistica(x, y), (2, -1), atol=0.15))


class DiversidadTests(SimpleTestCase):
    def test_cuenta_por_generacion(self):
        for metodo in e9_diversidad.METODOS:
            filas = e9_diversidad.una_corrida(("DIV1", metodo, 7, 30_000, None))
            self.assertEqual([f["generacion"] for f in filas], list(range(len(filas))))
            self.assertGreater(len(filas), 1)
            for f in filas:
                self.assertTrue(1 <= f["resultados"] <= f["distintas"] <= f["recetas"])
                self.assertEqual(f["mejoran"] > 0, f["baja"] > 0)


class ConfiguracionTests(SimpleTestCase):
    """El barrido de los números de la PG de recetas."""

    def test_el_barrido_encuentra_la_mejor(self):
        """Los dos métodos gastan lo mismo, y una corrida que ya está en el archivo no se repite."""
        rng, corridas = random.Random(1), []

        def inventada(trabajo):
            fila, numeros, _ = trabajo
            corridas.append(fila)
            km = 1e6 * (1 if fila["configuracion"] == 17 else 1.05) * rng.gauss(1, 5e-3)
            return {**fila, **numeros, "movimientos": 1, "reglas": 0, "km": km, "generaciones": 1, "segundos": 0}

        grupo = mock.Mock(imap_unordered=map)
        with tempfile.TemporaryDirectory() as carpeta, mock.patch.object(e11_configuracion, "una_corrida", inventada):
            for _ in range(2):
                for metodo in e11_configuracion.METODOS:
                    self.assertEqual(e11_configuracion.barrer(metodo, Path(carpeta) / "x.csv", 1, grupo), 17)
        self.assertEqual([sum(f["metodo"] == m for f in corridas) for m in e11_configuracion.METODOS], [162, 162])

    def test_cada_metodo_con_sus_numeros(self):
        pg, azar = (e11_configuracion.configuraciones(m) for m in e11_configuracion.METODOS)
        self.assertEqual([{n: c[n] for n in azar[0]} for c in pg], azar)
        for metodo, numeros in zip(e11_configuracion.METODOS, (pg[1], azar[1])):
            fila = dict(metodo=metodo, configuracion=1, torneo="DIV2", semilla=3)
            self.assertGreaterEqual(e11_configuracion.una_corrida((fila, numeros, 800))["movimientos"], 800)


class HerenciaTests(SimpleTestCase):
    def test_comparar(self):
        for antes, sin_cambio in ((None, 0), (1, 0.25), (2, 0)):
            self.assertEqual(e12_herencia.comparar([(1, 10), (2, 30)], [(1, 5), (3, 35)], antes), dict(
                hijos=2, nuevos=2, gana=0.625, empatan=0.25, sin_cambio=sin_cambio, mejor=0.5, movimientos_hijos=20,
                movimientos_nuevos=20))

    def test_medir_no_cambia_la_corrida(self):
        """La PG termina en el mismo costo que en E3 y E7, y los programas nuevos gastan lo que los hijos."""
        casos = [(e12_herencia.con_recetas(grupo, "DIV1", 3, 20_000), e3_recetas.una_corrida(("DIV1", metodo, 3, 20_000)))
                 for grupo, metodo in zip(e12_herencia.RECETAS, ("pg", "pg_desde_el_inicio"))]
        numeros = dict(generaciones=3, tam_poblacion=8)
        casos += [(e12_herencia.con_programas(v, 7, **numeros), e7_programas.una_corrida((v, 7, {}, ("pg",), numeros))[0])
                  for v in e12_herencia.PROGRAMAS]
        for (filas, km), como_antes in casos:
            self.assertAlmostEqual(km, como_antes["km"], delta=0.1)
            self.assertTrue(filas)
            for f in filas:
                hijos, nuevos = (f[x] * f[f"movimientos_{x}"] for x in ("hijos", "nuevos"))
                self.assertGreater(nuevos + 0.05 * (f["hijos"] + f["nuevos"]) + 1e-6, hijos)
        self.assertEqual([{f["calendario"] for f in filas} for (filas, _), _ in casos],
                         [{"padres", "otro", "siguiente"}, {"padres", "otro"}, *[{"padres"}] * 3])


class LigasTests(SimpleTestCase):
    def test_otra_liga(self):
        """Los tres métodos cumplen las mismas reglas en una liga chica y hacen los mismos movimientos."""
        filas = e13_ligas.una_corrida(("NPB_PACIFICO", 7, dict(generaciones=2, tam_poblacion=8)))
        self.assertEqual([f["metodo"] for f in filas], list(e7_programas.METODOS["series"]))
        self.assertEqual({(f["equipos"], f["multa"]) for f in filas}, {(6, 2914.2)})
        self.assertLess(max(f["movimientos"] for f in filas), 1.1 * min(f["movimientos"] for f in filas))
        self.assertEqual([e7_programas.Problema("series", 7, coords).maximo
                          for coords in (None, *map(e13_ligas.cargar_liga, e13_ligas.LIGAS))], [4, 8, 8, 8, 10, 13])


@unittest.skipIf(rapido.compilador() is None, "Falta un compilador de C++.")
class ViajanteTests(SimpleTestCase):
    """E16. Las ciudades son inventadas: las pruebas no descargan nada."""

    def setUp(self):
        r = random.Random(5)
        self.x = viajante.Instancia("inventada", [(r.randrange(900), r.randrange(900)) for _ in range(14)])
        self.psets, self.inicio = viajante.crear_psets(self.x), self.x.inicio(1)

    def test_las_dos_versiones_dan_lo_mismo(self):
        """Programas al azar: el mismo largo, los mismos movimientos y la misma ruta, con límite y sin él."""
        random.seed(3)
        usadas = set()
        for i in range(150):
            p, inicio = e16_viajante.al_azar(self.psets), self.x.inicio(i)
            usadas |= {nodo.name for arbol in p.arboles for nodo in arbol if isinstance(nodo, gp.Primitive)}
            for limite in (None, 70):
                largo, movimientos, ruta = self.x.aplicar(p.numeros, inicio, limite)
                self.assertEqual(viajante.largo_de(self.x.puntos, ruta), largo)
                if movimientos < 1_500:
                    self.assertEqual(viajante.aplicar_lento(self.x, p.arboles, self.psets, inicio, limite),
                                     (largo, movimientos, ruta), str(p.arboles))
                self.assertLessEqual(movimientos, limite or math.inf)
        self.assertEqual(usadas, set(viajante.NUMEROS) - {"ruta", "ciudad", "otra_ciudad", "lugar"})

    def test_el_revisor_nota_las_rutas_malas(self):
        self.assertEqual(viajante.largo_de([(0, 0), (0, 3), (4, 3)], [2, 0, 1]), 12)
        for ruta in ([0, 1], [0, 1, 1], [0, 1, 3]):
            with self.assertRaises(RuntimeError):
                viajante.largo_de([(0, 0), (0, 3), (4, 3)], ruta)

    def test_movimientos_sueltos(self):
        """Con más movimientos la ruta nunca es más larga, y al final ningún cambio la acorta."""
        largos = []
        for cuantos in (0, 10, 100, 10 ** 9):
            largo, ruta = self.x.sueltos(self.inicio, cuantos, 8)
            self.assertEqual(viajante.largo_de(self.x.puntos, ruta), largo)
            largos.append(largo)
        self.assertEqual(largos, sorted(largos, reverse=True))
        self.assertEqual(largos[0], viajante.largo_de(self.x.puntos, self.inicio))
        for pieza in (viajante.dos_opt, viajante.intercambiar, viajante.insertar):
            for a, b in itertools.permutations(range(self.x.n), 2):
                self.assertEqual(pieza(viajante.Ruta(self.x, ruta), a, b).orden, list(ruta))

    def correr(self, punto, gasto, aparte="a", hitos=(60, 300)):
        random.seed(1)
        primeros = [e16_viajante.al_azar(self.psets) for _ in range(40)]
        pg = e16_viajante.Busqueda(self.x, self.inicio, punto, gasto)
        notas, parejas = e16_viajante.evolucionar(pg, primeros, self.psets, e16_viajante.Aparte(aparte), hitos)
        azar = e16_viajante.Busqueda(self.x, self.inicio, punto, gasto)
        gastos = [m for _, m, *_ in notas]
        return pg, azar, notas, parejas, e16_viajante.sin_evolucionar(azar, primeros, self.psets, gastos)

    def test_los_dos_metodos_gastan_lo_mismo(self):
        for punto, gasto in itertools.product(e16_viajante.PUNTOS, e16_viajante.GASTOS):
            pg, azar, notas, parejas, del_azar = self.correr(punto, gasto)
            self.assertEqual([programas for programas, *_ in notas], [60, 300])
            for (_, gastados, *_), (programas, movimientos, *_) in zip(notas, del_azar):
                self.assertGreaterEqual(movimientos, gastados)
                if gasto == "igual":  # se pasa por menos de un programa
                    self.assertLess(movimientos - gastados, 5 * self.x.n)
                    self.assertGreaterEqual(programas * 5 * self.x.n, movimientos)
            self.assertEqual(pg.inicio == self.inicio, punto == "fijo")
            self.assertTrue(e16_viajante.repetir(pg, self.psets) or pg.mejor[2] > e16_viajante.REVISAR)
            # Medir a los hijos no cambia la corrida.
            otras, otras_parejas = self.correr(punto, gasto, "b")[2:4]
            self.assertEqual(notas, otras)
            self.assertNotEqual(parejas, otras_parejas)

    def test_el_azar_avanza_a_la_vez_que_la_pg(self):
        """Termina las mismas generaciones, cada una al gastar lo que llevaba la PG."""
        pg, _, notas, *_ = self.correr("ultimo", "igual")
        random.seed(1)
        primeros = [e16_viajante.al_azar(self.psets) for _ in range(40)]
        azar = e16_viajante.Busqueda(self.x, self.inicio, "ultimo", "igual")
        gastos = [m for _, m, *_ in notas]
        del_azar = e16_viajante.al_ritmo_de_la_pg(azar, primeros, self.psets, gastos, pg.cierres)
        self.assertEqual(len(azar.cierres), len(pg.cierres))
        for suyos, de_la_pg in zip([*azar.cierres, *(m for _, m, *_ in del_azar)], [*pg.cierres, *gastos]):
            self.assertIn(suyos - de_la_pg, range(5 * self.x.n))  # se pasa por menos de un programa

    def test_la_poblacion_mejora(self):
        """Una falla en la selección no puede pasar por un empate con el azar."""
        random.seed(2)
        poblacion = [e16_viajante.al_azar(self.psets) for _ in range(60)]
        b, promedios = e16_viajante.Busqueda(self.x, self.inicio, "fijo", "igual"), []
        for _ in range(8):
            for p in poblacion:
                b.probar(p)
            promedios.append(mean(p.largo for p in poblacion))
            nueva = e16_viajante.siguiente_generacion(poblacion, self.psets)
            self.assertEqual(len(nueva), len(poblacion))
            self.assertEqual([p.largo for p in nueva[:2]], sorted(p.largo for p in poblacion)[:2])
            self.assertTrue(all(a.height <= e16_viajante.ALTURA for p in nueva for a in p.arboles))
            poblacion = nueva
        self.assertLess(promedios[-1], 0.9 * promedios[0])

    def test_corridas_y_tablas(self):
        """Del programa a las tablas, con ciudades inventadas. Si se repite, no corre nada otra vez."""
        with tempfile.TemporaryDirectory() as carpeta, \
                mock.patch.object(e16_viajante, "Instancia", lambda nombre: self.x), \
                mock.patch.object(e16_viajante, "HITOS", (30, 40, 50, 60)), \
                mock.patch.object(analisis_viajante, "HITOS", (30, 40, 50, 60)), \
                mock.patch.object(analisis_viajante, "DECISIVOS", (30, 60)), \
                mock.patch.object(analisis_viajante, "COMBINACIONES", [
                    (p, g, h) for h in (60, 30) for p in e16_viajante.PUNTOS for g in e16_viajante.GASTOS]), \
                mock.patch.object(analisis_viajante, "PATRON", ("fijo", "igual", 60)), \
                mock.patch.object(analisis_viajante, "A_LA_VEZ", [("ultimo", "igual", 60)]):
            for _ in range(2):
                for nombre, *extra in (("viajante", "--poblacion", "10"), ("mismo_ritmo", "--poblacion", "10", "--ritmo"),
                                       ("gasto", "--gasto")):
                    salida = Path(carpeta) / f"e16_{nombre}.csv"
                    with mock.patch("sys.argv", ["e16", "--semillas", "1", "3", "--instancias", "eil51", "st70",
                                                 "--procesos", "2", "--salida", str(salida), *extra]):
                        e16_viajante.main()
                self.assertEqual([len(rapido.leer_filas(Path(carpeta) / f"e16_{x}.csv"))
                                  for x in ("viajante", "viajante_hijos", "mismo_ritmo", "gasto")],
                                 [3 * 2 * 4 * 12, 3 * 2 * 4 * 2, 3 * 2 * 2 * 4, 6])
                self.assertEqual(len(list(Path(carpeta).iterdir())), 4)
            texto = analisis_viajante.escribir(Path(carpeta))
        self.assertIn("| Siempre de la misma ruta | 5 por ciudad | 60 | 3 |", texto)
        self.assertIn("| De la última ruta | 5 por ciudad | 60 | 3 |", texto.split("## Si el azar avanza a la vez que la PG")[1])
        self.assertIn("la correlación de rangos", texto)

    def test_la_combinacion_que_faltaba(self):
        """E17: una ventaja que empieza en 20 % y se acaba."""
        filas = [dict(torneo=t, punto=p, metodo=m, semilla=s, hito=h, recetas=h, movimientos=h * 650, reglas=0,
                      km=1000 * (1 + s / 500) * (1.2 if (m, h) == ("azar", 208) else 1) * (1 + s % 3 / 1000 * (m == "pg")))
                 for t in ("DIV2", "MODELO2023") for p in ("fijo", "ultimo") for m in ("pg", "azar") for s in range(1, 7)
                 for h in (208, 512, 1024)]
        texto = analisis_viajante.recetas_seguidas(filas, {("ultimo", 208): "H30"})
        self.assertRegex(texto, r"Del último calendario \| 208 \| 6 \| \+(19\.[89]|20\.0)\d % .* \| ayuda \(H30\) ")
        self.assertRegex(texto, r"desde el último calendario: \+(19\.[89]|20\.0)\d %")

    def test_encuentra_el_efecto(self):
        filas = [dict(metodo=m, punto="fijo", gasto="igual", hito=2000, semilla=s, instancia=x,
                      largo=1_000 * (1.2 if m == "azar" else 1) * (1 + s / 100) + (s * i % 3))
                 for m in ("pg", "azar") for s in range(6) for i, x in enumerate(("eil51", "st70"))]
        texto = analisis_viajante.comparar(analisis_viajante.costos_de(filas), "azar", [("fijo", "igual", 2000)],
                                           ("eil51", "st70"), 8)
        self.assertRegex(texto, r"2,000 \| 6 \| \+(19\.9|20\.0)\d % .* \| ayuda \| 2 de 2")


class RobustezTests(SimpleTestCase):
    def test_prueba_de_signos(self):
        """Con pocos datos da la cuenta exacta, hecha aquí uno por uno. Con más, casi lo mismo que la t."""
        r = random.Random(4)
        valores = [math.log(1.01) + r.gauss(0.004, 0.01) for _ in range(9)]
        d = [v - math.log(1.01) for v in valores]
        iguales = [abs(sum(s * x for s, x in zip(signos, d))) >= abs(sum(d)) - 1e-12
                   for signos in itertools.product((1, -1), repeat=9)]
        self.assertAlmostEqual(robustez.probabilidad(valores, 1), sum(iguales) / 512)
        self.assertAlmostEqual(robustez.probabilidad([math.log(1.05)] * 10, 1), 2 / 1024)
        for efecto, conclusion in ((1.05, "ayuda"), (1.0, "no ayuda"), (1.01, "sin conclusión")):
            muchos = [math.log(efecto) + signo * r.random() / 50 for signo in (1, -1) * 20]
            self.assertEqual(robustez.con_signos(muchos, 3), conclusion)
            self.assertEqual(analisis.conclusion(*analisis.intervalo(muchos, 3)[1:]), conclusion)


class ReglasAprendidasTests(SimpleTestCase):
    def test_describir_una_regla(self):
        """La fórmula se lee como se calcula, y cada regla queda en su grupo."""
        casos = (("arbol 0.288 aceptados 947.0 suma por", "0.288 × (aceptados + 947)", 0.288 * 947.02, ("igual", "igual")),
                 ("arbol aceptados 11262.0 por", "aceptados × 11,262", 225.24, ("igual", "sube")),
                 ("arbol 600.0 1.0 avance 2.0 por resta entre", "600 ÷ (1 − avance × 2)", 1.0, ("baja", "igual")),
                 ("arbol 9648.0 aceptados 0.036 maximo avance 0.615 suma entre por",
                  "9,648 × máx(aceptados, 0.036) ÷ (avance + 0.615)", 9648 * 0.036 / 1.115, ("baja", "igual")))
        for regla, texto, a_la_mitad, grupo in casos:
            self.assertEqual(reglas_aprendidas.formula(regla), texto)
            self.assertAlmostEqual(reglas_aprendidas.temperatura(regla, 0.5, 0.02), a_la_mitad)
            self.assertEqual(reglas_aprendidas.que_hace(regla, 0.018), grupo)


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

    def test_que_aprendio_un_nodo(self):
        """La calificación se calcula como en el algoritmo y se sabe con qué datos sube o baja."""
        programa = rapido.nodos_de_arboles(["por(0.5, decae(por(series, exito)))"])
        datos = dict(avance=0.5, exito=0.1, separacion=0.2, lejos=1, series=4)
        self.assertAlmostEqual(analisis_adf.calificacion(programa.split(","), datos), 0.5 * math.exp(-0.4))
        self.assertEqual([analisis_adf.respuesta(programa, d) for d in ("series", "exito", "lejos")],
                         ["baja", "baja", "igual"])
        self.assertEqual(analisis_adf.respuesta("lejos,series,entre", "lejos"), "sube")
        self.assertEqual(analisis_adf.respuesta("lejos,series,resta", "lejos"), "igual")  # negativa: cuenta como cero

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

    def test_variantes_de_adf(self):
        """Las tablas de E6, E7, E10 y E11 encuentran efectos conocidos y solo deciden con los torneos del plan."""
        rng = random.Random(1)
        extra = {"azar": 1.03, "juntas": 1, "a_mano": 1.02, "a_mano_en_nodos": 1.01}
        with tempfile.TemporaryDirectory() as carpeta:
            escribir_csv(Path(carpeta) / "e6_nodos.csv", [
                {"variante": m if m.startswith("a_mano") else f"{m}_{r}", "inicio": i, "torneo": t, "pasos": 1000,
                 "reglas": 0, "segundos": 2 if m == "azar" else 1,
                 "distancia": 1e6 * rng.gauss(1, 1e-3) * (extra.get(m, 1) if t in analisis_adf.DECIDEN_E6 else 2)}
                for m in (*e6_nodos.METODOS, "a_mano", "a_mano_en_nodos") for i in range(2) for t in TORNEOS
                for r in (range(1) if m.startswith("a_mano") else range(301, 306))])
            escribir_csv(Path(carpeta) / "e6_nodos_mismo_tiempo.csv", [
                {"variante": e6_nodos.con_el_tiempo_de(m, 1000), "inicio": i, "torneo": t, "pasos": 2000, "reglas": 0,
                 "distancia": 0.98e6 * rng.gauss(1, 1e-3)}
                for m in e6_nodos.CON_SU_TIEMPO for i in range(2) for t in TORNEOS])
            escribir_csv(Path(carpeta) / "e6_repeticion.csv", [
                {"variante": f"{m}_{r}", "inicio": i, "torneo": t, "reglas": 0,
                 "distancia": 1e6 * rng.gauss(1, 1e-3) * extra.get(m, 1)}
                for m in ("una_por_nodo", "azar") for i in range(2) for t in TORNEOS for r in range(313, 319)])
            escribir_csv(Path(carpeta) / "e7_recetas.csv", [
                {"metodo": m, "semilla": r, "torneo": t, "reglas": 0, "km": (1.05 if m == "pg_sin_adf" else 1) * 1e6
                 * rng.gauss(1, 1e-3)} for m in e3_recetas.VARIANTES for r in range(5) for t in e3_recetas.TORNEOS])
            for nombre, programas, azar in (("e7_programas", 4000, 1), ("e7_programas_2", 200, 0.94)):
                escribir_csv(Path(carpeta) / f"{nombre}.csv", [
                    {"variante": v, "metodo": m, "semilla": r, "reglas": 0, "movimientos": 10, "segundos": 1,
                     "programas": programas, "km": 1e6 * rng.gauss(1, 1e-3) * {
                         "movimientos_sueltos": 0.5, "programas_al_azar": azar}.get(m, 1)}
                    for v, metodos in e7_programas.METODOS.items() for m in metodos for r in range(5)])
            escribir_csv(Path(carpeta) / "e3_recetas.csv", [
                {"metodo": m, "semilla": r, "torneo": t, "reglas": 0, "km": 1e6 * rng.gauss(1, 1e-3)}
                for m in ("pg", "recetas_al_azar") for r in range(9) for t in e3_recetas.TORNEOS])
            for nombre, metodos in (("e3_temperatura", e3_temperatura.METODOS), ("e10_terminales", e10_terminales.METODOS)):
                escribir_csv(Path(carpeta) / f"{nombre}.csv", [
                    {"variante": f"{m}_{r}", "inicio": i, "torneo": t, "reglas": 0, "distancia": 1e6 * rng.gauss(1, 1e-3)
                     * ((1.04 if m == "pg" else 1) if t in analisis.NUEVOS else 2)}
                    for m in metodos for r in range(101, 106) for i in range(2) for t in TORNEOS])
            escribir_csv(Path(carpeta) / "e11_configuracion.csv", [
                {"metodo": m, "semilla": r, "torneo": t, "reglas": 0, **e11_configuracion.REPOSITORIO,
                 "km": 1e6 * rng.gauss(1, 1e-3) / (1.02 if m == "pg_ajustada" else 1)}
                for m in e11_configuracion.METODOS for r in range(5) for t in e11_configuracion.DECIDEN])
            escribir_csv(Path(carpeta) / "e11_barrido.csv", [
                {"metodo": m, "configuracion": c, "semilla": e11_configuracion.CALENDARIO, "torneo": t, "reglas": 0,
                 "km": 1e6 * (1 + c / 10)}
                for m in e11_configuracion.METODOS for c in range(3) for t in e11_configuracion.PRACTICA])
            nodos, recetas, terminales, numeros = (
                f(Path(carpeta)) for f in (analisis_adf.e6, analisis_adf.e7, analisis_adf.e10, analisis_adf.e11))
        nodos, _, repeticion = nodos.partition("### Repetición de H8")
        renglones = {tuple(c.strip(" `") for c in r.split("|")[2:4]): [c.strip() for c in r.split("|")[4:7]]
                     for r in "\n".join((nodos, recetas, terminales, numeros)).splitlines() if r.startswith("| ")}
        for pareja, efecto, conclusion in ((("azar", "una_por_nodo"), 3, "ayuda"),
                                           (("juntas", "una_por_nodo"), 0, "no ayuda"),
                                           (("a_mano", "a_mano_en_nodos"), 1, None),
                                           ((e6_nodos.con_el_tiempo_de("una_por_nodo", 1000), "una_por_nodo"), -2,
                                            "no ayuda"),
                                           (("pg_sin_adf", "pg"), 5, "ayuda"),
                                           (("recetas_al_azar_por_turno", "pg_por_turno"), 0, "no ayuda"),
                                           (("series movimientos_sueltos", "series pg"), -50, "no ayuda"),
                                           (("bloques programas_al_azar", "bloques pg"), 0, "no ayuda"),
                                           (("arboles_al_azar_mas_datos", "pg_mas_datos"), 0, "no ayuda"),
                                           (("pg", "pg_mas_datos"), 4, "ayuda"),
                                           (("recetas_al_azar_ajustadas", "pg_ajustada"), 2, "ayuda"),
                                           (("recetas_al_azar", "recetas_al_azar_ajustadas"), 0, "no ayuda")):
            repeticiones, texto, dice = renglones[pareja]
            self.assertEqual(repeticiones, "5")
            self.assertAlmostEqual(float(texto.split(" ")[0]), efecto, delta=0.2)
            self.assertIn(dice, (conclusion,) if conclusion else ("ayuda", "no ayuda", "sin conclusión"))
        self.assertIn("| `azar` | 2.00 |", nodos)
        self.assertRegex(repeticion, r"\| `azar` \| `una_por_nodo` \| 6 \| \+[23]\.\d\d % .* \| ayuda ")
        self.assertIn("| `pg_ajustada` | 3 | +0.0 % | +10.0 % | +20.0 % |", numeros)
        self.assertRegex(recetas, r"\n\| 200 \| -[56]\.\d\d % .*\n\| 4,000 \| [-+]0\.\d\d % ")

    def test_herencia(self):
        """Cada corrida se parte a la mitad de sus generaciones."""
        with tempfile.TemporaryDirectory() as carpeta:
            escribir_csv(Path(carpeta) / "e12_herencia.csv", [
                {"grupo": g, "calendario": c, "torneo": t, "semilla": s, "generacion": k, "gana": 0.6 if k <= n / 2 else 0.9,
                 "mejor": 0.5, "movimientos_hijos": 10, "movimientos_nuevos": 2000}
                for g, c in e12_herencia.DECIDEN for t, n in (("DIV2", 4), ("DIV4", 9)) for s in range(3)
                for k in range(1, n + 1)])
            escribir_csv(Path(carpeta) / "e12_empates.csv", [
                {"grupo": "recetas", "calendario": "siguiente", "torneo": "DIV2", "semilla": s, "generacion": k,
                 "gana": 0.55, "empatan": 0 if k < 2 else 0.8, "sin_cambio": 0.7} for s in range(3) for k in range(1, 5)])
            texto = analisis_adf.e12(Path(carpeta))
        self.assertIn("| `recetas` | siguiente | 3 | 80 (80 a 80) | 70 (70 a 70) | 15 (15 a 15) | 5 (5 a 5) |", texto)
        self.assertIn("| DIV2 | 3 | 55 | 55 | 80 | 70 | 15 | 5 |", texto)
        for grupo, donde in e12_herencia.DECIDEN:
            self.assertIn(f"| `{grupo}` | {donde} | 3 | 60 (60 a 60) | 90 (90 a 90) | 50 (50 a 50) | 10 | 2,000 |", texto)

    def test_recetas_largas(self):
        """Junta las corridas nuevas con las de E3 y compara las dos ventajas."""
        rng, azar = random.Random(1), {"recetas_al_azar_desde_el_inicio": 1.06, "recetas_al_azar": 0.98}
        with tempfile.TemporaryDirectory() as carpeta:
            for nombre, casos in (("e14_recetas_largas", [("DIV2", m) for m in (*azar, "pg", "pg_desde_el_inicio")]
                                   + [("MODELO2023", m) for m in ("recetas_al_azar_desde_el_inicio", "pg_desde_el_inicio")]),
                                  ("e3_recetas_larga", [("MODELO2023", m) for m in ("recetas_al_azar", "pg")])):
                escribir_csv(Path(carpeta) / f"{nombre}.csv", [
                    {"torneo": t, "metodo": m, "semilla": s, "reglas": 0, "generaciones": 100,
                     "km": 1e6 * rng.gauss(1, 1e-3) * azar.get(m, 1)} for t, m in casos for s in range(5)])
            texto = analisis_adf.e14(Path(carpeta))
        self.assertRegex(texto, r"\| `recetas_al_azar_desde_el_inicio` \| `pg_desde_el_inicio` \| 5 \| \+[56]\.\d\d % .* \| ayuda ")
        self.assertRegex(texto, r"\| `recetas_al_azar` \| `pg` \| 5 \| -[12]\.\d\d % .* \| no ayuda ")
        self.assertRegex(texto, r"parte del inicio: \+8\.\d\d % ")
        self.assertIn("| MODELO2023 | `pg` | 1,600 |", texto)

    def test_mismo_gasto(self):
        rng = random.Random(1)
        with tempfile.TemporaryDirectory() as carpeta:
            escribir_csv(Path(carpeta) / "e15_mismo_gasto.csv", [
                {"torneo": t, "metodo": m, "semilla": s, "reglas": 2, "generaciones": "" if m == "recocido" else 50,
                 "km": 1e6 * rng.gauss(costo, 1e-3)} for t in ("DIV2", "MODELO2023") for s in range(5)
                for m, costo in (("recetas_al_azar_mismo_gasto", 1.04), ("pg_mismo_gasto", 1), ("recocido", 0.9))])
            escribir_csv(Path(carpeta) / "e15_gasto.csv", [
                {"grupo": "recetas", "torneo": "DIV2", "semilla": s, "programas": 300, "movimientos": 1000,
                 "correlacion": -0.9, "veces": 3.5} for s in range(3)])
            texto = analisis_adf.e15(Path(carpeta))
        self.assertRegex(texto, r"\| `pg_mismo_gasto` \| 5 \| \+[34]\.\d\d % .* \| ayuda ")
        self.assertIn("| DIV2 | `pg_mismo_gasto` | 800 | 2.0 |", texto)
        self.assertIn("| DIV2 | `recocido` |  | 2.0 |", texto)
        self.assertRegex(texto, r"\| `recocido` \| `pg_mismo_gasto` \| 5 \| -[89]\.\d\d % .* \| no ayuda ")
        self.assertIn("| `recetas` | DIV2 | 3 | 1,000 | -0.90 (-0.90 a -0.90) | 3.5 |", texto)

    def test_figura_con_los_numeros_de_las_tablas(self):
        rng = random.Random(1)

        def escribir(nombre, filas):
            escribir_csv(Path(carpeta) / nombre, filas)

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
