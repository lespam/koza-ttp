# Comprobaciones agregadas después de ver resultados

La sección 11 de [PLAN.md](../PLAN.md) las explica. Se reportan aparte, porque no estaban en el plan. Las tablas muestran cuánto empeora el costo contra el algoritmo completo.

## A. El mismo tiempo de cálculo

| Variante | Repeticiones | 10 equipos o más | La pieza | DIV1 | DIV2 | DIV4 | DIV5 | MLB2016 | MLB2019 | MLB2023 | Tiempo contra el completo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sin_kempe | 30 | +0.74 % (+0.49 a +0.99) | no ayuda | +0.1 % | +0.1 % | +1.0 % | +0.6 % | +0.4 % | +0.5 % | +1.8 % | +2.9 % |
| sin_turnos | 30 | -0.09 % (-0.36 a +0.18) | no ayuda | -1.9 % | -0.4 % | +0.1 % | -0.5 % | -0.0 % | -0.2 % | +0.5 % | +0.8 % |
| sin_sede | 30 | +0.81 % (+0.60 a +1.02) | sin conclusión | +0.4 % | +0.1 % | +1.0 % | +1.1 % | +1.1 % | +0.9 % | +0.7 % | -0.7 % |
| sin_equipos | 30 | +2.44 % (+2.19 a +2.68) | ayuda | -0.1 % | +3.1 % | +2.0 % | +1.7 % | +2.2 % | +2.2 % | +3.4 % | +2.4 % |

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
