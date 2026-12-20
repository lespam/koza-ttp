"""Una sola fuente de verdad sobre qué tan bien funciona cada versión del motor.

La portada, la demo y la página de avances leen estos datos. Cuando haya un
resultado nuevo, se cambia aquí y las tres páginas quedan de acuerdo.
Fuente de las cifras: PR #14 (python -m programa_genetico.comparar_bloques --semillas 3).
"""
from django.utils.translation import gettext_lazy as _

MOTOR = {
    "tesis": {
        "nombre": _("Versión de la tesis (2026)"),
        # 19.5 % más distancia que la búsqueda aleatoria (tabla del Histórico)
        "frente_al_azar": _("19.5\u00a0% más distancia que elegir calendarios al azar"),
        "supera_al_azar": False,
        # Distancia si elegir al azar = 100 (la usa la gráfica de la historia)
        "distancia_vs_azar": 119.5,
    },
    "mejorado": {
        "nombre": _("Motor PG (versión mejorada)"),
        "frente_al_azar": _("13\u00a0% menos viaje que elegir calendarios al azar"),
        "corridas": 3,
        "equipos": 30,
        "supera_al_azar": True,
        "distancia_vs_azar": 87,
        "fecha": "2026-11-08",
    },
    # Algoritmo más nuevo: modelo por turnos + temperatura aprendida con PG.
    # Fuente: static/data/temporada_2023.json (semilla 1, 400,000 pasos).
    "turnos": {
        "nombre": _("Algoritmo por turnos (el más nuevo)"),
        "frente_al_oficial": _("11\u00a0% menos viaje que el calendario oficial de las Grandes Ligas 2023"),
        "frente_al_azar": _("26\u00a0% menos viaje que el calendario al azar del inicio"),
        "fecha": "2026-11-15",
    },
    # Motor que corre el botón "Ejecutar optimización" de la demo
    "en_la_demo": "tesis",
}


def motor(request):
    datos = dict(MOTOR)
    datos["demo"] = MOTOR[MOTOR["en_la_demo"]]
    return {"motor": datos}
