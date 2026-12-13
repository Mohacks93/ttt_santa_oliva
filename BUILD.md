# Instalación y compilación

## Jugar

1. En Steam, abre las propiedades de Garry’s Mod y selecciona **Archivos instalados → Explorar**.
2. Copia `ttt_santa_oliva.bsp` a `garrysmod/maps/` dentro de esa instalación.
3. En **Sandbox**, selecciona Santa Oliva al iniciar una partida local. También puedes abrir la consola y ejecutar `map ttt_santa_oliva`.

El BSP incluye los materiales y los modelos propios del arbolado, las fachadas, las señales, los bancos, las farolas, la valla y los columpios. El cielo 2D procede del contenido base que distribuye Garry’s Mod. En Sandbox hay un punto de inicio en la explanada.

## Compilar el VMF incluido

Desde esta carpeta, en PowerShell con Python 3 y Garry’s Mod instalados, ejecuta:

```powershell
python compile_map.py ttt_santa_oliva.vmf --pack assets
```

El script detecta las bibliotecas de Steam. Puedes indicar la raíz de la instalación con `--gmod`. Añade `--fast` para compilar con VVIS rápido e iluminación LDR. La opción predeterminada ejecuta VVIS completo y VRAD final en LDR y HDR. La compilación intermedia usa una carpeta temporal con los materiales originales y empotra los VMT y VTF con BSPZIP. La aparición de un archivo `.lin` indica una fuga y permite mostrarla en Hammer con **Map → Load Pointfile**.

Para editar con Hammer, abre el VMF y añade `assets/materials` y `assets/models` al contenido disponible para la configuración de edición. El porxo y la pérgola son brushes editables. `model_source/` contiene las mallas SMD y los archivos QC del arbolado y mobiliario. Esta compilación usa directamente geometría de Source y no requiere un archivo Blender.

## Regenerar el VMF

El VMF y sus materiales ya están incluidos. Si partes de la cartografía, instala Python 3.11 o posterior y crea un entorno local. En la primera regeneración, Catastro requiere acceso a Internet. El servicio puede cambiar su cartografía con el tiempo.

```powershell
python -m venv .venv
$santaPython = '.venv/Scripts/python.exe'
& $santaPython -m pip install "shapely>=2.1,<2.2" numpy pyproj "pillow>=10.1" tifffile opencv-python-headless
& $santaPython geodatos/export_catastro.py --fetch
& $santaPython geodatos/export_roof_heights.py
& $santaPython make_materials.py
& $santaPython make_trees.py
& $santaPython make_park_props.py
& $santaPython make_streets.py
& $santaPython make_porxo.py
& $santaPython generate_map.py --catastro geodatos/catastro_lidar.json
& $santaPython compile_map.py ttt_santa_oliva.vmf --pack assets
```

El cruce de alturas LiDAR requiere las rejillas y los controles publicados en `geodatos/`. Consulta su [guía de procedencia y regeneración](geodatos/README.md) para reconstruirlos. Conserva los archivos catastrales originales en la caché de generación según su licencia.

## Verificación

Para repetir las 15 capturas en Windows con Steam abierto, utiliza PowerShell 7 desde esta carpeta. Sustituye la ruta de ejemplo por la carpeta que contiene `gmod_win64.exe`. El comando abre una instancia de prueba, actualiza las imágenes y el registro en `capturas/revision-porxo` y cierra únicamente esa instancia. Puedes indicar otro directorio de capturas con `-OutputDir` y otro BSP con `-Bsp`.

```powershell
./tests/test_casas.ps1 -Gmod 'D:/SteamLibrary/steamapps/common/GarrysMod'
```

Para comprobar el perfil de las dos escaleras del parque, la cobertura de la malla y la concordancia con las cotas guardadas en la última prueba de GMod, ejecuta los siguientes comandos. Si se ha modificado la geometría, usa un registro nuevo o prescinde del argumento `--log` para comprobar solo la malla.

```powershell
& $santaPython check_canopies.py
& $santaPython check_levels.py --log capturas/revision-porxo/prueba-motor.txt
& $santaPython check_streets.py --log capturas/revision-porxo/prueba-motor.txt
& $santaPython tests/check_gallery.py
```

Sin argumento, `check_streets.py` analiza el VMF, las posiciones y los archivos de los modelos. Con el registro también lee el BSP y contrasta los materiales y las mallas con las pruebas del motor. El script de diagnóstico `tests/capture_casas.lua` solo se activa en una partida local para un jugador con la copia temporal `ttt_santa_oliva_casas.bsp`. Se instala en `garrysmod/lua/autorun` durante la prueba y se retira al terminar. Las imágenes se escriben en `garrysmod/data/santa_oliva_casas`. El BSP normal funciona por sí solo.

[Datos de partida y método de prueba](COTAS.md) · [Control de las fachadas y el arbolado](FACHADAS.md)


Consulta [PROGRESS.md](PROGRESS.md) para las pruebas de esta compilación y [COMPARATIVAS.md](COMPARATIVAS.md) para las vistas en motor y sus referencias. El paquete de instalación solo requiere el BSP.

### Serie de control de la R4

La opción `-BaseR4` selecciona el inventario de la R4 y las mismas cámaras que la R5. Especifica el archivo histórico con `-Bsp`. Las capturas se guardan en `capturas/base-r4`. La prueba habitual usa la R5 y añade dos trazados de jugador entre el pie y el rellano de la capilla.

```powershell
./tests/test_casas.ps1 -Gmod 'D:/SteamLibrary/steamapps/common/GarrysMod' -BaseR4 -Bsp 'D:/SteamLibrary/steamapps/common/GarrysMod/garrysmod/maps/ttt_santa_oliva_r4.bsp'
```
