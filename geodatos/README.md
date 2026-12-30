# Base geográfica de Santa Oliva

## Acera del Porxo en R11

El polígono `portal_player_clip.extension` de [perimeter.geojson](perimeter.geojson) se expresa en píxeles de la segunda captura. Su unión con el perímetro jugable de R10 añade 11,21 m² frente a la puerta contigua a la fuente. El contorno resultante mide 304,58 m y encierra 4.578,77 m². Se conservan el anillo topográfico inicial y el ensanche del norte. Las colisiones del grifo y la pila se ajustan por separado en `generate_map.py`. [Referencias y pruebas](../CAMI.md).

## Ampliación del perímetro en R9

El trazo original sigue en `epsg25831_ring`. [perimeter-r8.geojson](perimeter-r8.geojson) conserva el límite de la R8 para las pruebas de regresión. [perimeter.geojson](perimeter.geojson) amplía `north_player_clip.extension` sobre el cruce rojo y el asfalto contiguo. La unión de los polígonos mide 302,08 m de contorno y ocupa 4.567,56 m² en planta. Las cifras se refieren al eje de la barrera. [Comparación y comprobaciones](../PUERTAS.md).

## Ajuste del paso de Vallès en R7

El trazado georreferenciado se conserva en `epsg25831_ring`. Para generar la colisión, `Survey` lo une con la franja `north_player_clip.extension`, expresada en píxeles de la segunda captura. El contorno de las revisiones R7 y R8 medía 285,95 m y abarcaba 4.399,98 m², frente a los 4.374,31 m² de la línea original. La superficie añadida responde al problema de paso comunicado por el jugador. [Método de medición y pruebas](../ACCESOS.md)

La geometría de trabajo usa ETRS89 / UTM zona 31N, EPSG:25831, con X hacia el este, Y hacia el norte y cotas ortométricas en metros. El GeoJSON del perímetro incluye también el anillo en longitud y latitud WGS 84 según RFC 7946.

## Archivos

| Archivo | Contenido |
|---|---|
| `perimeter.geojson` | Anillo de referencia de 4.374 m² y 284,6 m de perímetro. Caja UTM `[407702.94, 4600044.55, 407773.95, 4600144.58]`. |
| `perimeter.png` | Delimitación superpuesta a la ortofoto ICGC de 2021. |
| `screenshot-registration.json` | Tres transformaciones de píxeles de captura a UTM. Para cada fila `[a,b,c]`, la coordenada es `a*x + b*y + c`. |
| `terrain-icgc.json` | Cotas locales cuantizadas del MDT LiDAR de ICGC, remuestreadas a paso de 1 m. |
| `terrain.json` y `terrain-far.json` | Cotas IGN a pasos de 5 m y 200 m. El archivo lejano cubre 15,6 km por lado. |
| `wms-height.tif` e `icgc-height-points.json` | Visualización GeoTIFF del MDT LiDAR y 35 cotas numéricas públicas para su calibración. |
| `wms-building-heights.tif` e `icgc-roof-height-points.json` | Visualización GeoTIFF de alturas de edificios sobre rasante y sus controles numéricos. |
| `ign-near.tif` e `ign-far.tif` | Recortes originales de elevación IGN obtenidos mediante WCS INSPIRE. |
| `ortho-2020.jpg`, `ortho-2021.jpg`, `ortho-2022.jpg`, `ortho.png` | Ortofotografías ICGC en caja UTM `[407620,4599970,407880,4600250]` a 0,20 m/píxel de salida. |
| `ortho-wide-2021.jpg` | Ortofotografía ICGC en caja `[407435,4599750,408065,4600380]` a 0,50 m/píxel de salida. |
| `osm.xml` y `osm_features.json` | Recorte OSM original y extracción UTM de 69 vías, 12 edificios, 16 puntos y 11 áreas. |

Las rejillas de terreno tienen `width` columnas, `height` filas y `step` en metros. El centro de la primera muestra es `(x0,y0)` en el suroeste. Las columnas avanzan al este y las filas al norte. Los valores son metros sobre el datum vertical de la fuente.

## Precisión y procedencia

- **Perímetro.** Se digitalizó el eje de la línea verde y se registró la captura marcada con la captura próxima y después con la ortofoto ICGC de 2021. El primer registro utilizó 2.290 correspondencias y el segundo 27. El error cuadrático del segundo fue 0,39 m. La comprobación con las ortofotos de 2020 y 2022 produjo desplazamientos máximos de 1,34 m y 0,54 m respectivamente. El ancho del trazo verde añade ambigüedad. La tercera captura se registró de forma independiente con 144 correspondencias y 0,77 m de error cuadrático.
- **Relieve local.** La visualización del MDT LiDAR 2021–2023 en WMS cuantiza las cotas en 256 niveles. Se estimó la conversión a metros con cotas numéricas de la misma capa. Nueve controles apartados del ajuste dieron un error cuadrático de 0,065 m y un error máximo de 0,100 m. Esa medida valida la conversión de color para este recorte. Las cotas del perímetro van de 120,42 m a 127,85 m. La resolución efectiva del mapa depende también del tamaño de la malla, los desniveles abruptos y la modelización de escaleras. [Modelos de elevaciones ICGC](https://www.icgc.cat/es/Geoinformacion-y-mapas/Datos-y-productos/Elevaciones/Elevaciones-territorial/Modelos-de-elevaciones) · [WMS de elevaciones](https://geoserveis.icgc.cat/servei/catalunya/elevacions-territorial/wms?service=WMS&request=GetCapabilities)
- **Alturas de cubiertas.** Se tomó la capa LiDAR de alturas sobre el suelo a 1 m de ICGC. Tras calibrar la rampa gris con el servicio de cotas, la validación independiente dio un error cuadrático de 0,038 m en la conversión de color. Al cruzar las alturas con las huellas quedaron 849 de 924 partes de edificio con al menos cuatro muestras de cubierta válidas. Las salidas por huella contienen percentiles 25, 50 y 90 de altura sobre el suelo. [Modelos de alturas ICGC](https://www.icgc.cat/es/Geoinformacion-y-mapas/Datos-y-productos/Elevaciones/Elevaciones-territorial/Modelos-de-alturas)
- **Entorno y control geográfico.** El inventario patrimonial sitúa el Portal i capella de Santa Oliva en E 407760, N 4600083 y publica una cota de 127 m. GetFeatureInfo del MDT ICGC devolvió 127,576 m en un punto próximo, E 407758,75 y N 4600085,25. [Inventario patrimonial de la Diputació de Barcelona](https://patrimonicultural.diba.cat/index.php/print/pdf/node/55554#page=1)
- **Planos de referencia.** El expediente RPUC incluye proyectos de urbanización de 1996 y ajardinamiento de 2009, además de fotografías panorámicas. Las plantas y fotografías sirven para modelar superficies, transiciones y elementos que no se resuelven desde una vista cenital. [Expediente urbanístico y planos municipales](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=163)

## Licencias y reutilización

- Ortofotografías, visualización del terreno MDT y cotas de control. Institut Cartogràfic i Geològic de Catalunya, CC BY 4.0. El registro, el recorte, la superposición del perímetro y la reconstrucción de cotas son transformaciones del proyecto. [Ortofoto Territorial ICGC](https://www.icgc.cat/es/Geoinformacion-y-mapas/Datos-y-productos/Imagen/Ortofoto-Territorial) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es)
- Modelos de elevaciones de respaldo y horizonte. Obra derivada de MDT05 y MDT200, CC BY 4.0, Instituto Geográfico Nacional de España. [Servicio WCS INSPIRE del IGN](https://servicios.idee.es/wcs-inspire/mdt?service=WCS&request=GetCapabilities&version=2.0.1) · [Política de datos del IGN](https://www.scne.es/productos_info.html)
- Viario y datos asociados. © OpenStreetMap contributors, ODbL 1.0, descargado el 12 de diciembre de 2026. La extracción UTM conserva esa licencia. [Atribución y licencia de OpenStreetMap](https://www.openstreetmap.org/copyright)
- Geometría de edificios y número de plantas. Dirección General del Catastro, descarga del 12 de diciembre de 2026. Las huellas se pueden obtener para uso local con `export_catastro.py --fetch` y emplear como insumo para la geometría transformada. [Licencia INSPIRE de la Dirección General del Catastro](https://www.catastro.hacienda.gob.es/webinspire/documentos/Licencia.pdf)

## Regeneración

Desde la carpeta `geodatos`, instala las dependencias de procesamiento en un entorno virtual Python.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install numpy pyproj tifffile opencv-python-headless
.venv\Scripts\python.exe export_terrain.py
.venv\Scripts\python.exe icgc_height_checks.py
.venv\Scripts\python.exe export_osm.py
.venv\Scripts\python.exe export_catastro.py --fetch
.venv\Scripts\python.exe export_roof_heights.py
```

`export_catastro.py --fetch` consulta un servicio web la primera vez y conserva su respuesta en la caché local. `export_roof_heights.py` cruza la altura LiDAR con esas huellas. Para repetir el registro visual, sustituye los argumentos `captura-1.png`, `captura-2.png` y `captura-3.png` por las rutas a los adjuntos originales.

```powershell
.venv\Scripts\python.exe georeference.py captura-1.png ortho-2021.jpg perimeter.geojson --unmarked captura-2.png --cross-check ortho-2020.jpg ortho-2022.jpg --context captura-3.png --context-ortho ortho-wide-2021.jpg
```
