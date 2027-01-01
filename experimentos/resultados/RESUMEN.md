## E1. Operadores de la tesis

Hijos válidos de dos calendarios independientes, contados en todos los cortes:

| Equipos × días | Pares | Contados | Error estándar | Fórmula |
| --- | --- | --- | --- | --- |
| 4 × 6 | 2000 | 0.046813 | 0.000314 | 0.047259 |
| 6 × 10 | 2000 | 0.012269 | 0.000071 | 0.012161 |
| 10 × 20 | 2000 | 0.002048 | 0.000005 | 0.002053 |
| 20 × 20 | 2000 | 0.000489 | 0.000001 | 0.000489 |
| 30 × 30 | 2000 | 0.000145 | 0.000000 | 0.000145 |
| 30 × 163 | 2000 | 0.000027 | 0.000000 | 0.000027 |

Corridas completas del algoritmo de la tesis:

| Equipos × días | Corridas | Mejor en la generación 0 | Hijos válidos, padres iguales | Hijos válidos, padres distintos | Hijos que mejoran | Mutaciones válidas | Con otra distancia |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 4 × 6 | 30 | 30 | 974 de 11318 (963 según la fórmula) | 2230 de 31930 (entre 1509 y 2716 según las fórmulas) | 0 | 1798 de 2878 | 0 |
| 6 × 10 | 30 | 23 | 768 de 23662 (795 según la fórmula) | 480 de 17166 (entre 209 y 577 según las fórmulas) | 15 | 1574 de 2515 | 0 |
| 10 × 20 | 30 | 29 | 278 de 27368 (274 según la fórmula) | 94 de 12140 (entre 25 y 122 según las fórmulas) | 4 | 1391 de 2187 | 0 |
| 20 × 20 | 30 | 30 | 146 de 27434 (137 según la fórmula) | 32 de 11122 (entre 5 y 56 según las fórmulas) | 1 | 1236 de 2116 | 0 |
| 30 × 30 | 30 | 30 | 48 de 27020 (60 según la fórmula) | 6 de 11628 (entre 2 y 26 según las fórmulas) | 0 | 1304 de 2208 | 0 |
| 30 × 163 | 30 | 30 | 8 de 23284 (10 según la fórmula) | 2 de 15332 (entre 0 y 6 según las fórmulas) | 0 | 1393 de 2133 | 0 |

### Valor de evolucionar calendarios

Decide el promedio de 10 × 20, 20 × 20, 30 × 30, 30 × 163.

| Control | Repeticiones | Control contra PG | La PG | 4 × 6 | 6 × 10 | 10 × 20 | 20 × 20 | 30 × 30 | 30 × 163 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| calendarios_al_azar | 30 | -7.98 % (-9.21 a -6.74) | no ayuda | +0.0 % | -4.7 % | -14.1 % | -8.5 % | -6.9 % | -2.1 % |

## E2. Piezas del recocido

### 20,000,000 pasos

Cuánto empeora el costo contra el algoritmo completo:

| Variante | Repeticiones | 10 equipos o más | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sin_kempe | 30 | +1.58 % (+1.28 a +1.88) | ayuda | -0.0 % | +0.4 % | +1.3 % | +1.4 % | +1.8 % | +1.7 % | +3.0 % |
| sin_turnos | 30 | +0.28 % (+0.04 a +0.51) | no ayuda | -1.8 % | +0.4 % | -0.1 % | +0.1 % | +0.2 % | +0.1 % | +0.8 % |
| sin_sede | 30 | +0.53 % (+0.26 a +0.81) | no ayuda | +0.4 % | -0.2 % | +0.4 % | +0.5 % | +0.7 % | +0.9 % | +0.8 % |
| sin_equipos | 30 | +2.02 % (+1.78 a +2.26) | ayuda | -0.1 % | +3.5 % | +2.3 % | +1.2 % | +1.5 % | +1.2 % | +2.4 % |
| sin_kempe_ni_equipos | 30 | +24.94 % (+24.57 a +25.32) | ayuda | +4.5 % | +12.8 % | +22.4 % | +28.3 % | +28.4 % | +28.2 % | +30.4 % |
| solo_si_no_empeora | 30 | +22.40 % (+21.75 a +23.05) | ayuda | +6.5 % | +25.2 % | +25.0 % | +19.9 % | +20.6 % | +21.9 % | +21.9 % |
| temperatura_fija | 30 | +1.63 % (+1.42 a +1.85) | ayuda | +1.4 % | -0.5 % | +2.3 % | +2.2 % | +2.2 % | +1.9 % | +1.7 % |
| enfriamiento_original | 30 | +2.69 % (+2.46 a +2.93) | ayuda | -1.7 % | +1.7 % | +1.9 % | +2.9 % | +2.9 % | +3.2 % | +3.5 % |
| regla_pg_del_repositorio | 30 | +2.61 % (+2.39 a +2.83) | ayuda | -2.5 % | +1.8 % | +1.8 % | +2.6 % | +3.1 % | +2.9 % | +3.5 % |

Quitar Kempe y equipos a la vez empeora +20.56 % (+20.18 a +20.95) más que la suma de quitar cada uno.

Orden de las piezas en torneos públicos contra torneos de MLB: tau de Kendall = 0.67.

| Variante | Corridas sin reglas rotas | Tiempo contra el completo |
| --- | --- | --- |
| completo | 210 de 210 | 1.00 |
| sin_kempe | 209 de 210 | 0.76 |
| sin_turnos | 210 de 210 | 0.91 |
| sin_sede | 210 de 210 | 1.13 |
| sin_equipos | 210 de 210 | 1.10 |
| sin_kempe_ni_equipos | 164 de 210 | 0.87 |
| solo_si_no_empeora | 191 de 210 | 0.94 |
| temperatura_fija | 210 de 210 | 0.95 |
| enfriamiento_original | 209 de 210 | 0.99 |
| regla_pg_del_repositorio | 209 de 210 | 1.10 |

Algoritmo completo contra Moody (2010) o el calendario oficial, en millas:

| Torneo | Corridas válidas | Media | Mejor | Referencia | Media contra referencia |
| --- | --- | --- | --- | --- | --- |
| DIV1 | 30 | 53,937 | 53,412 | 54,801 | -1.6 % |
| DIV2 | 30 | 152,603 | 150,547 | 168,429 | -9.4 % |
| DIV4 | 30 | 348,066 | 341,975 | 381,066 | -8.7 % |
| DIV5 | 30 | 858,422 | 845,841 | 959,944 | -10.6 % |
| MLB2016 | 30 | 855,365 | 836,821 | 1,004,277 | -14.8 % |
| MLB2019 | 30 | 854,834 | 836,481 | 1,037,831 | -17.6 % |
| MLB2023 | 30 | 884,773 | 873,400 | 1,080,107 | -18.1 % |

### 1,000,000 pasos

Cuánto empeora el costo contra el algoritmo completo:

| Variante | Repeticiones | 10 equipos o más | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sin_kempe | 30 | +2.27 % (+1.89 a +2.65) | ayuda | -0.1 % | +1.0 % | +2.0 % | +1.9 % | +2.5 % | +2.7 % | +3.5 % |
| sin_turnos | 30 | +0.35 % (+0.10 a +0.61) | no ayuda | -1.8 % | +1.0 % | +0.4 % | -0.1 % | +0.1 % | +0.3 % | +0.4 % |
| sin_sede | 30 | +1.09 % (+0.75 a +1.43) | sin conclusión | +0.3 % | +1.3 % | +1.3 % | +1.0 % | +1.1 % | +1.3 % | +0.6 % |
| sin_equipos | 30 | +1.82 % (+1.45 a +2.19) | ayuda | -0.1 % | +4.4 % | +1.9 % | +0.9 % | +1.0 % | +1.1 % | +1.6 % |
| sin_kempe_ni_equipos | 30 | +19.80 % (+19.35 a +20.25) | ayuda | +4.3 % | +11.9 % | +18.3 % | +22.4 % | +21.7 % | +22.1 % | +22.8 % |
| solo_si_no_empeora | 30 | +12.74 % (+12.19 a +13.28) | ayuda | +4.9 % | +20.3 % | +16.3 % | +9.7 % | +9.3 % | +10.9 % | +10.4 % |
| temperatura_fija | 30 | +0.55 % (+0.27 a +0.82) | no ayuda | +1.2 % | +0.5 % | +0.9 % | +0.4 % | +0.6 % | +0.5 % | +0.3 % |
| enfriamiento_original | 30 | +2.75 % (+2.38 a +3.13) | ayuda | -1.5 % | +3.2 % | +2.9 % | +2.4 % | +2.4 % | +2.4 % | +3.3 % |
| regla_pg_del_repositorio | 30 | +2.94 % (+2.64 a +3.24) | ayuda | -2.1 % | +3.3 % | +3.4 % | +2.1 % | +2.7 % | +3.1 % | +3.1 % |

Quitar Kempe y equipos a la vez empeora +15.05 % (+14.64 a +15.47) más que la suma de quitar cada uno.

Orden de las piezas en torneos públicos contra torneos de MLB: tau de Kendall = 0.89.

| Variante | Corridas sin reglas rotas | Tiempo contra el completo |
| --- | --- | --- |
| completo | 208 de 210 | 1.00 |
| sin_kempe | 207 de 210 | 0.78 |
| sin_turnos | 210 de 210 | 0.91 |
| sin_sede | 209 de 210 | 1.13 |
| sin_equipos | 210 de 210 | 1.11 |
| sin_kempe_ni_equipos | 104 de 210 | 0.86 |
| solo_si_no_empeora | 191 de 210 | 0.94 |
| temperatura_fija | 209 de 210 | 0.98 |
| enfriamiento_original | 208 de 210 | 1.00 |
| regla_pg_del_repositorio | 205 de 210 | 1.09 |

Algoritmo completo contra Moody (2010) o el calendario oficial, en millas:

| Torneo | Corridas válidas | Media | Mejor | Referencia | Media contra referencia |
| --- | --- | --- | --- | --- | --- |
| DIV1 | 30 | 54,764 | 53,886 | 54,801 | -0.1 % |
| DIV2 | 30 | 158,816 | 154,495 | 168,429 | -5.7 % |
| DIV4 | 30 | 373,887 | 363,388 | 381,066 | -1.9 % |
| DIV5 | 29 | 941,042 | 924,600 | 959,944 | -2.0 % |
| MLB2016 | 30 | 944,535 | 927,229 | 1,004,277 | -5.9 % |
| MLB2019 | 30 | 940,657 | 922,548 | 1,037,831 | -9.4 % |
| MLB2023 | 29 | 976,510 | 958,210 | 1,080,107 | -9.6 % |

## E3. Valor de la evolución

### Recetas (e3_recetas)

Decide el promedio de MODELO2023, DIV2, DIV4, DIV5, MLB2023.

| Control | Repeticiones | Control contra PG | La PG | MODELO2023 | DIV2 | DIV4 | DIV5 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recetas_al_azar | 30 | -2.37 % (-2.88 a -1.86) | no ayuda | -3.5 % | -3.3 % | -1.5 % | -2.2 % | -1.4 % |
| movimientos_al_azar | 30 | +0.09 % (-0.47 a +0.65) | no ayuda | -1.7 % | +2.1 % | +2.0 % | -1.6 % | -0.3 % |
| recocido | 30 | -12.45 % (-12.87 a -12.02) | no ayuda | -14.2 % | -15.3 % | -12.4 % | -10.8 % | -9.4 % |

### Recetas (e3_recetas_larga)

Decide el promedio de MODELO2023.

| Control | Repeticiones | Control contra PG | La PG | MODELO2023 |
| --- | --- | --- | --- | --- |
| recetas_al_azar | 10 | -1.24 % (-2.68 a +0.23) | no ayuda | -1.2 % |

### Regla de temperatura (e3_temperatura)

Decide el promedio de DIV5, MLB2016, MLB2019, MLB2023.

| Control | Repeticiones | Control contra PG | La PG | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| arboles_al_azar | 40 | +0.15 % (-0.42 a +0.71) | no ayuda | +0.9 % | +0.6 % | +0.1 % | -0.1 % | +0.1 % | +0.0 % | +0.5 % |
| ajuste | 40 | -1.67 % (-2.03 a -1.31) | no ayuda | -1.8 % | -1.4 % | -2.2 % | -1.7 % | -1.5 % | -1.6 % | -1.8 % |
| enfriamiento_original | 40 | +0.71 % (+0.35 a +1.06) | sin conclusión | -2.6 % | +0.7 % | +0.4 % | +1.0 % | +0.9 % | +0.6 % | +0.3 % |
| regla_pg_del_repositorio | 40 | +0.97 % (+0.62 a +1.32) | sin conclusión | -3.7 % | +2.0 % | +0.1 % | +1.0 % | +1.6 % | +0.8 % | +0.5 % |

### Regla de temperatura (e3_temperatura_larga)

Decide el promedio de DIV5, MLB2016, MLB2019, MLB2023.

| Control | Repeticiones | Control contra PG | La PG | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| arboles_al_azar | 15 | +0.24 % (-0.23 a +0.71) | no ayuda | +0.3 % | +0.6 % | +0.2 % | +0.2 % | +0.3 % | +0.2 % | +0.4 % |
| ajuste | 15 | -0.43 % (-0.82 a -0.03) | no ayuda | -2.3 % | -0.7 % | -0.9 % | -0.5 % | -0.3 % | -0.5 % | -0.4 % |
| enfriamiento_original | 15 | +0.93 % (+0.64 a +1.22) | sin conclusión | -3.1 % | +2.4 % | +1.8 % | +0.7 % | +0.8 % | +1.0 % | +1.2 % |
| regla_pg_del_repositorio | 15 | +0.10 % (-0.19 a +0.39) | no ayuda | -4.0 % | +3.1 % | +1.6 % | +0.0 % | +0.6 % | -0.1 % | -0.1 % |

