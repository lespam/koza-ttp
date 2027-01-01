# Hipótesis y plan de análisis

**Versión 1, 29 de diciembre de 2026.** Este plan se escribió antes de los resultados finales. Si algo cambia después, el cambio se anota al final con su fecha y su razón.

## 1. Pregunta

**¿Qué piezas reducen el viaje en torneos como el de MLB, y evolucionar programas es una de ellas?**

Una pieza es algo que se puede quitar del algoritmo: un movimiento, la regla que acepta cambios o la evolución misma.

## 2. Regla para decidir

Es la misma para todas las piezas.

1. Se corre el algoritmo con la pieza y sin la pieza, desde los mismos calendarios.
2. Se mide cuánto empeora el resultado al quitarla, en porcentaje.
3. Se calcula un intervalo de confianza de ese porcentaje y se compara con 1 %.

| Intervalo | Conclusión |
| --- | --- |
| Todo arriba de 1 % | La pieza ayuda |
| Todo debajo de 1 % | La pieza no ayuda |
| Contiene 1 % | No hay conclusión |

**Por qué 1 %.** En la temporada 2023 de MLB, 1 % son 10,800 millas en total, o 360 por equipo. Es cerca de un viaje corto por equipo en toda la temporada. También es el tamaño de la diferencia entre dos temperaturas bien elegidas.

## 3. Hipótesis

| | Hipótesis | Predicción | Experimento |
| --- | --- | --- | --- |
| H1 | Si el árbol es el calendario, evolucionar no ayuda más que elegir el mejor de muchos calendarios al azar | Con 10 equipos o más, el mejor calendario sale de la generación 0 en al menos 90 % de las corridas | E1 |
| H2 | Las cadenas de Kempe y el intercambio de equipos se sustituyen | Quitar solo uno empeora entre 0 y 4 %. Quitar los dos empeora entre 10 y 30 % | E2 |
| H3 | Aceptar cambios que empeoran ayuda | Sin eso, el resultado empeora entre 10 y 30 % | E2 |
| H4 | Intercambiar turnos completos no ayuda | Quitarlo cambia el resultado menos de 1 % | E2 |
| H5 | Los torneos públicos y los de MLB ordenan las piezas de forma parecida | Las dos variantes que más empeoran son las mismas en los dos grupos | E2 |
| H6 | Evolucionar recetas de movimientos no ayuda más que probar recetas al azar | Diferencia menor que 1 % | E3 |
| H7 | Evolucionar la regla de temperatura no ayuda más que elegir la mejor de muchas reglas al azar | Diferencia menor que 1 % | E3 |

Si los datos contradicen una hipótesis, el artículo lo dirá.

## 4. Experimentos

### E1. El árbol como calendario

- **Algoritmo:** el de la tesis (`ProgramaGenetico`), sin cambios.
- **Control:** el mejor de una cantidad igual de calendarios al azar, cerca de 1,700.
- **Medida:** la distancia que usa la tesis, que suma las distancias entre rivales.
- **Tamaños:** 4 × 6, 6 × 10, 10 × 20, 20 × 20, 30 × 30 y 30 × 163 (equipos × días).
- **Repeticiones:** 30 por tamaño, semillas 1001 a 1030.
- **También se mide:** cada cruce y cada mutación. ¿El hijo es un calendario válido? ¿Mejora a sus padres?

**Una cuenta exacta.** Con *m* juegos y dos padres iguales, la proporción de hijos válidos es (4*m* − 3) / (2*m* − 1)², casi 1/*m*. Con padres independientes es menor. Una temporada de 30 equipos y 163 días tiene 2,445 juegos: menos de 1 hijo de cada 2,000 es válido. E1 compara estas fórmulas con dos cosas:

1. Las corridas. Con padres iguales esperamos la primera proporción. Con padres distintos esperamos un valor entre las dos, porque comparten ancestros.
2. Un conteo directo de todos los cortes posibles en 2,000 pares de calendarios independientes por tamaño.

### E2. Piezas del recocido

- **Algoritmo completo:** recocido con cuatro movimientos (cadenas de Kempe, intercambio de turnos, cambio de sede e intercambio parcial de equipos) y temperatura ajustada.
- **Torneos:** los 4 públicos de Moody (6, 10, 20 y 30 equipos) y 3 temporadas de MLB (2016, 2019 y 2023).
- **Repeticiones:** 30 calendarios iniciales por torneo, números 1001 a 1030, los mismos para todas las variantes.
- **Duración:** 20 millones de pasos. Se repite con 1 millón como análisis secundario.
- **Costo:** millas, más 5,000 por cada regla rota.

| Variante | Qué cambia |
| --- | --- |
| `sin_kempe` | Quita las cadenas de Kempe |
| `sin_equipos` | Quita el intercambio de equipos. Quedan los movimientos del algoritmo publicado en el sitio |
| `sin_kempe_ni_equipos` | Quita los dos |
| `sin_turnos` | Quita el intercambio de turnos completos |
| `sin_sede` | Quita el cambio de sede |
| `solo_si_no_empeora` | Nunca acepta un cambio que empeora |
| `temperatura_fija` | La temperatura no baja |
| `enfriamiento_original` | Usa las temperaturas del repositorio |
| `regla_pg_del_repositorio` | Usa la regla que la PG aprendió en noviembre |

**Ajuste justo.** Las siete variantes con temperatura propia prueban 30 opciones cada una, en DIV2 y DIV4, con 4 calendarios que no se usan después (101 a 104).

### E3. Valor de la evolución

**Recetas de movimientos** (`motor_turnos_pg.py`). Es la versión con un programa por turno: `ADF_turno` se aplica en cada turno y `AJUSTE` al final.

- **Métodos:** PG, recetas al azar, movimientos al azar y recocido. Cada uno gasta 1 millón de movimientos.
- **Control principal:** recetas al azar. Es el mismo ciclo, pero cada generación usa recetas nuevas, sin selección ni cruce ni mutación.
- **Calendarios:** el modelo de MLB 2023 del sitio (series de 2, 3 y 4 juegos), DIV2, DIV4, DIV5 y MLB 2023.
- **Repeticiones:** 30 semillas por calendario, 1001 a 1030.
- **Más presupuesto:** 10 semillas (2001 a 2010) con 10 millones de movimientos en el modelo de MLB 2023, solo PG contra recetas al azar. Con 1 millón, la PG completó entre 9 y 30 generaciones en ese calendario. Esta parte dice si necesitaba más. Es un análisis secundario.

**Regla de temperatura** (`motor_turnos_temperatura.py`).

- **Métodos:** PG, árboles al azar y ajuste de dos números. Los tres evalúan el mismo número de reglas, cerca de 230.
- **Control principal:** árboles al azar.
- **Entrenamiento:** 40 por método, en DIV2 y DIV4, con 1 millón de pasos por corrida.
- **Prueba:** cada regla se prueba en los 7 torneos con 10 calendarios nuevos (4001 a 4010) y la misma duración.
- **Qué decide:** los 4 torneos grandes que la regla no vio al entrenar (DIV5 y las 3 temporadas de MLB).
- **Más presupuesto:** 15 entrenamientos con 10 veces más evaluaciones (100 árboles, 24 generaciones) y corridas 10 veces más cortas. Sirve para saber si la PG solo necesitaba más generaciones. Es un análisis secundario.

## 5. Análisis

El programa `analisis.py` ya está escrito y hace estos cálculos:

1. Para cada torneo y cada calendario inicial, calcula el logaritmo del cociente entre el costo sin la pieza y el costo con la pieza.
2. Cada repetición aporta un solo número: el promedio de sus torneos. En la regla de temperatura, la repetición es el entrenamiento.
3. El promedio usa los torneos de 10 equipos o más. En la regla de temperatura usa solo los 4 que no sirvieron para entrenar. El torneo de 6 equipos se reporta aparte en todos los experimentos, porque es mucho más chico que MLB y se comporta distinto (sección 7).
4. El intervalo usa la t de Student. La confianza es de 95 % para todas las comparaciones de un grupo a la vez (corrección de Bonferroni): 9 en E2, y 3 para el valor de la PG (H1, H6 y H7).
5. H2 se decide con una resta: lo que empeora al quitar los dos movimientos, menos la suma de quitar cada uno. Si todo su intervalo está arriba de 1 %, los dos movimientos se sustituyen.

**Análisis secundarios,** sin conclusión formal: el efecto en cada torneo, la duración de 1 millón de pasos, el tiempo por paso, las corridas con reglas rotas, el orden de las piezas (tau de Kendall) y los controles que no son el principal.

## 6. Reglas del estudio

1. El número de corridas ya está fijo. No se agregan ni se quitan después de ver los resultados.
2. Las semillas finales no se usaron en ninguna prueba anterior.
3. Se publican todos los resultados, también los que contradigan las hipótesis.
4. Si una corrida se corta por una falla técnica, se repite con la misma semilla.

## 7. Lo que ya sabemos

Las predicciones no son a ciegas. Salen de una prueba corta con otros calendarios iniciales:

| Variante | 1 millón de pasos, 8 inicios | 20 millones de pasos, 2 inicios |
| --- | --- | --- |
| Sin Kempe | +2.7 % | +1.4 % |
| Sin intercambio de equipos | +1.7 % | +2.0 % |
| Sin los dos | +17.6 % | +22.6 % |
| Sin intercambio de turnos | −0.5 % | −0.2 % |
| Sin cambio de sede | +1.4 % | +0.5 % |
| Solo si no empeora | +12.7 % | +22.2 % |
| Temperatura fija | +0.8 % | +1.5 % |
| Enfriamiento del repositorio | +3.1 % | +2.5 % |
| Regla de la PG del repositorio | +3.1 % | +2.1 % |

Son promedios de los 6 torneos con 10 equipos o más. Los torneos públicos y los de MLB ordenaron las variantes de forma parecida: tau de Kendall de 0.83 y 0.72.

**Sobre el valor de la PG** hay tres antecedentes:

1. **Calendarios.** En la evaluación, el mejor salió de la generación 0 en 77 de 80 corridas con 10 equipos o más.
2. **Recetas.** Con 5 semillas, las recetas al azar cuestan 1.0 % menos que la PG (intervalo de 95 %: de −2.2 a +0.2 %).
3. **Regla de temperatura.** Con 5 entrenamientos, los árboles al azar cuestan 1.0 % menos que la PG en los 4 torneos que deciden (de −3.0 a +1.1 %).

**Hay un caso a favor de la PG.** En el torneo de 6 equipos, su regla de temperatura ganó por 4 a 5 % en los 5 entrenamientos. Ese torneo no entra en el promedio, pero el artículo lo reportará.

**Para qué sirvió esta prueba:** para elegir las repeticiones. Si la PG y el azar dan lo mismo, la probabilidad de concluirlo es cercana a 90 % con 40 entrenamientos, y mayor con 30 semillas de recetas. La decisión usa solo las corridas finales.

## 8. Cambios contra la evaluación aprobada

1. **La hipótesis sobre Kempe.** La evaluación decía que quitar Kempe empeora al menos 5 %. Con el movimiento nuevo, el intercambio de equipos puede hacer el mismo trabajo. Por eso ahora se quitan por separado y juntos.
2. **Los otros dos movimientos.** La evaluación decía que quitar los turnos o la sede cambia menos de 2 %. Ahora el margen es 1 % en todo el estudio. Para la sede no hay predicción, porque la prueba corta no fue clara. Su resultado se reporta igual.
3. **Las unidades de la prueba piloto.** Las temperaturas del repositorio están en kilómetros y los torneos en millas. La prueba piloto no las convirtió, así que usó temperaturas 1.6 veces más altas. Ahora se convierten.
4. **Una sola regla estadística.** Reemplaza a las pruebas de Wilcoxon, Mann-Whitney y el modelo mixto. Responde la misma pregunta en todos los experimentos y aprovecha que las corridas empiezan igual.
5. **Más repeticiones en E3.** Son 40 entrenamientos y 30 semillas, en lugar de 20.
6. **Un conteo directo en E1.** Reemplaza a la variante sin copias entre los padres. Mide lo mismo con menos error.
7. **Más presupuesto en E3.** Es un análisis nuevo, para saber si la PG solo necesitaba más generaciones.

## 9. Límites

- Las conclusiones valen para estos 7 torneos. Las tres temporadas de MLB tienen los mismos 30 equipos.
- Las variantes reciben los mismos pasos, no el mismo tiempo. El tiempo se reporta aparte.
- Solo la temperatura se ajusta en cada variante. La proporción entre los demás movimientos no cambia.
- La PG usa la configuración del repositorio. Otra configuración podría dar otro resultado.
- En E2, dos torneos del promedio (DIV2 y DIV4) también sirvieron para ajustar la temperatura, con otros calendarios iniciales. La tabla muestra cada torneo por separado.
- La comparación con otros métodos publicados (E4) y con más temporadas (E5) queda para el artículo largo.

## 10. Cambios después de la aprobación

Les aprobó el plan el 30 de diciembre de 2026 a la 01:48 UTC. Estos dos cambios son de ese día, antes de correr los experimentos finales. No cambian las hipótesis, las repeticiones ni el análisis.

1. **Un revisor aparte mide cada solución.** Ya era una regla de la evaluación aprobada, pero solo se aplicaba en las pruebas. Si la medida no coincide con la del algoritmo, la corrida se detiene.
2. **Un error en las recetas.** Los torneos fijan cuántas series juega cada pareja en cada sede. El revisor mostró que el recocido de `motor_turnos.py` no respetaba ese número: falló en 6 de 6 soluciones de prueba. También fallaron 2 de 6 de los movimientos al azar, y ninguna de las 12 de la PG y de las recetas al azar. Ahora los cuatro métodos lo respetan en DIV2, DIV4, DIV5 y MLB 2023. El modelo de MLB 2023 del sitio no tiene esa regla y sigue igual.

## 11. Comprobaciones agregadas después de ver resultados

A y B se agregaron el 30 de diciembre de 2026, con E1 y E2 terminados y antes de correrlas. C se agregó el mismo día, con todos los resultados a la vista. No cambian las hipótesis ni la regla del plan. Se reportan aparte, en `resultados/EXTRA.md`. El código está en `extras.py`.

**A. El mismo tiempo en lugar de los mismos pasos.**

- **Razón:** en E2, un paso sin cadenas de Kempe tardó 26 % menos que uno del algoritmo completo. Con los mismos pasos, esa variante usa menos tiempo.
- **Qué se hace:** cada una de las cuatro variantes sin un movimiento recibe los pasos que caben en el tiempo del algoritmo completo, según las 30 corridas de E2. Usa los mismos 30 calendarios iniciales y el mismo tipo de intervalo que E2. El algoritmo completo se corre otra vez con ellas, para comparar los tiempos reales.
- **Qué esperamos:** una cuenta con los datos de 1 y 20 millones de pasos indica que el efecto de Kempe bajaría de 1.6 % a cerca de 0.5 %. Los otros tres cambiarían menos de 0.4 puntos.
- **Se repitió una vez.** La primera medición de velocidad usó 8 corridas cortas por torneo y fue imprecisa. A la variante sin Kempe le dio 9 % más pasos de los debidos, y 33 % más en MLB2023. Con esos pasos, su efecto fue 0.69 % (0.42 a 0.96). El error se notó al comparar los tiempos reales. Por eso los pasos salen ahora de las 30 corridas de E2.

**B. Diez veces más pasos.**

- **Razón:** se calculó una cota inferior del viaje (`cota.py`). Con 20 millones de pasos, el promedio del algoritmo completo queda entre 11 y 28 % arriba de ella. Una corrida de prueba en cinco torneos, con 200 millones de pasos y el calendario inicial 9001, quedó entre 1 y 5 % abajo de ese promedio. Los torneos de 30 equipos todavía mejoran con más pasos.
- **Qué se hace:** las 10 variantes de E2 con 200 millones de pasos, en los 7 torneos y con 5 calendarios iniciales (1001 a 1005).
- **Qué esperamos:** las dos piezas más importantes siguen siendo las mismas. Con 5 repeticiones, los intervalos no alcanzan para decidir sobre las piezas de menos de 2 %.

**C. Sin los torneos de ajuste.**

- **Razón:** dos de los seis torneos que deciden (DIV2 y DIV4) también sirvieron para elegir la temperatura de cada variante.
- **Qué se hace:** la misma cuenta de E2, solo con DIV5 y las tres temporadas de MLB. No necesita corridas nuevas.

## 12. Ampliación: variantes de ADF, herencia y cambios de turnos

Les pidió esta ampliación el 30 de diciembre de 2026, con E1, E2 y E3 terminados. Esta sección se escribió ese día, antes de correr las versiones finales de E6, E7 y E8. No cambia las hipótesis ni los resultados anteriores. Va al artículo largo.

La regla es la misma de la sección 2: se quita una pieza, se mide cuánto más cuesta y el intervalo se compara con 1 %. Cada tabla tiene 95 % de confianza para todas sus comparaciones a la vez (Bonferroni, 6 por tabla). El programa `analisis_adf.py` ya está escrito.

### Hipótesis

| | Hipótesis | Predicción | Experimento |
| --- | --- | --- | --- |
| H8 | Con una estructura fija, evolucionar ayuda más que probar programas al azar | El azar cuesta más de 1 % más | E6 |
| H9 | Dar a cada nodo su propia población no ayuda más que evolucionar las cinco ADF juntas | Diferencia menor que 1 % | E6 |
| H10 | La PG no le gana a una fórmula sencilla que ve lo mismo | Diferencia menor que 1 % | E6 |
| H11 | Evolucionar programas que siempre empiezan del mismo calendario ayuda más que probarlos al azar | El azar cuesta más de 1 % más en las tres variantes | E7 |
| H12 | Esa PG no le gana a sus propios movimientos sueltos | Los movimientos sueltos cuestan menos | E7 |
| H13 | Heredar el calendario ayuda | Sin heredarlo, la PG cuesta más de 1 % más | E7 |
| H14 | La ADF de los turnos ayuda | Sin ella, la PG cuesta más de 1 % más | E7 |
| H15 | Con más datos, la PG de temperatura tampoco le gana al azar | El azar cuesta menos de 1 % más | E10 |
| H16 | Ver más datos no ayuda a la PG de temperatura | Sin ellos, cuesta menos de 1 % más | E10 |
| H17 | Con sus números ajustados, la PG de recetas tampoco le gana al azar | El azar ajustado cuesta menos de 1 % más | E11 |
| H18 | Ajustar los números de la PG de recetas ayuda | Con los del repositorio, cuesta más de 1 % más | E11 |
| H19 | Si todas las generaciones parten del mismo calendario, lo bueno se acumula de padres a hijos | Un hijo le gana a un programa nuevo en más de 75 de cada 100 parejas, en los cuatro grupos | E12 |
| H20 | Si cada generación parte del calendario que dejó la anterior, lo bueno no se acumula | Una hija le gana a una receta nueva en menos de 60 de cada 100 parejas | E12 |
| H21 | En otras ligas, con una ADF por serie, evolucionar también le gana al azar | El azar cuesta más de 1 % más | E13 |
| H22 | Ahí la PG tampoco le gana a sus propios movimientos sueltos | Los movimientos sueltos cuestan menos | E13 |
| H23 | Si todas las generaciones parten del mismo calendario y se prueban más de 1,000 recetas, la PG de recetas le gana al azar | Con 10 millones de movimientos, el azar cuesta más de 1 % más | E14 |
| H24 | Si cada generación parte del último calendario, probar más recetas no basta | Con 10 millones de movimientos, el azar cuesta menos de 1 % más | E14 |
| H25 | Si todas las generaciones parten del mismo calendario y todas las recetas hacen los mismos movimientos, la PG de recetas le gana al azar | Con 4 millones de movimientos, el azar cuesta más de 1 % más | E15 |

Las demás comparaciones no tienen predicción. Se reportan igual. H15 y H16 se agregaron el mismo día, cuando E7 ya corría y antes de correr E10. H17 y H18 se agregaron cuando E10 ya corría, con los resultados de E7 y E9 a la vista y antes de correr E11. H19 y H20 se agregaron el 31 de diciembre, durante el barrido de E11, con los resultados de E3, E6, E7 y E9 a la vista y antes de correr E12. H21 y H22 se agregaron el mismo día, con los de E7 y una parte de los de E11 y E12 a la vista, y antes de correr E13. H23 y H24 se agregaron después, con los de E13 y casi todos los de E12 a la vista, y antes de correr E14. H25 se agregó con los de E12 y las primeras corridas de E14 a la vista, y antes de correr E15.

### E6. Cada nodo del recocido es su propia ADF

**La estructura fija** es el algoritmo completo de E2. Tiene cinco nodos: la temperatura y la calificación de cada movimiento. En cada paso se sortea un cambio de cada tipo, cada nodo califica el suyo y una ruleta elige uno según las calificaciones. La PG escribe los programas de los nodos.

**Lo que ve el nodo de un movimiento:** el avance de la corrida, la fracción reciente de aceptados, la separación entre los turnos, la distancia entre los lugares que se intercambian y cuántas series cambian.

| Método | Qué hace |
| --- | --- |
| `una_por_nodo` | Cada nodo es su propia PG, con su propia población |
| `juntas` | Un individuo lleva las cinco ADF |
| `compartida` | Los cuatro movimientos usan la misma ADF |
| `sin_informacion` | Una PG por nodo, pero los nodos no ven el cambio que califican |
| `azar` | Programas al azar, sin evolucionar |
| `ajuste` | Barrido de seis números: un peso por movimiento y dos temperaturas |
| `ajuste_con_informacion` | Barrido de los números de una fórmula escrita a mano: peso · e^(−a · series − b · lejos) |

- **Esfuerzo:** 1,000 evaluaciones por método. Cada una son dos corridas de 300,000 pasos, en DIV4 y MLB2016.
- **Repeticiones:** 12 entrenamientos (301 a 312), con calendarios distintos.
- **Prueba:** los 7 torneos con 10 calendarios nuevos (5001 a 5010) y 300,000 pasos. Deciden DIV5, MLB2019 y MLB2023, porque nadie practicó en ellos.
- **Secundario:** 10 millones de pasos en esos tres torneos, con los calendarios 5001 y 5002, y el tiempo de cada método.

**Agregado el 31 de diciembre, después de ver los resultados de E6.** No cambia las conclusiones de H8, H9 y H10. Las tablas lo dicen.

- **Repetición de H8.** Con 12 entrenamientos, los programas al azar costaron 2.3 % más que la PG (de 0.7 a 3.9). El intervalo contiene 1 %, así que H8 quedó sin conclusión. La repetición usa 24 entrenamientos nuevos (313 a 336) y 10 calendarios de prueba nuevos (5011 a 5020). Solo compara `azar` con `una_por_nodo`, con el mismo esfuerzo, los mismos torneos que deciden y el mismo margen. La predicción es la de H8. Es una sola comparación, con 95 % de confianza. Con la variación de E6, el intervalo sería de ±0.7 puntos. Se analiza una vez, al terminar los 24, y se reporta aparte de los 12 primeros.
- **El mismo tiempo.** Un paso con programas tarda de 1.4 a 2 veces lo que un paso del algoritmo de E2. Aquí ese algoritmo corre todos los pasos que caben en el tiempo de `una_por_nodo` y en el de `ajuste_con_informacion`, desde los mismos calendarios. Pregunta si lo que se gana por paso también se gana por minuto. No tiene predicción.

### E7. Qué ADF y qué se hereda

**Programas** (`e7_programas.py`). Son las variantes de ADF que ya tenía el repositorio: una ADF por serie, dos ADF, y una ADF por nivel de la liga (`motor_bloques.py`). Cada programa empieza de nuevo desde el mismo calendario.

- **Métodos:** la PG, programas al azar y movimientos sueltos. Los tres hacen el mismo número de movimientos, cerca de 1.5 millones. Con dos ADF, los movimientos sueltos serían los mismos que con una, así que no se repiten.
- **Repeticiones:** 10 semillas (1001 a 1010).
- **Costo:** km, más 8,047 km (5,000 millas) por cada juego que rompe una regla.

**Una PG por ADF** (`una_por_nodo` y `juntas`). Se agregó el 30 de diciembre, cuando E7 ya corría. La estructura fija es la de `motor_bloques.py`: liga, división, interliga, serie y ajuste. En `una_por_nodo`, cada ADF es su propia PG, con su propia población. En `juntas`, un individuo lleva las cinco. Las dos usan los mismos operadores y los mismos movimientos que `pg`. Es una comparación secundaria, sin hipótesis.

**Recetas** (`e3_recetas.py`). Es la PG de recetas de E3 con otra ADF o con otra herencia. Usa los mismos calendarios y el mismo millón de movimientos.

| Variante | Qué cambia contra E3 |
| --- | --- |
| `_sin_adf` | La receta es solo `AJUSTE` |
| `_por_turno` | Cada turno tiene su propia ADF |
| `_desde_el_inicio` | Cada generación empieza otra vez del calendario de inicio: se hereda la receta, pero no el calendario |

- **Cada variante** se corre con evolución (`pg`) y con recetas al azar (`recetas_al_azar`).
- **Repeticiones:** 10 semillas (1001 a 1010) en los 5 calendarios. Se comparan con las mismas semillas de E3.

**Agregado después de ver los resultados de E7.** No es parte de las hipótesis, y las tablas lo dicen.

- **Con menos programas.** Las tres variantes de programas se repitieron con 2, 5 y 12 generaciones en lugar de 50, y con las mismas semillas. Pregunta cuántos programas necesita probar la PG para ganarle al azar.
- **Heredar las dos cosas contra no heredar nada:** la PG de E3 contra las recetas al azar que siempre empiezan del calendario de inicio.

### E8. Qué tienen los cambios que sí mejoran

Es una medición, sin hipótesis. El algoritmo completo de E2 corre en los 7 torneos con 10 calendarios nuevos (6001 a 6010) y 5 millones de pasos. Se anota uno de cada 250 cambios: cuántas series cambia, qué tan separados están los turnos, qué tan lejos están los lugares y si mejoró.

Después se pregunta si esos tres datos distinguen los cambios que mejoran. El modelo se ajusta con la mitad de las corridas y se prueba con la otra mitad.

### E9. Cuánta diversidad conserva la PG de recetas

Es una medición, sin hipótesis. Se agregó el 30 de diciembre, cuando E7 ya corría. Repite corridas de E3 (semillas 1001 a 1005 en los 5 calendarios) y anota en cada generación cuántas recetas son distintas entre sí (genotipo), cuántos costos distintos dan (fenotipo), cuántas mejoran el calendario y cuántos movimientos gasta cada una. Sirve para explicar por qué las recetas al azar ganaron en E3.

### E10. Terminales nuevos para la regla de temperatura

Les pidió explorar la configuración de la PG. Esta es la primera prueba. En E3, la regla de temperatura solo ve dos datos: `avance` y `aceptados`. ¿Empata con el azar porque ve muy poco?

| Terminal nueva | Qué dice |
| --- | --- |
| `sin_mejorar` | Qué parte de la corrida ha pasado desde el último mejor calendario |
| `lejos_del_mejor` | Cuántas millas cuesta de más el calendario actual que el mejor |
| `exito_kempe`, `exito_turnos`, `exito_sede`, `exito_equipos` | Qué fracción reciente de cada movimiento se aceptó |

| Método | Qué hace |
| --- | --- |
| `pg_mas_datos` | La evolución de E3, con los ocho datos |
| `arboles_al_azar_mas_datos` | El mejor de N árboles al azar, con los ocho datos |
| `ajuste_mas_datos` | El mejor de N juegos de cuatro números en una fórmula escrita a mano: T = T0 · (T1 / T0)^avance · e^(sube · sin_mejorar − baja · lejos_del_mejor) |

- **Esfuerzo:** el de E3. El entrenamiento 101 mide tantas reglas como el 101 de E3, con los mismos calendarios de práctica y un millón de pasos. Lo mismo con los demás (de 205 a 242 reglas).
- **Repeticiones:** 40 entrenamientos (101 a 140).
- **Prueba:** la de E3. Son los 7 torneos con los calendarios 4001 a 4010. Deciden DIV5, MLB2016, MLB2019 y MLB2023, porque nadie practicó en ellos.
- **La fórmula** la propuso Claude. Los rangos de `sube` (0.1 a 1,000) y `baja` (0.000001 a 0.003) van de un efecto casi nulo a uno muy fuerte, con los valores medidos en el calendario 8001.

### E11. ¿La PG de recetas pierde porque sus números no son los mejores?

Les pidió incluir el barrido de parámetros. En E3 y E7, la PG de recetas usa los números del repositorio. Aquí un barrido los elige, y las recetas al azar reciben el mismo trato.

| Número | Valor del repositorio | Lo que prueba el barrido | Lo usan las recetas al azar |
| --- | --- | --- | --- |
| Recetas por generación | 16 | De 4 a 128 | Sí |
| Veces que se repite la mejor receta | 16 | De 1 a 64 | Sí |
| Probabilidad de cruce | 0.8 | De 0 a 1 | No |
| Probabilidad de mutación | 0.3 | De 0 a 1 | No |
| Recetas por torneo de selección | 3 | De 1 a 8 | No |
| Recetas que pasan sin cambios | 2 | De 0 a 3 | No |
| Altura máxima | 6 | De 3 a 8 | No |

- **El barrido:** 36 configuraciones por método, la del repositorio y 35 al azar. Todas se prueban en un calendario de DIV4 y uno de MLB2016. Las 9 mejores siguen con tres calendarios más de cada torneo, y las 3 mejores con otros seis. Son 162 corridas por método, con los calendarios 9101 a 9110.
- **La prueba:** la mejor configuración de cada método, con los 30 calendarios de E3 (1001 a 1030) en MODELO2023, DIV5 y MLB2023. El barrido no los usa.
- **Esfuerzo:** un millón de movimientos por corrida, como en E3.
- **Secundario:** cada método ajustado contra el mismo método con los números del repositorio, que ya se corrió en E3.

### E12. ¿Lo bueno de un programa pasa a sus hijos?

Evolucionar solo ayuda si los hijos salen mejores que un programa nuevo al azar. E12 lo mide para explicar por qué la PG le gana al azar con los programas de E7 y pierde con las recetas.

| Grupo | De qué calendario parte cada generación |
| --- | --- |
| `series`, `series_dos_adf` y `bloques` (E7) | Siempre del mismo |
| `recetas_desde_el_inicio` (E7) | Siempre del mismo |
| `recetas` (E3) | Del que dejó la mejor receta de la generación anterior |

- **Corridas:** las de la PG de E3 y E7, con las mismas 10 semillas (1001 a 1010). Los programas corren 12 generaciones, como en `e7_programas_12.csv`. Medir no cambia las corridas: el programa falla si alguna no termina en el mismo costo.
- **Medida:** en cada generación, los programas que cambiaron por cruce o mutación se comparan con programas nuevos, hechos como los del método al azar de ese experimento. Se cuenta en qué parte de las parejas (un hijo y un nuevo) cuesta menos el hijo. Un empate cuenta la mitad.
- **Los límites:** sin herencia, el hijo gana 50 de cada 100. El que gana un torneo de tres le gana a 75 de cada 100 programas de su generación. Por eso H19 pide más de 75: más de lo que da una sola selección. H20 deja un margen de 10 sobre 50.
- **Decide** el promedio de la segunda mitad de cada corrida. En las recetas se promedian los cinco calendarios. Son cinco intervalos, con 95 % de confianza para todos a la vez.
- **Secundario:** las hijas de `recetas` en el calendario donde se eligió a sus padres, y si el mejor hijo le gana al mejor de los nuevos cuando entre todos hacen los mismos movimientos.
- **¿Se gasta o no se hereda?** Las hijas de los dos grupos de recetas se miden también en otro calendario de inicio (11001 a 11010) que la corrida nunca usa. Si ahí ganan y en el siguiente no, la receta sí mejoró, pero su ventaja se gasta al usarla. Es una comparación secundaria. Se agregó con los resultados de los programas a la vista y antes de analizar los de las recetas.
- **Cuántas parejas empatan.** Se agregó el 31 de diciembre, después de ver los resultados de E12. Un empate cuenta la mitad, así que las 55 de cada 100 que gana la hija de `recetas` pueden venir de muchos empates. Repite esas mismas corridas y guarda los empates aparte, en `e12_empates.csv`. También cuenta en cuántas parejas ninguna de las dos cambia el calendario del que parte. No tiene predicción: antes vimos los empates de una corrida y los motivos en tres.

### E13. ¿Evolucionar gana también en otras ligas?

La PG solo le ganó al azar con claridad en los programas de E7, y esa prueba usa una sola liga: los 30 equipos de MLB. E13 repite la variante de una ADF por serie en otras cinco.

| Liga | Equipos | Máximo de series por pareja | Costo de cada juego que rompe una regla |
| --- | --- | --- | --- |
| `MLB_10`, de costa a costa | 10 | 8 | 10,352 km |
| `LMP`, México | 10 | 8 | 2,825 km |
| `KBO`, Corea | 10 | 8 | 741 km |
| `LVBP`, Venezuela | 8 | 10 | 1,403 km |
| `NPB_PACIFICO`, Japón | 6 | 13 | 2,914 km |

- **Ligas:** las de `tesis/torneos.py`. LMP, LVBP y NPB son ligas que analiza la tesis. LMB sur no entra porque tiene 9 equipos y el algoritmo pide un número par.
- **Lo que no cambia:** la temporada de E7 (54 series de 3 juegos, la mitad en casa), los tres métodos, las 50 generaciones de 100 programas y las 10 semillas (1001 a 1010). Los tres métodos hacen los mismos movimientos.
- **Lo que cambia:** con menos rivales, cada pareja juega más series. El máximo son las que tocan si todas las parejas juegan lo mismo, y dos más. Con 30 equipos son 4, como en E7.
- **Costo:** km, más una cantidad por cada juego que rompe una regla. Es la de E7 en proporción a la distancia media entre los equipos.
- **Decide** el promedio de las cinco ligas. Son dos intervalos, con 95 % de confianza para los dos a la vez.
- **Las otras dos variantes no se repiten.** La segunda ADF no mostró ventaja, y la ADF por nivel necesita divisiones.

### E14. ¿Las recetas ganan si parten del inicio y se prueban más?

E7 y E12 sugieren que evolucionar ayuda cuando se cumplen dos condiciones: todas las generaciones parten del mismo calendario y se prueban 1,000 programas o más. Las recetas de E7 que siempre parten del inicio solo cumplen la primera. En esas corridas la PG probó entre 110 y 350 recetas, según el torneo, y quedó casi igual que el azar. E14 les da 10 veces más movimientos.

| Movimientos | Cada generación parte del último calendario | Siempre parte del inicio |
| --- | --- | --- |
| Un millón | E3 | E7 |
| 10 millones | E3 (MODELO2023) y E14 (DIV2) | E14 |

- **Métodos:** la PG y las recetas al azar de E3 y E7, sin cambios.
- **Torneos:** MODELO2023 y DIV2, de 30 y 10 equipos, con las 10 semillas de la prueba larga de E3 (2001 a 2010).
- **Decide** el promedio de los dos torneos. Son dos intervalos, con 95 % de confianza para los dos a la vez.
- **Secundario:** cuánto crece la ventaja de evolucionar al partir siempre del inicio, y las mismas comparaciones con un millón de movimientos.

### E15. ¿La PG de recetas aprende a escoger o a hacer más?

En E12, una receta hija hace de 3 a 5 veces más movimientos que una receta nueva. Hacer más baja el costo de esa receta, pero no da ventaja con el mismo gasto: alcanza para menos recetas. Puede ser la razón por la que la PG de recetas no le gana al azar, y la condición que falta en E14.

E15 se agregó el 31 de diciembre, después de ver E12 y las primeras corridas de E14.

- **Lo que cambia:** en `pg_mismo_gasto` y `recetas_al_azar_mismo_gasto`, cada receta se repite hasta hacer 5 movimientos por serie del torneo. Son 3,900 en MODELO2023 y 650 en DIV2. La mejor receta no se vuelve a aplicar.
- **Lo que no cambia:** los dos métodos son los de E14 que siempre parten del inicio, con los mismos torneos y semillas (MODELO2023 y DIV2, 2001 a 2010).
- **Gasto:** 4 millones de movimientos por corrida. Alcanza para unas 1,000 recetas en MODELO2023 y 6,000 en DIV2.
- **Decide** el promedio de los dos torneos, con 95 % de confianza.
- **Aparte, sin predicción:** el recocido de E3 con los mismos calendarios y 4 millones de movimientos. Dice si un método más sencillo sigue costando menos.
- **Una medida sin predicción:** se prueban 300 programas nuevos al azar por muestra, sin evolucionar, y se ve cuánto depende el costo de hacer más movimientos (correlación de rangos). Se mide en las recetas de E3 y en los tres grupos de programas de E7, con las semillas 1001 a 1010.
- **Un cambio a la mitad de las corridas:** después de 40 de las 60, el programa dejó de hacer las vueltas de una receta que se repiten igual. Solo las cuenta, y tarda de 3 a 44 veces menos en las recetas al azar. Los resultados son los mismos: lo comprueban una prueba en `tests.py` y 11 corridas hechas con las dos versiones. En el CSV, los segundos de las primeras 40 corridas son de la versión anterior.

### Lo que ya sabemos

Las predicciones salen de pruebas cortas con otros calendarios.

**E6.** Cuatro entrenamientos (901 a 904), medidos en los torneos de práctica. Los dos barridos solo se corrieron en el primero.

| Método | Costo contra `una_por_nodo` | Menor y mayor |
| --- | --- | --- |
| `azar` | +2.8 % | +2.2 y +3.0 % |
| `juntas` | +0.4 % | +0.1 y +0.6 % |
| `compartida` | +1.3 % | +0.1 y +2.1 % |
| `sin_informacion` | +0.7 % | −1.0 y +1.3 % |
| `ajuste` | +1.2 % | Un entrenamiento |
| `ajuste_con_informacion` | −0.7 % | Un entrenamiento |

Con esta variación, 12 entrenamientos dan intervalos de ±0.2 a ±1.0 puntos. Alcanzan para H8. Un efecto cercano a 1 % puede quedar sin conclusión.

**E7, programas.** Una semilla (8001). Los programas al azar cuestan entre 11 y 25 % más que la PG. Los movimientos sueltos cuestan 61 % menos que la PG con una ADF por serie, y 22 % menos con una ADF por nivel.

**E7, una PG por ADF.** Una semilla (8001) con 400,000 movimientos. Las cinco ADF en un individuo costaron 3.3 % más que una población por ADF.

**E7, recetas.** Una semilla (9001) en DIV4. La PG cuesta 8.6 % más sin la ADF, 0.8 % más con una ADF por turno y 8.7 % más sin heredar el calendario.

**E8.** Cuatro calendarios (8001 a 8004) y 2 millones de pasos. Mejoran 6 de cada 1,000 cambios. El área bajo la curva fue 0.83 en el torneo de 6 equipos y de 0.88 a 0.94 en los demás (0.5 es adivinar y 1 es acertar siempre).

**E9.** Una semilla (9001) en DIV2, con 200,000 movimientos. Después de la primera generación, las 16 recetas casi siempre eran distintas, pero daban entre 1 y 7 resultados distintos.

**E10.** No hay prueba corta de los costos. Solo se comprobó que el programa corre, con dos entrenamientos de 100,000 pasos que no se usan. La predicción sale de E2 y E3: con la escala correcta, la forma de la regla de temperatura cambia poco el costo.

**E11.** No hay prueba corta de los costos. Solo se comprobó que el programa corre. La predicción sale de E9: las recetas crecen y casi todas dan el mismo resultado. Otros números pueden corregir una parte.

**E12.** Una semilla (9001), con las recetas en DIV2 y DIV4. En la segunda mitad de la corrida, los hijos ganan de 98 a 99 de cada 100 parejas en los tres grupos de programas, 93 y 98 en las recetas que siempre parten del inicio, y 52 y 55 en las recetas que parten del último calendario.

**E13.** No hay prueba corta de los costos. Solo se comprobó que el programa corre y cuánto tarda, con la semilla 9001.

**E14.** No hay prueba corta. Con un millón de movimientos, en estos dos torneos, el azar cuesta 3.4 % menos que la PG si cada generación parte del último calendario, y 0.7 % menos si parte del inicio. De H24 ya se conoce una mitad: en MODELO2023, con 10 millones, el azar cuesta 1.2 % menos (E3).

**E15.** Una semilla (3001). La correlación de rangos entre movimientos y costo fue de −0.91 a −0.94 en las recetas y de −0.30 a −0.51 en los programas. En las dos primeras parejas de E14 que parten del inicio, el azar costó menos que la PG. Los 5 movimientos por serie se escogieron con 40 recetas al azar en MODELO2023: la mejor rompe 157 reglas con 500 movimientos y 2 con 4,000. En una prueba de tiempo, con 1,000 movimientos por receta y 200,000 en total, la PG rompió 39 reglas y el azar 57 en DIV5, y ninguno rompió reglas en DIV2. No se miraron otros costos.

**La fórmula escrita a mano de E6.** La propuso Claude, el modelo de lenguaje que ayuda en este estudio, después de medir qué cambios mejoran con los calendarios 1 a 8 y 8001 a 8020. El artículo lo dirá.

**Versión del programa.** Para E6 y E8, `recocido.cpp` se hizo cerca de dos veces más rápido. Da los mismos resultados que antes, número por número. Los tiempos de E2 y de la comprobación A son de la versión anterior (commit `8f43fe5`).

## 13. El patrón en otro problema

Esta sección se escribió el 1 de enero de 2027, antes de correr E16. Les aprobó ese día escribir el artículo largo para una revista de PG. El esquema del artículo dice lo que más falta: probar el patrón fuera de los calendarios.

**El patrón.** En los calendarios, la PG le ganó al azar solo donde se cumplían tres condiciones:

1. Ninguna generación parte de lo que dejó la anterior. En E7, E13 y E15 todas parten del mismo calendario. En E6, de calendarios nuevos.
2. Se prueban unos 1,000 programas o más.
3. La ventaja no viene de que un programa haga más movimientos que otro.

No siempre bastan: la regla de temperatura de E3 también las cumple, y casi empata con el azar.

Lo vimos al final, con los resultados a la vista y en un solo problema. Por eso no es una prueba. E16 cambia cada condición por separado en el problema del viajante, que busca la ruta más corta que pasa una vez por cada ciudad.

### Hipótesis

| | Hipótesis | Predicción |
| --- | --- | --- |
| H26 | Con las tres condiciones, evolucionar ayuda | El azar cuesta más de 1 % más |
| H27 | Si falta alguna, evolucionar no ayuda con claridad | En las otras siete combinaciones, el intervalo no queda completo arriba de 1 % |
| H28 | Lo bueno de un programa pasa a sus hijos solo si todas las generaciones parten de la misma ruta | En la segunda mitad de la corrida, un hijo le gana a un programa nuevo en más de 75 de cada 100 parejas si la ruta es la misma, y en menos de 60 si cambia |
| H29 | Con la misma ruta de inicio, la PG no le gana a sus propios movimientos sueltos | Los movimientos sueltos cuestan menos |

**Cómo se va a leer:**

- Si se cumplen H26 y H27, el patrón también predice lo que pasa en el viajante.
- Si se cumple H26 y no H27, las tres condiciones bastan, pero no todas hacen falta.
- Si no se cumple H26, el patrón no predice lo que pasa en el viajante. El artículo lo dirá igual.

### E16. Las tres condiciones en el problema del viajante

**Ocho combinaciones.** Cada condición tiene dos valores:

| Condición | Se cumple | No se cumple |
| --- | --- | --- |
| De dónde parte cada generación | Siempre de la misma ruta (`fijo`) | De la mejor ruta que dejaron las anteriores (`ultimo`) |
| Programas que prueba la PG | 2,000 | 200 |
| Movimientos de cada programa | 5 por ciudad, todos iguales (`igual`) | Los que quiera, en una vuelta (`libre`) |

**El programa** tiene la forma de una receta de E3: una ADF que se aplica en cada ciudad y un `AJUSTE` al final. Sus piezas son las de las recetas, con los cambios conocidos del viajante. La tabla está en `viajante.py`.

**Los métodos** parten de la misma ruta al azar y gastan los mismos movimientos:

- **PG.** Usa la población de E7 (100) y los números de las recetas de E3: cruce 0.8, mutación 0.3, torneos de 3, los 2 mejores pasan igual y altura máxima de 6. No se ajustaron.
- **Azar.** Es el mismo ciclo con programas nuevos en cada generación. Los hace el mismo generador que hace la primera generación de la PG, con alturas de 1 a 6. Los primeros 100 programas son los mismos en los dos métodos.
- **Movimientos sueltos.** Tres cambios al azar (`dos_opt`, `intercambiar` e `insertar`) que solo se aceptan si acortan la ruta, siempre sobre la última ruta.

**El gasto** lo fija la PG, como en E7. Si un programa ya se probó desde la misma ruta, no se vuelve a contar ni a gastar. El azar para cuando sus movimientos llegan a los de la PG, así que nunca gasta menos.

**Las instancias** son todas las de TSPLIB de tipo `EUC_2D` con 100 a 200 ciudades: son 23. No se escogieron por otra razón.

**Repeticiones:** 30 semillas (1 a 30). Una corrida de 2,000 programas pasa por los 200, así que las dos cantidades salen de la misma corrida.

**Análisis:** el de la sección 5. Cada semilla aporta el promedio de las 23 instancias. Hay 95 % de confianza para las ocho combinaciones a la vez, para las cuatro de H28 y para las cuatro de los movimientos sueltos. El programa `analisis_viajante.py` ya está escrito.

**Análisis secundarios,** sin conclusión formal:

- cuánto baja la ventaja al quitar una sola condición;
- la ventaja con 200, 500, 1,000 y 2,000 programas;
- el largo contra la ruta óptima, que TSPLIB publica;
- cuánto cuesta no heredar la ruta;
- las instancias como repeticiones, en lugar de las semillas;
- las semillas 1 a 10 con la población de las recetas (16), para saber si la conclusión depende de ese número;
- la correlación entre movimientos y largo en 300 programas al azar por muestra, como en E15.

**Lo que ya sabemos.** Solo hicimos una prueba técnica, con tres instancias más chicas que no están entre las 23 (`eil51`, `pr76` y `rat99`) y las semillas 9001 y 9002. Miramos cuánto tarda, cuántos movimientos hace cada programa y cuántos programas prueba cada método. No miramos el largo de las rutas de la PG ni del azar. También comprobamos dos cosas con ciudades inventadas: que las dos versiones del programa dan la misma ruta, y que la población de la PG mejora de una generación a otra.

**Límites.** Es un solo problema más, y los programas se hicieron parecidos a las recetas de béisbol a propósito. Si el patrón se cumple, dos problemas siguen sin ser todos.

**Una comprobación que no estaba en el plan.** La agregamos el 1 de enero de 2027, después de todos los resultados. La PG no cuenta los programas que se repiten en una generación, así que la termina con menos movimientos que el azar. Si cada generación parte de la última ruta, la PG también avanza antes. Repetimos los programas al azar con las mismas 30 semillas. Ahora terminan cada generación cuando la PG terminó la suya (`e16_viajante --ritmo`).

- Con 200 programas que hacen los mismos movimientos, el azar cuesta 10.4 % más (de 8.7 a 12.0), en lugar de 18.6 %. La H27 sigue sin cumplirse.
- Con 2,000 programas, la diferencia baja de 0.7 a 0.1 % (de −0.3 a 0.5). Si cada programa hace los movimientos que quiera, casi nada cambia.
- Con 16 programas por generación y 10 semillas, la ventaja del principio tampoco aparece: −3.6 % con 200 programas (de −7.3 a 0.4).
- Si todas las generaciones parten de la misma ruta, esto no afecta. En E17 casi no afecta, porque ahí cuentan todas las recetas.

## 14. La combinación que faltaba en los torneos

Esta sección se escribió el 1 de enero de 2027, con los resultados principales de E16 a la vista y antes de correr E17.

**Lo que pasó en E16.** H26 y H28 se cumplieron. H27 no: una de las otras siete combinaciones también quedó completa arriba de 1 %. Es la de 200 programas que hacen la misma cantidad de movimientos, desde la última ruta: el azar cuesta 18.6 % más (de 16.7 a 20.4). Con más programas, esa ventaja baja: 14.1 % con 500, 7.3 % con 1,000 y 0.7 % con 2,000. Al principio las rutas están lejos del óptimo. Al final, los dos métodos quedan cerca de donde se detienen los movimientos sueltos.

**Lo que falta saber.** En los torneos no probamos esa combinación. Las recetas que parten del último calendario hacen los movimientos que quieran (E3, E7, E11 y E14). Las que hacen la misma cantidad parten siempre del inicio (E15).

### Hipótesis

| | Hipótesis | Predicción |
| --- | --- | --- |
| H30 | Con la misma cantidad de movimientos por receta y desde el último calendario, evolucionar ayuda al principio de la corrida | Con 208 recetas, el azar cuesta más de 1 % más |
| H31 | Esa ventaja se acaba | La ventaja con 208 recetas es mayor que con 1,024: el intervalo de la resta queda completo arriba de cero |

**Cómo se va a leer:**

- Si se cumplen las dos, lo que vimos en el viajante también pasa en los torneos.
- Si no se cumple H30, la ventaja del principio depende del problema o de la configuración, y el artículo lo dirá.

### E17. Recetas que hacen la misma cantidad de movimientos, desde el último calendario

- **Lo que no cambia:** las recetas, los torneos (MODELO2023 y DIV2), las semillas (2001 a 2010) y la población (16) son los de E15. Cada receta hace 5 movimientos por serie del torneo.
- **Lo que cambia:** cada generación parte del calendario que dejó la anterior, con la regla de E3.
- **Puntos de control:** en cuanto la corrida gasta los movimientos de 208, 512 y 1,024 recetas.
- **Decide** el promedio de los dos torneos, con 95 % de confianza para las dos hipótesis a la vez.
- **Aparte, sin predicción:** los mismos puntos de control desde el calendario de inicio. En MODELO2023 son casi las mismas corridas de E15, así que su final ya se conoce.
- **Lo que ya sabemos:** solo hicimos una prueba técnica con la semilla 9001 y 64 recetas. Miramos cuánto tarda y cuántos movimientos hace, no los costos.
- **Límite:** E16 usa 100 programas por generación, y las recetas 16. Con 208 recetas ya pasaron 13 generaciones; en el viajante, con 200 programas, solo 2. Los dos «principios» no son iguales.

**Un cambio antes de terminar.** La primera versión anotaba el costo al final de la generación, así que un método podía gastar hasta 7 % más que el otro con 208 recetas. Ahora lo anota en el movimiento exacto. Paramos la primera versión cuando llevaba 27 de las 80 corridas y empezamos de nuevo, con las mismas semillas. Ya habíamos visto el promedio de dos semillas: con 208 recetas, el azar costaba 1.2 % más (de −4.7 a 7.5). El costo final de cada corrida no cambia.

**Una corrección, después de correr.** El límite de arriba dice que 200 programas del viajante son 2 generaciones. Son 3, porque los programas repetidos no se cuentan. Con 16 programas por generación son unas 20. No cambia ninguna corrida.

## 15. La misma prueba con más recetas por generación

Esta sección se escribió el 1 de enero de 2027, antes de correr esta parte. Ya conocíamos los resultados de E16, también los de la población de 16, y el promedio de dos semillas de E17.

**Por qué hace falta.** En el viajante, la ventaja del principio aparece con 100 programas por generación (18.6 %) y desaparece con 16 (−0.2 %, de −3.9 a 3.7). E17 usa 16 recetas por generación. Si ahí no hay ventaja, no sabremos si es por el problema o por la población.

| | Hipótesis | Predicción |
| --- | --- | --- |
| H32 | Con 100 recetas por generación y desde el último calendario, evolucionar ayuda al principio de la corrida | Con 200 recetas, el azar cuesta más de 1 % más |
| H33 | Con 100 recetas por generación y desde el mismo calendario, evolucionar ayuda | Con 1,000 recetas, el azar cuesta más de 1 % más |

La H33 repite la E15, que quedó sin conclusión con 16 recetas por generación (1.5 %, de 0.6 a 2.3).

- **Lo que no cambia:** las recetas, los torneos, las semillas y los movimientos de cada receta son los de E17.
- **Lo que cambia:** la población es de 100. Los puntos de control son los movimientos de 200, 500 y 1,000 recetas: 2, 5 y 10 generaciones.
- **Decide** el promedio de los dos torneos, con 95 % de confianza para las dos hipótesis a la vez. El análisis está en `analisis_viajante.py`.

**Cómo se va a leer:**

- Si se cumple la H32 y no la H30, la ventaja del principio depende de cuántos programas se prueban en cada generación, igual que en el viajante.
- Si no se cumple ninguna de las dos, lo que vimos al principio en el viajante no pasa con estas recetas.
