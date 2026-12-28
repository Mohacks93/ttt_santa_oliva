# R8 · Las dos entradas de Vallès y el recinto infantil

[Comparar las 15 vistas](CompararR8.html) · [Guía de las cámaras](COMPARATIVAS.md) · [Repetir la compilación](BUILD.md)

El trazo rojo de la cuarta captura indica la zona que había que reconstruir. El [perímetro verde original](geodatos/perimeter.geojson) sigue marcando hasta dónde puede llegar el jugador. La calle, las casas y el talud continúan al otro lado del límite.

## Cambios que se pueden ver en juego

| Vista | Qué pasaba en la R7 | Cómo comprobar la R8 |
| --- | --- | --- |
| [Garraf desde el Porxo](CompararR8.html#01-garraf) | El pavimento de la acera cortaba el asfalto en diagonal. Había un hueco oscuro a lo largo de la pendiente. | Baja por el centro de Garraf. Los dos bordillos siguen la calzada hasta el paso rojo. En el arranque hay una franja clara transversal y tres rejillas en el lado de la placeta. |
| [Escalera suroeste](CompararR8.html#02-escala) | La pendiente invadía el costado de los escalones y faltaba el muro de Garraf. | Entra entre las pilonas. Sube cuatro peldaños hasta el rellano y once más hasta la plaza. El nuevo muro empieza en el rellano. El del lado opuesto termina donde se abre la salida al parque. |
| [Juegos](CompararR8.html#03-jocs) | Las dos vallas del medio impedían ir directamente del columpio a los balancines. | Cruza las losas de lado a lado. Los seis juegos y los dos bancos comparten un recinto de madera. Tiene tres accesos abiertos. La puerta metálica del muro trasero es decorativa. |
| [Cruce norte](CompararR8.html#04-nord) | La pintura seguía por otra calle y la explanada se confundía con el asfalto. | Sigue la franja junto al muro hasta el cruce. Busca el pictograma, los registros, el ceda el paso, la isleta y los tres aparcabicis junto al muro ajardinado. |

## Referencia visual de Google Maps

Las fechas indican las panorámicas visibles al hacer la revisión. Google puede seleccionar otras al volver a abrir estos enlaces. No se pudo confirmar una vista de calle de 2026 de estos puntos.

- **Marzo de 2025, Vallès.** El [frente de la escalera](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5469462,1.8933947&heading=94&pitch=-3&fov=89) permite contar los tramos y ubicar los bolardos. Las vistas [hacia los columpios](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5474991,1.8937935&heading=135&pitch=0&fov=66) y [desde la alineación de árboles](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5474316,1.8937144&heading=62&pitch=2&fov=63) muestran parte de la valla y el camino. La aclaración del jugador confirma que el recinto es único.
- **Marzo de 2025, extremo norte.** Se contrastaron la [subida](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5476345,1.8939457&heading=38&pitch=-10&fov=90), el [giro del muro](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5476942,1.8940365&heading=110&pitch=-12&fov=103), la [entrada al paseo](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5477452,1.8941389&heading=179&pitch=-17&fov=105) y la [bifurcación](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5477452,1.8941389&heading=56&pitch=-14&fov=99). La isleta se sitúa con ayuda de la vista cenital aportada.
- **Junio de 2024, Garraf.** La [salida desde el Porxo](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470569,1.8940626&heading=237&pitch=-16&fov=98), la [cuesta](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470243,1.893928&heading=246&pitch=-13&fov=89), el [borde del aparcamiento](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.546897,1.8936587&heading=244&pitch=-9&fov=94) y el [lateral de la escalera](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5468536,1.8935179&heading=341&pitch=-5&fov=89) orientan la forma de los bordillos, los cambios de pavimento y el árbol inclinado.

## Medidas del modelo y margen de incertidumbre

Se conserva la escala métrica del proyecto. En el modelo hay de 4,06 a 4,71 m entre ejes de bordillo en las 87 secciones comprobadas del Garraf. Los bordillos alcanzan 9,1 cm y bajan a ras del paso. Las contrahuellas de la escalera suroeste miden de media 14,07 cm. La valla delimita 268,22 m². El sendero interior mide unos 95 cm de ancho. Las tres entradas dejan entre 1,72 y 2,28 m entre postes.

Son dimensiones de la reconstrucción. Las fotos y la cartografía permiten situar los elementos, pero carecemos de una medición de campo de los radios de giro, los huecos de la valla, las cotas de cada peldaño y la posición exacta del mobiliario. El color de los acabados y la forma de las copas también son aproximaciones. El entorno lejano tiene menos detalle que la zona jugable.

## Archivos de trabajo

- [viales.py](viales.py) traza la calzada, las aceras, los alcorques y la pintura antes de aplicar las vías de OpenStreetMap. [generate_map.py](generate_map.py) recorta cada acabado contra los planos inclinados del terreno. En [park-levels.json](park-levels.json) se desplazaron dos puntos de triangulación junto al Porxo, interpolando su elevación en la superficie anterior para evitar que una arista rozara el bordillo.
- [make_viales.py](make_viales.py) genera el asfalto, los pavimentos, la pintura, las rejillas, las señales, la puerta de mantenimiento, los palmitos y los paneles de madera. [escalera_sw.py](escalera_sw.py) crea el despiece de granito, las bandas antideslizantes, las pilonas, la tapa de registro y el árbol.
- [park-features.json](park-features.json) contiene la planta común del césped y el trazado de los cierres. [make_playground.py](make_playground.py) genera las once secciones de valla y sus puertas. La colisión sigue los tramos exteriores. No hay barrera en el sendero.

## Qué comprueban las pruebas

El comparador alterna [R7](capturas/base-r7/prueba-motor.txt) y [R8](capturas/revision-viales/prueba-motor.txt) usando los mismos encuadres de 1280 × 720. Las cuatro primeras cámaras siguen el orden de las capturas del jugador. La tercera permite ver el recinto desde arriba sin que la fila de árboles oculte la valla.

[El ensayo en Sandbox](tests/capture_casas.lua) desplaza una caja de 32 × 32 × 72 unidades sobre el suelo, con un escalón máximo de 17,9 unidades. En la R7 el trayecto entre juegos se bloqueaba en la muestra 8 de 60 al ir y en la 21 de 60 al volver. Las etiquetas para localizar el recorrido en ambos registros son `jocs_unit` y `jocs_tornada`. El ensayo también toma muestras verticales en tres líneas de Garraf, comprueba los cuatro apoyos de cada banco y verifica el paso bajo el Porxo.

[La prueba de geometría](check_streets.py) lee las caras de la calzada directamente del BSP. Comprueba el asfalto y el paso rojo desde 38 cm por dentro de los ejes de bordillo. Admite medio milímetro de redondeo por arista y excluye la base que queda 22 mm por debajo de la rasante. Así se detectan cortes más estrechos que el jugador. [La prueba de cotas](check_levels.py) compara el BSP con el terreno virtual. Estas comprobaciones miden la reproducción del modelo dentro del juego. Para comprobar las dimensiones reales harían falta medidas sobre el terreno.

## Resultados de la compilación final

| Prueba | Resultado |
| --- | --- |
| Recorridos de Sandbox | 32 de 32 libres. El cruce entre juegos completó 60 de 60 muestras en cada sentido. La escalera se puede subir por el centro, girar hacia el parque y recorrer en sentido inverso. |
| Garraf | 2.664 muestras válidas de asfalto. La mayor variación de altura entre muestras consecutivas fue de 13,72 mm. Se comprobaron 186,69 m² de caras interiores de la calzada sin huecos detectables con la tolerancia indicada. |
| Colisiones y elevación | Paso libre por el Porxo y siete barreras detectadas. En las 13 cotas de control la diferencia máxima del BSP respecto a la malla fue de 1,1 mm. |
| Bancos | 72 apoyos en 18 bancos, de 12,76 mm bajo el suelo a 3,16 mm sobre él. |
| Recursos | 691 archivos empotrados idénticos a los originales. GMod cargó 127 materiales y 112 modelos sin errores de recurso. Se verificaron ambas iluminaciones, LDR y HDR. |
| Comparador | 15 pares de capturas a 1280 × 720, con idéntica cámara en cada par. |

La prueba se hizo en Sandbox local sin complementos. Las pruebas de colisión utilizan trazas automáticas. Queda por probar el mapa con varios jugadores. El compilador utilizó 59.738 de los 65.536 planos de Source. Para ampliar el entorno conviene seguir empleando modelos para los detalles pequeños. VRAD avisó de parches de área nula y de la ausencia del archivo opcional `lights.rad` en la carpeta de herramientas. Ambas pasadas de luz finalizaron y se revisaron las capturas en juego.

El archivo de esta revisión ocupa 98.683.508 bytes. La copia instalada como `ttt_santa_oliva_r8.bsp` y el BSP del repositorio tienen el mismo SHA-256.

```text
22165670B430419F88DB18A42C173D56A8A4016A6B5BE1EF04B6A4905DECFE96
```
