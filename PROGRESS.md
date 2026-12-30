# Estado de Santa Oliva

## R11 · Camino de Garraf y entrada del Porxo

[Comparador](Comparar.html) · [Medidas y fuentes](CAMI.md) · [Control en R10](capturas/base-r10/prueba-motor.txt) · [Registro de R11](capturas/revision-cami/prueba-motor.txt)

El camino discurre bajo los árboles de Garraf y tiene una escalera lateral hacia la placeta. La escalera del mirador conserva sus cotas y muestra el frente de piedra del último escalón. Los seis juegos se orientan según las vistas de Vallès y el arbolado. Se ampliaron el paso y el pavimento junto a la nueva fuente del Porxo y se detallaron el pilar, el ventanal, el espejo y las placas.

| Prueba en Sandbox | R10 | R11 |
|---|---:|---:|
| Trayectos bloqueados de los 80 ensayados | 12 | 0 |
| Puntos del escalón con piedra visible | 0 de 5 | 5 de 5 |
| Área del frente sin cubrir en el BSP | 0,5064 m² | 0 m² |

Se revisan 13 cotas, 108 apoyos de bancos y papeleras, el paso en ambos sentidos por las tres puertas y los 749 recursos incrustados. Los resultados comparan el BSP con el proyecto. El ajuste a la situación real depende de la cobertura y de la fecha de las imágenes.

El compilador utiliza 63.604 de los 65.536 planos de Source. Para dejar margen se simplificaron las calles y cubiertas lejanas y se omitieron construcciones pequeñas fuera del área de juego. El VMF conserva los 29 frentes de calle detallados y 246 partes catastrales.

El BSP con iluminación LDR y HDR ocupa 103.869.324 bytes. SHA-256 `C90E0351609D8F2A025B48515FFEC1F2731F14E8AD93006047183D3C4D54D1EC`. El registro de compilación incluye avisos por `cfg/mount.cfg`, `lights.rad` y 46 mensajes de subdivisiones de luz sin área entre las dos pasadas de VRAD. Estos avisos no detuvieron la generación del BSP.

## R10 · Escalera del patio, rampa y fuente de Vallès

[Comparador](CompararR10.html) · [Medidas y referencias](RAMPA.md) · [Control en R9](capturas/base-r9/prueba-motor.txt) · [Registro de R10](capturas/revision-rampa/prueba-motor.txt)

La escalera se trasladó al patio de la casa y se reconstruyeron sus dos tramos, el rellano y la puerta lateral. El paseo bajo y la terraza ahora se comunican mediante una rampa continua. Junto al cruce se añadió la fuente del Mestre Joan Llongueras y se recolocaron el banco, las farolas, las señales y los aparcabicis.

El mismo ensayo de colisión registró siete bloqueos en la R9 y ninguno en los 62 recorridos de la R10. Se revisaron las tres puertas del recinto, los 108 apoyos de bancos y papeleras y los 741 archivos empotrados en el BSP. El control de las copas comprueba además que las ramas de los árboles próximos dejan libre una franja central de 1,30 m por 2,10 m a lo largo de la rampa.

El BSP final de 104.503.640 bytes incorpora iluminación LDR y HDR. El compilador usó 63.960 de 65.536 planos de Source (97,6 %). VRAD informó de 22 subdivisiones de área nula en cada pasada y de la ausencia del archivo opcional `lights.rad`. Las herramientas también avisaron de la falta de `cfg/mount.cfg` en la carpeta temporal. La compilación terminó sin fugas.

SHA-256 del BSP publicado en esta revisión

```
C35534B26F59CEC577B66020413409F58EFC3788540C8E19340464AF47074BFA
```

## R9 · Entradas, mobiliario y límite de Vallès

[Comparador](CompararR9.html) · [Decisiones y medidas](PUERTAS.md) · [Prueba repetida sobre R8](capturas/base-r8/prueba-motor.txt) · [Registro de R9](capturas/revision-puertas/prueba-motor.txt)

La R8 cortaba el recorrido sobre el rojo en la muestra 8 de 116 y la diagonal en la 15 de 156. El perímetro ampliado conserva el anterior y añade 167,58 m² al norte. Los dos recorridos, sus vueltas y los pasos por el asfalto quedan libres.

Se sustituyeron las hojas decorativas por tres puertas de Source. La prueba emite la orden de uso del jugador para abrir y cerrar cada hoja dos veces y comprueba la colisión en cada estado. El paseo incorpora siete bancos y dos papeleras. Se han revisado el arbolado, los materiales de los viales y la posición del armario de servicio en el muro.

La R9 completó 48 recorridos en Sandbox y la validación de los 707 archivos del BSP. Se mantienen los comparadores anteriores. La [guía de reproducción](BUILD.md) incluye las cámaras, las pruebas y los generadores de la R9.

## R8 · Garraf, Vallès y continuidad del recinto infantil

[Comparador](CompararR8.html) · [Geometría, referencias y verificaciones de R8](VIALES.md) · [Control de partida en R7](capturas/base-r7/prueba-motor.txt)

- Las cuatro capturas del jugador guían la revisión de la acera de Garraf, la escalera suroeste, los juegos y el acceso norte. Las quince cámaras de esta serie se definen en `tests/capture_base_r7.lua` y `tests/capture_casas.lua`.
- En la R7 las vallas interiores cortaban el paso entre los juegos. Al repetir la prueba sobre esa versión, `jocs_unit` se bloqueó en el paso 8 de 60 y `jocs_tornada` en el 21 de 60. La R8 conserva una valla exterior e integra el camino de losas en un único recinto.
- La escalera incorpora juntas de losa, dos bandas junto a cada borde y un segundo muro desde el descansillo. Un alcorque con un árbol inclinado, las pilonas y una tapa de registro sitúan la entrada desde Vallès.
- En `viales.py` se trazan por separado los dos bordes de la calzada de Garraf. El paso peatonal rojo del cruce norte termina en la plaza. Los sumideros y los registros siguen la pendiente local. Las panorámicas de calle orientan los cambios de pavimento. Falta medir sobre el terreno el ancho de las bandas y la distancia hasta los muros.

La compilación final superó los 32 recorridos automáticos de Sandbox y las siete pruebas de barrera. Los dos trayectos entre los juegos que se bloqueaban en la R7 quedan libres. Se comprobaron los 72 apoyos de los bancos, 2.664 puntos del asfalto y los 691 recursos incluidos en el BSP. [Resultados, tolerancias y límites de la prueba](VIALES.md) · [Registro de GMod](capturas/revision-viales/prueba-motor.txt)

## R7 · Paso de Vallès, lateral del Porxo y fachadas

[Antes y después](CompararR7.html) · [Mediciones y referencias](ACCESOS.md) · [Pruebas de R6](capturas/base-r6/prueba-motor.txt) · [Pruebas de R7](capturas/revision-accesos/prueba-motor.txt)

- Se amplió la zona de paso ante el muro norte. La separación mínima en planta entre el remate de piedra y la barrera aumenta de 0,916 a 2,721 m. El centro del trazo verde sigue disponible como referencia. Las siete pruebas del giro pasan en R7, incluidas las cinco que se bloqueaban en R6.
- Se reconstruyeron la jardinera y su olivo, el carril, el encuentro de pavimentos, la pérgola y los pasamanos. Se ajustaron ventanas, persianas y balcones y se vincularon 29 frentes a sus parcelas. La terraza y Vallès incorporan tres bancos. La escena usa 820 instancias de 95 modelos distintos, incluidos 84 árboles.
- En Sandbox se verificaron 22 recorridos de colisión, el paso del portal, siete barreras, 72 apoyos de 18 bancos y 13 cotas. La diferencia máxima de las cotas del BSP respecto a la malla fue de 2 mm. Las patas de los bancos quedan entre −12,76 y 3,16 mm respecto al suelo. Los controles de galería comprueban las 30 vistas emparejadas a 1280 × 720 y los inventarios.
- El BSP v20 pesa 92.886.640 bytes e incorpora iluminación LDR y HDR. Los 615 archivos empotrados del proyecto coinciden byte a byte con los de `assets`. El juego cargó los 110 materiales y 101 modelos de la biblioteca sin errores. Se verificaron los niveles de detalle de 42 texturas.
- Al unir triángulos adyacentes que forman polígonos convexos en un mismo plano, el BSP final usa 56.554 de 65.536 planos de Source. Quedan 8.982 disponibles. El compilador advierte de ocupación elevada, de la falta de `mount.cfg` y `lights.rad` en la configuración de prueba y de subdivisiones de área nula durante las dos pasadas de luz. La compilación terminó sin fugas.
- La primera instancia de captura final se cerró con el código −1073741819 antes de generar la serie. Las dos ejecuciones posteriores del mismo archivo completaron las 15 vistas cada una y produjeron registros de prueba idénticos. No se ha aislado la causa del cierre inicial.
- Copia instalada en `garrysmod/maps/ttt_santa_oliva_r7.bsp`, con las anteriores intactas. SHA-256 del archivo instalado y del BSP del repositorio `014cb83101c5500e959969a2ae637b236bc5548093474f3da47dfe3f990bfd74`.

## R6 · Recintos infantiles, bancos y vegetación

[Ver los cambios con quince cámaras](CompararR6.html) · [Plano de los bancos](CompararR6.html#07-prat) · [Fuentes y límites de la reconstrucción](PARC.md) · [Registro de Sandbox](capturas/revision-parc/prueba-motor.txt)

- Las referencias más recientes localizadas a pie de calle son de marzo de 2025 en Vallès y junio de 2024 en Garraf. El material municipal de 2026 permite contrastar el entorno durante las fiestas. Sigue pendiente verificar la posición exacta del equipamiento desde dentro del parque.
- Se reconstruyeron los dos recintos con once tramos de valla ajustados al terreno, tres entradas, columpios, caseta con presas de escalada, red, puente y dos balancines. Se corrigió el choque de la caseta con el recorrido de entrada y se separaron las huellas de uso bajo los asientos. Los juegos son estáticos.
- Se orientaron los once bancos del parque a partir de sus ejes y del lado hacia el que mira cada asiento. Se revisó la separación entre los quince bancos, incluidos cuatro de la placeta, y se midieron sus sesenta puntos de apoyo en el BSP. El rango respecto al suelo compilado es de -12,76 a 3,16 mm. La separación mínima de los ejes respecto a un tronco es de 1,78 m.
- Las pruebas visuales condujeron a rehacer la franja de tierra de trece árboles de Vallès, la continuidad del revoco con el remate de la terraza, los tallos de hiedra y la madera de las vallas y bancos. Los materiales incorporan nueve escaneos CC0 de Poly Haven. Se verificaron 31 texturas VTF, sus niveles de detalle y la cobertura de las hojas a distancia.
- El BSP v20 con iluminación LDR y HDR ocupa 95.540.372 bytes y contiene 518 recursos. El mapa usa 603 instancias y 57.826 de 65.536 planos de Source. La compilación terminó sin fugas. Se mantienen los avisos de configuración de la carpeta temporal, de ausencia de `lights.rad` y de subdivisiones de área nula. Quedan 7.710 planos para futuras revisiones.
- En GMod se cargaron 84 modelos y 96 materiales sin errores de recurso. Se comprobaron 15 recorridos con volumen de jugador, el paso del portal, seis barreras y trece cotas frente a la malla. La diferencia máxima de las cotas fue de 2 mm. Las 30 capturas de las dos versiones comparten cámara y resolución de 1280 × 720.
- Se conservan las versiones anteriores. El archivo instalado en el equipo de desarrollo es `ttt_santa_oliva_r6.bsp`. SHA-256 `18ccb5fad7b08e4b49c5071908952fbe7904f487ddb57adf79419ea55a5f2bd7`.

## R5 · El Porxo y la placeta

[Comparar R4 y R5](CompararR5.html) · [Fotos y medidas estimadas](PORXO.md) · [Prueba de Sandbox](capturas/revision-porxo/prueba-motor.txt)

- Se reconstruyeron el ventanal arqueado de tres paños, el antepecho, el remate de ladrillo, las jambas y el arco de descarga posterior. El paso lleva vigas, luminaria, jardineras, registros y pavimento nuevo.
- La escalera se alineó con la pared. El primer ensayo mostró una interferencia entre la ruta bajo el portal y la jardinera izquierda. Se acercaron los tiestos a los muros y se comprobó el paso otra vez. También se retiró un banco de la trayectoria de los escalones.
- En la placeta se ajustaron la hiedra, el arbolado joven, las señales, el poste, el cable y los encuentros del bordillo con los sumideros.
- El BSP v20 pesa 40.090.400 bytes e incorpora iluminación LDR y HDR, 395 recursos, 605 instancias y 56.396 de 65.536 planos de Source. Quedan 9.140 planos. Se mantiene la advertencia sobre lights.rad y las subdivisiones de área nula en VRAD. La compilación terminó sin fugas. Se regeneró un VMF idéntico desde los datos locales.
- Garry’s Mod cargó los 65 modelos y los 76 materiales sin errores. Pasaron los 12 trazados con volumen de jugador, el paso cubierto y las seis barreras. Se comprobaron 13 cotas con una diferencia máxima de 2 mm frente a la malla digital. Se verificaron 15 pares de capturas a 1280 × 720. La R5 está instalada localmente como `ttt_santa_oliva_r5.bsp`.
- SHA-256 del BSP de la R5, `211a5bd882b3257d20f152af29eb862bf8a1ba332721e2753e9a962a5b7c89cd`. El archivo de distribución se llama `ttt_santa_oliva.bsp`.

## R4 · Copas ajustadas y exposición HDR

- [Comparar 15 vistas de la R2 y la R4](CompararR4.html) · [Registro final](capturas/revision-casas/prueba-motor.txt) · [Referencias y método](FACHADAS.md)
- La R4 incorpora 14 mallas de árbol específicas para muestras de altura del ICGC en Vallès, Garraf, la pista y el paseo. En los otros 70 árboles se mantienen modelos por clases de tamaño. Se ha comprobado el máximo vertical de cada malla nueva frente al valor del ráster en la muestra correspondiente.
- El controlador de exposición limita la adaptación HDR al intervalo 0,64–1,53 y reduce el resplandor a 0,18. En los JPG de Sandbox la proporción de píxeles con brillo de al menos 250 sobre 255 bajó del 14,07 % al 0,46 % en la fachada de los arcos y del 17,61 % al 0,34 % en la pista entre la R3 y la R4. Son dos capturas de prueba con la misma cámara en este equipo. Quedan un punto de luz fuerte en la pista y sombras profundas en Garraf.
- El BSP v20 pesa 34.043.400 bytes y contiene luz LDR y HDR, 310 archivos de recursos, 586 instancias y 55.436 planos de 65.536. Compilación sin fugas, con avisos de subdivisiones de área nula y ausencia de lights.rad en el directorio temporal. Se comprobaron los 61 materiales y los 51 modelos empotrados, de los que 48 se usan en la escena.
- Las pruebas en Sandbox cubrieron diez recorridos, el paso del portal, seis barreras y trece cotas. La diferencia máxima entre el BSP y la malla fue de 2 mm. Las pruebas del motor solo comprueban la representación del modelo. El error medio absoluto del terreno modelado respecto al MDT es de 7,3 cm en los 3.239 puntos comprobados, fuera de las zonas de muro y escalera.
- SHA-256 de la R4 comprobada en el juego e instalada localmente como `ttt_santa_oliva_r4.bsp` en la carpeta de mapas de GMod, `a1839ef03117ab475f6a5e697e29b46c784cb5c200006a432a8f7b1e18ea95f0`. La descarga del repositorio conserva el nombre `ttt_santa_oliva.bsp`.

## R3 · Fachadas, casas y vegetación

- Se identificaron 26 frentes sobre las huellas de Catastro y se añadieron tres frentes en Vallès y dos en Creu Reial con fondos estimados. Se reconstruyeron la placeta elevada, sus peldaños, el adoquinado y los caminos de losas. [Criterios y mediciones](FACHADAS.md)
- La escena contiene 586 instancias de modelos, entre ellas 84 árboles, 248 grupos de hierba y 12 bancos. Se corrigieron varios troncos en la calzada, un cruce de tronco y banco, la posición de una farola sobre las losas y la separación entre la capilla y la casa contigua.
- Se empotraron 254 archivos de recursos. El mapa ocupa 55.436 de 65.536 planos de Source (84,6 %). El indicador de ocupación alta aconseja usar mallas para nuevos detalles. Compilación LDR y HDR sin fugas. VRAD avisa de subdivisiones de área nula y de la ausencia de lights.rad en el directorio de compilación. Se sigue viendo alguna junta de pavimento y exceso de brillo con HDR.
- En Sandbox se verificaron 61 materiales, las mallas de 37 modelos y 15 capturas. De esos modelos, 34 tienen instancias en la escena. El volumen de jugador recorrió diez trazados, incluido el acceso nuevo en ambos sentidos, y se comprobó el paso del portal y el bloqueo de seis barreras. La diferencia máxima en 13 cotas entre la malla y el BSP fue de 2 mm. Las cifras respecto al terreno real se tratan en [COTAS.md](COTAS.md).
- SHA-256 del BSP de esta prueba `a19a275fa3b13280080602d4bbd7a28f33b59d074d747a62afc05d5a36e257ca`. [Imágenes y registro de la R3](https://github.com/Mohacks93/ttt_santa_oliva/tree/8bf42fd4d013b1ba506faa91de870e12fadc85c7/capturas/revision-casas)

## Revisión de muros y rasantes

- El terreno del parque y la calle se calculan a ambos lados de los muros. Se han rehecho las dos escaleras y sus rellanos, la pista hundida, el paseo alto, la jardinera norte y los bordes de Vallès y Garraf. Se ha ajustado la pérgola y se ha regenerado la textura de piedra y mortero.
- La diferencia absoluta media respecto al MDT se redujo de 21,5 a 7,3 cm en 3.239 muestras de suelo. [Medidas, fuentes y grado de certeza](COTAS.md)
- Para reservar geometría junto al parque, se ha espaciado la triangulación exterior y el anillo interior del paisaje 3D. La prueba rápida pasó de 63.336 a 59.906 planos de un máximo de 65.536.
- Las pruebas de volumen en Sandbox cubren las dos escaleras en ambos sentidos, la conexión entre pista y mirador, Vallès y el paseo alto. También se comprueban dos muros, la valla, el paso del portal y tres direcciones del perímetro. [Registro y capturas](COMPARATIVAS.md)
- El BSP final incluye 99 archivos de recursos, luz LDR y HDR, 60 instancias y 59.906 planos. Compiló sin fugas. Se verificaron 36 materiales y la geometría de ocho modelos por lectura de sus triángulos. La diferencia máxima entre 13 lecturas de suelo en el motor y la malla es de 2 mm. VRAD avisó de subdivisiones de área nula y de la ausencia de lights.rad en el directorio de compilación. Se observan algunas juntas finas y zonas sobreexpuestas al sol.
- La suma SHA-256 del BSP probado es `a903401475783f5b6abb717ebf4fc8658e77cdce4298289e74d42d8795cc4c14`.

## Revisión del portal y el parque

- Se rehizo el paso del portal con jambas diferenciadas, vigas vistas, arco de descarga, escalera exterior y puerta alta. La fachada sur incorpora balcón, barandilla, marco del ventanal, placa roja, bolardo y dos tipos de pavimento en el acceso.
- La pista incorpora dos gradas bajas. Los bancos de listones, farolas con difusor, tramos de valla y columpios son modelos propios. Las posiciones se estimaron a partir del plano, las fotografías y la ortofoto. Los modelos se colocan a la altura de la malla que usa el motor.
- Los edificios lejanos conservan su huella y una altura estimada de cubierta. Se simplificó el perfil de las cubiertas a más de 30 m del recinto para dedicar geometría al entorno inmediato.
- En Sandbox, con el BSP final, una traza con el volumen de un jugador atravesó el paso cubierto y otra chocó con el vallado sin comenzar dentro de un sólido. Los nueve materiales probados cargaron. El bolardo requiere pasar por un lado como en la referencia. [Capturas y registro de la prueba](COMPARATIVAS.md)
- El BSP final contiene 99 archivos de recursos, 60 instancias de modelos estáticos y luz LDR y HDR. La compilación utiliza 58.412 de los 65.536 planos de Source. La primera compilación rápida de esta revisión utilizaba 65.382.

## Base geográfica y compilación

- BSP v20 con iluminación LDR y HDR, VMF editable y recursos propios empotrados. La compilación terminó sin fugas.
- Perímetro georreferenciado de 4.374 m². El MDT LiDAR indica 7,44 m de desnivel dentro del límite. La reconstrucción usa 39,37008 unidades de Source por metro.
- La geometría incluye la pista circular, los jardines, la terraza, los muros y escaleras, la pérgola y el paso del portal. En el entorno hay 300 partes de edificio procedentes de Catastro, calles de OSM y un horizonte 3D derivado del MDT del IGN.
- La primera revisión jugable introdujo tres modelos de árbol propios, ajustó la iluminación y prolongó los cimientos para corregir edificios que parecían flotar en pendientes.

## Comprobaciones

- En la primera revisión jugable se comprobó suelo en siete puntos, el bloqueo en tres pruebas de colisión hacia el exterior, el bloqueo del jugador al caminar hacia el oeste y la carga de ocho materiales.
- Queda repetir el recorrido completo por los accesos y la escalera lateral y modelar con más detalle las fachadas vecinas, el cruce de Creu Reial y el paisaje. [Lista de trabajo](TODO.md)
