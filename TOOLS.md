# Herramientas de Santa Oliva

## Entorno comprobado

- Steam registra Garry’s Mod como aplicación 4000, instalación `GarrysMod` y compilación 27128702. El flujo usa los ejecutables nativos de 64 bits, fechados el 3 de diciembre de 2026. La biblioteca se detecta al compilar mediante `libraryfolders.vdf`. [Facepunch, herramientas de 64 bits](https://gmod.facepunch.com/news/september-2026-update)
- `VBSP` genera la estructura y las colisiones del mapa. `VVIS` calcula la visibilidad. `VRAD` genera la iluminación. `BSPZIP` empotra recursos originales. Probé las cuatro herramientas con un recinto de ensayo sellado y obtuve BSP v20 en modo rápido, iluminación LDR/HDR en modo completo y un material de prueba en el archivo empotrado. Esta prueba verifica el compilador. La validación del mapa se registra en [PROGRESS.md](PROGRESS.md).
- El juego incluye Hammer, el FGD de Garry’s Mod, `studiomdl`, `vtex` y `vpk`. `vpk l <archivo_dir.vpk>` permite comprobar si un modelo o material viene con el juego. El proyecto solo referencia estos recursos por nombre cuando los utiliza.
- Python 3.14 está instalado. `compile_map.py` utiliza la biblioteca estándar y se ejecuta en Windows. Blender 5.0.0 está instalado. QGIS y GDAL no aparecieron en las rutas de aplicaciones consultadas. [Licencia de Blender](https://www.blender.org/about/license/) · [QGIS](https://qgis.org/)

## Producción de materiales en R6

[NumPy y Pillow](BUILD.md) procesan los escaneos, generan la mezcla de detalle, normalizan los vectores de relieve y comprimen los niveles de textura en bloques DXT1 y DXT5 para VTF 7.2. Los generadores escriben las mallas SMD y los archivos QC que recibe `studiomdl`. La prueba Lua verifica las mallas cargadas, los materiales y los recorridos en Sandbox.

## Alternativas evaluadas

| Herramienta | Compatibilidad y dependencias | Decisión |
|---|---|---|
| [Hammer MCP](https://github.com/EpicMorg/Hammer-MCP) | MIT. Servidor de Windows con control del editor Hammer abierto a través de mensajes y enlace MCP por HTTP. Puede exponer operaciones de escritura y guardado. | Se conserva como opción de edición interactiva. La generación automatizada escribe VMF y llama a compiladores nativos. |
| [VMF Skill](https://github.com/bssth/claude-vmf-skill) | MIT. Instrucciones y scripts de consulta de VMF en un paquete de Claude Code. | Se evaluó el patrón de consultar fragmentos del VMF. La regeneración desde los datos y la consulta puntual con herramientas locales cubren el flujo actual. |
| [OSM2VMF](https://github.com/lewa-j/osm2vmf) | Conversor de OSM a VMF y OBJ para Windows. El repositorio consultado ofrece un ejecutable y no muestra una licencia. | El generador del proyecto admite fuentes métricas y tratamiento del relieve. |
| [Blosm](https://github.com/vvoovv/blosm) | Código GPL. Complemento de Blender con importación de OSM y terreno. Su importador de mallas de Google está sujeto a las condiciones de la fuente. | Se conserva como alternativa de importación. Los datos geográficos y el VMF se procesan con scripts reproducibles. |
| [GMod MCP](https://github.com/mathis1M/gmod-mcp) | MIT. Requiere Node.js 20 o posterior, un complemento Lua y un puente nativo dentro del juego. Puede ejecutar Lua y capturar la pantalla en la sesión. | La prueba local usa los comandos y registro del propio juego. |
| [Hammer++ y Tools++](https://ficool2.github.io/HammerPlusPlus-Website/tools.html) | Editor gratuito y compiladores opcionales con compatibilidad declarada con Garry’s Mod. La distribución y las instrucciones provienen del autor. | El conjunto nativo de la instalación permite abrir y compilar el VMF. |
| [Blender Source Tools](https://github.com/Artfunkel/BlenderSourceTools) | GPL v2 o posterior. Complemento de exportación SMD/DMX que requiere una versión compatible de Blender. El MDL se compila con `studiomdl`. | Opción para mallas editadas en Blender. Las mallas SMD programáticas se pueden llevar directamente a `studiomdl`. |
| [GCS GMod](https://github.com/m4bwav/gcs-gmod) | Ejemplo documentado de reconstrucción 1:1, VMF con Python y texturas procedurales. Código MIT y mapa, texturas y capturas CC BY-SA 4.0. | Referencia metodológica de generación y empaquetado. |
| [Compile Pal](https://github.com/ruarai/CompilePal) · [srctools](https://srctools.readthedocs.io/) | El primero organiza compilación y dependencias. El segundo facilita la manipulación de VMF, VPK y BSP desde Python. | Opciones para ampliar la inspección de dependencias. El compilador del juego y el script cubren el proceso de compilación. |

La compilación usa la instalación existente de Garry’s Mod. En el área de trabajo se añadieron Shapely 2.1, NumPy, Pillow, pyproj, tifffile y OpenCV, procedentes de PyPI. Los scripts de generación y prueba usan esos paquetes, el compilador nativo y la API Lua del juego. Las órdenes se describen en [BUILD.md](BUILD.md).

## Delegación en Codex

Se usaron tres subagentes para cartografía, referencias visuales y verificación del conjunto Source. El agente principal integró los datos, escribió la geometría y los materiales y dirigió la compilación y las pruebas. La sesión permitió delegar y los agentes lanzados heredaron el modelo de la sesión. La configuración de Codex admite seleccionar un modelo y esfuerzo por agente donde la cuenta los ofrezca. La disponibilidad y coste deben comprobarse en la cuenta antes de elegir una variante para otra sesión. [Documentación de subagentes de Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents)

Las regeneraciones usan datos intermedios guardados, texturas deterministas y compilación rápida para iterar. La inspección gráfica se reservó para la referencia de Google Maps y el resultado en el motor.

## Recursos creados para las revisiones R3 y R4

El generador `make_streets.py` compone carpintería, forja, señales, ramas y hojas con coordenadas locales en metros. Las mallas pasan a SMD y QC y se compilan con StudioMDL. Pillow y NumPy producen texturas VTF con niveles de detalle y máscaras de recorte. Para la placa se usa la fuente integrada en Pillow. El proyecto conserva tanto las mallas como los modelos compilados.

`check_canopies.py` toma muestras del modelo de alturas. `check_streets.py` analiza la escena y el paquete de recursos. `tests/test_casas.ps1` ejecuta las capturas y las pruebas de Sandbox en PowerShell 7. [Procedimiento](BUILD.md)
