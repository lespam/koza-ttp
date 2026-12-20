# Auditoría de UX y completitud de Koza-TTP

Fecha: 19 de diciembre de 2026. Pedida por Les.
Sitio: https://koza-ttp.lesliedickinson.dev

Esta auditoría revisa el sitio en vivo y el código de `main` (`1531090`).
Se entrega un hallazgo a la vez, en orden de impacto.

## Estado general

- Las 7 páginas principales cargan en menos de 1.5 segundos.
- La letra Atkinson Hyperlegible Next de 18 px ya está en todo el sitio.
- La cabecera tiene 4 enlaces y una salida al sitio principal (auditoría del 14 de noviembre).

## Hallazgo 1. Un enlace dejaba la pantalla en blanco casi 4 minutos (resuelto)

- **Qué pasaba:** `/pt/?ejecutar=true` llevaba a `/pt/demo/tesis/?ejecutar=true`.
  Esa página corría el algoritmo de la tesis en el servidor antes de mostrar algo.
  Tardó 3 minutos 47 segundos, sin aviso de espera.
- **Por qué importa:** casi todas las personas cierran una página que no responde en 10 segundos.
  Además, cada visita ponía a trabajar el servidor varios minutos.
- **Qué se hizo (19 y 20 de diciembre):** el sitio pasó a GitHub Pages (sitio estático).
  - El sitio estático tiene 675 páginas y 0 enlaces internos rotos.
  - El dominio usa HTTPS con certificado de Let's Encrypt.
  - El enlace viejo ahora abre la portada en portugués al instante.
  - La VM de Azure ya no recibe visitas.

## Hallazgo 2. La portada muestra un resultado viejo y esconde el mejor (en curso)

- **Qué pasa:** la portada dice "13 % menos viaje que elegir calendarios al azar, en pruebas preliminares".
  Esa cifra es del 8 de noviembre (algoritmo por bloques).
  El mejor resultado es del 15 de noviembre: 11 % menos viaje que el calendario oficial de la MLB 2023,
  y 26 % menos que el calendario al azar del inicio. Solo aparece en "Temporada 2023".
- **Por qué importa:**
  - "Mejor que el calendario oficial de la MLB" se entiende sin saber de algoritmos.
  - La portada compara contra el azar y la página 2023 contra el calendario oficial.
    Leídas juntas, las cifras parecen contradecirse.
- **Causa:** `tesis/templates/tesis/inicio.html` (líneas 13 y 91) lee `motor.mejorado`
  en vez de `motor.turnos` de `project/estado_motor.py`.
- **Propuesta:** decir primero la cifra contra el calendario oficial, después la del azar,
  y enlazar a "Temporada 2023".

## Hallazgos pendientes de revisar a detalle

3. Faltan las páginas del funnel de 4 niveles (Conocer, Aprender, Trabajar; registro; mentoría; auditoría).
4. La Guía de 5 pasos mostraba el paso 1 como "hecho" a una persona nueva.
   El sitio estático ya no incluye la Guía; falta decidir si regresa.
5. El enlace "Contacto" usa `#contact`; el diseño nuevo del sitio principal usa `#contacto`.
