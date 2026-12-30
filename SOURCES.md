# Fuentes de Santa Oliva

## Referencias de la R11

Las cuatro vistas del jugador delimitan los cambios. [CAMI.md](CAMI.md) enlaza las referencias de Google Street View de junio de 2024 en Garraf y marzo de 2025 en Vallès, la planta municipal de febrero de 2009, las ortofotos del ICGC y una vista histórica del Portal. La cobertura varía por calle. Los enlaces por coordenadas pueden abrir panorámicas posteriores.

Las fotografías sirven para situar las piezas y estimar sus proporciones. La fuente, las letras, los carteles, la ornamentación de hierro y los reflejos son dibujos y mallas propios. Las ortofotos y las panorámicas de Google quedan fuera de los materiales del juego.

## Referencias de la R10

Las tres capturas del jugador localizaron la casa del carrer Vallès, la rampa del paseo y la entrada del carrer del Mestre Joan Llongueras. Las [cuatro vistas de Street View](RAMPA.md) consultadas corresponden a marzo de 2025. El enlace por coordenadas puede abrir una toma posterior. Las imágenes se usaron para interpretación visual y quedan fuera del BSP y del repositorio.

La posición de la fuente se obtuvo del [nodo 11107035670 de OpenStreetMap](https://www.openstreetmap.org/node/11107035670), © [colaboradores de OpenStreetMap](https://www.openstreetmap.org/copyright), ODbL. La geometría del patio, la grifería, la rejilla y el dibujo del panel proceden de los generadores del proyecto. La rampa emplea la base cartográfica y las [cotas del ICGC](geodatos/README.md) con ajuste visual en los tramos ocultos por los árboles.

## Referencias de la R9

Las dos capturas de GMod del jugador sitúan el espacio vacío bajo el mirador y el punto de bloqueo en el paso rojo. La fotografía aportada de Vallès orienta la disposición de los bancos de listones, las papeleras, la valla y los árboles. La foto no incluye una fecha verificable. Se han reutilizado las [referencias de calle documentadas en R8](VIALES.md). No se distribuye la imagen de Maps.

El mobiliario de [mobiliari.py](mobiliari.py) usa una variación de color del escaneo de madera CC0 de Poly Haven que consta en [scans.json](scans.json). Los herrajes, las puertas y las nuevas superficies de la carretera proceden de los generadores locales. [Criterios y estimaciones](PUERTAS.md).

## Referencias de la R8

Las cuatro capturas que envió el jugador corresponden al encuentro de Garraf con el Porxo, la escalinata de Vallès, la zona infantil y el cruce al norte del parque. La indicación de que los juegos comparten recinto aclara una parte que los árboles ocultan desde la calle. [Vistas fechadas, decisiones y límites](VIALES.md).

Las panorámicas de Street View de marzo de 2025 y junio de 2024 se usaron como referencia visual. Las imágenes del comparador son capturas de Garry’s Mod. Los materiales y modelos de esta revisión se generan con [make_viales.py](make_viales.py), [escalera_sw.py](escalera_sw.py) y [make_playground.py](make_playground.py). Las superficies reutilizan los mapas de normales del inventario de [escaneos](scans.json).

## Referencias de la R7

- Las dos capturas de GMod facilitadas por el jugador identifican el estrechamiento de Vallès y el terreno bajo el olivo. La primera orienta la corrección del límite en [el GeoJSON del mapa](geodatos/perimeter.geojson).
- Se consultaron las panorámicas de [la curva de Vallès](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5476942,1.8940365&heading=151&pitch=-5&fov=90) y [el arranque del paseo](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5477452,1.8941389&heading=186&pitch=-6&fov=90), fechadas en marzo de 2025, para ubicar la pintura, los bancos, el murete y los óculos.
- Se contrastó el jardín de la capilla desde [Garraf](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470243,1.893928&heading=39&pitch=7&fov=90) y [la entrada de Santa Oliva](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470569,1.8940626&heading=311&pitch=7&fov=95), ambas de junio de 2024. [Alcance de las estimaciones](ACCESOS.md).
- Las mallas y texturas nuevas se crean con `make_accesos.py`, `make_canopies.py`, `make_facades.py`, `make_jardineria.py` y `make_senyals.py`. Se reutilizan también los materiales y normales del inventario de escaneos [scans.json](scans.json). Los gráficos de las señales se dibujan mediante geometría y color. No se incluyen imágenes de Street View en el juego.

## Alcance e inspección del lugar

- Las tres capturas del encargo corresponden al Parc del Porxo de Santa Oliva, en Olesa de Montserrat. La primera aporta el trazo verde que delimita el área explorable. La segunda permite identificar los bordes de los parterres y los recorridos. La tercera orienta las calles exteriores y el paisaje. Las capturas son referencias visuales y quedan fuera de los materiales del mapa. [Localización en Google Maps](https://www.google.com/maps/search/?api=1&query=Parc+del+Porxo+de+Santa+Oliva+Olesa+de+Montserrat) · [Condiciones de uso de Google para Maps y Street View](https://about.google/brand-resource-center/products-and-services/geo-guidelines/)
- Se consultaron directamente la vista satélite, el modo globo 3D y Street View. En Carrer Vallès, la imagen de marzo de 2025 muestra el murete bajo de mampostería marrón con remate claro, los bancos oscuros, las farolas y el terraplén con cañaveral al norte. En Carrer del Garraf, las vistas de junio de 2024 y julio de 2022 permiten estudiar la pérgola, la barandilla gris, la escalera y la silueta de la sierra. [Entorno del parque en Google Maps](https://www.google.com/maps/search/?api=1&query=Parc+del+Porxo+de+Santa+Oliva+Olesa+de+Montserrat)
- La búsqueda pública de Mapillary no localizó una secuencia identificable para este tramo. La documentación municipal y las fotos de Commons amplían la referencia del parque y del portal. [Visor de Mapillary centrado en Santa Oliva](https://www.mapillary.com/app/?lat=41.5471&lng=1.8938&z=17)

## Plantas, secciones y fotografías municipales

El expediente de la modificación puntual 26 del PGOU contiene fotografías del parque urbanizado y dos series de planos históricos. La copia de consulta y los recortes de trabajo se conservan en `work/references`. El expediente mezcla documentación municipal e imágenes de distinta procedencia. Se consultó como referencia y se enlaza aquí para localizar las páginas originales.

| Páginas del PDF | Fecha | Observaciones |
|---|---|---|
| 24–25 | Expediente de 2019 | La panorámica separa los prados con cercas de madera baja, los pasos diagonales claros, la explanada de arena y la pista circular. En el paseo alto se ven losas rosa grisáceo, muretes de piedra con remate claro y una cubierta plana de listones marrones sobre postes metálicos gris claro. El cruce de Creu Reial muestra bandas de adoquín oscuro y rojo, bancos, tres peldaños y una medianera con hiedra. [Fotos del expediente](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=24) |
| 37 | Expediente de 2019 | Perspectiva de la placeta elevada junto al portal y Creu Reial. Se aprecian el frente de acero de tono óxido, la barandilla de metal, los bolardos y el pavimento escalonado. [Vista de la placeta](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=37) |
| 153–155 | Septiembre de 1996 | Propuesta de ordenación a 1:500, planta a 1:200 y seis secciones a 1:200. Las secciones permiten distinguir terraplenes, plataformas y muros. Los planos de propuesta se contrastaron con el satélite y las fotos para reconocer los rasgos construidos. [Planta de ordenación](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=154) · [Secciones](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=155) |
| 159–164 | Febrero de 2009 | Emplazamiento, topográfico y planta general de los alrededores. La ampliación muestra el conjunto de la pérgola y las escaleras junto al muro curvo, la pista y el ámbito de la placeta. Las cotas del plano se usan para desniveles relativos hasta contrastar el datum con el MDT. [Planta general de 2009](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=163) · [Ampliación](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=164) |

La [ficha de rasantes y escaleras](COTAS.md) describe cómo se interpretan los trazos de la planta, cómo se reparten las alturas medidas en el MDT y qué detalles se han estimado a partir de las fotos.

## Referencias por fachada

La [ficha de fachadas y vegetación](FACHADAS.md) enlaza las vistas consultadas de Santa Oliva, Creu Reial, Garraf y Vallès, indica sus fechas y separa los detalles observados de los estimados. Los recursos de la R3 son mallas SMD y texturas generadas por los scripts del proyecto. Las fotos externas permanecen como referencias de consulta.

## Arquitectura y contraste temporal

- Los inventarios patrimoniales sitúan la capilla sobre el paso a nivel de calle. El paso está adintelado y tiene vigas negras a la vista. En la cara de ladrillo hay un arco de descarga cerrado sobre el dintel y una escalera exterior de piedra con barandilla de hierro. En la otra cara se distinguen el balcón de forja frente al ventanal, el revestimiento claro y las jambas de mampostería y ladrillo. [Ficha de la Diputació de Barcelona](https://patrimonicultural.diba.cat/index.php/element/portal-i-capella-de-santa-oliva) · [Inventario fotográfico de Pobles de Catalunya, 2006 y 2019](https://www.poblesdecatalunya.cat/element.php?e=527)
- Las visitas de Turisme d'Olesa documentan el portal y Cal Puigjaner. La fachada de Cal Puigjaner se contrasta con referencias posteriores a su rehabilitación de 2021. El reportaje municipal de 2026 permite comprobar el estado reciente del portal y observar el parque, teniendo en cuenta las instalaciones temporales de las fiestas. [Visitas virtuales](https://www.turismeolesademontserrat.cat/ca/visitar/visites-virtuals) · [Fiestas de Santa Oliva de 2026](https://www.olesademontserrat.cat/article/olesa-festa-santa-oliva-2026)
- Se consultaron el registro de los restos de la muralla y el inventario de las piedras de molino para distinguir el mobiliario y la obra histórica locales. [Muralla de Olesa](https://patrimonicultural.diba.cat/index.php/print/pdf/node/55586) · [Piedras de molino](https://patrimonicultural.diba.cat/index.php/print/pdf/node/55587)
- Las fotografías de Pobles de Catalunya, las fotos de prensa y el vídeo municipal se usan como referencia visual. Pobles de Catalunya exige consentimiento expreso para reproducir sus imágenes. [Aviso al pie de la ficha del portal](https://www.poblesdecatalunya.cat/element.php?e=527)

## Fotografías de Wikimedia Commons

Cada enlace lleva a la ficha original. Las fotografías originales conservadas como referencia bajo `references/commons/` se distribuyen con la licencia [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) y su autoría. Son fotografías de consulta, independientes de los materiales en el juego.

| Archivo de referencia | Autor | Fecha | Ficha original |
|---|---|---|---|
| `portal-cara-exterior.jpg` | Enfo | 27 de enero de 2013 | [078 Portal de Santa Oliva](https://commons.wikimedia.org/wiki/File:078_Portal_de_Santa_Oliva_(Olesa).jpg) |
| `portal-cara-posterior.jpg` | Enfo | 27 de enero de 2013 | [080 Portal de Santa Oliva, vista posterior](https://commons.wikimedia.org/wiki/File:080_Portal_de_Santa_Oliva_(Olesa),_vista_posterior.jpg) |
| `fachadas-carrer-santa-oliva.jpg` | Enfo | 27 de enero de 2013 | [081 Cases al c. Santa Oliva, 57–67](https://commons.wikimedia.org/wiki/File:081_Cases_al_c._Santa_Oliva,_57-67_(Olesa).jpg) |
| `cal-puigjaner-2013.jpg` | Enfo | 27 de enero de 2013 | [091 Cal Puigjaner, c. Creu Reial 18](https://commons.wikimedia.org/wiki/File:091_Cal_Puigjaner,_c._Creu_Reial_18_(Olesa).jpg) |

## Datos geográficos

Véase también la atribución y metadatos de los archivos geográficos del proyecto. [Descargas ICGC](https://visors.icgc.cat/appdownloads/) · [Atribución y licencia ODbL de OpenStreetMap](https://www.openstreetmap.org/copyright)

## Contraste visual del Porxo en la R5

Las dos fotografías de Enfo documentan los pilares, el paso, la fábrica posterior y la escalera. Para la parte alta del frente de Garraf se consultó la galería de [Pobles de Catalunya](https://www.poblesdecatalunya.cat/element.php?e=527). La vista 3 de la página 25 del PDF municipal guía la placeta, incluida la orientación de las señales. Las fechas y los ángulos de las fuentes difieren. [Criterios de reconstrucción](PORXO.md)

El vidrio, la placa, el ladrillo, el revoco, la piedra y el desgaste se generan con código local en `make_porxo.py`. No se han extraído texturas de las fotografías.


## R6 · Recintos, vegetación y materiales

La [ficha del parque](PARC.md) reúne los puntos de observación de Street View, las fechas, el contexto municipal de junio de 2026 y la incertidumbre de cada ajuste. Las panorámicas se usaron como referencia visual. Las mallas y los carteles se generaron localmente.

Los siguientes escaneos se obtuvieron de Poly Haven bajo [CC0](https://polyhaven.com/license). El [inventario de descargas](scans.json) identifica autoría, archivos y huellas SHA-256. Se ajustaron color, contraste, oclusión, detalle y relieve según el uso. El BSP distribuye los materiales convertidos a Source.

| Escaneo | Autoría |
|---|---|
| [Grass Ground](https://polyhaven.com/a/grass_ground) | Charlotte Baglioni |
| [Leafy Grass](https://polyhaven.com/a/leafy_grass) | Charlotte Baglioni |
| [Stone Wall](https://polyhaven.com/a/stone_wall) | Dario Barresi, Charlotte Baglioni |
| [Gravelly Sand](https://polyhaven.com/a/gravelly_sand) | Dario Barresi |
| [Concrete Floor 02](https://polyhaven.com/a/concrete_floor_02) | Rob Tuytel |
| [Bark Platanus](https://polyhaven.com/a/bark_platanus) | Dimitrios Savva |
| [Chinese Hackberry Bark](https://polyhaven.com/a/chinese_hackberry_bark) | Charlotte Baglioni |
| [Asphalt 02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel |
| [Wood Table Worn](https://polyhaven.com/a/wood_table_worn) | Dimitrios Savva, Rico Cilliers |
