# R11 · Del camino de Garraf al Porxo

[Antes y después](Comparar.html) · [Registro de R10](capturas/base-r10/prueba-motor.txt) · [Registro de R11](capturas/revision-cami/prueba-motor.txt) · [Repetir las pruebas](BUILD.md)

El mapa usa la escala de 39,37 unidades de Source por metro. El registro de la [base cartográfica](geodatos/README.md) tiene un error cuadrático de 39 cm respecto a la ortofoto de 2021. Las medidas de las piezas expresan lo construido en el juego. La vegetación y las vistas desde la calle impiden certificar una reproducción exacta de cada elemento. Tampoco se ha podido confirmar una vista de 2026 de estas zonas.

## 1. Camino de Garraf

[Vista aérea](Comparar.html#01-cami) · [Desde el aparcamiento](Comparar.html#05-ombra) · [Bajada desde la placeta](Comparar.html#07-placeta)

La primera captura del jugador apunta a la franja entre las copas alineadas con Garraf y la tapia de las casas. En R10 toda la franja tenía el mismo acabado de arena que el aparcamiento. Un plátano y una encina estaban a 6 y 29 cm del eje que ahora recorre el camino. El borde de la placeta del Portal estaba cerrado por completo con la barandilla.

### Referencias del camino

- La [planta de febrero de 2009, página 164](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=164) distingue una banda peatonal entre la alineación de árboles del Carrer Garraf y los jardines del muro trasero. En el extremo de la Placeta del Portal de Santa Oliva se dibuja una escalera transversal a la barandilla que desciende hacia ese paseo. El plano corresponde al proyecto municipal y la ejecución puede diferir en medidas.
- La [vista de Street View de junio de 2024](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470243,1.893928&heading=174&pitch=-11&fov=90) identifica el acceso lateral desde la placeta, el acero rojizo, los largueros de la barandilla y los escalones. La [vista de Garraf](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.546897,1.8936587&heading=126&pitch=9&fov=100) enmarca la alineación de árboles.
- Las ortofotos ICGC de 2021 a 2025 en la caché geográfica sitúan las copas, los coches estacionados, los límites del aparcamiento y la placeta. Las copas impiden leer directamente la mayor parte del pavimento. OSM no aporta un eje peatonal aquí. El trazo entre los accesos, el despiece de losas, la altura de los muretes y el número de contrahuellas son aproximaciones.

### Medidas del modelo

La banda de 2,12 m de ancho se apoya en el terreno a lo largo de 40,65 m en planta. Las losas siguen el rumbo de la calle. Desde el aparcamiento, el paso discurre entre los árboles del aparcamiento y el murete bajo del jardín y sale a la acera junto a la placeta. El límite jugable original queda al menos a 1,78 m del eje. Se han apartado cinco encinas, un plátano y dos arbustos, conservando las alturas registradas de la alineación principal.

También se puede subir a la placeta por ocho huellas de 34 cm con contrahuellas de 13,2 cm. La última entrega al terreno salva una altura variable debido a la pendiente transversal. El remate lateral utiliza acero corten, con tres barras horizontales de metal por lado. El acceso desde Creu Reial sigue teniendo sus escalones originales.

Coordenadas en la segunda captura de referencia

- Eje del camino desde el aparcamiento (356,631), (386,615), (445,577), (493,548), (516,532), (526,518), (532,508).
- Escalinata desde la placeta (541,532), (517,543). Enlace con el eje en (510,536).
- Las 500 muestras del eje pasan por suelo de losas en el generador. El ensayo de movimiento recorre los seis tramos en ambos sentidos en GMod.

## 2. Cierre del último escalón

[Frente del peldaño](Comparar.html#02-grao) · [Bajada desde la terraza](Comparar.html#09-mirador)

El último frente de la escalera pertenecía al pavimento de la terraza. En R10 la colisión era sólida pero el material de esa cara era `TOOLS/TOOLSNODRAW`. A la altura del ojo del jugador se veía el parque por debajo de las losas. El generador asigna ahora `santa_oliva/coping` a la arista que une los dos muros y conserva ocultas las caras interiores de la malla. La escalera mantiene sus dos tramos de 10 y 11 contrahuellas, con 17,52 cm de altura media.

En Sandbox, cinco trazas a lo ancho de la última contrahuella comprueban su material. Además, `check_streets.py` proyecta las caras del BSP sobre todo el frente entre los muros, dejando 24 cm por costado para la piedra lateral y 1 mm de tolerancia al redondeo del compilador. El área sin cubrir pasa de 0,506384 m² en R10 a 0 m² en R11.

## 3. Un solo parque infantil

[Recinto desde arriba](Comparar.html#03-parc) · [Columpios](Comparar.html#11-gronxadors) · [Red y balancines](Comparar.html#12-molles)

Se revisaron las ortofotos territoriales del ICGC de 2021, 2022, 2023, 2024 y 2025 y las panorámicas municipales de la página 24 de la modificación 26 del PGOU. La colocación final da prioridad a las huellas de 2024 y 2025 y a las vistas de Vallès de marzo de 2025 tomadas [frente al recinto](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5474991,1.8937935&heading=137&pitch=-4&fov=78), [desde el norte](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5475664,1.8938696&heading=166&pitch=-2&fov=62) y [desde la zona de la red](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5474316,1.8937144&heading=140&pitch=-4&fov=90). En la panorámica municipal antigua se ven juegos que han cambiado desde entonces.

La ortofoto se registró sobre la captura 2 con la transformación de `geodatos/screenshot-registration.json`. El detalle del recinto se ajustó al muro y a las losas existentes. La posición aparente de las sombras en la ortofoto varía unos píxeles respecto al suelo. El contorno de las copas tampoco revela la posición exacta del tronco. Las coordenadas de la tabla son del modelo y no tienen precisión topográfica.

| Juego | Centro en la captura 2 | Eje de Source | Criterio |
|---|---|---:|---|
| Puente | 492, 230 | 48° | En la punta estrecha del cierre, junto a la caseta. |
| Caseta | 486, 255 | 48° | Centrada en la primera mancha cuadrada de césped. Las rampas siguen el eje NE–SO visto desde Vallès. |
| Dos columpios | 503, 285 | 48° | Detrás de la caseta, con el travesaño paralelo a Vallès. Las dos zonas de desgaste coinciden con los asientos. |
| Red | 447, 295 | −42° | En la mancha verde situada al otro lado de las losas. |
| Muelle azul | 439, 287 | 48° | Junto al cierre bajo, por delante de la red. Posición estimada. |
| Muelle rojo | 466, 313 | −42° | Entre el árbol y la red, en el lado sur. Posición estimada. |

El área interior es de 259,86 m². Un único vallado, con once tramos fijos y tres hojas móviles, rodea los seis juegos. El paso claro de 1,60 m va desde el acceso de Vallès hacia el árbol. La diferencia de tono entre el césped más amarillento y los tres sectores verdes representa el contraste visible en los vuelos de verano. El verde se prolonga bajo la copa por estimación. Las posiciones de las puertas y la anchura del paso se han interpretado a partir de las fotos.

Los dos bancos que aparecían dentro en R10 se han colocado en el paseo de Vallès, separados de ambas puertas. Los tres bancos del lado alto y la papelera siguen la dirección del cerramiento junto a la rampa. Los centros y los respaldos se han orientado tomando como guía las vistas de calle y la foto facilitada por el jugador. El número de asientos del fondo y sus separaciones no se distinguen con certeza.

Los aparatos siguen siendo estáticos. Al regenerarlos, usar `make_scans.py` para las seis huellas de `park-wear.json` y `make_playground.py` para los tramos del vallado antes de generar el VMF.

## 4. Portal y fuente de fundición

[Vista de la entrada](Comparar.html#04-portal) · [Detalle de la fuente](Comparar.html#13-font) · [Paso bajo las vigas](Comparar.html#14-pas)

La [panorámica de junio de 2024](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.54704581,1.8940277&heading=354&pitch=-11&fov=95) permite situar el poste de acabado corten y placa clara, el espejo junto al árbol, la flecha hacia la izquierda con el texto interpretado como «EXCEPTE RESIDENTS» y la placa cerámica del carrer de Santa Oliva.

La [fotografía de Enfo de enero de 2013](https://commons.wikimedia.org/wiki/File:078_Portal_de_Santa_Oliva_(Olesa).jpg) muestra de cerca los ladrillos de las jambas y los remates escalonados, la viga oscura con un perfil delgado inferior, la pilona de sección cuadrada girada y la forma en ángulo de la señal informativa. El color rojo de la señal corresponde a la vista antigua. La proporción general del arco rebajado y los tres paños se mantiene de la R5, documentada en [PORXO.md](PORXO.md).

El cristal y el espejo reflejan un paisaje dibujado de forma procedural y fijo. La sala y las mecánicas de TTT quedan pendientes. El dibujo del rótulo y sus letras son originales, las medidas de la señal, las molduras y la reja son aproximaciones. El modelo de ventana usa su mismo punto de inserción, 0,285 m a la derecha del eje y 3,095 m sobre el origen de la fachada. Las placas siguen la orientación del plano de la casa contigua y su centro se sitúa a unos 3,59 m a la derecha del eje. Cotas estimadas de 2,19 m para la señal de tráfico, 1,77 m para la excepción y 3,22 m para la placa.

Mirando desde Garraf, la fuente está junto a la jamba derecha, contra la casa clara. Es una pieza distinta de la [fuente del acceso norte](RAMPA.md). El modelo de [font_porxo.py](font_porxo.py) tiene una base estriada, pila de fundición, rejilla de cinco barras, respaldo arqueado y caño de latón. Los 1,22 m de altura y los 60 cm de ancho se estimaron comparando con la puerta. Es decorativa. El límite de movimiento se amplió 11,21 m² para poder acercarse y seguir por la acera. La pila y el respaldo tienen volúmenes de colisión independientes.

## Ideas para TTT

Estas son propuestas para una fase posterior.

- **Habitación sobre el Porxo.** Conservar el arco, las tres hojas y la reja. Construir un interior entre dos fachadas con materiales de una sola cara, oscuro y reflectante hacia la calle y transparente desde dentro. Añadir una colisión que detenga jugadores y disparos en ambos sentidos. Probar desde dos clientes que ni la silueta, ni el nombre ni las sombras del ocupante lo delatan.
- **Visibilidad y salida.** Incorporar un monitor que alterne entre dos cámaras, una del paseo de Garraf y otra del parque. Activarlo solo al usarlo. Una puerta de servicio permitiría entrar y una salida al paseo daría una segunda ruta. El servidor comprobaría el rol y la ronda antes de abrir.
- **Cajas.** Repartir cajones de fruta cerca de los comercios y cajas municipales junto a los bancos, con la misma pequeña marca pintada para reconocerlos. El servidor registraría la primera rotura de cada caja, soltaría una sola arma permitida por el modo de juego con munición limitada y repondría la caja al comenzar la siguiente ronda. Repartir los puntos de aparición entre plaza, paseo y entrada evitaría concentrar todas las armas junto al Porxo.
