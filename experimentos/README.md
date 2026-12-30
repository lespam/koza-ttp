# Experimentos del artículo

Esta carpeta responde una pregunta: **¿qué piezas reducen el viaje en torneos como el de MLB, y evolucionar programas (PG) es una de ellas?**

Los experimentos usan los algoritmos del repositorio. No cambian el sitio.

| Experimento | Qué compara | Programa |
| --- | --- | --- |
| E1 | El algoritmo de la tesis contra calendarios al azar | `e1_operadores.py` |
| E2 | El recocido completo contra 9 variantes sin una pieza | `e2_piezas.py` |
| E3, recetas | Recetas evolucionadas (`ADF_turno` y `AJUSTE`) contra recetas al azar | `e3_recetas.py` |
| E3, temperatura | Reglas de temperatura evolucionadas contra reglas al azar | `e3_temperatura.py` |

En cada experimento, todos los métodos gastan lo mismo. Las hipótesis y la regla para decidir están en [PLAN.md](PLAN.md), escrito antes de los resultados finales.

## Resultados

Las siete hipótesis del plan se cumplieron. Las tablas están en [resultados/RESUMEN.md](resultados/RESUMEN.md).

1. **Dos piezas dan casi toda la mejora.** Sin los movimientos que cambian quién juega contra quién en un turno, el costo sube 24.9 %. Sin aceptar cambios que empeoran, sube 22.4 %.
2. **Uno solo de esos movimientos da casi toda la mejora.** Sin las cadenas de Kempe, el costo sube 1.6 %. Sin el intercambio de equipos, 2.0 %.
3. **La PG no superó al azar** en ninguno de los tres niveles: el calendario, la receta de movimientos y la regla de temperatura.
4. **Las cadenas de Kempe valen menos con el mismo tiempo.** Si todas las variantes reciben el mismo tiempo en lugar de los mismos pasos, quitarlas cuesta 0.7 %. Es menos que el margen de 1 %, así que con la regla del plan ahí no ayudan.
5. **Con 10 veces más pasos, las dos piezas más importantes son las mismas.** Cuestan 26.9 y 27.1 %. Las cadenas de Kempe cuestan 1.0 %, y con 5 repeticiones no alcanza para concluir.

Las comprobaciones 4 y 5 no estaban en el plan. Se reportan aparte, en [resultados/EXTRA.md](resultados/EXTRA.md).

La mejor solución de cada torneo está en [mejores/](mejores/). En los cuatro torneos de Moody viajan entre 6 y 15 % menos que las publicadas y quedan entre 7 y 16 % arriba de la cota inferior.

## Qué necesitas

1. Python 3.10 o más nuevo, con los paquetes del repositorio y los de esta carpeta:

   ```
   pip install -r requirements.txt -r experimentos/requisitos.txt
   ```

2. Un compilador de C++ (`g++` o `clang++`) para E2 y para la regla de temperatura. En Windows, usa WSL.
3. Opcional: PyPy 3.11 para las recetas. Tarda entre 3 y 7 veces menos. Necesita `deap`, `numpy`, `haversine` y `networkx`.

Para comprobar la instalación:

```
python manage.py test experimentos
```

## Cómo repetirlos

Desde la raíz del repositorio. Los tiempos son de una computadora con 4 núcleos.

| Paso | Comando | Tiempo |
| --- | --- | --- |
| E1, corridas | `python -m experimentos.e1_operadores corridas` | 40 min |
| E1, fórmula | `python -m experimentos.e1_operadores formula` | 10 s |
| E2, ajuste de temperatura | `python -m experimentos.e2_piezas ajustar` | 13 min |
| E2, 20 millones de pasos | `python -m experimentos.e2_piezas correr` | 85 min |
| E2, 1 millón de pasos | `python -m experimentos.e2_piezas correr --pasos 1000000` | 5 min |
| E3, recetas | `pypy3 -m experimentos.e3_recetas` | 145 min |
| E3, recetas con 10 veces más movimientos | `pypy3 -m experimentos.e3_recetas --salida experimentos/resultados/e3_recetas_larga.csv --semillas 2001 2010 --torneos MODELO2023 --metodos pg recetas_al_azar --movimientos 10000000` | 70 min |
| E3, entrenar la temperatura | `python -m experimentos.e3_temperatura entrenar` | 95 min |
| E3, probar la temperatura | `python -m experimentos.e3_temperatura probar` | 20 min |
| E3, entrenar con 10 veces más evaluaciones | `python -m experimentos.e3_temperatura entrenar --nombre e3_temperatura_larga --entrenamientos 201 215 --poblacion 100 --generaciones 24 --pasos 100000` | 40 min |
| E3, probar esas reglas | `python -m experimentos.e3_temperatura probar --nombre e3_temperatura_larga` | 1 min |
| Comprobaciones extra, corridas | `python -m experimentos.extras correr` | 3.5 h |
| Comprobaciones extra, tablas | `python -m experimentos.extras tablas` | 2 s |
| Cota inferior del viaje | `python -m experimentos.cota` | 1 min |
| Tablas del análisis | `python -m experimentos.analisis` | 2 s |
| Figura principal | `python -m experimentos.figuras` | 3 s |
| Mejores soluciones, con el formato de RobinX | `python -m experimentos.soluciones robinx <carpeta>` | 1 s |

Si un paso se corta, repite el mismo comando: continúa donde se quedó. Cada corrida es un renglón de un CSV en `resultados/`.

Un revisor que no usa los algoritmos mide cada solución antes de anotarla. Las soluciones de E2 y de la regla de temperatura quedan en una carpeta con el nombre del CSV.

**Semillas.** Cada corrida depende solo de sus semillas. PyPy y CPython dan números distintos con la misma semilla en las recetas, porque ordenan los conjuntos de otra forma. Usa siempre el mismo.

## Datos

- **`datos/moody/`**: torneos de 6, 10, 20 y 30 equipos con sus soluciones, publicados por Moody (2010).
- **`datos/mlb/`**: series entre equipos y distancias de las temporadas 2016, 2019 y 2023, calculadas con datos de Retrosheet. Copia siempre el aviso de `AVISO.txt` junto a los datos.

`torneos.py` lee los datos. Su función `revisar` comprueba cualquier solución sin usar los algoritmos.

## Cómo está organizado

- `rapido.py` compila y ejecuta `cpp/recocido.cpp`: el mismo recocido de `motor_turnos.py`, para torneos donde cada serie ocupa un turno.
- `analisis.py` lee los CSV y escribe las tablas. `figuras.py` dibuja los mismos números.
- `cota.py` calcula lo mínimo que viajaría cada equipo si estuviera solo. Ningún calendario puede bajar de esa suma.
- `extras.py` tiene tres comprobaciones agregadas después de los resultados de E2 (sección 11 del plan).
- `soluciones.py` mide otra vez las mejores soluciones, guardadas en `mejores/`. También las escribe, con sus cotas inferiores, en el formato del repositorio [RobinX](https://robinxval.ugent.be/RobinX/).
- `tests.py` compara el programa rápido con el revisor, las fórmulas de E1 con el cruce real de la tesis y el análisis con datos inventados.
