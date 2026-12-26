# R7 · Vallès, la terraza y el lateral del Porxo

[Ver los cambios desde 15 cámaras](CompararR7.html) · [Registro de R6](capturas/base-r6/prueba-motor.txt) · [Registro de R7](capturas/revision-accesos/prueba-motor.txt)

## La curva que obligaba a ir pegado al muro

La primera captura del jugador apunta a la unión del paseo alto con Vallès. Al reconstruir la línea central del trazo verde, la colisión del mapa atravesaba el paso. La R7 conserva el trazado de referencia y mueve la barrera hasta el borde exterior de la franja marcada en este punto. Esta corrección suma 25,67 m² dentro del contorno. El resto del perímetro mantiene su posición.

| Control en planta | R6 | R7 |
| --- | ---: | ---: |
| Superficie dentro del anillo | 4.374,31 m² | 4.399,98 m² |
| Hueco mínimo ante el remate norte | 0,92 m | 2,72 m |
| Recorridos del norte que terminan sin choque | 2 de 7 | 7 de 7 |

El hueco se calcula en la geometría del mapa. A la distancia mínima entre el eje del muro y el perímetro se restan la mitad del ancho de la tapa de piedra de 48,5 cm y la mitad del grosor de la colisión de 25 cm. El resultado representa el espacio físico entre ambas caras antes de descontar el volumen del jugador. La anchura real de la calle no se ha medido sobre el terreno.

La [vista desde el cruce](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5477452,1.8941389&heading=186&pitch=-6&fov=90) y el [giro desde Vallès](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5476942,1.8940365&heading=151&pitch=-5&fov=90) muestran, en marzo de 2025, el carril rojizo con bordes blancos, la coronación de piedra y la transición a la acera. Se corrigieron la pendiente, el borde antes cortado y la continuidad del color en el giro. Se añadieron las señales, el bolardo, los registros, el aparcabicis, el banco del lado este y dos farolas. La posición de cada pieza, el giro de la pintura y las cotas intermedias son estimaciones apoyadas en la planta.

## Comprobación en Garry’s Mod

En una partida local de Sandbox, `util.TraceHull` avanza en intervalos de hasta tres unidades con un volumen de 32 × 32 × 72 unidades de Source, máscara de jugador y un margen de subida de 17,9 unidades. La prueba comprueba el espacio de paso y el apoyo en el suelo. No reproduce las aceleraciones de un jugador al correr.

| Recorrido | R6 | R7 |
| --- | --- | --- |
| Giro desde la terraza, `nord_gir` | Bloqueado | Libre |
| Entrada por Vallès, `nord_acces` | Bloqueada | Libre |
| Diagonal de subida y bajada, `nord_rampa` y `nord_baixada` | Ambas bloqueadas | Ambas libres |
| Paso interior, `nord_interior` | Bloqueado | Libre |
| Cruce en ambos sentidos, `nord_valles` y `nord_terrassa` | Ambos fuera de la barrera anterior | Ambos libres dentro del área jugable |

Los dos cruces que antes daban resultado positivo estaban al otro lado de la barrera. Por eso se prueban también la entrada, la salida y el giro. La prueba `limit_nord_pas` sale en dirección al exterior y debe chocar con el límite nuevo. [Comparación del giro](CompararR7.html#04-nord) · [Vista transversal](CompararR7.html#05-pas)

## El árbol y la esquina del Porxo

La segunda captura se corresponde con la [vista elevada del lateral](CompararR7.html#01-lateral). En las panorámicas de junio de 2024 se distingue la jardinera que había quedado sin representar, con un muro sobre Garraf y un fondo de arbustos bajo el olivo. La forma de la copa, los troncos y el remate junto al acceso se contrastaron desde [Garraf](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470243,1.893928&heading=39&pitch=7&fov=90) y [la entrada de la capilla](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5470569,1.8940626&heading=311&pitch=7&fov=95).

- La jardinera tiene cuerpo de mampostería, tapa de piedra y tierra independiente de la acera. El olivo nace sobre la tierra, con varios troncos, brotes plateados y la copa recortada del lado de la capilla. Se desactivó la sombra opaca del modelo que ennegrecía el pavimento en la R6.
- El borde lleva masas de flores y vegetación colgante. Los colores y el porte se inspiran en las vistas de calle. Las variedades botánicas y la distribución de cada grupo son interpretaciones.
- Se reconstruyeron la celosía en 36 paños de lamas alternas, los apoyos y dos bancos bajo la pérgola. Los pasamanos de la escalera siguen cada tramo y el rellano. Las dimensiones de la cerrajería se estimaron visualmente.
- La piedra del lateral y el ladrillo usan texturas propias de 1024 × 1024 con mapas de normales. La banda de adoquín llega al umbral y enlaza con la calle. El encuentro de las juntas y el color del desgaste siguen siendo aproximados.

## Fachadas y vegetación

Se revisaron las carpinterías, persianas, portones, barandillas y arcos en las [casas de Santa Oliva](CompararR7.html#10-santa), [Creu Reial](CompararR7.html#11-creu) y [Vallès](CompararR7.html#12-arcades). Las huellas proceden de Catastro y las alturas se apoyan en el LiDAR disponible. Tres frentes adicionales en el acceso norte incluyen los dos óculos altos. La proporción de las hojas de ventana, el estado de cada persiana y los interiores tras el vidrio siguen siendo aproximaciones.

La [vista del parque desde Vallès](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=41.5474991,1.8937935&heading=47&pitch=-5&fov=95) orienta la posición de la vegetación baja del talud. El modelo usa troncos, ramas y brotes con volumen. Las hojas y flores pequeñas se dibujan mediante materiales recortados sobre superficies curvas. Las alturas de referencia de catorce copas se verifican en [el control LiDAR](check_canopies.py).

## Alcance temporal

Las panorámicas citadas son las más recientes que se pudieron consultar en esos puntos. Las referencias de 2026 del [Ayuntamiento de Olesa](https://www.olesademontserrat.cat/article/olesa-festa-santa-oliva-2026) aportan contexto de las fiestas. Quedan por verificar sobre el terreno las medidas finas y los cambios posteriores a las panorámicas. Las fotos externas se consultan mediante enlaces. El comparador distribuye capturas del mapa tomadas con la misma cámara en ambas versiones.

[Generadores y compilación](BUILD.md) · [Procedencia de las referencias](SOURCES.md) · [Trabajo pendiente](TODO.md)
