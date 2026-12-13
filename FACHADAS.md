# Fachadas, casas y vegetación · R4

El mapa mantiene la escala de 39,37008 unidades de Source por metro. El registro de la captura 2 sobre la ortofoto de 2021 tiene un error cuadrático de 39 cm. Un píxel en esa captura representa unos 18,7 cm. Las medidas de carpintería, forja y jardinería pequeña se interpretaron a partir de las fotos. No se dispone de alzados acotados de cada vivienda.

![Cruce de Creu Reial en el juego](capturas/revision-casas/11-placeta.jpg)

## Cómo se modelan las calles

[street-fronts.json](street-fronts.json) guarda los extremos de cada frente en la captura 2. Los elementos del alzado se definen mediante la fracción del ancho, la altura en metros y el nombre del modelo, de izquierda a derecha desde la calle. El generador busca la arista de la huella de Catastro que coincide con ambos extremos, con una tolerancia de 42 cm. La R3 encontró las 26 aristas. La tolerancia sirve para identificar el muro al regenerar el VMF. La exactitud de la fachada respecto al lugar requiere medidas independientes.

| Tramo | Rasgos reconocidos en las referencias | Qué queda por medir |
|---|---|---|
| [Santa Oliva desde el portal](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.54704581,1.8940277&heading=45&pitch=9&fov=100) | Puerta doble clara y balcón pequeño, frente amarillo con garaje, casa rosa y sucesión de balcones. Se ha cerrado el encuentro oblicuo de la casa con la capilla. | Distancia entre huecos, anchura de portales y salientes. La parte más lejana de la calle sigue una tipología estimada. |
| [Inicio de Creu Reial](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.54704581,1.8940277&heading=145&pitch=9&fov=100) | Contraventanas color vino, dos rejas bajas, placa, fachada de ladrillo, luz de pared y canalizaciones bajo los balcones. Adoquín oscuro, franjas claras y aceras rojas. | Se han completado dos volúmenes con profundidad provisional. Las medianeras y traseras pueden solaparse en el interior. Los cables son tramos simplificados. |
| [Placeta](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=25) | Peldaños en abanico, plataforma de arena, frente de acero, barandilla, bancos, papelera, hiedra, chapa y alcorque. [Segundo ángulo](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=37) | Los tres peldaños se han modelado con 14,4 cm de contrahuella y la plataforma a cota 127,84 m. Son ajustes a la pendiente y la fotografía. La señalización es esquemática. |
| [Vallès sur](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470664,1.8934106&heading=282&pitch=6&fov=95) | Cancelas oscuras, muro de hormigón, planta retranqueada y escalera exterior de la casa blanca. | La escalera del patio es decorativa. Faltan las medidas del patio y las cotas del cerramiento. |
| [Curva de Vallès](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.54723135,1.8935081&heading=302&pitch=9&fov=100) | Paño crema con tres ventanas, tres arcos rebajados, puerta acanalada de garaje y celosía cerámica. | Tres frentes visibles en la ortofoto y el modelo de alturas se completaron fuera de los contornos importados. Se estimaron los fondos y el interior oscuro tras los arcos. |

Las panorámicas de referencia de Vallès son de marzo de 2025 y las del cruce de junio de 2024. Google puede mostrar otra fecha al abrir los enlaces. Las fotos y los planos se usaron como referencias visuales. Los materiales, las letras de la placa y las mallas se generan localmente. Las puertas y ventanas de las casas no dan acceso a interiores.

## Vegetación y prados

![Paseo alto en GMod](capturas/revision-casas/09-terrassa.jpg)

Los centros de copa se tomaron de las ortofotos y se contrastaron con el modelo de alturas del ICGC y las [fotos municipales del paseo y los prados](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=24). La altura máxima local también puede incluir cubiertas, copas cercanas y ruido. Los valores orientan la elección del modelo.

| Zona | Referencia aproximada sobre rasante | Reconstrucción |
|---|---|---|
| Vallès | 12,81–13,97 m en el centro de tres copas estrechas. Máximos locales de 12,92–15,36 m | Tres copas individuales de 12,81, 12,92 y 13,97 m. El cuarto árbol estrecho conserva la altura nominal de 12,3 m. Troncos proyectados sobre la franja peatonal entre el muro y la calzada. Cañaveral y matorral en el talud. |
| [Garraf](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.546897,1.8936587&heading=126&pitch=9&fov=100) | 7,23–8,51 m en cinco muestras. Máximos locales de 7,70–8,86 m | Cinco copas anchas ajustadas a la altura central y otras de 7,5 y 8,2 m nominales con vallado de madera y fondo de arbustos. |
| Pista y paseo alto | 4,45–7,35 m en seis muestras. Máximos locales de 4,91–7,93 m | Varias alturas y diámetros, hiedra en el muro y grupos de hierba baja sobre el prado. |

El script [check_canopies.py](check_canopies.py) repite las 14 lecturas a partir de las coordenadas de la segunda captura. Devuelve la muestra central y el máximo de las 25 celdas del entorno de 5 × 5 m.

La R4 usa 14 variantes de árbol, una por cada punto contrastado. Para cada posición se asocia la muestra de la copa más cercana antes de proyectar los troncos de Vallès sobre la acera. Las parejas están en `vegetation.json`. La distancia entre el centro original y la muestra no supera un metro. El generador ajusta la altura máxima de los vértices del follaje y conserva el ancho de copa. El control de altura comprueba el archivo SMD contra el ráster. La altura visible depende también de la transparencia de las hojas y de la proyección del tronco al suelo. Los otros 70 árboles se representan por clases de tamaño.

Se eligió follaje de verano para mantener una estación coherente. Las especies, la poda, los troncos ocultos y el contorno exacto de cada copa siguen siendo aproximaciones. [park-props.json](park-props.json) recoge los elementos individuales. [vegetation.json](vegetation.json) agrupa plantaciones por zona. [make_streets.py](make_streets.py) construye las mallas y los materiales. Los grupos de hierba aparecen solo cerca del jugador.

## Revisión dentro del juego

La prueba utiliza una copia temporal del BSP con el nombre `ttt_santa_oliva_casas` en Sandbox, sin complementos. [El script de captura](tests/capture_casas.lua) comprueba modelos y materiales, recorre diez trazados con el volumen de un jugador, sondea trece cotas y genera quince imágenes. [Ver capturas](COMPARATIVAS.md) · [Registro](capturas/revision-casas/prueba-motor.txt) · [Comandos de validación](BUILD.md)

[check_streets.py](check_streets.py) verifica distancias entre troncos y bancos, la colocación respecto a los caminos, los archivos empaquetados y las pruebas de barreras. Estas comprobaciones detectan problemas del mapa. La coincidencia con cada elemento construido solo se puede certificar con referencias métricas suficientes.
