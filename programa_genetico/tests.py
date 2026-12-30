from unittest import mock

from django.test import SimpleTestCase

from programa_genetico.planificador import ModuloPlanificador
from programa_genetico.programagenetico import ProgramaGenetico, cruce_un_punto_sesgado


class _EquipoFalso:
    """Imita al modelo Equipo: la web pasa objetos, no cadenas."""

    def __init__(self, abreviatura):
        self.team_abbreviation = abreviatura

    def __str__(self):
        return self.team_abbreviation


class IniciarPlanificacionTests(SimpleTestCase):
    """Regresión del paso "Generar juegos" de la web.

    Antes fallaba con AttributeError (getProgramaGenetico no existe) y luego
    con TypeError en juegos_a_arbol (recibía una lista y la llamaba como función).
    """

    def test_iniciar_planificacion_genera_calendario_inicial(self):
        planificador = ModuloPlanificador()
        planificador.establecer_equipos([_EquipoFalso(a) for a in ("AAA", "BBB", "CCC", "DDD")])
        planificador.establecer_fechas(
            ["2026-04-06", "2026-04-07", "2026-04-08", "2026-04-09",
             "2026-04-11", "2026-04-13", "2026-04-14", "2026-04-15"])
        planificador.establecer_numero_de_juegos_por_equipo(2)
        planificador.setNumeroDeSeriesPorEquipo(2)

        # La gráfica del árbol necesita pygraphviz y escribe en media/; no es parte de esta prueba.
        with mock.patch.object(ProgramaGenetico, "genera_grafica"):
            resultado = planificador.iniciar_planificacion()

        juegos = planificador.obtener_calendario_inicial()
        self.assertEqual(len(juegos), 2 * 2 * 2)  # series * juegos * parejas por fecha
        self.assertIsInstance(resultado, str)


class MotorSeriesTests(SimpleTestCase):
    """El motor por series nunca rompe el número de juegos por equipo."""

    def test_juegos_por_equipo_se_conservan(self):
        import random

        from programa_genetico.motor_series import Instancia, evolucionar

        equipos = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
        posiciones = {e: i for i, e in enumerate(equipos)}
        inst = Instancia(equipos, lambda a, b: abs(posiciones[a] - posiciones[b]),
                         num_series=6, dias_por_serie=3)
        cal0 = inst.calendario_aleatorio(random.Random(0))
        avance = []
        r = evolucionar(inst, cal0, generaciones=5, tam_poblacion=20, semilla=0,
                        on_generation=lambda g, c1, c2: avance.append(g))

        self.assertEqual(r.fitness[0], 0)  # C1 = 0: todos juegan 18
        self.assertEqual(inst.evaluar(r.mejor_calendario), r.fitness)
        self.assertLessEqual(r.fitness[1], r.historial[0][2])  # el elitismo nunca empeora
        self.assertEqual(avance, [0, 1, 2, 3, 4])

    def test_viaje_total_sigue_a_cada_equipo_serie_por_serie(self):
        from programa_genetico.motor_series import Calendario, Instancia

        pos = {"A": 0, "B": 1, "C": 5, "D": 6}
        inst = Instancia(list(pos), lambda a, b: abs(pos[a] - pos[b]), num_series=2, dias_por_serie=1)
        cal = Calendario([(("A", "B"), ("C", "D")), (("C", "A"), ("D", "B"))])
        # Serie 1: B va a A (1), D va a C (1).
        # Serie 2: A va de A a C (5), C se queda (0), D va de C a D (1), B va de A a D (6).
        # Regreso a casa: A de C (5), B de D (5), C y D ya están en casa.
        self.assertEqual(inst.viaje_total(cal), 24)

    def test_reglas_de_localia_y_rivales_entran_en_c1(self):
        from programa_genetico.motor_series import Calendario, Instancia

        pos = {"A": 0, "B": 1, "C": 5, "D": 6}
        inst = Instancia(list(pos), lambda a, b: abs(pos[a] - pos[b]), num_series=2,
                         dias_por_serie=1, tolerancia_casa=0, max_series_pareja=1)
        # A y C juegan las dos series en casa (2 en casa; lo justo es 1) y
        # las parejas A-B y C-D se repiten (máximo 1 serie).
        cal = Calendario([(("A", "B"), ("C", "D")), (("A", "B"), ("C", "D"))])
        # Localía: A +1, B -1, C +1, D -1 -> 4 juegos. Rivales: 2 parejas con 1 de más -> 2.
        self.assertEqual(inst.penalizacion(cal), 6)
        self.assertEqual(inst.evaluar(cal)[0], -6)

    def test_combinar_con_adf1_conserva_las_reglas_duras(self):
        import random

        from programa_genetico.motor_series import Instancia, evolucionar

        equipos = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
        posiciones = {e: i for i, e in enumerate(equipos)}
        inst = Instancia(equipos, lambda a, b: abs(posiciones[a] - posiciones[b]),
                         num_series=6, dias_por_serie=3)
        r = evolucionar(inst, inst.calendario_aleatorio(random.Random(1)), generaciones=4,
                        tam_poblacion=20, semilla=1, combinar=True)
        self.assertEqual(len(r.mejor_individuo), 3)  # MAIN, ADF0, ADF1
        conteo = {e: 0 for e in equipos}
        for serie in r.mejor_calendario:
            for a, b in serie:
                conteo[a] += 3
                conteo[b] += 3
        self.assertEqual(set(conteo.values()), {18})

    def test_intercambiar_series_solo_cambia_el_orden(self):
        from programa_genetico.motor_series import Calendario, Instancia, intercambiar_series

        pos = {"A": 0, "B": 1, "C": 5, "D": 6}
        inst = Instancia(list(pos), lambda a, b: abs(pos[a] - pos[b]), num_series=3, dias_por_serie=1)
        cal = Calendario([(("A", "B"), ("C", "D")), (("C", "A"), ("D", "B")), (("A", "D"), ("B", "C"))])
        otro = intercambiar_series(cal, 0, 1)
        self.assertEqual(otro, Calendario([cal[1], cal[0], cal[2]]))
        self.assertEqual(inst.penalizacion(otro), inst.penalizacion(cal))
        self.assertEqual((inst.viaje_total(cal), inst.viaje_total(otro)), (44, 42))

    def test_reglas_por_division_liga_e_interliga(self):
        from programa_genetico.motor_series import Calendario, Instancia, ReglaNivel

        # 2 ligas x 1 división x 2 equipos: A-B y C-D son división, A-C liga no existe,
        # así que A-C, A-D, B-C, B-D son interliga.
        divisiones = {"X Div": ["A", "B"], "Y Div": ["C", "D"]}
        reglas = {
            "division": ReglaNivel(juegos=2, tolerancia=0, min_series=2, max_series=2),
            "liga": ReglaNivel(juegos=0, tolerancia=0, min_series=0, max_series=0),
            "interliga": ReglaNivel(juegos=2, tolerancia=0, min_series=1, max_series=1),
        }
        inst = Instancia(["A", "B", "C", "D"], lambda a, b: 1.0, num_series=4, dias_por_serie=1,
                         tolerancia_casa=None, divisiones=divisiones, reglas_nivel=reglas)
        bueno = Calendario([(("A", "B"), ("C", "D")), (("A", "C"), ("B", "D")),
                            (("A", "D"), ("B", "C")), (("B", "A"), ("D", "C"))])
        self.assertEqual(inst.penalizacion(bueno), 0)
        malo = Calendario([(("A", "B"), ("C", "D"))] * 4)
        self.assertGreater(inst.penalizacion(malo), 0)


class MotorBloquesTests(SimpleTestCase):
    """Cada ADF es un calendario: las reglas por nivel se cumplen por construcción."""

    def _instancia(self, **kw):
        from programa_genetico.motor_bloques import REGLAS_BLOQUES
        from programa_genetico.motor_series import MLB_DIVISIONES, Instancia

        equipos = [e for lista in MLB_DIVISIONES.values() for e in lista]
        pos = {e: (i % 6, i // 6) for i, e in enumerate(equipos)}
        return Instancia(equipos, lambda a, b: abs(pos[a][0] - pos[b][0]) + abs(pos[a][1] - pos[b][1]),
                         divisiones=MLB_DIVISIONES, reglas_nivel=REGLAS_BLOQUES, **kw)

    def test_bloques_aleatorios_cumplen_las_reglas_por_nivel(self):
        import random

        from programa_genetico.motor_bloques import Bloques, Jerarquia
        from programa_genetico.motor_series import MLB_DIVISIONES

        inst = self._instancia(tolerancia_casa=None)
        jer = Jerarquia(MLB_DIVISIONES)
        for semilla in range(5):
            cal = Bloques.aleatorios(jer, random.Random(semilla)).ensamblar_simple()
            self.assertEqual(len(cal), 54)
            self.assertEqual(inst.evaluar(cal)[0], 0)

    def test_evolucion_conserva_las_reglas(self):
        import random

        from programa_genetico.motor_bloques import Bloques, Jerarquia, evolucionar
        from programa_genetico.motor_series import MLB_DIVISIONES

        inst = self._instancia(tolerancia_casa=None)
        bloques = Bloques.aleatorios(Jerarquia(MLB_DIVISIONES), random.Random(0))
        r = evolucionar(inst, bloques, generaciones=3, tam_poblacion=10, semilla=0)
        self.assertEqual(r.fitness[0], 0)
        self.assertEqual(len(r.mejor_individuo), 5)  # ADF_liga, ADF_division, ADF_interliga, ADF_serie, AJUSTE


class MotorTurnosTests(SimpleTestCase):
    """Series de 2, 3 y 4 juegos con descansos: no todos juegan al mismo tiempo."""

    def _calendario(self, semilla=0):
        import random

        from programa_genetico.motor_series import MLB_DIVISIONES
        from programa_genetico.motor_turnos import CalendarioTurnos, series_mlb_2023

        equipos = [e for lista in MLB_DIVISIONES.values() for e in lista]
        pos = {e: (i % 6, i // 6) for i, e in enumerate(equipos)}
        rng = random.Random(semilla)
        cal = CalendarioTurnos(series_mlb_2023(rng), equipos,
                               lambda a, b: abs(pos[a][0] - pos[b][0]) + abs(pos[a][1] - pos[b][1]))
        self.assertTrue(cal.construir(rng))
        return cal, rng

    def _sin_choques(self, cal):
        for e in range(len(cal.equipos)):
            for t in range(cal.T):
                k = cal.en[e][t]
                if k >= 0:
                    self.assertEqual(cal.turno[k], t)
                    self.assertIn(e, (cal.local[k], cal.visita[k]))
        for k, t in enumerate(cal.turno):
            self.assertEqual(cal.en[cal.local[k]][t], k)
            self.assertEqual(cal.en[cal.visita[k]][t], k)

    def test_estructura_mlb_2023(self):
        import random
        from collections import Counter

        from programa_genetico.motor_turnos import series_mlb_2023

        series = series_mlb_2023(random.Random(3))
        juegos, casa, num = Counter(), Counter(), Counter()
        for h, a, n in series:
            juegos[h] += n
            juegos[a] += n
            casa[h] += n
            num[h] += 1
            num[a] += 1
        self.assertEqual(set(juegos.values()), {162})
        self.assertEqual(set(casa.values()), {81})
        self.assertEqual(set(num.values()), {52})
        self.assertEqual({n for _, _, n in series}, {2, 3, 4})

    def test_construccion_y_recocido_sin_choques(self):
        from programa_genetico.motor_turnos import recocido

        cal, rng = self._calendario()
        self._sin_choques(cal)
        antes = cal.evaluar()
        despues = recocido(cal, rng, pasos=3000)
        self._sin_choques(cal)
        self.assertEqual(despues, cal.evaluar())
        self.assertLessEqual(despues[0], antes[0])

    def test_intercambio_de_equipos(self):
        """Los dos equipos cambian sus series en esos turnos y todo lo demás queda igual."""
        cal, rng = self._calendario()
        n, T = len(cal.equipos), cal.T
        hechos = 0
        for _ in range(3000):
            i, j = rng.sample(range(n), 2)
            destinos = cal.intercambio_equipos(i, j, rng.randrange(T), rng)
            if not destinos:
                continue
            hechos += 1
            antes = [[cal._clave(e, t) for t in range(T)] for e in range(n)]
            estado = cal.copia_estado()
            regreso = [(k, cal.turno[k]) for k, _ in destinos]
            cal.mover(destinos)
            self._sin_choques(cal)
            self.assertTrue(all(cal.permitido(k, t) for k, t in enumerate(cal.turno)))
            cambio = [t for t in range(T) if cal._clave(i, t) != antes[i][t]]
            self.assertGreaterEqual(len(cambio), 2)
            for t in cambio:
                self.assertEqual((cal._clave(i, t), cal._clave(j, t)), (antes[j][t], antes[i][t]))
            for e in set(range(n)) - {i, j}:
                for t in range(T):
                    if cal._clave(e, t) != antes[e][t]:  # solo cambia el rival: i por j, o j por i
                        self.assertIn(t, cambio)
                        self.assertEqual({cal._clave(e, t)[0], antes[e][t][0]}, {i, j})
                        self.assertEqual(cal._clave(e, t)[1:], antes[e][t][1:])
            cal.mover(regreso)
            self.assertEqual(cal.copia_estado(), estado)
        self.assertGreater(hechos, 20)

    def test_recocido_con_intercambio_de_equipos(self):
        from programa_genetico.motor_turnos import recocido

        cal, rng = self._calendario(4)
        antes = cal.evaluar()
        despues = recocido(cal, rng, pasos=3000, prob_equipos=0.3)
        self._sin_choques(cal)
        self.assertEqual(despues, cal.evaluar())
        self.assertLessEqual(despues[0], antes[0])

    def test_pg_no_rompe_el_calendario(self):
        from programa_genetico.motor_turnos_pg import busqueda_aleatoria, evolucionar

        cal, _ = self._calendario(2)
        antes = cal.evaluar()
        r = evolucionar(cal, generaciones=2, tam_poblacion=4, repeticiones=1, semilla=0)
        self._sin_choques(r.mejor_calendario)
        self.assertEqual(r.fitness, r.mejor_calendario.evaluar())
        self.assertLessEqual((r.fitness[0], r.fitness[1]), (antes[0], antes[1] + 1e-6))
        self.assertEqual(len(r.mejor_individuo), 2)  # ADF_turno, AJUSTE
        otro, _ = self._calendario(2)
        c, fit = busqueda_aleatoria(otro, 500, __import__("random").Random(1))
        self._sin_choques(c)

    def test_regla_de_temperatura_de_la_pg(self):
        from deap import gp

        from programa_genetico.motor_turnos import recocido
        from programa_genetico.motor_turnos_temperatura import PSET

        regla = gp.compile(gp.PrimitiveTree.from_string(
            "por(entre(entre(102.0, decae(maximo(avance, avance))), suma(avance, aceptados)), 0.587)", PSET), PSET)
        self.assertGreater(regla(0.5, 0.2), 0)
        self.assertEqual(gp.compile(gp.PrimitiveTree.from_string("entre(avance, 0.0)", PSET), PSET)(0.3, 0.1), 1.0)
        cal, rng = self._calendario(3)
        antes = cal.evaluar()
        despues = recocido(cal, rng, pasos=2000, temperatura=regla)
        self._sin_choques(cal)
        self.assertLessEqual(despues[0], antes[0])

    def test_medicion_de_juegos_por_fecha(self):
        from programa_genetico.motor_turnos import haversine_km, medir_juegos

        cal, _ = self._calendario(1)
        coords = {e: (30 + i % 6, -100 + i // 6) for i, e in enumerate(cal.equipos)}
        juegos = cal.juegos_por_fecha()
        self.assertEqual(len(juegos), 2430)
        m = medir_juegos(juegos, coords)
        self.assertEqual(m["juegos"], (162, 162))
        # La medición independiente coincide con el costo del modelo.
        cal.D = [[haversine_km(coords[a], coords[b]) for b in cal.equipos] for a in cal.equipos]
        self.assertAlmostEqual(m["km"], cal.evaluar()[1], delta=1)


class MotorNodosTests(SimpleTestCase):
    """PG de estructura fija: un programa por nodo."""

    def evolucionar(self, variante, semilla=1):
        from programa_genetico.motor_turnos_nodos import VARIANTES, evolucionar

        medidas = []

        def evaluar(programas, generacion):
            # Costo inventado: cuántas veces falta «series» en cada nodo de movimiento.
            costos = [sum("series" not in texto for texto in p[1:]) for p in programas]
            medidas.append((generacion, costos))
            return costos

        return evolucionar(VARIANTES[variante], evaluar, generaciones=5, evaluaciones=30, semilla=semilla), medidas

    def test_mismo_esfuerzo_y_mismos_resultados(self):
        for variante in ("una_por_nodo", "juntas", "compartida", "sin_informacion"):
            finalistas, medidas = self.evolucionar(variante)
            self.assertEqual(sum(len(c) for _, c in medidas), 5 * 30)
            self.assertEqual({g for g, _ in medidas}, set(range(5)))
            self.assertEqual(len(finalistas), len(set(finalistas)))
            self.assertEqual(len(finalistas), 10)
            self.assertEqual((finalistas, medidas), self.evolucionar(variante))
            for programa in finalistas:
                self.assertEqual(len(programa), 5)
                self.assertFalse(any(t in programa[0] for t in ("series", "lejos", "separacion")))
                self.assertEqual(variante == "compartida", len(set(programa[1:])) == 1)
                if variante == "sin_informacion":
                    self.assertFalse(any(t in "".join(programa) for t in ("series", "lejos", "separacion")))

    def test_evolucionar_encuentra_lo_que_se_pide(self):
        for variante in ("una_por_nodo", "juntas", "compartida"):
            _, medidas = self.evolucionar(variante)
            self.assertEqual(min(medidas[-1][1]), 0)

    def test_los_padres_no_cambian(self):
        import random

        from programa_genetico.motor_turnos_nodos import VARIANTES, al_azar, cruzar, mutar

        random.seed(1)
        psets = VARIANTES["juntas"].adf
        for _ in range(200):
            a, b = al_azar(psets), al_azar(psets)
            antes = [[str(x) for x in i] for i in (a, b)]
            hijo = mutar(cruzar(a, b, 5), psets, 5)
            self.assertEqual([[str(x) for x in i] for i in (a, b)], antes)
            self.assertTrue(all(x.height <= 5 for x in hijo))


class DemoTurnosTests(SimpleTestCase):
    """El algoritmo más nuevo en la demo: valores ya elegidos, de 3 a 10 equipos."""

    COORDS = {"NYA": (40.83, -73.93), "BOS": (42.35, -71.10), "TOR": (43.64, -79.39),
              "BAL": (39.28, -76.62), "TBA": (27.77, -82.65), "CLE": (41.50, -81.69),
              "DET": (42.34, -83.05), "CHA": (41.83, -87.63), "MIN": (44.98, -93.28),
              "KCA": (39.05, -94.48)}

    def test_corre_con_valores_por_defecto(self):
        from programa_genetico.demo_turnos import correr_demo

        r = correr_demo(self.COORDS)
        self.assertEqual(r.reglas_rotas, 0)
        self.assertLess(r.km_final, r.km_azar)
        self.assertEqual(r.revision["juegos"], (54, 54))  # 9 rivales x 2 series x 3 juegos
        self.assertLessEqual(r.revision["max_visita"], 12)
        self.assertLessEqual(r.revision["max_dias_seguidos"], 20)
        self.assertGreater(len(r.historial), 2)

    def test_reglas_y_tamanos(self):
        from programa_genetico.demo_turnos import ConfigDemo, correr_demo

        for regla in ("pg", "a_mano", "solo_mejoras"):
            r = correr_demo(dict(list(self.COORDS.items())[:5]), ConfigDemo(regla=regla, pasos=2000))
            self.assertEqual(r.revision["juegos"], (24, 24))
        with self.assertRaises(ValueError):
            correr_demo(dict(list(self.COORDS.items())[:2]))

    def test_formulario(self):
        from programa_genetico.demo_turnos import CONFIG_CAMPOS, ConfigDemo, config_desde_dict

        self.assertEqual(config_desde_dict(None), ConfigDemo())
        self.assertEqual(config_desde_dict({"pasos": "abc", "regla": "x", "juegos_por_serie": "9"}),
                         ConfigDemo(juegos_por_serie=4))
        self.assertEqual({c["grupo"] for c in CONFIG_CAMPOS}, {"torneo", "algoritmo"})
        for c in CONFIG_CAMPOS:
            self.assertTrue(str(c["etiqueta"]))


class CruceTests(SimpleTestCase):
    """deap.gp.cxOnePointLeafBiased falla en Python 3.11+ (random.sample con un set)."""

    def test_cruce_intercambia_subarboles_del_mismo_tipo(self):
        import operator
        from deap import gp
        pset = gp.PrimitiveSet("MAIN", 0)
        pset.addPrimitive(operator.add, 2)
        pset.addTerminal(1)
        pset.addTerminal(2)
        a = gp.PrimitiveTree.from_string("add(add(1, 1), 1)", pset)
        b = gp.PrimitiveTree.from_string("add(2, add(2, 2))", pset)
        nodos = len(a) + len(b)
        a, b = cruce_un_punto_sesgado(a, b, termpb=0)
        self.assertEqual(len(a) + len(b), nodos)
        self.assertEqual(str(a).count("1") + str(b).count("1"), 3)

    def test_cruce_con_tipos_respeta_la_semilla(self):
        """gp.cxOnePoint elegía el tipo desde un set, y su orden cambia con la memoria."""
        import random
        from deap import gp
        from programa_genetico.cruce import cruce_un_punto

        resultados = set()
        for _ in range(40):  # clases nuevas en cada vuelta: otra posición en la memoria
            tipos = [type(nombre, (), {}) for nombre in "ABCD"]
            pset = gp.PrimitiveSetTyped("MAIN", [], tipos[0])
            pset.addPrimitive(max, tipos, tipos[0], name="f")
            for tipo in tipos:
                for x in range(3):
                    pset.addTerminal(x, tipo, name=f"{tipo.__name__}{x}")
            a = gp.PrimitiveTree.from_string("f(f(A0, B0, C0, D0), B1, C1, D1)", pset)
            b = gp.PrimitiveTree.from_string("f(A2, B2, C2, D2)", pset)
            random.seed(5)
            resultados.add(tuple(str(x) for x in cruce_un_punto(a, b)))
        self.assertEqual(len(resultados), 1)


class GraficaArbolTests(SimpleTestCase):
    """Regresión: los nodos del árbol se encimaban en la gráfica.

    Las etiquetas se ponían después de calcular el acomodo de Graphviz.
    """

    def test_nodos_del_mismo_nivel_no_se_enciman(self):
        try:
            from programa_genetico.programagenetico import construir_grafica_arbol
            construir_grafica_arbol([0], [], {0: "x"})
        except ImportError:
            self.skipTest("pygraphviz no está instalado")

        etiquetas = {0: "crear_juego", 1: "New York Yankees", 2: "Boston Red Sox",
                     3: "2026-04-01", 4: "EquipoRandom"}
        aristas = [(0, 1), (0, 2), (0, 3), (0, 4)]
        g = construir_grafica_arbol(list(etiquetas), aristas, etiquetas)

        cajas = []
        for nodo in g.nodes():
            x, y = map(float, nodo.attr["pos"].split(","))
            cajas.append((x, y, float(nodo.attr["width"]) * 72))
        for i, a in enumerate(cajas):
            for b in cajas[i + 1:]:
                if abs(a[1] - b[1]) < 1:  # mismo nivel
                    self.assertGreaterEqual(abs(a[0] - b[0]), (a[2] + b[2]) / 2)
        self.assertEqual(g.get_node(1).attr["label"], "New York Yankees")


class CalendarioGrandeTests(SimpleTestCase):
    """Regresión: con más de unos 100 juegos, gp.compile (eval) lanzaba
    SyntaxError "too many nested parentheses" en "Generar juegos"."""

    def test_iniciar_planificacion_con_muchos_juegos(self):
        planificador = ModuloPlanificador()
        equipos = [_EquipoFalso(letra * 3) for letra in "ABCDEFGHIJ"]
        planificador.establecer_equipos(equipos)
        planificador.establecer_fechas([f"2026-05-{dia:02d}" for dia in range(1, 31)])
        planificador.establecer_numero_de_juegos_por_equipo(3)
        planificador.setNumeroDeSeriesPorEquipo(10)

        with mock.patch.object(ProgramaGenetico, "genera_grafica"):
            resultado = planificador.iniciar_planificacion()

        self.assertGreater(len(planificador.obtener_calendario_inicial()), 100)
        self.assertIsInstance(resultado, str)
