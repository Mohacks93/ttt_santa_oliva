# Muros, plataformas y escaleras

El mapa usa metros en ETRS89 / UTM 31N y una escala de 39,37008 unidades de Source por metro. El origen vertical corresponde a 120 m. Las cifras de esta página describen el modelo construido. La precisión de los planos históricos, las fotos y el MDT limita el ajuste al lugar actual.

## Qué se ha medido y qué se ha deducido

- La [cartografía del ICGC](geodatos/README.md) proporciona las cotas del terreno. Se han tomado muestras a ambos lados de los saltos para evitar que la interpolación del LiDAR convierta un muro en un talud. La rejilla es de 1 m.
- Las [secciones de 1996, p. 155](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=155) distinguen tres niveles. La distribución definitiva se ha contrastado con la [planta de 2009, p. 164](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=164), la ortofoto y las [fotos municipales de 2019, p. 24](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=384358&downloadType=1&idioma=ca#page=24). Se han mantenido las alturas absolutas del ICGC, puesto que el topográfico de 2009 utiliza otra referencia vertical.
- El recuento de peldaños interpreta las líneas transversales de la planta ampliada como contrahuellas, incluida la entrada al rellano. El valor vertical se reparte por igual entre ellas. Los grosores de los muros, la altura de los parapetos, el perfil de las albardillas y la posición de cada quiebro se estiman con las fotos. No se dispone de un levantamiento actual de esos detalles.
- La pista se modela horizontal a 122,96 m, con un diámetro aproximado de 10,48 m. El anillo exterior sube a 123,28 m. La transición opuesta a las gradas conserva una pendiente simplificada.

## Accesos

| Escalera | Sentido de subida | Pie | Rellano | Llegada | Tramos | Contrahuella media |
|---|---|---:|---:|---:|---:|---:|
| Mirador | Norte, junto a la pérgola | 123,68 m | 125,43 m | 127,36 m | 10 + 11 | 17,52 cm |
| Suroeste | Este, desde Vallès | 121,10 m | 121,66 m | 123,21 m | 4 + 11 | 14,07 cm |

El tramo del mirador tiene unos 3,37 m entre ejes de muro y un rellano de 1,50 m de fondo. En el suroeste la escalera se estrecha al seguir la alineación oblicua de Garraf. El pavimento a ambos extremos continúa con la pendiente de la calle o del paseo.

## Perfiles de contención

| Tramo | Longitud modelada en planta | Tratamiento |
|---|---:|---|
| Vallès | 91,54 m | La calle asciende mientras el parque conserva una pendiente suave. El muro pierde altura vista hacia el norte. |
| Paseo alto hasta la escalera | 57,76 m | Mampostería de piedra, coronación clara y 18,48 m de barandilla en la curva. |
| Franja arbolada | 30,28 m | Segundo muro al oeste del paseo, con tierra a una cota intermedia. |
| Garraf | 25,43 m | La calzada gana altura sobre la explanada al acercarse al portal. |
| Límite de fincas | 32,89 m | Cerramiento junto al paseo alto. Faltan parte del enfoscado, vegetación y acabados propios de cada finca. |

## Regeneración y pruebas

[park-levels.json](park-levels.json) recoge los ejes en píxeles de la segunda captura. En los perfiles de muro las columnas tercera y cuarta indican las cotas locales de cada lado y la quinta indica la coronación. En la escalera oeste de la terraza, el cuarto valor es la cota de peldaño y el tercero corresponde al jardín. Los puntos de pavimento y jardín solo tienen una cota. El generador triangula por separado las superficies que comparten un muro y comprueba el área del conjunto. Las líneas auxiliares de [park-features.json](park-features.json) sirven para leer la planta, y los perfiles mandan en la construcción de los muros y escaleras.

La prueba reproducible compara el suelo anterior y el nuevo con la misma rejilla de referencia. Se usan coordenadas enteras locales dentro del perímetro y se excluyen las bandas de 2 m alrededor de perfiles y de 1 m alrededor de escaleras. Son 3.239 muestras. La diferencia absoluta media baja de 0,215 m a 0,073 m y la raíz del error cuadrático medio baja de 0,360 m a 0,131 m. El MDT también se usa para la generación, por lo que estos valores miden interpolación y ajuste a esa fuente. No cuantifican el error frente a una medición independiente en la calle.

Con el entorno de [BUILD.md](BUILD.md) se puede ejecutar la prueba desde la raíz del proyecto.

```powershell
python check_levels.py --log capturas/revision-cotas/prueba-motor.txt
```

El registro se obtiene en una copia local de prueba del BSP en Sandbox. El [script de diagnóstico](tests/capture_cotas.lua) solo se activa en una partida individual llamada `ttt_santa_oliva_cotas`. No forma parte del mapa instalado. Las pruebas desplazan una caja de 32 × 32 × 72 unidades con trazas horizontales y verticales, comprobando apoyos cada 3 unidades como máximo. Las trazas de perímetro se realizan a 12 m sobre el origen local. Las 13 lecturas verticales del BSP se comparan con la malla generada. Este control complementa el recorrido manual y deja pendientes saltos y recorridos laterales fuera de las líneas probadas.
