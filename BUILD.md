# Instalación y compilación

## Jugar

La copia local instalada con sufijo de revisión se abre con `map ttt_santa_oliva_r11`. Para una instalación desde el repositorio sigue estos pasos.

1. En Steam, abre las propiedades de Garry’s Mod y selecciona **Archivos instalados → Explorar**.
2. Copia `ttt_santa_oliva.bsp` a `garrysmod/maps/` dentro de esa instalación.
3. En **Sandbox**, selecciona Santa Oliva al iniciar una partida local. También puedes abrir la consola y ejecutar `map ttt_santa_oliva`.

El BSP incluye los materiales y los modelos propios del arbolado, las fachadas, las señales, los bancos, las farolas, la valla y los columpios. El cielo 2D procede del contenido base que distribuye Garry’s Mod. En Sandbox hay un punto de inicio en la explanada.

## Compilar el VMF incluido

Desde esta carpeta, en PowerShell con Python 3 y Garry’s Mod instalados, ejecuta el comando siguiente.

```powershell
python compile_map.py ttt_santa_oliva.vmf --pack assets
```

El script detecta las bibliotecas de Steam. Puedes indicar la raíz de la instalación con `--gmod`. Añade `--fast` para compilar con VVIS rápido e iluminación LDR. La opción predeterminada ejecuta VVIS completo y VRAD final en LDR y HDR. La compilación intermedia usa una carpeta temporal con los materiales originales y empotra los VMT y VTF con BSPZIP. La aparición de un archivo `.lin` indica una fuga y permite mostrarla en Hammer con **Map → Load Pointfile**.

Para editar con Hammer, abre el VMF y añade `assets/materials` y `assets/models` al contenido disponible para la configuración de edición. El porxo y la pérgola son brushes editables. `model_source/` contiene las mallas SMD y los archivos QC del arbolado y mobiliario. Esta compilación usa directamente geometría de Source y no requiere un archivo Blender.

## Regenerar el VMF

El VMF y sus materiales ya están incluidos. Si partes de la cartografía, instala Python 3.11 o posterior y crea un entorno local. En la primera regeneración, Catastro y los escaneos de Poly Haven requieren acceso a Internet. El servicio puede cambiar su cartografía con el tiempo.

```powershell
python -m venv .venv
$santaPython = '.venv/Scripts/python.exe'
& $santaPython -m pip install "shapely>=2.1,<2.2" numpy pyproj "pillow>=12.2" tifffile opencv-python-headless
& $santaPython geodatos/export_catastro.py --fetch
& $santaPython geodatos/export_roof_heights.py
& $santaPython make_materials.py
& $santaPython make_trees.py
& $santaPython make_park_props.py
& $santaPython make_streets.py
& $santaPython make_porxo.py
& $santaPython make_scans.py
& $santaPython make_canopies.py
& $santaPython make_playground.py
& $santaPython make_facades.py
& $santaPython make_senyals.py
& $santaPython make_jardineria.py
& $santaPython make_accesos.py
& $santaPython make_viales.py
& $santaPython escalera_sw.py
& $santaPython puertas.py
& $santaPython mobiliari.py
& $santaPython font_valles.py
& $santaPython make_rampa.py
& $santaPython font_porxo.py
& $santaPython generate_map.py --catastro geodatos/catastro_lidar.json
& $santaPython compile_map.py ttt_santa_oliva.vmf --pack assets
```

Los últimos pasos sustituyen materiales y mallas de revisiones anteriores. Ejecuta `make_viales.py` y `escalera_sw.py` después de `make_streets.py` y de los demás generadores de materiales. El primero prepara los acabados, las señales y el mobiliario del viario y el segundo crea los peldaños de granito, el álamo, las pilonas y la tapa de registro. Si cambias la escalera en `park-levels.json`, vuelve a ejecutar `escalera_sw.py` antes de generar el VMF para que coincidan las losas visibles y la superficie de paso. Para cambiar el trazado de Garraf o el cruce norte, edita `viales.py` y regenera el VMF. Mantén la escala UV de los materiales en `generate_map.py`.

Ejecuta `puertas.py` para crear los tres materiales de las hojas móviles. `make_playground.py` genera los postes y las bisagras fijas. `mobiliari.py` compila bancos y papeleras a partir de la madera de `.scans/`. Admite la misma opción `--cache` que `make_scans.py`. El propio generador del VMF coloca el mobiliario y construye las puertas con entidades de Source.

`make_streets.py` genera la escalera y la carpintería del patio de Vallès. `font_valles.py` construye la fuente con el desagüe y crea los acabados de metal. Ejecuta a continuación `make_rampa.py` para preparar el panel, el armario y la canaleta de la plaza. `font_porxo.py` genera la segunda fuente, incluida la rejilla y el caño. Ejecuta este paso después de `font_valles.py`. Los perfiles de la rampa están en `park-levels.json`. Mantén alineados los cinco puntos de `ramp` con los puntos tercero a séptimo de `terrace`.

El script de escaneos comprueba cada SHA-256 de `scans.json` y guarda los originales en `.scans/`. Admite `--cache RUTA` para reutilizar una descarga. Para recompilar el VMF con los recursos de `assets/` puedes omitir toda la regeneración. La compresión de las texturas se probó con Pillow 13.

El cruce de alturas LiDAR requiere las rejillas y los controles publicados en `geodatos/`. Consulta su [guía de procedencia y regeneración](geodatos/README.md) para reconstruirlos. Conserva los archivos catastrales originales en la caché de generación según su licencia.

## Verificación

Para repetir las 15 capturas en Windows con Steam abierto, utiliza PowerShell 7 desde esta carpeta. Sustituye la ruta de ejemplo por la carpeta que contiene `gmod_win64.exe`. El comando abre una instancia de prueba, actualiza las imágenes y el registro en `capturas/revision-cami` y cierra únicamente esa instancia. Puedes indicar otro directorio de capturas con `-OutputDir` y otro BSP con `-Bsp`.

```powershell
./tests/test_casas.ps1 -Gmod 'D:/SteamLibrary/steamapps/common/GarrysMod'
```

### Serie de control de la R10

Conserva el [BSP de R10](https://github.com/Mohacks93/ttt_santa_oliva/blob/31b69fab0cfc0b4647470c75ff378b6ba8f12255/ttt_santa_oliva.bsp) para el control de las 15 cámaras de R11. El parámetro `-BaseR10` selecciona `tests/capture_base_r10.lua` y guarda imágenes y registro en `capturas/base-r10/`. Ejecútalo una vez cerrada la instancia anterior.

```powershell
./tests/test_casas.ps1 -Gmod 'D:/SteamLibrary/steamapps/common/GarrysMod' -BaseR10 -Bsp 'D:/SteamLibrary/steamapps/common/GarrysMod/garrysmod/maps/ttt_santa_oliva_r10.bsp'
```

### Serie de control de la R9

Para repetir la comparación histórica, usa las 15 cámaras de la R10 con el mobiliario y los materiales de la R9. El parámetro `-BaseR9` selecciona `tests/capture_base_r9.lua` y guarda el resultado en `capturas/base-r9/`. Los seis bloqueos en la rampa y el del acceso a la fuente corresponden a la geometría antigua. Las capturas originales de las puertas siguen en `capturas/revision-puertas/`.

```powershell
./tests/test_casas.ps1 -Gmod 'D:/SteamLibrary/steamapps/common/GarrysMod' -BaseR9 -Bsp 'D:/SteamLibrary/steamapps/common/GarrysMod/garrysmod/maps/ttt_santa_oliva_r9.bsp'
```

### Serie de control de la R8

Usa el BSP de R8 guardado antes de la actualización. `-BaseR8` requiere indicar `-Bsp` y selecciona `tests/capture_base_r8.lua`, con el inventario de R8 y las cámaras de R9. Las quince vistas de control se guardan en `capturas/base-r8/`. Los seis bloqueos en esta serie documentan el límite antiguo.

```powershell
./tests/test_casas.ps1 -Gmod 'D:/SteamLibrary/steamapps/common/GarrysMod' -BaseR8 -Bsp 'D:/SteamLibrary/steamapps/common/GarrysMod/garrysmod/maps/ttt_santa_oliva_r8.bsp'
```

### Serie de control de la R7

Para repetir la comparación usa el BSP de R7 guardado antes de la actualización. `-BaseR7` requiere indicar `-Bsp` y selecciona `tests/capture_base_r7.lua`, con el inventario histórico y las cámaras de R8. Las quince vistas de control se guardan en `capturas/base-r7/`. La carpeta `capturas/revision-accesos/` conserva los encuadres de la galería [R6 y R7](CompararR7.html). Si la serie de control ya está disponible y las cámaras siguen iguales, puedes reutilizarla.

```powershell
./tests/test_casas.ps1 -Gmod 'D:/SteamLibrary/steamapps/common/GarrysMod' -BaseR7 -Bsp 'D:/SteamLibrary/steamapps/common/GarrysMod/garrysmod/maps/ttt_santa_oliva_r7.bsp'
```

### Geometría y galería

Para comprobar el perfil de las dos escaleras del parque, la cobertura de la malla y la concordancia con las cotas guardadas en la última prueba de GMod, ejecuta los siguientes comandos. Si se ha modificado la geometría, usa un registro nuevo o prescinde del argumento `--log` para comprobar solo la malla.

```powershell
& $santaPython check_canopies.py
& $santaPython check_levels.py --log capturas/revision-cami/prueba-motor.txt
& $santaPython check_streets.py --log capturas/revision-cami/prueba-motor.txt
& $santaPython tests/build_plan.py
& $santaPython tests/check_gallery.py
```

Tras regenerar el VMF y obtener los dos registros, `tests/build_plan.py` actualiza el plano y la tabla de recorridos de `Comparar.html`. La prueba `tests/check_gallery.py` exige 30 capturas de 1280 × 720, las mismas 15 cámaras por versión y los 80 recorridos libres en R11. La serie de control debe reproducir los bloqueos de R10 en `cami_1`, `cami_2`, `baixada` y `font_porxo`. Las cinco trazas del último escalón comprueban el cambio de material. Además, `check_streets.py` mide el área sin cubrir en el frente del escalón del BSP. Si cambia el mobiliario, actualiza en la prueba de Lua los orígenes y ángulos de `seats` y `bins` según el VMF. El control de galería comprueba que coinciden.

En la instancia temporal, el jugador acciona las tres puertas con la orden `IN_USE`. El registro conserva las posiciones angulares, los cruces con el volumen de colisión del jugador y los resultados de cierre. Para revisar una compilación preliminar indica `--fast --bsp RUTA` en `check_streets.py` junto con el registro de esa prueba. Para la entrega se exigen ambas iluminaciones.

Sin argumento, `check_streets.py` analiza el VMF, las posiciones y los archivos de los modelos. Con el registro también lee el BSP y contrasta los materiales y las mallas con las pruebas del motor. El script de diagnóstico `tests/capture_casas.lua` solo se activa en una partida local para un jugador con la copia temporal `ttt_santa_oliva_casas.bsp`. Se instala en `garrysmod/lua/autorun` durante la prueba y se retira al terminar. Las imágenes se escriben en `garrysmod/data/santa_oliva_casas`. El BSP normal funciona por sí solo.

[Datos de partida y método de prueba](COTAS.md) · [Control de las fachadas y el arbolado](FACHADAS.md)


Consulta [PROGRESS.md](PROGRESS.md) para las pruebas de esta compilación y [COMPARATIVAS.md](COMPARATIVAS.md) para las vistas en motor y sus referencias. El paquete de instalación solo requiere el BSP.
