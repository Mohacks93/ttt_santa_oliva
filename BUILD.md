# InstalaciÃ³n y compilaciÃ³n

## Jugar

1. En Steam, abre las propiedades de Garryâ€™s Mod y selecciona **Archivos instalados â†’ Explorar**.
2. Copia `ttt_santa_oliva.bsp` a `garrysmod/maps/` dentro de esa instalaciÃ³n.
3. En **Sandbox**, selecciona Santa Oliva al iniciar una partida local. TambiÃ©n puedes abrir la consola y ejecutar `map ttt_santa_oliva`.

El BSP incluye los materiales y los modelos propios del arbolado, las fachadas, las seÃ±ales, los bancos, las farolas, la valla y los columpios. El cielo 2D procede del contenido base que distribuye Garryâ€™s Mod. En Sandbox hay un punto de inicio en la explanada.

## Compilar el VMF incluido

Desde esta carpeta, en PowerShell con Python 3 y Garryâ€™s Mod instalados, ejecuta:

```powershell
python compile_map.py ttt_santa_oliva.vmf --pack assets
```

El script detecta las bibliotecas de Steam. Puedes indicar la raÃ­z de la instalaciÃ³n con `--gmod`. AÃ±ade `--fast` para compilar con VVIS rÃ¡pido e iluminaciÃ³n LDR. La opciÃ³n predeterminada ejecuta VVIS completo y VRAD final en LDR y HDR. La compilaciÃ³n intermedia usa una carpeta temporal con los materiales originales y empotra los VMT y VTF con BSPZIP. La apariciÃ³n de un archivo `.lin` indica una fuga y permite mostrarla en Hammer con **Map â†’ Load Pointfile**.

Para editar con Hammer, abre el VMF y aÃ±ade `assets/materials` y `assets/models` al contenido disponible para la configuraciÃ³n de ediciÃ³n. El porxo y la pÃ©rgola son brushes editables. `model_source/` contiene las mallas SMD y los archivos QC del arbolado y mobiliario. Esta compilaciÃ³n usa directamente geometrÃ­a de Source y no requiere un archivo Blender.

## Regenerar el VMF

El VMF y sus materiales ya estÃ¡n incluidos. Si partes de la cartografÃ­a, instala Python 3.11 o posterior y crea un entorno local. En la primera regeneraciÃ³n, Catastro requiere acceso a Internet. El servicio puede cambiar su cartografÃ­a con el tiempo.

```powershell
python -m venv .venv
$santaPython = '.venv/Scripts/python.exe'
& $santaPython -m pip install "shapely>=2.1,<2.2" numpy "pillow>=10.1" tifffile opencv-python-headless
& $santaPython geodatos/export_catastro.py --fetch
& $santaPython geodatos/export_roof_heights.py
& $santaPython make_materials.py
& $santaPython make_trees.py
& $santaPython make_park_props.py
& $santaPython make_streets.py
& $santaPython generate_map.py --catastro geodatos/catastro_lidar.json
& $santaPython compile_map.py ttt_santa_oliva.vmf --pack assets
```

El cruce de alturas LiDAR requiere las rejillas y los controles publicados en `geodatos/`. Consulta su [guÃ­a de procedencia y regeneraciÃ³n](geodatos/README.md) para reconstruirlos. Conserva los archivos catastrales originales en la cachÃ© de generaciÃ³n segÃºn su licencia.

## VerificaciÃ³n

Para comprobar el perfil de las dos escaleras, la cobertura de la malla y la concordancia con las cotas guardadas en la Ãºltima prueba de GMod, ejecuta el siguiente comando. Si se ha modificado la geometrÃ­a, usa un registro nuevo o prescinde del argumento `--log` para comprobar solo la malla.

```powershell
& $santaPython check_canopies.py
& $santaPython check_levels.py --log capturas/revision-casas/prueba-motor.txt
& $santaPython check_streets.py --log capturas/revision-casas/prueba-motor.txt
```

Sin argumento, `check_streets.py` analiza el VMF, las posiciones y los archivos de los modelos. Con el registro tambiÃ©n lee el BSP y contrasta los materiales y las mallas con las pruebas del motor. El script de diagnÃ³stico `tests/capture_casas.lua` solo se activa en una partida local para un jugador con la copia temporal `ttt_santa_oliva_casas.bsp`. Se instala en `garrysmod/lua/autorun` durante la prueba y se retira al terminar. Las imÃ¡genes se escriben en `garrysmod/data/santa_oliva_casas`. El BSP normal funciona por sÃ­ solo.

[Datos de partida y mÃ©todo de prueba](COTAS.md) Â· [Control de las fachadas y el arbolado](FACHADAS.md)


Consulta [PROGRESS.md](PROGRESS.md) para las pruebas de esta compilaciÃ³n y [COMPARATIVAS.md](COMPARATIVAS.md) para las vistas en motor y sus referencias. El paquete de instalaciÃ³n solo requiere el BSP.
