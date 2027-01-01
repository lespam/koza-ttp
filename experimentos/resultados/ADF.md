## E6. Una ADF por nodo del recocido

### 300,000 pasos

Decide el promedio de DIV5, MLB2019, MLB2023.

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar los programas | `azar` | `una_por_nodo` | 12 | +2.30 % (+0.74 a +3.88) | sin conclusión | -0.6 % | +1.2 % | +2.7 % | +2.2 % | +2.2 % | +2.4 % | +2.2 % |
| Una población aparte por nodo | `juntas` | `una_por_nodo` | 12 | -0.31 % (-0.79 a +0.17) | no ayuda | -0.1 % | -0.8 % | -0.2 % | -0.2 % | -0.2 % | -0.3 % | -0.4 % |
| Un programa distinto por movimiento | `compartida` | `una_por_nodo` | 12 | +1.36 % (+0.62 a +2.11) | sin conclusión | -0.3 % | -0.4 % | +1.2 % | +1.2 % | +1.4 % | +1.3 % | +1.5 % |
| Ver el cambio antes de calificarlo | `sin_informacion` | `una_por_nodo` | 12 | +0.43 % (-1.50 a +2.41) | sin conclusión | +0.1 % | +0.6 % | +0.9 % | +0.5 % | +0.6 % | +0.6 % | +0.3 % |
| Programas en lugar de seis números | `ajuste` | `una_por_nodo` | 12 | -0.25 % (-1.13 a +0.64) | no ayuda | -0.2 % | -1.4 % | -0.7 % | -0.2 % | -0.3 % | -0.2 % | -0.3 % |
| Evolucionar en lugar de ajustar una fórmula escrita a mano | `ajuste_con_informacion` | `una_por_nodo` | 12 | -1.15 % (-1.89 a -0.39) | no ayuda | -0.2 % | -0.4 % | -1.1 % | -1.1 % | -1.1 % | -1.3 % | -1.1 % |

Comparaciones secundarias:

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, contra el algoritmo de E2 | `a_mano` | `una_por_nodo` | 12 | +1.87 % (+1.44 a +2.30) | ayuda | -0.1 % | +0.5 % | +0.3 % | +1.7 % | +2.3 % | +2.0 % | +2.0 % |
| La fórmula con información, contra el algoritmo de E2 | `a_mano` | `ajuste_con_informacion` | 12 | +3.05 % (+2.80 a +3.31) | ayuda | +0.2 % | +0.9 % | +1.4 % | +2.7 % | +3.5 % | +3.3 % | +3.1 % |
| Descartar los cambios que no cambian nada | `a_mano` | `a_mano_en_nodos` | 12 | +1.16 % (+1.16 a +1.16) | ayuda | -0.2 % | +1.7 % | +0.2 % | +1.0 % | +1.6 % | +0.9 % | +1.6 % |

Tiempo contra el algoritmo de E2, con los mismos pasos:

| Método | Tiempo |
| --- | --- |
| `una_por_nodo` | 1.96 |
| `juntas` | 1.91 |
| `compartida` | 1.94 |
| `sin_informacion` | 1.88 |
| `azar` | 1.75 |
| `ajuste` | 1.59 |
| `ajuste_con_informacion` | 1.44 |
| `a_mano` | 1.00 |
| `a_mano_en_nodos` | 1.70 |

Con el mismo tiempo (comprobación agregada después de ver los resultados):

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, contra el algoritmo de E2 | `a_mano con el tiempo de una_por_nodo en 300000 pasos` | `una_por_nodo` | 12 | -0.87 % (-1.29 a -0.46) | no ayuda | -0.5 % | -2.9 % | -2.1 % | -0.8 % | -0.2 % | -0.9 % | -0.9 % |
| La fórmula con información, contra el algoritmo de E2 | `a_mano con el tiempo de ajuste_con_informacion en 300000 pasos` | `ajuste_con_informacion` | 12 | +1.68 % (+1.43 a +1.94) | ayuda | -0.3 % | -1.8 % | -0.1 % | +2.3 % | +2.0 % | +1.4 % | +1.3 % |

### 10,000,000 pasos

Decide el promedio de DIV5, MLB2019, MLB2023.

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | DIV5 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar los programas | `azar` | `una_por_nodo` | 12 | +0.76 % (-2.60 a +4.23) | sin conclusión | +0.9 % | +0.9 % | +0.5 % |
| Una población aparte por nodo | `juntas` | `una_por_nodo` | 12 | -1.11 % (-3.38 a +1.21) | sin conclusión | -1.1 % | -1.3 % | -1.0 % |
| Un programa distinto por movimiento | `compartida` | `una_por_nodo` | 12 | -0.00 % (-2.45 a +2.51) | sin conclusión | -0.1 % | -0.2 % | +0.2 % |
| Ver el cambio antes de calificarlo | `sin_informacion` | `una_por_nodo` | 12 | +0.08 % (-5.02 a +5.46) | sin conclusión | +0.0 % | +0.1 % | +0.1 % |
| Programas en lugar de seis números | `ajuste` | `una_por_nodo` | 12 | -2.85 % (-5.32 a -0.32) | no ayuda | -2.7 % | -2.5 % | -3.4 % |
| Evolucionar en lugar de ajustar una fórmula escrita a mano | `ajuste_con_informacion` | `una_por_nodo` | 12 | -3.69 % (-5.95 a -1.38) | no ayuda | -3.6 % | -3.6 % | -3.9 % |

Comparaciones secundarias:

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | DIV5 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, contra el algoritmo de E2 | `a_mano` | `una_por_nodo` | 12 | -1.81 % (-3.47 a -0.12) | no ayuda | -1.5 % | -1.9 % | -2.0 % |
| La fórmula con información, contra el algoritmo de E2 | `a_mano` | `ajuste_con_informacion` | 12 | +1.95 % (+1.55 a +2.36) | ayuda | +2.3 % | +1.7 % | +1.9 % |
| Descartar los cambios que no cambian nada | `a_mano` | `a_mano_en_nodos` | 12 | +1.64 % (+1.64 a +1.64) | ayuda | +1.8 % | +1.0 % | +2.2 % |

Tiempo contra el algoritmo de E2, con los mismos pasos:

| Método | Tiempo |
| --- | --- |
| `una_por_nodo` | 2.07 |
| `juntas` | 1.91 |
| `compartida` | 2.17 |
| `sin_informacion` | 1.97 |
| `azar` | 1.84 |
| `ajuste` | 1.69 |
| `ajuste_con_informacion` | 1.49 |
| `a_mano` | 1.00 |
| `a_mano_en_nodos` | 1.74 |

Con el mismo tiempo (comprobación agregada después de ver los resultados):

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | DIV5 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, contra el algoritmo de E2 | `a_mano con el tiempo de una_por_nodo en 10000000 pasos` | `una_por_nodo` | 12 | -3.99 % (-5.61 a -2.34) | no ayuda | -3.2 % | -4.5 % | -4.2 % |
| La fórmula con información, contra el algoritmo de E2 | `a_mano con el tiempo de ajuste_con_informacion en 10000000 pasos` | `ajuste_con_informacion` | 12 | +0.63 % (+0.23 a +1.03) | sin conclusión | +0.2 % | +1.3 % | +0.3 % |

### Repetición de H8

Otros entrenamientos y otros calendarios de prueba (agregada después de ver los resultados).

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar los programas | `azar` | `una_por_nodo` | 24 | +2.35 % (+1.49 a +3.20) | ayuda | -0.6 % | +0.9 % | +2.2 % | +2.3 % | +2.3 % | +2.4 % | +2.3 % |

Qué hace la calificación en los 12 programas de `una_por_nodo` (en los demás no cambia, o depende de los otros datos):

| Si aumenta | KEMPE | TURNOS | SEDE | EQUIPOS |
| --- | --- | --- | --- | --- |
| `avance` | baja en 2, sube en 2 | baja en 0, sube en 4 | baja en 1, sube en 3 | baja en 3, sube en 2 |
| `exito` | baja en 0, sube en 2 | baja en 2, sube en 4 | baja en 2, sube en 3 | baja en 8, sube en 0 |
| `separacion` | baja en 1, sube en 2 | baja en 0, sube en 3 | baja en 1, sube en 2 | baja en 2, sube en 0 |
| `lejos` | baja en 1, sube en 4 | baja en 0, sube en 1 | baja en 0, sube en 0 | baja en 1, sube en 3 |
| `series` | baja en 2, sube en 3 | baja en 1, sube en 0 | baja en 1, sube en 2 | baja en 1, sube en 7 |

Qué hace la calificación en los 12 programas de `azar` (en los demás no cambia, o depende de los otros datos):

| Si aumenta | KEMPE | TURNOS | SEDE | EQUIPOS |
| --- | --- | --- | --- | --- |
| `avance` | baja en 2, sube en 2 | baja en 1, sube en 4 | baja en 2, sube en 2 | baja en 1, sube en 0 |
| `exito` | baja en 3, sube en 2 | baja en 0, sube en 3 | baja en 3, sube en 0 | baja en 1, sube en 1 |
| `separacion` | baja en 2, sube en 0 | baja en 1, sube en 0 | baja en 2, sube en 6 | baja en 2, sube en 3 |
| `lejos` | baja en 1, sube en 5 | baja en 1, sube en 3 | baja en 2, sube en 3 | baja en 2, sube en 3 |
| `series` | baja en 0, sube en 3 | baja en 0, sube en 0 | baja en 2, sube en 0 | baja en 0, sube en 7 |

## E7. Qué ADF y qué se hereda

### Programas que siempre empiezan del mismo calendario

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza |
| --- | --- | --- | --- | --- | --- |
| Evolucionar, con una ADF por serie | `series programas_al_azar` | `series pg` | 10 | +19.70 % (+12.83 a +27.00) | ayuda |
| Evolucionar, con dos ADF | `series_dos_adf programas_al_azar` | `series_dos_adf pg` | 10 | +16.93 % (+11.97 a +22.10) | ayuda |
| Evolucionar, con una ADF por nivel | `bloques programas_al_azar` | `bloques pg` | 10 | +10.98 % (+8.17 a +13.87) | ayuda |
| La segunda ADF | `series pg` | `series_dos_adf pg` | 10 | -2.18 % (-5.38 a +1.13) | sin conclusión |
| La PG contra sus movimientos sueltos, por serie | `series movimientos_sueltos` | `series pg` | 10 | -59.16 % (-61.17 a -57.04) | no ayuda |
| La PG contra sus movimientos sueltos, por nivel | `bloques movimientos_sueltos` | `bloques pg` | 10 | -18.21 % (-20.87 a -15.47) | no ayuda |

Comparaciones secundarias:

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza |
| --- | --- | --- | --- | --- | --- |
| Una población aparte por ADF | `bloques juntas` | `bloques una_por_nodo` | 10 | +0.57 % (-3.29 a +4.59) | sin conclusión |
| Evolucionar, con una población por ADF | `bloques programas_al_azar` | `bloques una_por_nodo` | 10 | +12.75 % (+10.20 a +15.37) | ayuda |
| Una población por ADF, contra la PG del repositorio | `bloques pg` | `bloques una_por_nodo` | 10 | +1.59 % (-0.01 a +3.23) | sin conclusión |

| Variante | Método | Km, en promedio | Corridas sin reglas rotas | Movimientos | Segundos |
| --- | --- | --- | --- | --- | --- |
| `series_dos_adf` | `pg` | 1,878,886 | 10 de 10 | 1,712,495 | 87 |
| `series_dos_adf` | `programas_al_azar` | 2,081,559 | 0 de 10 | 1,713,111 | 46 |
| `series` | `pg` | 1,838,350 | 10 de 10 | 1,768,594 | 90 |
| `series` | `programas_al_azar` | 2,087,433 | 0 de 10 | 1,768,836 | 50 |
| `series` | `movimientos_sueltos` | 751,130 | 10 de 10 | 1,768,594 | 88 |
| `bloques` | `pg` | 1,874,054 | 10 de 10 | 1,387,737 | 104 |
| `bloques` | `programas_al_azar` | 2,053,673 | 5 de 10 | 1,387,856 | 68 |
| `bloques` | `movimientos_sueltos` | 1,533,177 | 10 de 10 | 1,387,737 | 100 |
| `bloques` | `una_por_nodo` | 1,844,700 | 10 de 10 | 1,387,953 | 78 |
| `bloques` | `juntas` | 1,856,931 | 10 de 10 | 1,387,896 | 70 |

Cuánto más cuestan los programas al azar si la PG prueba menos programas (comprobación agregada después de ver los resultados):

| Programas que prueba la PG | Evolucionar, con una ADF por serie | Evolucionar, con dos ADF | Evolucionar, con una ADF por nivel |
| --- | --- | --- | --- |
| 182 | -8.60 % (-12.26 a -4.79) | -5.84 % (-9.46 a -2.07) | -6.09 % (-10.64 a -1.32) |
| 432 | +4.01 % (-0.65 a +8.88) | +7.83 % (+3.41 a +12.43) | -0.71 % (-5.86 a +4.72) |
| 1,012 | +13.82 % (+9.65 a +18.16) | +13.82 % (+8.88 a +18.98) | +5.81 % (+3.04 a +8.65) |
| 4,141 | +19.70 % (+15.03 a +24.56) | +16.93 % (+13.57 a +20.38) | +10.98 % (+9.08 a +12.92) |

### Recetas

Decide el promedio de MODELO2023, DIV2, DIV4, DIV5, MLB2023.

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | MODELO2023 | DIV2 | DIV4 | DIV5 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| La ADF de los turnos | `pg_sin_adf` | `pg` | 10 | +1.78 % (+0.54 a +3.03) | sin conclusión | -0.4 % | +3.0 % | +3.1 % | -0.2 % | +3.4 % |
| Que los turnos compartan la ADF | `pg_por_turno` | `pg` | 10 | +2.24 % (+0.44 a +4.08) | sin conclusión | +3.2 % | -0.2 % | +2.4 % | +1.4 % | +4.5 % |
| Heredar el calendario | `pg_desde_el_inicio` | `pg` | 10 | +3.82 % (+2.23 a +5.43) | ayuda | +6.0 % | -1.0 % | +4.6 % | +4.6 % | +5.1 % |
| Evolucionar, sin ADF | `recetas_al_azar_sin_adf` | `pg_sin_adf` | 10 | -3.14 % (-4.68 a -1.58) | no ayuda | -3.4 % | -4.0 % | -1.5 % | -2.4 % | -4.3 % |
| Evolucionar, con una ADF por turno | `recetas_al_azar_por_turno` | `pg_por_turno` | 10 | -4.40 % (-5.77 a -3.00) | no ayuda | -6.4 % | -4.2 % | -2.4 % | -3.9 % | -5.1 % |
| Evolucionar, sin heredar el calendario | `recetas_al_azar_desde_el_inicio` | `pg_desde_el_inicio` | 10 | -0.24 % (-2.03 a +1.59) | sin conclusión | -0.3 % | -1.2 % | -0.5 % | +0.1 % | +0.7 % |

Comparaciones secundarias, con las mismas semillas:

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | MODELO2023 | DIV2 | DIV4 | DIV5 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, con una ADF compartida (E3) | `recetas_al_azar` | `pg` | 10 | -2.15 % (-3.05 a -1.25) | no ayuda | -4.3 % | -2.6 % | -1.0 % | -2.5 % | -0.3 % |
| Heredar el calendario, sin evolucionar | `recetas_al_azar_desde_el_inicio` | `recetas_al_azar` | 10 | +5.85 % (+5.09 a +6.62) | ayuda | +10.4 % | +0.5 % | +5.1 % | +7.4 % | +6.1 % |
| Heredar la receta y el calendario | `recetas_al_azar_desde_el_inicio` | `pg` | 10 | +3.57 % (+2.56 a +4.59) | ayuda | +5.7 % | -2.2 % | +4.0 % | +4.7 % | +5.8 % |

## E8. Qué tienen los cambios que mejoran

Cuántos cambios mejoran el calendario, de cada 100 medidos (torneos de 10 equipos o más):

| Series que cambian | kempe | turnos | sede | equipos | todos |
| --- | --- | --- | --- | --- | --- |
| 0 a menos de 4 | 2.61 % |  | 2.03 % |  | 2.09 % |
| 4 a menos de 8 | 0.93 % |  |  | 2.66 % | 1.25 % |
| 8 a menos de 12 | 0.03 % | 0.04 % |  | 0.22 % | 0.05 % |
| 12 a menos de 20 | 0.01 % |  |  | 0.04 % | 0.01 % |
| 20 o más | 0.00 % | 0.00 % |  | 0.01 % | 0.00 % |

| Turnos entre los dos | kempe | turnos | sede | equipos | todos |
| --- | --- | --- | --- | --- | --- |
| 1 a menos de 2 | 1.17 % | 0.15 % | 0.00 % |  | 0.97 % |
| 2 a menos de 4 | 0.47 % | 0.00 % | 3.53 % |  | 1.46 % |
| 4 a menos de 8 | 0.16 % | 0.01 % | 1.68 % |  | 0.49 % |
| 8 a menos de 16 | 0.14 % | 0.00 % | 1.61 % |  | 0.47 % |
| 16 o más | 0.17 % | 0.00 % | 1.90 % |  | 0.56 % |

| Distancia entre los lugares (1 es la media) | kempe | turnos | sede | equipos | todos |
| --- | --- | --- | --- | --- | --- |
| 0 a menos de 0.25 | 0.33 % | 1.69 % | 4.53 % | 1.16 % | 0.97 % |
| 0.25 a menos de 0.5 | 0.45 % | 0.03 % | 3.38 % | 0.94 % | 1.35 % |
| 0.5 a menos de 1 | 0.19 % | 0.00 % | 1.68 % | 0.55 % | 0.43 % |
| 1 a menos de 2 | 0.05 % | 0.00 % | 0.35 % | 0.39 % | 0.16 % |
| 2 o más | 0.02 % |  | 0.14 % | 0.44 % | 0.07 % |

Qué tan bien se distinguen los cambios que mejoran (área bajo la curva: 0.5 es adivinar y 1 es acertar siempre):

| Torneo | Cambios de prueba | Mejoran | Con todo | Solo series | Solo turnos entre los dos | Solo distancia |
| --- | --- | --- | --- | --- | --- | --- |
| DIV1 | 83,620 | 1,820 | 0.83 | 0.78 | 0.46 | 0.57 |
| DIV2 | 82,483 | 601 | 0.91 | 0.81 | 0.54 | 0.71 |
| DIV4 | 74,061 | 548 | 0.91 | 0.84 | 0.56 | 0.63 |
| DIV5 | 69,036 | 425 | 0.91 | 0.85 | 0.54 | 0.62 |
| MLB2016 | 68,527 | 431 | 0.92 | 0.85 | 0.56 | 0.63 |
| MLB2019 | 68,444 | 441 | 0.91 | 0.85 | 0.55 | 0.64 |
| MLB2023 | 65,739 | 319 | 0.94 | 0.87 | 0.60 | 0.64 |

## E9. Cuánta diversidad conserva la PG de recetas

De cada 100 recetas de una generación, en promedio:

| Generación | Método | Programas distintos | Resultados distintos | Mejoran el calendario | Generaciones en que todas dan lo mismo, de cada 100 | Movimientos por receta |
| --- | --- | --- | --- | --- | --- | --- |
| La primera | `pg` | 100 | 98 | 95 | 0 | 791 |
| La primera | `recetas_al_azar` | 100 | 98 | 94 | 0 | 775 |
| 2 a 5 | `pg` | 93 | 50 | 55 | 7 | 2,213 |
| 2 a 5 | `recetas_al_azar` | 100 | 57 | 46 | 3 | 710 |
| 6 a 10 | `pg` | 91 | 31 | 40 | 22 | 2,287 |
| 6 a 10 | `recetas_al_azar` | 100 | 44 | 33 | 4 | 752 |
| 11 en adelante | `pg` | 95 | 12 | 6 | 75 | 1,072 |
| 11 en adelante | `recetas_al_azar` | 100 | 22 | 7 | 16 | 459 |

## E10. Terminales nuevos para la regla de temperatura

Decide el promedio de DIV5, MLB2016, MLB2019, MLB2023.

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, con más datos | `arboles_al_azar_mas_datos` | `pg_mas_datos` | 40 | +0.41 % (-0.71 a +1.55) | sin conclusión | +1.0 % | +0.6 % | +0.8 % | +0.3 % | +0.5 % | +0.4 % | +0.4 % |
| Los datos nuevos, en la PG | `pg` | `pg_mas_datos` | 40 | -0.85 % (-1.93 a +0.24) | no ayuda | +0.7 % | -0.6 % | -0.2 % | -0.4 % | -0.7 % | -0.7 % | -1.5 % |
| Los datos nuevos, en los árboles al azar | `arboles_al_azar` | `arboles_al_azar_mas_datos` | 40 | -1.12 % (-1.90 a -0.33) | no ayuda | +0.7 % | -0.7 % | -0.9 % | -0.8 % | -1.1 % | -1.1 % | -1.4 % |
| Los datos nuevos, en el barrido | `ajuste` | `ajuste_mas_datos` | 40 | -0.30 % (-0.62 a +0.02) | no ayuda | -0.7 % | -0.7 % | -0.3 % | -0.3 % | -0.3 % | -0.3 % | -0.3 % |
| Evolucionar en lugar de ajustar la fórmula, con más datos | `ajuste_mas_datos` | `pg_mas_datos` | 40 | -2.22 % (-3.13 a -1.29) | no ayuda | -0.5 % | -1.3 % | -2.0 % | -1.8 % | -2.0 % | -2.0 % | -3.0 % |
| La PG con más datos, contra el barrido de dos números | `ajuste` | `pg_mas_datos` | 40 | -2.51 % (-3.44 a -1.57) | no ayuda | -1.1 % | -2.0 % | -2.3 % | -2.1 % | -2.3 % | -2.4 % | -3.3 % |

Cuántas reglas ganadoras usan cada dato:

| Dato | `pg_mas_datos` | `arboles_al_azar_mas_datos` |
| --- | --- | --- |
| `avance` | 23 de 40 | 13 de 40 |
| `aceptados` | 16 de 40 | 15 de 40 |
| `sin_mejorar` | 8 de 40 | 9 de 40 |
| `lejos_del_mejor` | 3 de 40 | 4 de 40 |
| `exito_kempe` | 17 de 40 | 16 de 40 |
| `exito_turnos` | 5 de 40 | 3 de 40 |
| `exito_sede` | 20 de 40 | 10 de 40 |
| `exito_equipos` | 19 de 40 | 19 de 40 |

## E11. Los números de la PG de recetas

Decide el promedio de MODELO2023, DIV5, MLB2023.

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | MODELO2023 | DIV5 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, con los números ajustados | `recetas_al_azar_ajustadas` | `pg_ajustada` | 30 | -2.28 % (-2.78 a -1.78) | no ayuda | -2.9 % | -1.8 % | -2.2 % |
| Ajustar los números de la PG | `pg` | `pg_ajustada` | 30 | +1.38 % (+0.84 a +1.93) | sin conclusión | +1.8 % | +1.8 % | +0.6 % |
| Ajustar los números de las recetas al azar | `recetas_al_azar` | `recetas_al_azar_ajustadas` | 30 | +1.29 % (+0.87 a +1.71) | sin conclusión | +1.1 % | +1.4 % | +1.4 % |
| La PG ajustada, contra recetas al azar sin ajustar | `recetas_al_azar` | `pg_ajustada` | 30 | -1.02 % (-1.50 a -0.54) | no ayuda | -1.8 % | -0.4 % | -0.8 % |

Los números que eligió el barrido:

| Método | `tam_poblacion` | `repeticiones` | `prob_cruce` | `prob_mutacion` | `tam_torneo` | `elite` | `altura_max` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `pg` | 16 | 16 | 0.8 | 0.3 | 3 | 2 | 6 |
| `pg_ajustada` | 40 | 7 | 0.28 | 1.0 | 2 | 2 | 5 |
| `recetas_al_azar_ajustadas` | 42 | 2 | no lo usa | no lo usa | no lo usa | no lo usa | no lo usa |

Cuánto cambia el costo con otros números, en los dos primeros calendarios del barrido, contra los del repositorio:

| Método | Configuraciones | La mejor | La de en medio | La peor |
| --- | --- | --- | --- | --- |
| `pg_ajustada` | 36 | -3.6 % | +0.0 % | +3.9 % |
| `recetas_al_azar_ajustadas` | 36 | -2.4 % | +0.9 % | +5.3 % |

## E12. ¿Lo bueno de un programa pasa a sus hijos?

De cada 100 parejas de un hijo y un programa nuevo al azar, cuántas gana el hijo. Sin herencia serían 50. El que gana un torneo de tres le gana a 75 de cada 100 programas de su generación. Los intervalos se cortan en 0 y en 100.

| Grupo | Calendario | Semillas | Primera mitad de la corrida | Segunda mitad | Segunda mitad: el mejor hijo contra el mejor nuevo, con el mismo gasto | Movimientos por hijo | Por programa nuevo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `series` | padres | 10 | 76 (70 a 82) | 97 (96 a 99) | 98 (93 a 100) | 319 | 304 |
| `series_dos_adf` | padres | 10 | 77 (71 a 83) | 98 (97 a 99) | 100 (100 a 100) | 288 | 551 |
| `bloques` | padres | 10 | 73 (67 a 78) | 95 (92 a 98) | 100 (100 a 100) | 248 | 269 |
| `recetas_desde_el_inicio` | padres | 10 | 84 (78 a 89) | 96 (94 a 98) | 91 (79 a 100) | 4,349 | 806 |
| `recetas` | siguiente | 10 | 55 (51 a 60) | 55 (51 a 59) | 26 (17 a 35) | 2,575 | 824 |
| `recetas` | padres | 10 | 67 (61 a 73) | 63 (58 a 68) | 33 (22 a 44) | 2,575 | 823 |
| `recetas` | otro | 10 | 75 (70 a 80) | 82 (77 a 87) | 64 (48 a 79) | 2,576 | 823 |
| `recetas_desde_el_inicio` | otro | 10 | 83 (78 a 87) | 95 (92 a 98) | 83 (69 a 97) | 4,352 | 808 |

En la tabla de arriba, un empate cuenta la mitad. Aquí está aparte, en la segunda mitad de la corrida. Se agregó después de ver esa tabla.

| Grupo | Calendario | Semillas | Empatan | Empatan porque ninguno cambia el calendario | Gana el hijo | Gana el nuevo |
| --- | --- | --- | --- | --- | --- | --- |
| `recetas` | padres | 10 | 37 (32 a 42) | 37 (32 a 41) | 45 (38 a 51) | 18 (15 a 22) |
| `recetas` | otro | 10 | 0 (0 a 0) | 0 (0 a 0) | 82 (77 a 87) | 18 (13 a 23) |
| `recetas` | siguiente | 10 | 44 (39 a 49) | 44 (39 a 49) | 33 (27 a 39) | 23 (19 a 26) |

Las recetas en el calendario que sigue, por torneo (promedios):

| Torneo | Semillas | Primera mitad | Segunda mitad | Empatan | Empatan porque ninguno cambia el calendario | Gana el hijo | Gana el nuevo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DIV2 | 10 | 54 | 54 | 86 | 86 | 11 | 3 |
| DIV4 | 10 | 54 | 52 | 73 | 73 | 16 | 11 |
| DIV5 | 10 | 56 | 62 | 14 | 14 | 55 | 31 |
| MLB2023 | 10 | 61 | 58 | 24 | 24 | 46 | 30 |
| MODELO2023 | 10 | 53 | 50 | 24 | 24 | 38 | 38 |

## E13. ¿Evolucionar gana también en otras ligas?

Decide el promedio de las cinco ligas.

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | MLB_10 | LMP | KBO | LVBP | NPB_PACIFICO |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, con una ADF por serie | `programas_al_azar` | `pg` | 10 | +26.46 % (+23.93 a +29.04) | ayuda | +25.3 % | +23.8 % | +23.9 % | +28.3 % | +31.1 % |
| La PG contra sus movimientos sueltos | `movimientos_sueltos` | `pg` | 10 | -40.59 % (-42.31 a -38.82) | no ayuda | -43.3 % | -42.7 % | -43.8 % | -40.2 % | -32.1 % |

Juegos que rompen una regla, en promedio:

| Método | MLB_10 | LMP | KBO | LVBP | NPB_PACIFICO |
| --- | --- | --- | --- | --- | --- |
| `pg` | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| `programas_al_azar` | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| `movimientos_sueltos` | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

## E14. ¿Las recetas ganan si parten del inicio y se prueban más?

Con 10 millones de movimientos. Decide el promedio de los dos torneos.

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | MODELO2023 | DIV2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, siempre desde el inicio | `recetas_al_azar_desde_el_inicio` | `pg_desde_el_inicio` | 10 | -0.74 % (-2.06 a +0.61) | no ayuda | +0.9 % | -2.4 % |
| Evolucionar, desde el último calendario | `recetas_al_azar` | `pg` | 10 | -3.53 % (-4.85 a -2.19) | no ayuda | -1.2 % | -5.8 % |

Cuánto crece la ventaja de evolucionar si cada generación parte del inicio: +2.89 % (+1.17 a +4.64).

Con un millón de movimientos, en los mismos torneos (E3 y E7).

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | MODELO2023 | DIV2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, siempre desde el inicio | `recetas_al_azar_desde_el_inicio` | `pg_desde_el_inicio` | 10 | -0.74 % (-2.61 a +1.16) | sin conclusión | -0.3 % | -1.2 % |
| Evolucionar, desde el último calendario | `recetas_al_azar` | `pg` | 30 | -3.38 % (-4.50 a -2.24) | no ayuda | -3.5 % | -3.3 % |

Cuánto crece la ventaja de evolucionar si cada generación parte del inicio: +2.81 % (+0.61 a +5.05).

Con 10 millones de movimientos, en promedio:

| Torneo | Método | Recetas que prueba | Juegos que rompen una regla | Km |
| --- | --- | --- | --- | --- |
| DIV2 | `pg` | 8,114 | 0.0 | 311,317 |
| DIV2 | `pg_desde_el_inicio` | 3,019 | 0.0 | 310,499 |
| DIV2 | `recetas_al_azar` | 15,907 | 0.0 | 293,303 |
| DIV2 | `recetas_al_azar_desde_el_inicio` | 7,342 | 0.0 | 303,017 |
| MODELO2023 | `pg` | 2,456 | 0.0 | 1,675,609 |
| MODELO2023 | `pg_desde_el_inicio` | 821 | 0.0 | 1,790,928 |
| MODELO2023 | `recetas_al_azar` | 7,115 | 0.0 | 1,654,939 |
| MODELO2023 | `recetas_al_azar_desde_el_inicio` | 3,118 | 0.0 | 1,807,586 |

## E15. ¿La PG de recetas aprende a escoger o a hacer más?

Siempre desde el inicio. Cada receta hace la misma cantidad de movimientos. Decide el promedio de los dos torneos.

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | MODELO2023 | DIV2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Evolucionar, con la misma cantidad de movimientos en cada receta | `recetas_al_azar_mismo_gasto` | `pg_mismo_gasto` | 10 | +1.46 % (+0.61 a +2.31) | sin conclusión | +0.7 % | +2.2 % |

Aparte, sin predicción, con los mismos 4 millones de movimientos:

| Pieza | Sin ella | Con ella | Repeticiones | Cuánto más cuesta quitarla | La pieza | MODELO2023 | DIV2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| La PG, contra el recocido de E3 | `recocido` | `pg_mismo_gasto` | 10 | -26.40 % (-27.37 a -25.43) | no ayuda | -29.7 % | -22.9 % |

En promedio:

| Torneo | Método | Recetas que prueba | Juegos que rompen una regla | Km |
| --- | --- | --- | --- | --- |
| DIV2 | `pg_mismo_gasto` | 6,160 | 0.0 | 341,168 |
| DIV2 | `recetas_al_azar_mismo_gasto` | 6,176 | 0.1 | 347,882 |
| DIV2 | `recocido` |  | 0.0 | 263,068 |
| MODELO2023 | `pg_mismo_gasto` | 1,040 | 1.0 | 1,998,047 |
| MODELO2023 | `recetas_al_azar_mismo_gasto` | 1,075 | 1.8 | 2,006,173 |
| MODELO2023 | `recocido` |  | 0.0 | 1,409,544 |

Programas nuevos al azar, sin evolucionar. Si la correlación de rangos se acerca a −1, casi todo depende de hacer más movimientos:

| Grupo | Torneo | Muestras | Movimientos por programa | Correlación entre movimientos y costo | Movimientos de la mejor décima parte, entre el promedio |
| --- | --- | --- | --- | --- | --- |
| `bloques` | MLB2023 | 10 | 269 | -0.30 (-0.37 a -0.24) | 1.3 |
| `recetas` | DIV2 | 10 | 305 | -0.93 (-0.93 a -0.92) | 3.3 |
| `recetas` | DIV4 | 10 | 538 | -0.93 (-0.94 a -0.92) | 3.7 |
| `recetas` | DIV5 | 10 | 1,183 | -0.93 (-0.94 a -0.92) | 3.7 |
| `recetas` | MLB2023 | 10 | 1,155 | -0.92 (-0.93 a -0.92) | 3.9 |
| `recetas` | MODELO2023 | 10 | 666 | -0.91 (-0.92 a -0.90) | 3.6 |
| `series` | MLB2023 | 10 | 305 | -0.35 (-0.45 a -0.26) | 1.3 |
| `series_dos_adf` | MLB2023 | 10 | 511 | -0.24 (-0.31 a -0.17) | 1.1 |

