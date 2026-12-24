import datetime
import re
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.utils import translation
from django.urls import reverse
from django.test import SimpleTestCase, TestCase
from django.urls import URLPattern

from programa_genetico.programagenetico import ProgramaGenetico

from .models import Calendario, Configuracion, Equipo, Juego, Liga, Serie, Torneo
from .urls import urlpatterns


def crear_datos_de_ejemplo():
    """Dos equipos, una liga, un torneo, un calendario con una serie de 2 juegos
    y una configuración: lo mínimo para recorrer todas las páginas."""
    local = Equipo.objects.create(team_abbreviation="SEA", team_name="Seattle", lat=47.59, lon=-122.33)
    visita = Equipo.objects.create(team_abbreviation="CHC", team_name="Chicago", lat=41.94, lon=-87.65)
    liga = Liga.objects.create(nombre="Liga de prueba")
    liga.equipos.add(local, visita)
    torneo = Torneo.objects.create(
        nombre="Torneo de prueba", fecha_inicio=datetime.date(2026, 4, 1),
        fecha_fin=datetime.date(2026, 4, 30), numero_de_juegos=2, numero_de_series=1,
        metodo="haversine", unidad="km")
    torneo.liga.add(liga)
    calendario = Calendario.objects.create(torneo=torneo)
    serie = Serie.objects.create(calendario=calendario, numero_de_serie=1)
    for dia in (1, 2):
        inicio = datetime.datetime(2026, 4, dia, 19, tzinfo=datetime.timezone.utc)
        Juego.objects.create(serie=serie, fecha_de_inicio=inicio,
                             fecha_de_fin=inicio + datetime.timedelta(hours=3),
                             equipo_en_casa=local, equipo_visita=visita)
    configuracion = Configuracion.objects.create(
        calendario=calendario, nombre="Prueba", poblacion=10, generaciones=1,
        probabilidad_de_cruce=0.8, probabilidad_de_reproduccion=0.2)
    return configuracion


class PaginaDeInicio(TestCase):
    def test_portada(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Un mejor calendario de la MLB <span class="clave">con programación genética.</span>')
        self.assertNotContains(r, "dijo la verdad")
        self.assertContains(r, 'id="boton-tema"')
        for nombre in ("documentacion:index", "tesis:guia", "documentacion:historico"):
            self.assertContains(r, f'href="{reverse(nombre)}"')

    def test_enlaces_viejos_a_la_demo_siguen_funcionando(self):
        r = self.client.get("/?configuracion=4&ejecutar=true")
        self.assertRedirects(r, "/demo/tesis/?configuracion=4&ejecutar=true", fetch_redirect_response=False)


class PaginaDeDemo(TestCase):
    def test_base_vacia_muestra_como_empezar(self):
        r = self.client.get("/demo/tesis/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Todavía no hay ninguna configuración")
        self.assertContains(r, "Para presentarlo a tu equipo")

    def test_elige_la_configuracion_con_juegos(self):
        Configuracion.objects.create(nombre="Sin calendario", poblacion=1, generaciones=1,
                                     probabilidad_de_cruce=0, probabilidad_de_reproduccion=0)
        configuracion = crear_datos_de_ejemplo()
        r = self.client.get("/demo/tesis/")
        self.assertEqual(r.context["configuracion"], configuracion)
        self.assertEqual(len(r.context["juegos"]), 2)
        self.assertContains(r, f"?configuracion={configuracion.pk}&amp;ejecutar=true")

    def test_ejecutar_optimizacion_no_da_error(self):
        # Regresión: "Server Error (500)" por DEAP 1.4.1 con Python 3.11 o más nuevo.
        configuracion = crear_datos_de_ejemplo()
        # La gráfica del árbol necesita pygraphviz y escribe en media/; no es parte de esta prueba.
        with mock.patch.object(ProgramaGenetico, "genera_grafica"):
            r = self.client.get(f"/demo/tesis/?configuracion={configuracion.pk}&ejecutar=true")
        self.assertEqual(r.status_code, 200)

    def test_dice_que_motor_usa_y_la_cifra_del_mejorado(self):
        # IA-8: la demo dice qué motor produjo el resultado y usa la misma cifra que la portada.
        from project.estado_motor import MOTOR
        crear_datos_de_ejemplo()
        r = self.client.get("/demo/tesis/")
        self.assertContains(r, "Motor: Versión de la tesis (2026)")
        self.assertContains(r, "esta página usa el algoritmo de la tesis")
        # Ya no dice que el algoritmo nuevo "todavía no está en esta demo": la demo principal lo usa
        self.assertContains(r, str(MOTOR["turnos"]["frente_al_oficial"]))
        self.assertNotContains(r, "Todavía no está en esta demo")
        # Calendario dinámico con todos los juegos
        self.assertContains(r, 'id="calendario-datos"')
        self.assertContains(r, "js/calendario.js")

    def test_aviso_de_espera_con_animacion(self):
        # H-1: al ejecutar se muestra un aviso con el árbol animado (Lottie)
        crear_datos_de_ejemplo()
        r = self.client.get("/demo/tesis/")
        self.assertContains(r, 'id="espera" role="status" hidden')
        self.assertContains(r, "lottie/arbol_evoluciona.json")
        self.assertContains(r, "js/espera.js")
        self.assertNotContains(r, "Tarda unos segundos.")

    def test_configuracion_inexistente_da_404(self):
        self.assertEqual(self.client.get("/demo/tesis/?configuracion=999").status_code, 404)


class TodasLasPaginas(TestCase):
    """Cada página de la herramienta abre sin error. Se omiten las que borran datos
    o ejecutan el algoritmo genético (tardan y cambian la base)."""

    omitidas = ("delete", "generar", "programacion_genetica", "obtener_", "<slug:paso>")

    def test_ninguna_pagina_da_error(self):
        configuracion = crear_datos_de_ejemplo()
        calendario = configuracion.calendario
        pks = {
            "equipo": Equipo.objects.first().pk, "liga": Liga.objects.first().pk,
            "torneo": calendario.torneo.pk, "configuracion": configuracion.pk,
            "calendario": calendario.pk, "serie": calendario.series.first().pk,
            "juego": Juego.objects.first().pk,
        }
        # La demo corta guarda el torneo en la sesión: se elige con los valores ya puestos
        self.client.post(reverse("tesis:dashboard"), {"nombre": "", "torneo": "mlb"})
        for patron in urlpatterns:
            ruta = str(patron.pattern)
            if not isinstance(patron, URLPattern) or any(o in ruta for o in self.omitidas):
                continue
            if "condicion/<int:pk>" in ruta:
                continue  # no hay condiciones en los datos de ejemplo
            prefijo = ruta.split("/")[0]
            url = "/" + ruta.replace("<int:pk>", str(pks.get(prefijo, calendario.pk))).replace("<slug:clave>", "mlb")
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)


class FlujoCompleto(TestCase):
    """Del registro al calendario, como lo haría una persona con los formularios:
    equipos → liga → torneo → calendario → configuración → generar juegos → inicio."""

    def test_del_registro_al_calendario(self):
        equipos = [("SEA", 47.59, -122.33), ("CHC", 41.94, -87.65),
                   ("NYY", 40.83, -73.93), ("BOS", 42.35, -71.10)]
        for abreviatura, lat, lon in equipos:
            r = self.client.post("/equipo/create/", {"team_abbreviation": abreviatura,
                                                     "team_name": abreviatura, "lat": lat, "lon": lon})
            self.assertEqual(r.status_code, 302)

        r = self.client.post("/liga/create/", {"nombre": "Liga", "equipos": list(
            Equipo.objects.values_list("pk", flat=True))})
        self.assertEqual(r.status_code, 302)

        r = self.client.post("/torneo/create/", {
            "nombre": "Torneo", "liga": [Liga.objects.get().pk], "fecha_inicio": "2026-04-01",
            "fecha_fin": "2026-09-30", "dias_seleccionados": "Lunes, Martes",
            "numero_de_juegos": 6, "numero_de_series": 3, "metodo": "haversine", "unidad": "km"})
        self.assertEqual(r.status_code, 302)
        torneo = Torneo.objects.get()

        r = self.client.post(f"/calendario/create/{torneo.pk}/", {"torneo": torneo.pk})
        self.assertEqual(r.status_code, 302)
        calendario = Calendario.objects.get()

        r = self.client.post(f"/configuracion/create/{calendario.pk}/", {
            "calendario": calendario.pk, "nombre": "Prueba", "poblacion": 10, "generaciones": 1,
            "probabilidad_de_cruce": 0.8, "probabilidad_de_reproduccion": 0.2})
        self.assertEqual(r.status_code, 302)
        configuracion = Configuracion.objects.get()

        r = self.client.get(f"/configuracion/{configuracion.pk}/generar_juegos/")
        self.assertRedirects(r, f"/calendario/{calendario.pk}/")
        juegos = Juego.objects.filter(serie__calendario=calendario).count()
        self.assertGreater(juegos, 0)

        r = self.client.get(f"/calendario/{calendario.pk}/")
        self.assertEqual(r.status_code, 200)
        r = self.client.get(f"/demo/tesis/?configuracion={configuracion.pk}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.context["juegos"]), min(juegos, 50))


class GuiaDeCincoPasos(TestCase):
    """La guía lleva de los equipos al calendario, un paso a la vez."""

    def test_recorrido_completo(self):
        r = self.client.get("/guia/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'aria-label="Pasos de la guía"')

        # Sin equipos no se puede saltar a la liga
        r = self.client.get("/guia/liga/")
        self.assertRedirects(r, "/guia/equipos/")

        for abreviatura, lat, lon in [("SEA", 47.59, -122.33), ("CHC", 41.94, -87.65),
                                      ("NYY", 40.83, -73.93), ("BOS", 42.35, -71.10)]:
            r = self.client.post("/guia/equipos/", {"team_abbreviation": abreviatura,
                                                    "team_name": abreviatura, "lat": lat, "lon": lon})
            self.assertRedirects(r, "/guia/equipos/")
        self.assertContains(self.client.get("/guia/equipos/"), "/guia/liga/")

        r = self.client.post("/guia/liga/", {"nombre": "Liga", "equipos": [Equipo.objects.first().pk]})
        self.assertContains(r, "Elige al menos 2 equipos.")
        self.assertContains(r, 'aria-invalid="true"')
        r = self.client.post("/guia/liga/", {"nombre": "Liga", "equipos": list(
            Equipo.objects.values_list("pk", flat=True))})
        self.assertRedirects(r, "/guia/torneo/")

        r = self.client.post("/guia/torneo/", {"nombre": "Torneo", "fecha_inicio": "2026-04-01",
                                               "fecha_fin": "2026-03-01", "numero_de_juegos": 2,
                                               "numero_de_series": 3})
        self.assertContains(r, "El último día debe ser igual o posterior al primero.")
        r = self.client.post("/guia/torneo/", {"nombre": "Torneo", "fecha_inicio": "2026-04-01",
                                               "fecha_fin": "2026-09-30", "numero_de_juegos": 2,
                                               "numero_de_series": 3})
        self.assertRedirects(r, "/guia/configuracion/")
        torneo = Torneo.objects.get()
        self.assertEqual(list(torneo.liga.all()), [Liga.objects.get()])

        r = self.client.post("/guia/configuracion/", {
            "nombre": "Prueba", "poblacion": 10, "generaciones": 1,
            "probabilidad_de_cruce": 1.5, "probabilidad_de_reproduccion": 0.2})
        self.assertContains(r, "Debe estar entre 0 y 1.")
        r = self.client.post("/guia/configuracion/", {
            "nombre": "Prueba", "poblacion": 10, "generaciones": 1,
            "probabilidad_de_cruce": 0.8, "probabilidad_de_reproduccion": 0.2})
        self.assertRedirects(r, "/guia/calendario/")
        configuracion = Configuracion.objects.get()
        self.assertEqual(configuracion.calendario.torneo, torneo)

        r = self.client.post("/guia/calendario/")
        self.assertRedirects(r, "/guia/calendario/")
        juegos = Juego.objects.filter(serie__calendario=configuracion.calendario).count()
        self.assertGreater(juegos, 0)
        r = self.client.get("/guia/calendario/")
        self.assertContains(r, f"?configuracion={configuracion.pk}")
        self.assertEqual(r.context["total_juegos"], juegos)

        # Volver a generar reemplaza los juegos, no los duplica
        self.client.post("/guia/calendario/")
        self.assertEqual(Juego.objects.filter(serie__calendario=configuracion.calendario).count(), juegos)

    def test_paso_desconocido_vuelve_al_inicio(self):
        self.assertRedirects(self.client.get("/guia/otro/"), "/guia/")


class CorreccionCoorsField(TestCase):
    def test_migracion_corrige_solo_el_valor_erroneo(self):
        from importlib import import_module
        from django.apps import apps
        migracion = import_module("tesis.migrations.0003_corregir_longitud_coors_field")
        mal = Equipo.objects.create(team_abbreviation="COL", lat=39.75588, lon=-39.75588)
        otro = Equipo.objects.create(team_abbreviation="DEN", lat=39.75588, lon=-39.75588)
        migracion.corregir(apps, None)
        mal.refresh_from_db(); otro.refresh_from_db()
        self.assertAlmostEqual(mal.lon, -104.99420)
        self.assertAlmostEqual(otro.lon, -39.75588)  # solo se corrige COL
class FraseDeLaTesisArchivada(TestCase):
    """"Mi tesis dijo la verdad" vive solo en el Histórico."""

    def test_solo_en_historico(self):
        for nombre in ("tesis:inicio", "tesis:historia", "tesis:dashboard", "tesis:guia", "documentacion:index"):
            with self.subTest(pagina=nombre):
                self.assertNotContains(self.client.get(reverse(nombre)), "dijo la verdad")
        self.assertContains(self.client.get(reverse("documentacion:historico")), "Mi tesis dijo la verdad")


class HistoriaPasoAPaso(SimpleTestCase):
    """La historia "Entender la idea en 2 minutos" (/historia/)."""

    def test_carga_con_los_siete_pasos_y_los_30_estadios(self):
        r = self.client.get(reverse("tesis:historia"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content.decode().count('class="historia-paso"'), 7)
        self.assertContains(r, 'id="historia-datos"')
        self.assertEqual(len(r.context["historia_datos"]["estadios"]), 30)
        self.assertContains(r, "historia.js")
        self.assertContains(r, "historia_mapa.js")

    def test_cifras_salen_de_estado_motor(self):
        from project.estado_motor import MOTOR
        r = self.client.get(reverse("tesis:historia"))
        self.assertEqual(r.context["historia_datos"]["indice"],
                         {"tesis": MOTOR["tesis"]["distancia_vs_azar"],
                          "bloques": MOTOR["mejorado"]["distancia_vs_azar"]})

    def test_barra_superior_enlaza_a_la_historia(self):
        # reverse() usa el idioma que dejó activo la prueba anterior (por ejemplo /pt/).
        # Se fija el español para revisar el texto en español.
        with translation.override(settings.LANGUAGE_CODE):
            r = self.client.get(reverse("documentacion:index"))
            self.assertContains(r, f'href="{reverse("tesis:historia")}"')
            r = self.client.get(reverse("tesis:historia"))
            self.assertContains(r, 'aria-current="page">Cómo funciona')

    def test_ultimo_paso_ofrece_probar_la_herramienta(self):
        r = self.client.get(reverse("tesis:historia"))
        self.assertContains(r, 'id="historia-final"')

    def test_portada_enlaza_a_la_historia(self):
        r = self.client.get(reverse("tesis:inicio"))
        self.assertContains(r, f'href="{reverse("tesis:historia")}"')


class VistaPreviaAlCompartir(SimpleTestCase):
    """La imagen y el texto que aparecen al compartir el enlace en redes."""

    def test_portada_tiene_imagen_para_compartir(self):
        r = self.client.get(reverse("tesis:inicio"))
        self.assertContains(r, 'property="og:image"')
        self.assertContains(r, "img/koza-ttp-compartir.png")
        self.assertContains(r, 'name="twitter:card" content="summary_large_image"')


class IconoDeLaPestana(SimpleTestCase):
    """El ícono que se ve en la pestaña del navegador."""

    def test_paginas_enlazan_el_icono(self):
        r = self.client.get(reverse("tesis:historia"))
        self.assertContains(r, 'rel="icon"')
        self.assertContains(r, "img/icono.svg")
        self.assertContains(r, 'rel="apple-touch-icon"')

    def test_favicon_ico_lleva_al_icono(self):
        r = self.client.get("/favicon.ico")
        self.assertEqual(r.status_code, 301)
        self.assertTrue(r["Location"].endswith("img/icono-32.png"))


class RepeticionTemporada2023(TestCase):
    """Demo con datos reales: corrida guardada del motor contra el calendario oficial 2023."""

    def test_pagina_con_cifras_y_tablas(self):
        r = self.client.get(reverse("tesis:repeticion"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'id="repeticion-datos"')
        self.assertContains(r, "js/repeticion.js")
        self.assertContains(r, "Oficial de las Grandes Ligas")
        # 30 equipos en la tabla por equipo
        self.assertEqual(r.content.decode().count("</td></tr>"), 30 + 3)

    def test_datos_reales_y_honestos(self):
        from tesis.repeticion import cargar_datos
        d = cargar_datos()
        self.assertEqual(len(d["oficial"]["equipos"]), 30)
        self.assertEqual(len(d["motor"]["equipos"]), 30)
        self.assertEqual(d["oficial"]["km"], sum(v["km"] for v in d["oficial"]["equipos"].values()))
        # El algoritmo por turnos le gana al oficial y al calendario al azar del inicio
        self.assertLess(d["motor"]["km"], d["oficial"]["km"])
        self.assertLess(d["motor"]["km"], d["azar"]["km"])
        self.assertEqual(len(d["motor"]["pasos_de_cada_punto"]), len(d["motor"]["generaciones"]))
        # Reglas de una temporada real: giras de 12 juegos como máximo
        self.assertLessEqual(max(v["visita"] for v in d["motor"]["equipos"].values()), 12)
        # Desde que cumple las reglas, la curva nunca sube
        g = [km for km, ok in zip(d["motor"]["generaciones"], d["motor"]["cumple"]) if ok]
        self.assertTrue(d["motor"]["cumple"][-1])
        self.assertTrue(all(b <= a for a, b in zip(g, g[1:])))

    def test_la_demo_enlaza_la_repeticion(self):
        r = self.client.get(reverse("tesis:dashboard"))
        self.assertContains(r, reverse("tesis:repeticion"))


class AuditoriaDelOchoDeNoviembre(TestCase):
    """Cambios de la auditoría UX, HCI e IA del 8 de noviembre de 2026."""

    def test_demo_explica_resultados_y_parametros(self):
        crear_datos_de_ejemplo()
        r = self.client.get("/demo/tesis/")
        # IA-1: avisa que el motor de la tesis no usa los parámetros guardados
        self.assertContains(r, "guarda estos valores, pero no los usa")
        # H-3: ya no muestra el número interno de la configuración
        self.assertNotContains(r, "Configuración 1<")
        # A-6: el bloque de código se alcanza con el teclado
        self.assertContains(r, '<pre class="bloque-codigo" tabindex="0"')

    def test_resultado_explica_las_reglas(self):
        # IA-9 e IA-4: se explica qué quiere decir 0 y qué es el árbol
        configuracion = crear_datos_de_ejemplo()
        with mock.patch("tesis.views.run_genetic_algorithm_logic",
                        return_value={"svg_content": "<svg></svg>", "distancia": 10, "diferencia": 0}):
            r = self.client.get(f"/demo/tesis/?configuracion={configuracion.pk}&ejecutar=true")
        self.assertContains(r, "quiere decir que el calendario es válido")
        self.assertContains(r, "El árbol es el programa que arma el mejor calendario")
        # A-2: la ventana del árbol es un <dialog> con título
        self.assertContains(r, '<dialog id="svgModal"')

    def test_paginas_de_administracion_legibles(self):
        # H-5, A-9, H-8: hoja de estilo, idioma correcto y región principal
        for url in ("/equipo/", "/liga/", "/torneo/", "/configuracion/", "/calendario/", "/equipo/create/"):
            with self.subTest(url=url):
                html = self.client.get(url).content.decode()
                self.assertIn('<html lang="es-MX">', html)
                self.assertIn("/static/css/admin.css", html)
                self.assertIn("<main>", html)

    def test_avances_al_dia(self):
        html = self.client.get("/documentacion/avances/", HTTP_ACCEPT_LANGUAGE="es-MX").content.decode()
        self.assertNotIn("Planeado", html)
        self.assertIn("Segunda auditoría de la experiencia", html)


class DemoCorta(TestCase):
    """Demo en 3 pasos: se puede ver todo con "Siguiente" sin cambiar nada."""

    def valores(self, r):
        datos = {}
        for campo in r.context["form"]:
            datos[campo.name] = campo.value()
        return datos

    def test_siguiente_siguiente_siguiente(self):
        from tesis.demo import PRESELECCION
        r = self.client.get(reverse("tesis:dashboard"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["form"]["torneo"].value(), "mlb")
        self.assertContains(r, 'value="Mi torneo de prueba"')
        # Paso 1: el torneo que ya venía elegido
        r = self.client.post(reverse("tesis:dashboard"), {"nombre": "", "torneo": "mlb"})
        self.assertRedirects(r, reverse("tesis:demo_configuracion"))
        # Paso 2: equipos y reglas ya elegidos
        r = self.client.get(reverse("tesis:demo_configuracion"))
        datos = self.valores(r)
        self.assertEqual(datos["equipos"], PRESELECCION)
        self.assertEqual(datos["pasos"], 20000)
        r = self.client.post(reverse("tesis:demo_configuracion"), datos)
        self.assertRedirects(r, reverse("tesis:demo_resultado"))
        # Paso 3: el calendario cumple las reglas y viaja menos que al azar
        r = self.client.get(reverse("tesis:demo_resultado"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["resultado"].reglas_rotas, 0)
        self.assertGreater(r.context["mejora"], 0)
        self.assertContains(r, "Cumple todas las reglas")
        self.assertContains(r, reverse("tesis:repeticion"))
        self.assertContains(r, reverse("tesis:dashboard_tesis"))

    def test_cada_torneo_ya_configurado_corre(self):
        from tesis.torneos import TORNEOS, equipos_de
        for t in TORNEOS:
            with self.subTest(torneo=t["clave"]):
                self.assertTrue(3 <= len(t["marcados"]) <= 10)
                self.assertTrue(set(t["marcados"]) <= set(equipos_de(t["clave"])))
                self.client.post(reverse("tesis:dashboard"), {"nombre": "", "torneo": t["clave"]})
                r = self.client.get(reverse("tesis:demo_configuracion"))
                datos = self.valores(r)
                self.assertEqual(datos["series_por_pareja"], t["config"]["series_por_pareja"])
                datos["pasos"] = 3000  # más rápido para la prueba
                self.client.post(reverse("tesis:demo_configuracion"), datos)
                r = self.client.get(reverse("tesis:demo_resultado"))
                self.assertEqual(r.status_code, 200)
                self.assertContains(r, str(t["nombre"]))
                self.assertLess(r.context["resultado"].km_final, r.context["resultado"].km_azar)

    def test_otro_torneo_trae_sus_equipos(self):
        self.client.post(reverse("tesis:dashboard"), {"nombre": "", "torneo": "lmp"})
        r = self.client.get(reverse("tesis:demo_configuracion"))
        self.assertContains(r, "Naranjeros de Hermosillo")
        self.assertNotContains(r, "Seattle Mariners")

    def test_maximo_diez_equipos(self):
        from tesis.demo import equipos_mlb
        self.client.post(reverse("tesis:dashboard"), {"nombre": "", "torneo": "mlb"})
        datos = self.valores(self.client.get(reverse("tesis:demo_configuracion")))
        once = list(equipos_mlb())[:11]
        r = self.client.post(reverse("tesis:demo_configuracion"), {**datos, "equipos": once})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Elige como máximo 10 equipos.")
        r = self.client.post(reverse("tesis:demo_configuracion"), {**datos, "equipos": once[:2]})
        self.assertContains(r, "Elige al menos 3 equipos.")

    def test_sin_equipos_regresa_al_paso_1(self):
        self.assertRedirects(self.client.get(reverse("tesis:demo_resultado")), reverse("tesis:dashboard"))
        self.assertRedirects(self.client.get(reverse("tesis:demo_configuracion")), reverse("tesis:dashboard"))

    def test_resultado_con_calendario_dinamico(self):
        self.client.post(reverse("tesis:dashboard"), {"nombre": "", "torneo": "lmp"})
        datos = self.valores(self.client.get(reverse("tesis:demo_configuracion")))
        datos["pasos"] = 2000
        self.client.post(reverse("tesis:demo_configuracion"), datos)
        r = self.client.get(reverse("tesis:demo_resultado"))
        cal = r.context["calendario_datos"]
        self.assertEqual(len(cal["juegos"]), r.context["total_juegos"])
        self.assertIn("HER", cal["equipos"])
        self.assertContains(r, 'id="calendario-datos"')
        # Mapa del torneo: cada equipo elegido es un punto dentro del dibujo
        mapa = r.context["mapa_datos"]
        self.assertContains(r, 'id="mapa-datos"')
        self.assertEqual({e["c"] for e in mapa["equipos"]}, set(cal["equipos"]))
        for e in mapa["equipos"]:
            self.assertTrue(0 < e["x"] < mapa["ancho"] and 0 < e["y"] < mapa["alto"], e)

    def test_cada_torneo_tiene_mapa(self):
        from .mapa_torneo import datos as datos_del_mapa
        from .torneos import TORNEOS
        for t in TORNEOS:
            mapa = datos_del_mapa(t["clave"], t["equipos"]())
            self.assertTrue(mapa and mapa["tierra"], t["clave"])
            for e in mapa["equipos"]:
                self.assertTrue(0 < e["x"] < mapa["ancho"] and 0 < e["y"] < mapa["alto"], (t["clave"], e))

    def test_la_historia_enlaza_la_temporada_2023(self):
        r = self.client.get(reverse("tesis:historia"))
        self.assertContains(r, f'href="{reverse("tesis:repeticion")}"')

    def test_enlaces_viejos_van_al_algoritmo_de_la_tesis(self):
        r = self.client.get("/demo/?configuracion=4&ejecutar=true")
        self.assertRedirects(r, "/demo/tesis/?configuracion=4&ejecutar=true", fetch_redirect_response=False)


class CalendarioDinamico(TestCase):
    """La página de un calendario guardado muestra los juegos mes por mes."""

    def test_pagina_del_calendario(self):
        configuracion = crear_datos_de_ejemplo()
        calendario = configuracion.calendario
        r = self.client.get(reverse("tesis:calendario_detail", args=[calendario.pk]), HTTP_ACCEPT_LANGUAGE="es-MX")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'id="calendario-datos"')
        self.assertContains(r, "js/calendario.js")
        datos = r.context["calendario_datos"]
        self.assertEqual(datos["juegos"], [["2026-04-01", "SEA", "CHC"], ["2026-04-02", "SEA", "CHC"]])
        self.assertEqual(datos["equipos"]["CHC"], "Chicago")
        # Cada texto que pide calendario.js existe (T.algo y T["prefijo_" + vista])
        js = (Path(settings.BASE_DIR) / "static" / "js" / "calendario.js").read_text(encoding="utf-8")
        pedidos = set(re.findall(r"\bT\.(\w+)", js))
        pedidos |= {f"{p}{v}" for p in re.findall(r'T\["(\w+_)" \+ (?:vista|v)\]', js)
                    for v in ("semana", "mes", "anio")}
        self.assertTrue(pedidos)
        self.assertEqual(pedidos - set(datos["textos"]), set())
        # Usa la plantilla del sitio (cabecera, idioma, accesibilidad)
        self.assertContains(r, 'id="boton-menu"')


class MotorPGPorDentro(TestCase):
    """La página del motor PG dibuja la regla aprendida y una evolución guardada."""

    def test_pagina(self):
        from programa_genetico.motor_turnos_temperatura import REGLA_PG_APRENDIDA
        r = self.client.get(reverse("tesis:motor_pg"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'id="motor-pg-datos"')
        self.assertContains(r, "js/motor_pg.js")
        datos = r.context["motor_pg_datos"]
        self.assertEqual(datos["regla"], REGLA_PG_APRENDIDA)
        gens = datos["generaciones"]
        self.assertGreaterEqual(len(gens), 2)
        for g in gens:
            costos = [x[1] for x in g["individuos"]]
            self.assertEqual(g["mejor"], min(costos))
        # Genealogía: cada padre es un árbol de la generación anterior
        for antes, g in zip(gens, gens[1:]):
            ids_antes = {x[3] for x in antes["individuos"]}
            for x in g["individuos"]:
                self.assertTrue(set(x[4]) <= ids_antes, x)
                self.assertEqual(bool(x[4]), x[2] != "nuevo", x)
        # El mejor nunca empeora: los 2 de élite pasan a la siguiente generación
        mejores = [g["mejor"] for g in gens]
        self.assertEqual(mejores, sorted(mejores, reverse=True))

    def test_cada_pieza_tiene_nombre(self):
        """Cada primitiva y terminal de la PG tiene un nombre que motor_pg.js puede escribir."""
        from programa_genetico.motor_turnos_temperatura import PSET
        from .motor_pg import textos
        nombres = {p.name for ps in PSET.primitives.values() for p in ps}
        nombres |= set(PSET.arguments)  # avance y aceptados (las constantes se escriben como número)
        self.assertEqual(nombres - set(textos()["piezas"]), set())


class SitioEstatico(TestCase):
    """El sitio estático se genera sin servidor y no enlaza páginas que necesitan uno."""

    def test_cada_torneo_tiene_resultado_guardado(self):
        from .torneos import TORNEOS
        for t in TORNEOS:
            r = self.client.get(reverse("tesis:demo_torneo", args=[t["clave"]]))
            self.assertEqual(r.status_code, 200, t["clave"])
            self.assertContains(r, 'id="mapa-datos"')
            self.assertContains(r, 'id="calendario-datos"')
            self.assertEqual(r.context["resultado"].reglas_rotas, 0, t["clave"])
        self.assertEqual(self.client.get("/demo/torneo/no-existe/").status_code, 404)

    def test_generar(self):
        import tempfile
        from django.core.management import call_command
        with tempfile.TemporaryDirectory() as carpeta:
            salida = Path(carpeta) / "sitio"
            call_command("generar_estatico", "--salida", str(salida), "--idiomas", "es-mx", "en",
                         "--dominio", "ejemplo.dev", stdout=open("/dev/null", "w"))
            paginas = {str(p.relative_to(salida)) for p in salida.rglob("index.html")}
            for ruta in ["index.html", "demo/index.html", "demo/torneo/kbo/index.html", "demo/motor-pg/index.html",
                         "historia/index.html", "en/index.html", "en/demo/torneo/mlb/index.html"]:
                self.assertIn(ruta, paginas)
            self.assertTrue((salida / "404.html").exists())
            self.assertEqual((salida / "CNAME").read_text().strip(), "ejemplo.dev")
            todo = "".join((salida / p).read_text(encoding="utf-8") for p in paginas)
            self.assertNotRegex(todo, r'href="(/en)?/(guia|equipo|liga|calendario|configuracion|demo/tesis|demo/resultado)/')
            self.assertIn("data-estatico", todo)
