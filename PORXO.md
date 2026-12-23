# El Porxo desde Garraf y el parque

[Comparador R4 y R5](CompararR5.html) · [Fotos y permisos](SOURCES.md) · [Capturas](COMPARATIVAS.md) · [Estado del mapa](PROGRESS.md)

La R5 se centra en la capilla, el paso cubierto y la placeta de Creu Reial. El mapa usa 39,37 unidades de Source por metro. El alzado se ha reconstruido por proporciones sobre la planta existente. Un píxel en la captura de situación abarca unos 18,7 cm y el ajuste sobre la ortofoto tiene un error cuadrático medio de 39 cm. Un registro así permite situar el conjunto y deja incertidumbre en los detalles pequeños.

## Fachada de Garraf

[Entrada fotografiada por Enfo](references/commons/portal-cara-exterior.jpg) · [Galería de Pobles de Catalunya](https://www.poblesdecatalunya.cat/element.php?e=527) · [Captura en el juego](capturas/revision-porxo/02-portal.jpg)

La R4 tenía una cubierta triangular, un balcón profundo y un marco rectangular con travesaños. La foto frontal muestra una línea de cornisa horizontal, el extremo de mampostería continuo y un ventanal con arco rebajado y tres paños altos. La R5 modela el marco, los dos montantes, la reja con rombos, el vierteaguas, la bajante y el mazo de cables. Se ha supuesto una cubierta baja detrás de la cornisa. El reflejo de la sierra en el vidrio es una textura fija.

![Ventanal desde Garraf](capturas/revision-porxo/13-balco.jpg)

## Desde la terraza

[Fotografía posterior de Enfo](references/commons/portal-cara-posterior.jpg) · [Escalera en Sandbox](capturas/revision-porxo/04-escala.jpg) · [Vista de conjunto](capturas/revision-porxo/07-pati.jpg)

El arco de descarga de ladrillo queda por encima de las vigas rectas. La escalera sigue la medianera. Tiene dos tramos, rellano, peldaños de piedra con vuelo, base encalada, barandilla de hierro retorcido, armario inferior y puerta oscura. La barandilla y las jardineras tienen volúmenes de colisión simples. Se han desplazado dos bancos hacia el norte tras detectar en las capturas que uno atravesaba los escalones. Las ventanas de la casa contigua llevan una malla diagonal. Las manchas y los trazos del revoco se han interpretado de forma libre.

![Cara de ladrillo y escalera](capturas/revision-porxo/03-nord.jpg)

## Valores de la reconstrucción

| Elemento | Valor en el juego | Criterio |
|---|---|---|
| Paso | Eje de unos 5,69 m y luz nominal de 3,10 m | Eje conservado de la planta, con pequeños salientes en las jambas. |
| Cornisa | Unos 6,42 m sobre el nivel de referencia local | Proporción entre hueco, ventanal y remate. |
| Ventanal | 2,30 m de ancho exterior, unos 2,76 m de alto | Marco y vidrio ajustados a la fotografía frontal. |
| Escalera | 16 contrahuellas de 18 cm y huellas de 24 cm, con rellano intermedio de 52 cm | Estimación de dos tramos entre la terraza y la puerta. La primera altura efectiva depende de la rasante. |
| Arco y paso | 39 ladrillos radiales, siete vigas interiores, dos jardineras | Interpretación del aparejo y de las piezas visibles. El recuento de ladrillos y vigas es aproximado. |

Se han usado fechas distintas. Las fotos de Enfo son de enero de 2013. La galería patrimonial y la documentación municipal muestran otros estados. Una comprobación métrica independiente tendrá que confirmar alturas, retranqueos, cubierta y mobiliario actual.

## Creu Reial

La vista 3 de la [página 25 del documento municipal](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=25) muestra las dos señales de espaldas, el árbol joven con tutores, el poste alto y el tendido sobre la calle. Se corrigieron estos elementos y el tamaño de la hiedra. El bordillo y las rejillas siguen la pendiente del terreno. El encuentro entre peldaños, calzada y acera aún necesita una medición. La vista de fondo y los edificios alejados del perímetro conservan volúmenes simplificados.

## Archivos editables

- [make_porxo.py](make_porxo.py) construye las texturas y mallas originales con NumPy y Pillow. StudioMDL compila las mallas. El rótulo es un diseño propio que identifica el lugar.
- [generate_map.py](generate_map.py) define los pilares, el paso, los tramos de escalera, los acabados y sus colisiones. Las luces de apoyo simulan luz reflejada bajo las vigas.
- [street-fronts.json](street-fronts.json) y [park-props.json](park-props.json) guardan los huecos de las fachadas y la colocación del mobiliario.
- [Prueba del motor](tests/capture_casas.lua) toma las capturas y comprueba la geometría con el volumen de jugador. [Instrucciones para repetirla](BUILD.md).
