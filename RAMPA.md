# R10 · Las tres correcciones de Vallès

[Comparar en GMod](CompararR10.html) · [Prueba de la R9](capturas/base-r9/prueba-motor.txt) · [Prueba de la R10](capturas/revision-rampa/prueba-motor.txt) · [Repetir las pruebas](BUILD.md)

Las tres primeras cámaras siguen el orden de las capturas del jugador. Las demás permiten mirar detrás del cierre de la casa, recorrer la rampa en ambos sentidos y acercarse al caño de la fuente.

## 1. La escalera pertenece al patio

La [vista desde el sur](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.54704,1.893403&heading=321&pitch=2&fov=58) permite seguir la barandilla hasta la puerta lateral. La [vista frontal](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5471309,1.8934208&heading=295&pitch=2&fov=95) muestra tres ventanas en la fachada que da a la calle.

En la R9 la escalera sobresalía por delante de la casa y un macizo tapaba la puerta. En [el patio de la R10](CompararR10.html#04-pati) el tramo inferior llega a un rellano, gira y sigue junto al muro de hormigón. Se ven la puerta con reja, el aplique, los pasamanos, las macetas y la celosía cerámica. La acera discurre por delante del zócalo blanco y la pantalla oscura.

Los 10 peldaños inferiores y los 12 superiores son una estimación a partir de las vistas parciales. El patio privado forma parte del decorado. La prueba de paso sigue la acera, que queda en el lado jugable.

## 2. Del paseo de los juegos a la terraza

En la R9 los dos muros se unían por ambos extremos y encerraban una cuña de terreno. La [vista desde Vallès](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5475664,1.8938696&heading=115&pitch=2&fov=54) muestra el acceso inferior entre muros, la papelera y el arbolado. En la R10 los dos perfiles dejan una [entrada a ras del paseo](CompararR10.html#06-entrada) y una [salida a la terraza](CompararR10.html#08-sortida). Se desplazaron algunos troncos y se estrecharon las copas más próximas.

| Magnitud en el modelo | Valor |
|---|---:|
| Longitud sobre el eje en planta | 22,17 m |
| Cota inferior sobre el origen local | 3,71 m |
| Cota superior sobre el origen local | 6,52 m |
| Desnivel | 2,81 m |
| Pendiente media | 12,7 % |
| Ancho libre mínimo calculado | 2,03 m |

Se emparejan cinco secciones de los muros en [park-levels.json](park-levels.json) y se comprueba la pendiente en 257 puntos. Las cotas del terreno y la ortofoto del ICGC ayudan a encajar los extremos. La copa de los árboles oculta parte del trazado y las medidas de la tabla describen la reconstrucción.

## 3. La fuente del Mestre Joan Llongueras

La posición procede del [nodo 11107035670 de OpenStreetMap](https://www.openstreetmap.org/node/11107035670), en 41,5476180° N, 1,8941732° E. La [panorámica del acceso](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5477452,1.8941389&heading=174&pitch=-6&fov=31) ayuda a orientar la fuente y el banco.

La [fuente](CompararR10.html#11-aigua) consta de una columna de acero de 1,05 m, un caño con pulsador y una rejilla en espiga con un borde húmedo. El desagüe sigue la pendiente de las baldosas. El caño es decorativo y no emite agua. La altura, el detalle de los herrajes y las distancias al mobiliario se estimaron visualmente.

El [conjunto de la entrada](CompararR10.html#14-cruilla) incluye el banco de listones, dos farolas, señales, un armario de servicio y tres aparcabicis sobre el pavimento. El panel tiene un esquema propio del parque porque la referencia no permite leer el original.

## Cómo se verificó el paso

Se repitieron los mismos recorridos con la envolvente del jugador en Sandbox. El script de prueba usa trazas de 32 × 32 × 72 unidades Source y toma muestras a intervalos de hasta tres unidades. La galería muestra los resultados de ambos registros.

| Recorrido | R9 | R10 |
|---|---:|---:|
| Cinco secciones de la rampa en dos sentidos | 4 de 10 | 10 de 10 |
| Acceso desde el cruce y paseo junto a la fuente | 2 de 3 | 3 de 3 |
| Acera de la casa | 1 de 1 | 1 de 1 |

Las cuatro panorámicas consultadas eran de **marzo de 2025**. No se pudo confirmar una vista posterior para estos puntos. Los enlaces por coordenadas pueden cambiar cuando Google actualice la cobertura. Los materiales y las mallas se generan localmente. [Procedencia de las referencias](SOURCES.md).
