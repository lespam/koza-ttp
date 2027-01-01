# Qué hacen las reglas de temperatura

Lo escribe `python -m experimentos.reglas_aprendidas`. Se agregó después de ver los resultados. Una regla cambia si su temperatura baja a menos de 80 % o sube a más de 125 %.

## E3: 40 entrenamientos por método

| La temperatura | Evolucionadas | Al azar |
| --- | --- | --- |
| Casi constante | 11 | 9 |
| Sube si se aceptan más cambios, sin mirar el avance | 10 | 16 |
| Baja si se aceptan más cambios, sin mirar el avance | 8 | 5 |
| Enfría: baja conforme avanza la corrida | 8 | 7 |
| Sube conforme avanza la corrida | 3 | 3 |
| Símbolos de la regla (mediana) | 10 | 7 |

Evolucionadas, las más cortas. Casi constante:

- `0.288 × (aceptados + 947)`: 273 millas a media corrida
- `0.617 ÷ mín(0.617 ÷ aceptados, 0.001)`: 617 millas a media corrida
- `e^(−e^(−aceptados)) × 0.058 × 19,076`: 421 millas a media corrida

Evolucionadas, las más cortas. Sube si se aceptan más cambios, sin mirar el avance:

- `13,966 × aceptados`: 566 millas a media corrida
- `aceptados × 11,262`: 383 millas a media corrida
- `(14,160 − aceptados) × mín(aceptados, 0.135)`: 551 millas a media corrida

Al azar, las más cortas. Casi constante:

- `0.015 × 22,002`: 330 millas a media corrida
- `10,592 × 0.034`: 360 millas a media corrida
- `636 − (aceptados + 0.72)`: 635 millas a media corrida

Al azar, las más cortas. Sube si se aceptan más cambios, sin mirar el avance:

- `11,014 × aceptados`: 369 millas a media corrida
- `aceptados × 11,996`: 425 millas a media corrida
- `aceptados × 12,334`: 447 millas a media corrida

## E6: la temperatura en los tres mejores grupos de fórmulas de la repetición

| Entrenamiento | Temperatura | Cambios aceptados | Al 10 % de la corrida | Al 90 % |
| --- | --- | --- | --- | --- |
| 325 | `9,648 × máx(aceptados, 0.036) ÷ (avance + 0.615)` | 1.7 % | 486 millas | 229 millas |
| 335 | `360.6 − mín(0.04152, 291.4)` | 2.3 % | 361 millas | 361 millas |
| 336 | `2.603 ÷ mín(e^(−aceptados), mín(aceptados, 1.447) × avance ÷ e^(−aceptados))` | 2.7 % | 936 millas | 104 millas |

El barrido de E2 escogió, para el algoritmo completo, una temperatura que baja de 600 a 200 millas: 538 al 10 % de la corrida y 223 al 90 %.
