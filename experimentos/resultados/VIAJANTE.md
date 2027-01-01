# E16. Las tres condiciones en el problema del viajante

La sección 13 de [PLAN.md](../PLAN.md) explica el experimento y sus hipótesis (H26 a H29).

Son 23 instancias de TSPLIB, todas las de tipo `EUC_2D` con 100 a 200 ciudades, y 30 semillas. El mejor programa se repitió con las piezas lentas en 2,847 de 5,520 corridas de la PG y del azar, y dio lo mismo.

## Cuánto más cuesta el azar que la PG

El patrón predice que la PG gana solo en el primer renglón.

| Cada generación parte | Movimientos por programa | Programas | Semillas | Cuánto más cuesta el control | Evolucionar | Instancias donde gana la PG |
| --- | --- | --- | --- | --- | --- | --- |
| Siempre de la misma ruta | 5 por ciudad | 2,000 | 30 | +27.02 % (+24.53 a +29.57) | ayuda | 23 de 23 |
| Siempre de la misma ruta | Los que quiera | 2,000 | 30 | +0.41 % (+0.33 a +0.49) | no ayuda | 23 de 23 |
| De la última ruta | 5 por ciudad | 2,000 | 30 | +0.74 % (+0.33 a +1.14) | sin conclusión | 11 de 23 |
| De la última ruta | Los que quiera | 2,000 | 30 | -0.61 % (-0.68 a -0.55) | no ayuda | 0 de 23 |
| Siempre de la misma ruta | 5 por ciudad | 200 | 30 | +0.93 % (-0.47 a +2.35) | sin conclusión | 17 de 23 |
| Siempre de la misma ruta | Los que quiera | 200 | 30 | -0.07 % (-0.22 a +0.08) | no ayuda | 10 de 23 |
| De la última ruta | 5 por ciudad | 200 | 30 | +18.55 % (+16.74 a +20.39) | ayuda | 23 de 23 |
| De la última ruta | Los que quiera | 200 | 30 | -0.40 % (-0.46 a -0.33) | no ayuda | 0 de 23 |

## Un hijo contra un programa nuevo

De cada 100 parejas que parten de la misma ruta, cuántas gana el hijo. Un empate cuenta la mitad.

| Cada generación parte | Movimientos por programa | Primera mitad | Segunda mitad | Empatan en la segunda mitad | Movimientos por hijo | Por programa nuevo |
| --- | --- | --- | --- | --- | --- | --- |
| Siempre de la misma ruta | Los que quiera | 94.2 (94.1 a 94.3) | 97.0 (96.9 a 97.1) | 0.0 (0.0 a 0.0) | 174,970 | 33,749 |
| Siempre de la misma ruta | 5 por ciudad | 86.2 (85.7 a 86.7) | 89.3 (88.4 a 90.2) | 0.0 (0.0 a 0.0) | 676 | 677 |
| De la última ruta | Los que quiera | 56.2 (55.9 a 56.5) | 54.9 (54.8 a 55.1) | 85.0 (84.7 a 85.4) | 80,339 | 33,719 |
| De la última ruta | 5 por ciudad | 65.4 (64.9 a 65.8) | 57.7 (57.1 a 58.3) | 51.1 (49.8 a 52.4) | 680 | 680 |

## Cuánto más cuestan los movimientos sueltos que la PG

| Cada generación parte | Movimientos por programa | Programas | Semillas | Cuánto más cuesta el control | Evolucionar | Instancias donde gana la PG |
| --- | --- | --- | --- | --- | --- | --- |
| Siempre de la misma ruta | 5 por ciudad | 2,000 | 30 | -47.19 % (-48.11 a -46.26) | no ayuda | 0 de 23 |
| Siempre de la misma ruta | Los que quiera | 2,000 | 30 | +4.57 % (+4.32 a +4.82) | ayuda | 23 de 23 |
| De la última ruta | 5 por ciudad | 2,000 | 30 | -0.94 % (-1.33 a -0.56) | no ayuda | 6 de 23 |
| De la última ruta | Los que quiera | 2,000 | 30 | +3.43 % (+3.12 a +3.73) | ayuda | 23 de 23 |

# Análisis secundarios

## Qué aporta cada condición

La ventaja con las tres condiciones, menos la ventaja sin una de ellas.

| Condición que se quita | Cuánto baja la ventaja |
| --- | --- |
| Partir siempre de la misma ruta | +26.10 % (+23.85 a +28.39) |
| La misma cantidad de movimientos | +26.50 % (+24.34 a +28.71) |
| Probar 2,000 programas y no 200 | +25.85 % (+23.04 a +28.72) |

## Según cuántos programas prueba la PG

Cuánto más cuesta el azar. Cada intervalo es de 95 %, sin corregir.

| Programas que prueba la PG | Siempre de la misma ruta; los que quiera | Siempre de la misma ruta; 5 por ciudad | De la última ruta; los que quiera | De la última ruta; 5 por ciudad |
| --- | --- | --- | --- | --- |
| 200 | -0.07 % (-0.17 a +0.03) | +0.93 % (-0.04 a +1.91) | -0.40 % (-0.44 a -0.35) | +18.55 % (+17.29 a +19.82) |
| 500 | +0.38 % (+0.32 a +0.44) | +10.57 % (+9.64 a +11.50) | -0.79 % (-0.85 a -0.73) | +14.14 % (+13.20 a +15.09) |
| 1,000 | +0.42 % (+0.36 a +0.47) | +19.90 % (+18.57 a +21.25) | -0.74 % (-0.80 a -0.69) | +7.27 % (+6.64 a +7.90) |
| 2,000 | +0.41 % (+0.35 a +0.47) | +27.02 % (+25.29 a +28.79) | -0.61 % (-0.66 a -0.57) | +0.74 % (+0.45 a +1.02) |

## Contra la ruta óptima

Promedios con 2,000 programas.

| Cada generación parte | Movimientos por programa | PG | Azar | Movimientos sueltos |
| --- | --- | --- | --- | --- |
| Siempre de la misma ruta | Los que quiera | +1.8 % | +2.2 % | +6.4 % |
| Siempre de la misma ruta | 5 por ciudad | +101.5 % | +156.0 % | +6.4 % |
| De la última ruta | Los que quiera | +2.9 % | +2.3 % | +6.4 % |
| De la última ruta | 5 por ciudad | +7.4 % | +8.2 % | +6.4 % |

## Heredar la ruta

| Método | Movimientos por programa | Cuánto más cuesta partir siempre de la misma ruta |
| --- | --- | --- |
| `pg` | Los que quiera | -1.09 % (-1.19 a -0.99) |
| `pg` | 5 por ciudad | +87.58 % (+85.06 a +90.14) |
| `azar` | Los que quiera | -0.07 % (-0.16 a +0.02) |
| `azar` | 5 por ciudad | +136.53 % (+135.14 a +137.94) |

## Cuánto gasta cada método

| Cada generación parte | Movimientos por programa | Método | Programas que prueba | Movimientos de cada uno |
| --- | --- | --- | --- | --- |
| Siempre de la misma ruta | Los que quiera | `pg` | 2,000 | 159,678 |
| Siempre de la misma ruta | Los que quiera | `azar` | 9,345 | 34,181 |
| Siempre de la misma ruta | 5 por ciudad | `pg` | 2,000 | 677 |
| Siempre de la misma ruta | 5 por ciudad | `azar` | 2,000 | 677 |
| De la última ruta | Los que quiera | `pg` | 2,000 | 80,285 |
| De la última ruta | Los que quiera | `azar` | 4,613 | 34,819 |
| De la última ruta | 5 por ciudad | `pg` | 2,000 | 680 |
| De la última ruta | 5 por ciudad | `azar` | 2,000 | 680 |

Si cada programa hace los movimientos que quiera:

Con 300 programas al azar por muestra, la correlación de rangos entre movimientos y largo es -0.91 (-0.91 a -0.90). La mejor décima parte hace 4.1 veces los movimientos del promedio.

## Si el azar avanza a la vez que la PG

Esta comprobación no estaba en el plan. Desde la última ruta, cada generación que termina acorta la ruta de la que parte la siguiente. Los dos métodos no terminan sus generaciones con los mismos movimientos: la PG no cuenta los programas repetidos, y con los movimientos que quiera, sus programas hacen más. Aquí el azar las termina cuando la PG termina las suyas.

| Cada generación parte | Movimientos por programa | Programas | Semillas | Cuánto más cuesta el control | Evolucionar | Instancias donde gana la PG |
| --- | --- | --- | --- | --- | --- | --- |
| De la última ruta | 5 por ciudad | 200 | 30 | +10.37 % (+8.74 a +12.02) | ayuda | 23 de 23 |
| De la última ruta | 5 por ciudad | 500 | 30 | +8.78 % (+7.57 a +10.00) | ayuda | 23 de 23 |
| De la última ruta | 5 por ciudad | 1,000 | 30 | +4.81 % (+3.91 a +5.72) | ayuda | 18 de 23 |
| De la última ruta | 5 por ciudad | 2,000 | 30 | +0.12 % (-0.28 a +0.52) | no ayuda | 9 de 23 |
| De la última ruta | Los que quiera | 200 | 30 | -0.19 % (-0.25 a -0.14) | no ayuda | 1 de 23 |
| De la última ruta | Los que quiera | 500 | 30 | -0.68 % (-0.76 a -0.59) | no ayuda | 0 de 23 |
| De la última ruta | Los que quiera | 1,000 | 30 | -0.75 % (-0.83 a -0.67) | no ayuda | 0 de 23 |
| De la última ruta | Los que quiera | 2,000 | 30 | -0.64 % (-0.71 a -0.58) | no ayuda | 0 de 23 |

## Con las instancias como repeticiones

| Cada generación parte | Movimientos por programa | Programas | Cuánto más cuesta el azar | Evolucionar |
| --- | --- | --- | --- | --- |
| Siempre de la misma ruta | 5 por ciudad | 2,000 | +27.02 % (+22.33 a +31.90) | ayuda |
| Siempre de la misma ruta | Los que quiera | 2,000 | +0.41 % (+0.30 a +0.52) | no ayuda |
| De la última ruta | 5 por ciudad | 2,000 | +0.74 % (-0.90 a +2.40) | sin conclusión |
| De la última ruta | Los que quiera | 2,000 | -0.61 % (-0.82 a -0.41) | no ayuda |
| Siempre de la misma ruta | 5 por ciudad | 200 | +0.93 % (-0.56 a +2.45) | sin conclusión |
| Siempre de la misma ruta | Los que quiera | 200 | -0.07 % (-0.16 a +0.03) | no ayuda |
| De la última ruta | 5 por ciudad | 200 | +18.55 % (+15.77 a +21.40) | ayuda |
| De la última ruta | Los que quiera | 200 | -0.40 % (-0.49 a -0.30) | no ayuda |

## Con la población de las recetas (16)

| Cada generación parte | Movimientos por programa | Programas | Semillas | Cuánto más cuesta el control | Evolucionar | Instancias donde gana la PG |
| --- | --- | --- | --- | --- | --- | --- |
| Siempre de la misma ruta | 5 por ciudad | 2,000 | 10 | +18.38 % (+13.48 a +23.49) | ayuda | 23 de 23 |
| Siempre de la misma ruta | Los que quiera | 2,000 | 10 | -0.08 % (-0.30 a +0.13) | no ayuda | 9 de 23 |
| De la última ruta | 5 por ciudad | 2,000 | 10 | -1.45 % (-2.07 a -0.83) | no ayuda | 1 de 23 |
| De la última ruta | Los que quiera | 2,000 | 10 | -1.22 % (-1.51 a -0.94) | no ayuda | 0 de 23 |
| Siempre de la misma ruta | 5 por ciudad | 200 | 10 | +6.02 % (+2.80 a +9.33) | ayuda | 19 de 23 |
| Siempre de la misma ruta | Los que quiera | 200 | 10 | -0.29 % (-0.54 a -0.05) | no ayuda | 6 de 23 |
| De la última ruta | 5 por ciudad | 200 | 10 | -0.17 % (-3.91 a +3.71) | sin conclusión | 8 de 23 |
| De la última ruta | Los que quiera | 200 | 10 | -1.94 % (-2.38 a -1.50) | no ayuda | 0 de 23 |

Si el azar avanza a la vez que la PG:

| Cada generación parte | Movimientos por programa | Programas | Semillas | Cuánto más cuesta el control | Evolucionar | Instancias donde gana la PG |
| --- | --- | --- | --- | --- | --- | --- |
| De la última ruta | 5 por ciudad | 200 | 10 | -3.56 % (-7.33 a +0.37) | no ayuda | 6 de 23 |
| De la última ruta | 5 por ciudad | 500 | 10 | -6.69 % (-8.03 a -5.34) | no ayuda | 0 de 23 |
| De la última ruta | 5 por ciudad | 1,000 | 10 | -2.97 % (-3.64 a -2.29) | no ayuda | 1 de 23 |
| De la última ruta | 5 por ciudad | 2,000 | 10 | -1.38 % (-2.07 a -0.70) | no ayuda | 2 de 23 |
| De la última ruta | Los que quiera | 200 | 10 | -1.94 % (-2.44 a -1.43) | no ayuda | 0 de 23 |
| De la última ruta | Los que quiera | 500 | 10 | -1.96 % (-2.40 a -1.53) | no ayuda | 0 de 23 |
| De la última ruta | Los que quiera | 1,000 | 10 | -1.70 % (-2.08 a -1.32) | no ayuda | 0 de 23 |
| De la última ruta | Los que quiera | 2,000 | 10 | -1.26 % (-1.60 a -0.91) | no ayuda | 0 de 23 |

## En cada instancia, con las tres condiciones

| Instancia | Óptimo | Cuánto más cuesta el azar | PG, arriba del óptimo |
| --- | --- | --- | --- |
| kroA100 | 21,282 | +25.2 % | +98.9 % |
| kroB100 | 22,141 | +31.7 % | +80.8 % |
| kroC100 | 20,749 | +22.2 % | +106.8 % |
| kroD100 | 21,294 | +28.9 % | +94.5 % |
| kroE100 | 22,068 | +30.8 % | +89.4 % |
| rd100 | 7,910 | +32.1 % | +82.8 % |
| eil101 | 629 | +24.6 % | +68.1 % |
| lin105 | 14,379 | +21.5 % | +110.4 % |
| pr107 | 44,303 | +21.4 % | +63.7 % |
| pr124 | 59,030 | +25.6 % | +92.2 % |
| bier127 | 118,282 | +36.8 % | +94.8 % |
| ch130 | 6,110 | +18.0 % | +136.4 % |
| pr136 | 96,772 | +31.2 % | +112.9 % |
| pr144 | 58,537 | +20.6 % | +93.7 % |
| ch150 | 6,528 | +42.3 % | +106.3 % |
| kroA150 | 26,524 | +27.9 % | +142.7 % |
| kroB150 | 26,130 | +38.2 % | +121.6 % |
| pr152 | 73,682 | +24.3 % | +159.1 % |
| u159 | 42,080 | +10.9 % | +39.3 % |
| rat195 | 2,323 | +19.0 % | +83.7 % |
| d198 | 15,780 | +22.0 % | +77.9 % |
| kroA200 | 29,368 | +36.2 % | +169.9 % |
| kroB200 | 29,437 | +35.1 % | +167.7 % |

# E17. La combinación que faltaba en los torneos

Cada receta hace 5 movimientos por serie. La sección 14 del plan explica el experimento (H30 y H31).

La resta de abajo decide la H31.

| Cada generación parte | Recetas | Semillas | Cuánto más cuesta el azar | Evolucionar | DIV2 | MODELO2023 |
| --- | --- | --- | --- | --- | --- | --- |
| Del último calendario | 208 | 10 | -1.19 % (-3.42 a +1.10) | sin conclusión (H30) | -1.4 % | -1.0 % |
| Del último calendario | 512 | 10 | -1.69 % (-3.70 a +0.36) |  | -2.0 % | -1.3 % |
| Del último calendario | 1,024 | 10 | -1.99 % (-4.28 a +0.36) |  | -2.8 % | -1.1 % |
| Siempre del mismo calendario | 208 | 10 | +0.51 % (-1.03 a +2.07) |  | +0.6 % | +0.4 % |
| Siempre del mismo calendario | 512 | 10 | +1.02 % (-0.36 a +2.41) |  | +1.3 % | +0.8 % |
| Siempre del mismo calendario | 1,024 | 10 | +1.22 % (-0.02 a +2.49) |  | +1.7 % | +0.7 % |

La ventaja con 208 recetas menos la ventaja con 1,024, desde el último calendario: +0.82 % (-0.30 a +1.96).

## Con la población de E16 (100 recetas por generación)

La sección 15 del plan explica esta parte (H32 y H33). La resta de abajo no tiene predicción.

| Cada generación parte | Recetas | Semillas | Cuánto más cuesta el azar | Evolucionar | DIV2 | MODELO2023 |
| --- | --- | --- | --- | --- | --- | --- |
| Del último calendario | 200 | 10 | +0.29 % (-1.91 a +2.54) | sin conclusión (H32) | +0.1 % | +0.5 % |
| Del último calendario | 500 | 10 | +0.97 % (-0.29 a +2.25) |  | +0.9 % | +1.1 % |
| Del último calendario | 1,000 | 10 | +0.07 % (-1.24 a +1.39) |  | -1.0 % | +1.1 % |
| Siempre del mismo calendario | 200 | 10 | -0.13 % (-1.44 a +1.20) |  | -0.6 % | +0.4 % |
| Siempre del mismo calendario | 500 | 10 | +0.75 % (-0.12 a +1.63) |  | +0.3 % | +1.2 % |
| Siempre del mismo calendario | 1,000 | 10 | +0.98 % (+0.16 a +1.81) | sin conclusión (H33) | +1.3 % | +0.6 % |

La ventaja con 200 recetas menos la ventaja con 1,000, desde el último calendario: +0.23 % (-3.18 a +3.75).
