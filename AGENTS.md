# Santa Oliva para Garry’s Mod

## Alcance del mapa

- Recrear el Parc del Porxo de Santa Oliva y su entorno en Olesa de Montserrat. El perímetro de juego se lee de `geodatos/perimeter.geojson`.
- Mantener la distribución, las cotas, los accesos y la escala reales. El contexto exterior continúa visualmente y se separa mediante colisión de jugador.
- La fase actual abarca el escenario físico y visual en Sandbox. Las reglas, armas y apariciones de TTT quedan para la fase de adaptación.
- Referencia cartográfica ETRS89 / UTM 31N, EPSG:25831. Origen del mundo principal E 407745, N 4600100, Z 120 m. Un metro equivale a 39,37007874 unidades de Source, con este y norte positivos.

## Flujo de trabajo

- Consultar `PROGRESS.md`, `TODO.md`, `BUILD.md`, `SOURCES.md` y `geodatos/README.md` antes de cambiar geometría.
- Mantener la geometría repetitiva en scripts y los rasgos del parque en `park-features.json`, `park-levels.json` y `park-props.json`. Consultar `FACHADAS.md` antes de editar `vegetation.json` o `street-fronts.json`. Reflejar las correcciones manuales de Hammer en los insumos para que el generador las conserve.
- Registrar la fuente y el grado de certeza al corregir cotas, fachadas, puertas, escaleras, mobiliario o vegetación. Conservar licencias y referencias con su procedencia.
- Mantener las descargas originales de Catastro en la caché local. Las capturas Google y la fototeca municipal se usan para consulta visual. Los materiales distribuidos proceden del generador local.
- Probar primero con la opción `--fast`, y validar sellado, colisiones, archivos empotrados y captura en juego antes de compilar con iluminación final.
- Reutilizar la caché geográfica antes de descargar o reprocesar. Cuando se deleguen comprobaciones, asignar consultas independientes y concretas.
