# Estado de Santa Oliva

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
