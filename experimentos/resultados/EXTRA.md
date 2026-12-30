# Comprobaciones agregadas después de ver resultados

La sección 11 de [PLAN.md](../PLAN.md) las explica. Se reportan aparte, porque no estaban en el plan. Las tablas muestran cuánto empeora el costo contra el algoritmo completo.

## A. El mismo tiempo de cálculo

Los tiempos son de la versión de `recocido.cpp` del commit `8f43fe5`. La versión actual da los mismos resultados y es cerca de dos veces más rápida.

| Variante | Repeticiones | 10 equipos o más | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 | Tiempo contra el completo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sin_kempe | 30 | +0.74 % (+0.49 a +0.99) | no ayuda | +0.1 % | +0.1 % | +1.0 % | +0.6 % | +0.4 % | +0.5 % | +1.8 % | +2.9 % |
| sin_turnos | 30 | -0.09 % (-0.36 a +0.18) | no ayuda | -1.9 % | -0.4 % | +0.1 % | -0.5 % | -0.0 % | -0.2 % | +0.5 % | +0.8 % |
| sin_sede | 30 | +0.81 % (+0.60 a +1.02) | sin conclusión | +0.4 % | +0.1 % | +1.0 % | +1.1 % | +1.1 % | +0.9 % | +0.7 % | -0.7 % |
| sin_equipos | 30 | +2.44 % (+2.19 a +2.68) | ayuda | -0.1 % | +3.1 % | +2.0 % | +1.7 % | +2.2 % | +2.2 % | +3.4 % | +2.4 % |

## B. 200 millones de pasos

| Variante | Repeticiones | 10 equipos o más | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 | Tiempo contra el completo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sin_kempe | 5 | +0.99 % (+0.43 a +1.54) | sin conclusión | +0.1 % | +0.4 % | +0.6 % | +1.0 % | +1.0 % | +1.6 % | +1.4 % | -29.0 % |
| sin_turnos | 5 | -0.07 % (-0.95 a +0.82) | no ayuda | -1.9 % | +0.4 % | -0.9 % | -0.1 % | -0.0 % | +0.5 % | -0.3 % | -13.1 % |
| sin_sede | 5 | +0.47 % (+0.12 a +0.82) | no ayuda | +0.8 % | +0.7 % | +0.6 % | +0.4 % | +1.1 % | +0.6 % | -0.6 % | +8.7 % |
| sin_equipos | 5 | +2.21 % (+1.09 a +3.34) | ayuda | -0.0 % | +3.8 % | +2.2 % | +1.4 % | +1.7 % | +2.0 % | +2.2 % | +12.7 % |
| sin_kempe_ni_equipos | 5 | +26.89 % (+25.89 a +27.91) | ayuda | +4.6 % | +12.9 % | +23.4 % | +31.3 % | +31.1 % | +30.8 % | +32.9 % | -13.0 % |
| solo_si_no_empeora | 5 | +27.07 % (+24.54 a +29.66) | ayuda | +9.0 % | +27.0 % | +28.1 % | +25.2 % | +26.3 % | +28.6 % | +27.1 % | -8.3 % |
| temperatura_fija | 5 | +2.43 % (+1.74 a +3.13) | ayuda | +1.7 % | +0.1 % | +3.0 % | +3.6 % | +3.1 % | +3.1 % | +1.9 % | -2.3 % |
| enfriamiento_original | 5 | +2.10 % (+0.83 a +3.39) | sin conclusión | -1.4 % | +1.9 % | +0.9 % | +2.2 % | +2.5 % | +2.6 % | +2.5 % | -0.1 % |
| regla_pg_del_repositorio | 5 | +1.71 % (+0.20 a +3.24) | sin conclusión | -2.1 % | +1.8 % | +0.6 % | +2.1 % | +1.5 % | +2.3 % | +1.9 % | +9.0 % |

Costo promedio del algoritmo completo, en millas:

| Torneo | 20 millones de pasos | 200 millones de pasos | Cambio | Contra la cota inferior |
| --- | --- | --- | --- | --- |
| DIV1 | 53,747 | 53,405 | -0.6 % | +10.8 % |
| DIV2 | 152,774 | 148,853 | -2.6 % | +8.1 % |
| DIV4 | 347,509 | 339,425 | -2.3 % | +15.4 % |
| DIV5 | 855,516 | 824,108 | -3.7 % | +17.7 % |
| MLB2016 | 851,916 | 817,201 | -4.1 % | +19.1 % |
| MLB2019 | 860,331 | 815,545 | -5.2 % | +19.0 % |
| MLB2023 | 884,423 | 847,351 | -4.2 % | +22.8 % |

## C. Sin los torneos de ajuste (DIV2 y DIV4)

| Variante | Repeticiones | DIV5 y las temporadas de MLB | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 | Tiempo contra el completo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sin_kempe | 30 | +1.96 % (+1.59 a +2.32) | ayuda | -0.0 % | +0.4 % | +1.3 % | +1.4 % | +1.8 % | +1.7 % | +3.0 % | -34.9 % |
| sin_turnos | 30 | +0.33 % (+0.03 a +0.63) | no ayuda | -1.8 % | +0.4 % | -0.1 % | +0.1 % | +0.2 % | +0.1 % | +0.8 % | -12.6 % |
| sin_sede | 30 | +0.74 % (+0.43 a +1.05) | sin conclusión | +0.4 % | -0.2 % | +0.4 % | +0.5 % | +0.7 % | +0.9 % | +0.8 % | +12.0 % |
| sin_equipos | 30 | +1.58 % (+1.22 a +1.95) | ayuda | -0.1 % | +3.5 % | +2.3 % | +1.2 % | +1.5 % | +1.2 % | +2.4 % | +22.3 % |
| sin_kempe_ni_equipos | 30 | +28.84 % (+28.39 a +29.29) | ayuda | +4.5 % | +12.8 % | +22.4 % | +28.3 % | +28.4 % | +28.2 % | +30.4 % | -5.7 % |
| solo_si_no_empeora | 30 | +21.08 % (+20.42 a +21.74) | ayuda | +6.5 % | +25.2 % | +25.0 % | +19.9 % | +20.6 % | +21.9 % | +21.9 % | -6.8 % |
| temperatura_fija | 30 | +1.99 % (+1.69 a +2.28) | ayuda | +1.4 % | -0.5 % | +2.3 % | +2.2 % | +2.2 % | +1.9 % | +1.7 % | -4.5 % |
| enfriamiento_original | 30 | +3.13 % (+2.83 a +3.43) | ayuda | -1.7 % | +1.7 % | +1.9 % | +2.9 % | +2.9 % | +3.2 % | +3.5 % | -1.5 % |
| regla_pg_del_repositorio | 30 | +3.01 % (+2.68 a +3.35) | ayuda | -2.5 % | +1.8 % | +1.8 % | +2.6 % | +3.1 % | +2.9 % | +3.5 % | +6.3 % |
