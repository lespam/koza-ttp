# Experimentos del artículo

Esta carpeta responde una pregunta: **¿qué piezas reducen el viaje en torneos como el de MLB, y evolucionar programas (PG) es una de ellas?**

Los experimentos usan los algoritmos del repositorio. No cambian el sitio.

| Experimento | Qué compara | Programa |
| --- | --- | --- |
| E1 | El algoritmo de la tesis contra calendarios al azar | `e1_operadores.py` |
| E2 | El recocido completo contra 9 variantes sin una pieza | `e2_piezas.py` |
| E3, recetas | Recetas evolucionadas (`ADF_turno` y `AJUSTE`) contra recetas al azar | `e3_recetas.py` |
| E3, temperatura | Reglas de temperatura evolucionadas contra reglas al azar | `e3_temperatura.py` |
| E6 | El recocido con cinco nodos, cada uno con su propia ADF, contra programas al azar y barridos de parámetros | `e6_nodos.py` |
| E7, programas | Las ADF por serie y por nivel de la liga, contra programas al azar y movimientos sueltos | `e7_programas.py` |
| E7, recetas | Recetas con otra ADF, y qué conviene heredar: la receta, el calendario o los dos | `e3_recetas.py` |
| E8 | Qué tienen los cambios que mejoran el calendario | `e8_cambios.py` |
| E9 | Cuántas recetas distintas quedan en cada generación y cuántos resultados distintos dan | `e9_diversidad.py` |
| E10 | La regla de temperatura con seis datos más, contra árboles al azar y un barrido | `e10_terminales.py` |
| E11 | La PG de recetas con sus números ajustados por un barrido, contra recetas al azar con el mismo trato | `e11_configuracion.py` |
| E12 | Si lo bueno de un programa pasa a sus hijos, en corridas de la PG de E3 y E7 | `e12_herencia.py` |
| E13 | Si evolucionar gana también en otras cinco ligas, con una ADF por serie | `e13_ligas.py` |
| E14 | Si las recetas ganan cuando parten siempre del mismo calendario y se prueban 10 veces más | `e3_recetas.py` |
| E15 | Si la PG de recetas aprende a escoger mejor o solo a hacer más movimientos | `e3_recetas.py` y `e15_gasto.py` |
| E16 | Si el patrón de los calendarios predice cuándo ayuda evolucionar en otro problema, el del viajante | `viajante.py` y `e16_viajante.py` |
| E17 | Recetas que hacen la misma cantidad de movimientos, según de dónde parte cada generación y con 16 o 100 recetas por generación | `e17_recetas_seguidas.py` |

En cada experimento, todos los métodos gastan lo mismo. Las hipótesis y la regla para decidir están en [PLAN.md](PLAN.md), escrito antes de los resultados finales. E6 a E15 son una ampliación (sección 12 del plan). E16 y E17 prueban el patrón que salió de ellos (secciones 13 a 15).

## Resultados

Las siete hipótesis de E1, E2 y E3 se cumplieron. Las tablas están en [resultados/RESUMEN.md](resultados/RESUMEN.md).

1. **Dos piezas dan casi toda la mejora.** Sin los movimientos que cambian quién juega contra quién en un turno, el costo sube 24.9 %. Sin aceptar cambios que empeoran, sube 22.4 %.
2. **Uno solo de esos movimientos da casi toda la mejora.** Sin las cadenas de Kempe, el costo sube 1.6 %. Sin el intercambio de equipos, 2.0 %.
3. **La PG no superó al azar** en ninguno de los tres niveles: el calendario, la receta de movimientos y la regla de temperatura.
4. **Las cadenas de Kempe valen menos con el mismo tiempo.** Si todas las variantes reciben el mismo tiempo en lugar de los mismos pasos, quitarlas cuesta 0.7 %. Es menos que el margen de 1 %, así que con la regla del plan ahí no ayudan.
5. **Con 10 veces más pasos, las dos piezas más importantes son las mismas.** Cuestan 26.9 y 27.1 %. Las cadenas de Kempe cuestan 1.0 %, y con 5 repeticiones no alcanza para concluir.

Las comprobaciones 4 y 5 no estaban en el plan. Se reportan aparte, en [resultados/EXTRA.md](resultados/EXTRA.md).

### Ampliación (E6 a E15)

Las tablas están en [resultados/ADF.md](resultados/ADF.md). Las hipótesis H8 a H25 están en la sección 12 del plan.

1. **Evolucionar le gana al azar en las ADF por serie y por nivel de la liga**, si se prueban 1,000 programas o más. Los programas al azar cuestan entre 11 y 20 % más.
2. **Los mismos movimientos, sueltos y sin programa, ganan por más.** Cuestan entre 18 y 59 % menos que esa PG.
3. **En otras cinco ligas también gana la evolución.** Con una ADF por serie, los programas al azar cuestan 26.5 % más que la PG (de 23.9 a 29.0), en el promedio de México, Venezuela, Japón, Corea y 10 equipos de MLB. Los movimientos sueltos vuelven a ganar: cuestan 40.6 % menos.
4. **En las recetas por turno gana el azar**, con una ADF, con una por turno o sin ella. Casi todas las recetas de una generación son distintas, pero dan el mismo resultado.
5. **Conviene heredar el calendario, no la receta.** Sin heredar el calendario, el costo de la PG sube 3.8 %.
6. **Dar más datos a la regla de temperatura no ayuda.**
7. **En el recocido con cinco nodos, evolucionar le gana al azar por 2.3 %** (de 0.7 a 3.9). Con 12 entrenamientos no alcanza para asegurar que pasa de 1 %. Con otros 24 entrenamientos sí alcanza: 2.3 % (de 1.5 a 3.2).
8. **Una fórmula escrita a mano, con sus números ajustados por un barrido, cuesta 1.1 % menos que esa PG.** En corridas de 10 millones de pasos, lo que aprendió la PG deja de servir y la fórmula sigue ganando.
9. **Ajustar los números de la PG no cambia quién gana.** Con los dos métodos ajustados por un barrido, las recetas al azar cuestan 2.3 % menos que la PG (de 1.8 a 2.8). Los números del repositorio le cuestan a la PG 1.4 % (de 0.8 a 1.9), sin conclusión.
10. **La ventaja de evolucionar se acumula solo si todas las generaciones parten del mismo calendario.** En la segunda mitad de esas corridas, un hijo le gana a un programa nuevo al azar en 95 a 98 de cada 100 comparaciones. En las recetas que parten del último calendario gana 55 de cada 100, al principio y al final.
11. **Con 10 veces más movimientos, la PG de recetas tampoco le gana al azar.** Si todas las generaciones parten del mismo calendario, las recetas al azar cuestan casi lo mismo que la PG (−0.7 %, de −2.1 a +0.6). Si cada generación parte del último, cuestan 3.5 % menos (de 2.2 a 4.9). Partir siempre del mismo calendario sí mejora a la PG frente al azar, en 2.9 % (de 1.2 a 4.6).
12. **Si todas las recetas hacen la misma cantidad de movimientos, la PG gana por poco.** Las recetas al azar cuestan 1.5 % más (de 0.6 a 2.3), sin conclusión. Si cada receta gasta lo que quiera, su costo depende casi solo de cuántos movimientos hace (correlación de rangos de −0.92), y la PG aprende sobre todo a hacer más.

### El patrón, a prueba (E16 y E17)

En los torneos, evolucionar le ganó al azar solo cuando se juntaban tres condiciones: ninguna generación parte de lo que dejó la anterior, se prueban unos 1,000 programas o más, y la ventaja no viene de hacer más movimientos. Las tablas están en [resultados/VIAJANTE.md](resultados/VIAJANTE.md). Las hipótesis H26 a H33 están en las secciones 13 a 15 del plan.

1. **Con las tres condiciones, evolucionar también gana en el problema del viajante.** Los programas al azar cuestan 27.0 % más (de 24.5 a 29.6), y pasa en las 23 instancias.
2. **No todas son necesarias.** Evolucionar también gana si cada generación parte de la última ruta, pero solo al principio: 18.6 % con 200 programas y 0.7 % con 2,000. Esa predicción falló. Una parte de esa ventaja viene de que la PG no cuenta los programas repetidos y termina antes sus generaciones. Si el azar las termina a la vez que la PG, son 10.4 % con 200 programas (de 8.7 a 12.0) y 0.1 % con 2,000. Esta comprobación no estaba en el plan.
3. **Esa ventaja del principio necesita muchos programas por generación.** Con 16 en lugar de 100 desaparece (−0.2 %, de −3.9 a 3.7). Si el azar termina sus generaciones a la vez que la PG, son −3.6 % (de −7.3 a 0.4).
4. **Un hijo le gana con claridad a un programa nuevo solo si todas las generaciones parten de la misma ruta:** 89 a 97 de cada 100 parejas, contra 55 a 58.
5. **Los movimientos sueltos no siempre ganan.** Si cada programa hace los movimientos que quiera, cuestan 4.6 % más que la PG. Esa predicción también falló. Los programas al azar también les ganan.

E17 repite la prueba con las recetas de los torneos. Todas hacen la misma cantidad de movimientos.

6. **En los torneos no vimos la ventaja del principio.** Si cada generación parte del último calendario, con 200 recetas las de al azar cuestan 1.2 % menos con 16 por generación (de −3.4 a 1.1) y 0.3 % más con 100 (de −1.9 a 2.5). Las hipótesis H30 a H32 quedaron sin conclusión, pero los dos intervalos descartan una ventaja como la del viajante.
7. **Con las tres condiciones, la ventaja es chica.** Desde el mismo calendario, con 1,000 recetas y 100 por generación, el azar cuesta 1.0 % más (de 0.2 a 1.8), sin conclusión (H33). Con 16 por generación, 1.2 % más (de 0.0 a 2.5). En el viajante, con 1,000 programas, cuesta 19.9 % más.

**Comprobación aparte.** La regla para decidir supone que los promedios siguen una distribución casi normal. Una prueba de cambio de signos, que no lo supone, da la misma conclusión en 36 de 37 comparaciones: [resultados/ROBUSTEZ.md](resultados/ROBUSTEZ.md). La otra es la H30: queda sin conclusión con la regla del plan, y con esta prueba evolucionar no ayuda.

### Soluciones

La mejor solución de cada torneo está en [mejores/](mejores/). En los cuatro torneos de Moody viajan entre 6 y 15 % menos que las publicadas y quedan entre 7 y 16 % arriba de la cota inferior.

## Qué necesitas

1. Python 3.10 o más nuevo, con los paquetes del repositorio y los de esta carpeta:

   ```
   pip install -r requirements.txt -r experimentos/requisitos.txt
   ```

2. Un compilador de C++ (`g++` o `clang++`) para E2 y para la regla de temperatura. En Windows, usa WSL.
3. Opcional: PyPy 3.11 para las recetas y los programas. Tarda entre 3 y 7 veces menos. Necesita `deap`, `numpy`, `haversine` y `networkx`.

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
| E8 | `python -m experimentos.e8_cambios` | 2 min |
| E7, programas | `pypy3 -m experimentos.e7_programas` | 40 min |
| E7, programas, con menos generaciones (también con 5 y 12) | `pypy3 -m experimentos.e7_programas --generaciones 2 --metodos pg programas_al_azar --salida experimentos/resultados/e7_programas_2.csv` | 8 min en total |
| E7, recetas | `pypy3 -m experimentos.e3_recetas --semillas 1001 1010 --salida experimentos/resultados/e7_recetas.csv --metodos pg_sin_adf recetas_al_azar_sin_adf pg_por_turno recetas_al_azar_por_turno pg_desde_el_inicio recetas_al_azar_desde_el_inicio` | 110 min |
| E9 | `pypy3 -m experimentos.e9_diversidad` | 15 min |
| E10, entrenar | `python -m experimentos.e10_terminales entrenar` | 110 min |
| E10, probar | `python -m experimentos.e10_terminales probar` | 15 min |
| E6, entrenar | `python -m experimentos.e6_nodos entrenar --entrenamientos 301 312` | 160 min |
| E6, probar | `python -m experimentos.e6_nodos probar` | 6 min |
| E6, probar con 10 millones de pasos | `python -m experimentos.e6_nodos probar --torneos DIV5 MLB2019 MLB2023 --inicios 5001 5002 --pasos 10000000` | 15 min |
| E6, el algoritmo de E2 con el mismo tiempo | `python -m experimentos.e6_nodos mismo_tiempo` | 30 s |
| E6, repetición de H8, entrenar | `python -m experimentos.e6_nodos entrenar --nombre e6_repeticion --metodos una_por_nodo azar --entrenamientos 313 336` | 120 min |
| E6, repetición de H8, probar | `python -m experimentos.e6_nodos probar --nombre e6_repeticion --inicios 5011 5020` | 5 min |
| E11, barrido | `pypy3 -m experimentos.e11_configuracion barrer` | 100 min |
| E11, probar | `pypy3 -m experimentos.e11_configuracion probar` | 71 min |
| E12 | `pypy3 -m experimentos.e12_herencia` | 70 min |
| E12, cuántas parejas empatan | `pypy3 -m experimentos.e12_herencia --empates` | 34 min |
| E13 | `pypy3 -m experimentos.e13_ligas` | 21 min |
| E14, desde el inicio | `pypy3 -m experimentos.e3_recetas --salida experimentos/resultados/e14_recetas_largas.csv --semillas 2001 2010 --torneos MODELO2023 DIV2 --metodos pg_desde_el_inicio recetas_al_azar_desde_el_inicio --movimientos 10000000` | 108 min |
| E14, desde el último calendario | `pypy3 -m experimentos.e3_recetas --salida experimentos/resultados/e14_recetas_largas.csv --semillas 2001 2010 --torneos DIV2 --metodos pg recetas_al_azar --movimientos 10000000` | 25 min |
| E15, con la misma cantidad de movimientos en cada receta | `pypy3 -m experimentos.e3_recetas --salida experimentos/resultados/e15_mismo_gasto.csv --semillas 2001 2010 --torneos MODELO2023 DIV2 --metodos pg_mismo_gasto recetas_al_azar_mismo_gasto recocido --movimientos 4000000` | 50 min (estimado) |
| E15, programas al azar | `pypy3 -m experimentos.e15_gasto` | 5 min |
| Tablas de E6 a E15 | `python -m experimentos.analisis_adf` | 2 s |
| E16 | `python -m experimentos.e16_viajante` | 28 min |
| E16, con la población de las recetas | `python -m experimentos.e16_viajante --poblacion 16 --semillas 1 10 --salida experimentos/resultados/e16_poblacion_16.csv` | 13 min |
| E16, con el azar que avanza a la vez que la PG | `python -m experimentos.e16_viajante --ritmo` | 10 min |
| E16, lo mismo con la población de las recetas | `python -m experimentos.e16_viajante --ritmo --poblacion 16 --semillas 1 10 --salida experimentos/resultados/e16_mismo_ritmo_16.csv` | 5 min |
| E16, programas al azar | `python -m experimentos.e16_viajante --gasto` | 5 s |
| E17 | `pypy3 -m experimentos.e17_recetas_seguidas` | 29 min |
| E17, con la población de E16 | `pypy3 -m experimentos.e17_recetas_seguidas --poblacion 100 --puntos ultimo fijo --hitos 200 500 1000 --salida experimentos/resultados/e17_poblacion_100.csv` | 26 min |
| Tablas de E16 y E17 | `python -m experimentos.analisis_viajante > experimentos/resultados/VIAJANTE.md` | 15 s |
| Qué hacen las reglas de temperatura | `python -m experimentos.reglas_aprendidas > experimentos/resultados/REGLAS.md` | 1 s |
| Las conclusiones sin suponer una distribución normal | `python -m experimentos.robustez > experimentos/resultados/ROBUSTEZ.md` | 15 s |
| Cota inferior del viaje | `python -m experimentos.cota` | 1 min |
| Tablas del análisis | `python -m experimentos.analisis` | 2 s |
| Figura principal | `python -m experimentos.figuras` | 3 s |
| Mejores soluciones, con el formato de RobinX | `python -m experimentos.soluciones robinx <carpeta>` | 1 s |

Si un paso se corta, repite el mismo comando: continúa donde se quedó. Cada corrida es un renglón de un CSV en `resultados/`.

Los tiempos de E2 y de la comprobación con el mismo tiempo son de la versión anterior de `recocido.cpp` (commit `8f43fe5`). La versión actual da los mismos resultados y es cerca de dos veces más rápida.

Un revisor que no usa los algoritmos mide cada solución antes de anotarla. Las soluciones de E2 y de la regla de temperatura quedan en una carpeta con el nombre del CSV.

**Semillas.** Cada corrida depende solo de sus semillas. PyPy y CPython dan números distintos con la misma semilla en las recetas, porque ordenan los conjuntos de otra forma. Usa siempre el mismo.

## Datos

- **`datos/moody/`**: torneos de 6, 10, 20 y 30 equipos con sus soluciones, publicados por Moody (2010).
- **`datos/mlb/`**: series entre equipos y distancias de las temporadas 2016, 2019 y 2023, calculadas con datos de Retrosheet. Copia siempre el aviso de `AVISO.txt` junto a los datos.

`torneos.py` lee los datos. Su función `revisar` comprueba cualquier solución sin usar los algoritmos.

Las instancias de TSPLIB para E16 no están en el repositorio. `viajante.py` las descarga de su página oficial y comprueba con SHA-256 que sean las mismas.

## Cómo está organizado

- `rapido.py` compila y ejecuta `cpp/recocido.cpp`: el mismo recocido de `motor_turnos.py`, para torneos donde cada serie ocupa un turno.
- `analisis.py` lee los CSV y escribe las tablas. `figuras.py` dibuja los mismos números.
- `cota.py` calcula lo mínimo que viajaría cada equipo si estuviera solo. Ningún calendario puede bajar de esa suma.
- `analisis_adf.py` escribe las tablas de E6 a E15.
- `analisis_viajante.py` escribe las tablas de E16 y E17.
- `viajante.py` tiene las instancias y las piezas de los programas de E16. `cpp/viajante.cpp` es su versión rápida.
- `figuras_articulo.py` dibuja las demás figuras del artículo.
- `robustez.py` repite las decisiones con una prueba que no supone una distribución normal.
- `reglas_aprendidas.py` describe las reglas de temperatura que ganaron su entrenamiento: [resultados/REGLAS.md](resultados/REGLAS.md).
- La receta de ejemplo del artículo es con la que termina la corrida `DIV2,pg,1004` de E3 (`mejor_individuo` de `evolucionar`).
- `extras.py` tiene tres comprobaciones agregadas después de los resultados de E2 (sección 11 del plan).
- `soluciones.py` mide otra vez las mejores soluciones, guardadas en `mejores/`. También las escribe, con sus cotas inferiores, en el formato del repositorio [RobinX](https://robinxval.ugent.be/RobinX/).
- `tests.py` compara el programa rápido con el revisor, las fórmulas de E1 con el cruce real de la tesis y el análisis con datos inventados.
