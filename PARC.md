# El parque en R6

[Comparar en el juego](CompararR6.html) · [Prueba del motor](capturas/revision-parc/prueba-motor.txt) · [Fuentes](SOURCES.md)

## Fecha y alcance

En diciembre de 2026 se revisó el historial de Street View disponible en los puntos de observación de Vallès y Garraf. Las panorámicas más recientes que encontramos allí eran de marzo de 2025 y junio de 2024, respectivamente. El [reportaje municipal de la fiesta de junio de 2026](https://www.olesademontserrat.cat/article/olesa-festa-santa-oliva-2026) aporta contexto del lugar. Las imágenes de fiesta no permiten verificar el equipamiento permanente de todo el parque. Se ha omitido la decoración temporal.

| Observación | Interpretación en el mapa | Incertidumbre |
|---|---|---|
| [Juegos desde Vallès](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5474991,1.8937935&heading=137&pitch=-4&fov=100) | Caseta verde con presas, puente, dos columpios y cierre de tablas de cabeza redondeada. | Perfil posterior de la caseta, alturas y distancia entre aparatos. |
| [Recinto central](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5474316,1.8937144&heading=140&pitch=-4&fov=100) | Red vertical, dos juegos de muelle y separación entre los dos recintos. | Silueta de los coches, contorno del desgaste y posición de los accesos. |
| [Bancos y paseo](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.54723135,1.8935081&heading=96&pitch=-6&fov=100) | Parejas de asientos, arbolado joven, farolas curvas con disco, tierra junto al murete. | Posición de cada pata, diámetro y variedad de los árboles. |
| [Garraf](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.546897,1.8936587&heading=18&pitch=-4&fov=100) y [cruce del Porxo](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.54704581,1.8940277&heading=288&pitch=-4&fov=100) | Tablero verde junto al acceso, espejo y señal junto a la esquina. | El texto del panel es una recreación y el espejo es estático. |

Las vistas enlazadas se abren cerca de la posición consultada. El servicio puede mostrar imágenes posteriores. El mapa conserva las coordenadas métricas de los datos de partida. Los ajustes del mobiliario son interpretaciones visuales, sin levantamiento topográfico de los objetos.

## Bancos, accesos y colisiones

Cada banco del parque tiene en [park-props.json](park-props.json) dos puntos de alineación en `axis` y un punto frente al asiento en `faces`. El generador transforma los puntos a coordenadas locales y elige cuál de los dos sentidos debe tener el respaldo. Así se puede rectificar una pareja de bancos sin recalcular sus ángulos manualmente. El control de escena compara esos datos con el VMF, mide las separaciones entre los 15 ejes y comprueba la distancia a los troncos. Incluye cuatro bancos de la placeta en las pruebas de separación.

Los once tramos de valla se construyen a la longitud y pendiente de cada segmento. El remate redondeado y el cuerpo de cada tabla forman una pieza. Las vallas pasan de 43.692 triángulos en la primera prueba a 23.068. La veta se orienta a lo largo de la pieza con un desfase diferente en cada una. Los bancos incorporan cantos biselados y 24 fijaciones por unidad.

La caseta tiene dos aberturas circulares y presas con volumen que siguen la inclinación de las rampas. La entrada norte se ensanchó y la caseta se desplazó hacia dentro tras detectar un choque con su extremo. El mismo recorrido diagonal de 39 muestras se repitió después del ajuste. El mapa prueba también los pasos central y este. Los juegos son objetos estáticos con volúmenes de colisión simplificados.

## Suelo y vegetación

- El césped mezcla dos escaneos y una capa de detalle a distinta escala. Las texturas de césped, arena y mampostería tienen 2048 × 2048 píxeles. La pista, el pavimento, la madera, las cortezas y el asfalto utilizan 1024 × 1024. Cinco mapas de normales añaden relieve en la iluminación. Los archivos VTF incluyen niveles de detalle hasta 1 × 1.
- Se distribuyeron 228 matas de hierba con hojas modeladas fuera de caminos y manchas de desgaste. El degradado de cada hoja va desde la raíz hasta la punta. En las [seis zonas de desgaste](park-wear.json) se mezcla el césped con la tierra sin perder la alineación con el resto del prado. El columpio deja dos huellas. Se ha estimado la forma del desgaste.
- En Vallès, la franja de tierra tiene prioridad sobre el pavimento bajo los trece troncos. El revoco de la terraza sigue el perfil de la coronación del muro y la hiedra se apoya en su cara exterior.
- Siete formas de árbol tienen tronco, arranque de las raíces y ramas modeladas. Cada copa nueva distribuye 357 brotes en varias direcciones. Las hojas se recortan mediante máscaras alfa sobre pequeñas superficies curvadas. Los niveles de detalle de las hojas compensan la pérdida de densidad al alejarse de la copa. Catorce alturas individuales se ajustaron a los controles LiDAR. El recuento de 84 árboles incluye el entorno exterior a la zona jugable.

La lista de [archivos de origen](scans.json) contiene procedencia y huellas SHA-256. Los materiales se generan con [make_scans.py](make_scans.py), la vegetación con [make_canopies.py](make_canopies.py) y el mobiliario con [make_playground.py](make_playground.py). Las instrucciones completas están en [BUILD.md](BUILD.md).
