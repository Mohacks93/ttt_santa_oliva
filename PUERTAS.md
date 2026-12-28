# R9 · Puertas y paseo del Parc del Porxo

[Ver los cambios desde 15 cámaras](CompararR9.html) · [Registro de R8](capturas/base-r8/prueba-motor.txt) · [Registro de R9](capturas/revision-puertas/prueba-motor.txt)

## Cómo entrar

Acércate a la puerta y apunta al tirador o al travesaño superior. Pulsa **E** con los controles predeterminados y deja libre el giro. Para cerrar, apunta a la hoja en su posición abierta y pulsa otra vez. Si te quedas en medio, la hoja puede detenerse contra el jugador. Al apartarte puede terminar el movimiento. Las tres puertas empiezan cerradas y permanecen abiertas hasta el siguiente uso.

| Entrada | Ancho de la hoja en el modelo | Captura |
| --- | ---: | --- |
| Norte | 1,78 m | [Desde Vallès](CompararR9.html#07-acces) |
| Central | 2,19 m | [Cerrada](CompararR9.html#04-porta) y [abierta](CompararR9.html#05-oberta) |
| Este | 1,63 m | [Lado del mirador](CompararR9.html#06-est) |

Las hojas son entidades `func_door_rotating` con un recorrido de 112 grados y una velocidad de 136 grados por segundo. El ángulo deja pasar el volumen de colisión del jugador en la entrada este. Los listones móviles tienen remate recto para limitar el número de planos. Los postes y los listones fijos mantienen el remate de la valla anterior. Las bisagras, el refuerzo diagonal y las manillas se generan con [puertas.py](puertas.py) y [make_playground.py](make_playground.py). No hace falta instalar Lua para abrirlas.

## Cruce de Vallès

La barrera de la R8 atravesaba la banda roja. En la R9 el contorno rodea el cruce por el norte sin retirar ningún tramo de la zona jugable anterior. El área dentro del eje del límite pasa de 4.399,98 a 4.567,56 m². La distancia mínima entre el borde del remate norte del muro y la barrera sube de 2,72 a 6,38 m. Estas medidas describen el modelo en planta.

| Prueba con la envolvente del jugador | R8 | R9 |
| --- | --- | --- |
| [Por el rojo](CompararR9.html#03-roig) | Bloqueo en la muestra 8 de 116 | 116 de 116 |
| [Diagonal del cruce](CompararR9.html#11-nord) | Bloqueo en la muestra 15 de 156 | 156 de 156 |
| Vuelta por el rojo y por la diagonal | Ambas bloqueadas | Ambas libres |
| Asfalto y lateral del cruce | Ambos bloqueados | Ambos libres |

Se conservaron el [perímetro de R8](geodatos/perimeter-r8.geojson) y el polígono georreferenciado del encargo. Solo cambia la ampliación de juego en [perimeter.geojson](geodatos/perimeter.geojson). Fuera del perímetro se sigue viendo el entorno.

## Bancos, papeleras y firmes

La [vista desde el norte](CompararR9.html#02-bancs) muestra dos bancos seguidos y un tercero más separado, de espaldas a la valla. Otros cuatro siguen la curva del muro bajo el mirador. Las dos papeleras están en los extremos del paseo. Cuatro bancos existentes adoptan el mismo modelo de listones oscuros y patas curvas. El conjunto del mapa suma 25 bancos. [Mobiliario y colisiones](mobiliari.py) · [Arbolado](vegetation.json)

El asfalto de Garraf y el cruce usa una textura de 2048 × 2048 y un mapa de normales de 1024 × 1024. La capa roja de 1024 × 1024 deja ver pequeñas zonas del árido. Se ajustaron el color de los bordillos, las losas y el hormigón. El material se genera con [make_viales.py](make_viales.py). La luz y los ajustes de vídeo influyen en el color percibido.

## Qué procede de las imágenes

La fotografía de Vallès aportada por el jugador muestra el mobiliario, el árbol junto al muro, la separación de los bancos de la valla y parte del fondo. La situación de los elementos ocultos en sombra, el número de asientos al fondo, las alturas, los herrajes y el sentido de giro son aproximaciones. El arbolado se representa con hojas. La imagen de referencia muestra ramas desnudas.

Las referencias fechadas del proyecto son [Vallès, marzo de 2025](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5477452,1.8941389&heading=179&pitch=-17&fov=105) y [Garraf, junio de 2024](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470569,1.8940626&heading=237&pitch=-16&fov=98). No se ha podido confirmar una panorámica de 2026. El [inventario de vistas](VIALES.md) identifica los demás puntos y el uso de cada fuente.

## Validación

El script temporal de [capturas](tests/capture_casas.lua) envía la orden de uso de un jugador en Sandbox. La prueba mide cada hoja cerrada, abierta desde un lado, cerrada de nuevo, abierta desde el otro lado y finalmente cerrada. Los recorridos se comprueban con trazas de la caja de colisión de 32 × 32 × 72 unidades. El registro separa las acciones del jugador de las trazas. Son pruebas locales de un solo jugador.

[Cómo repetir las pruebas](BUILD.md) · [Pendientes de medición](TODO.md)

## Resultados de la compilación instalada

| Control | Resultado |
| --- | --- |
| Juego local | 48 recorridos libres, incluidas las vueltas por las tres puertas. El jugador mantuvo su vida al interrumpir el giro. Cada hoja terminó el cierre al quedar libre. |
| Mobiliario | 100 apoyos de banco y 4 de papelera. Distancias verticales al suelo entre −12,76 y +3,16 mm. |
| Garraf | 2.664 muestras sin fallos de material. La diferencia máxima entre muestras consecutivas fue de 13,72 mm. |
| Recursos | 707 archivos del BSP idénticos a los originales. GMod cargó 132 materiales y 114 modelos sin fallos. |
| Capturas | 15 pares de 1280 × 720 con las mismas cámaras y dos estados de la puerta central. |

El BSP v20 tiene iluminación LDR y HDR. El compilador utilizó 62.982 de 65.536 planos de Source (96,1 %). VRAD avisó de subdivisiones de área nula y de la ausencia de `lights.rad`. Las herramientas tampoco encontraron `cfg/mount.cfg`. El mapa terminó las dos pasadas de luz, cargó en Sandbox y superó los controles de recursos y colisión.

El archivo `ttt_santa_oliva.bsp` ocupa 103.853.200 bytes y coincide con la copia instalada como `ttt_santa_oliva_r10.bsp`. Su SHA-256 es `0D86AB90F0E26B4FA1B7EDC3A530438DC70E3B31C39233B3252D7C6550E3D2C3`.
