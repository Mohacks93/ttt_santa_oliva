# Estado de Santa Oliva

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
