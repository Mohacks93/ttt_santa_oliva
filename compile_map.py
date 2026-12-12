"""Compile a VMF with the Source tools distributed with Garry's Mod."""

import argparse
import io
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import winreg
import zipfile


def find_gmod(override):
    if override is not None:
        candidates = [override]
    else:
        steam_dirs = []
        keys = (
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Valve\Steam", "InstallPath"),
        )
        for hive, key, name in keys:
            try:
                with winreg.OpenKey(hive, key) as handle:
                    steam_dirs.append(Path(winreg.QueryValueEx(handle, name)[0]))
            except OSError:
                pass
        steam_dirs.append(Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Steam")
        libraries = set(steam_dirs)
        for steam in steam_dirs:
            manifest = steam / "steamapps/libraryfolders.vdf"
            if manifest.is_file():
                for entry in re.findall(r'"path"\s+"([^"]+)"', manifest.read_text(encoding="utf-8-sig")):
                    libraries.add(Path(entry.replace("\\\\", "\\")))
        candidates = sorted(libraries)
        candidates = [library / "steamapps/common/GarrysMod" for library in candidates]
    for candidate in candidates:
        if (candidate / "garrysmod/gameinfo.txt").is_file():
            return candidate.resolve()
    raise ValueError("No se encuentra Garry's Mod. Indica su directorio con --gmod.")


def find_tools(gmod):
    for directory in (gmod / "bin/win64", gmod / "bin"):
        if all((directory / (name + ".exe")).is_file() for name in ("vbsp", "vvis", "vrad", "bspzip")):
            return directory
    raise ValueError("La instalación de Garry's Mod no contiene VBSP, VVIS, VRAD y BSPZIP.")


def run_stage(exe, arguments, directory, log):
    # Check the exit code and diagnostic text. Several Source errors exit with code 0.
    command = [str(exe), *map(str, arguments)]
    result = subprocess.run(command, cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    diagnostic = result.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
    with log.open("a", encoding="utf-8") as handle:
        handle.write(f"\n{exe.stem.upper()}\n{subprocess.list2cmdline(command)}\n{diagnostic}\n")
    if result.returncode or re.search(
        r"(?i)\*\*\*\* leaked \*\*\*\*|^error:|^fatal error|couldn't read|can't load|"
        r"material .* not found|could not find material|error loading studio model|"
        r"has no VMT|leaked!|Brush.*(degenerate|with no volume|no visible sides)",
        diagnostic,
        re.MULTILINE,
    ):
        raise ValueError(f"{exe.stem.upper()} falló. Revisa {log}")


def verify_bsp(path, packed_names=()):
    with path.open("rb") as handle:
        header = handle.read(1036)
    if len(header) != 1036 or header[:4] != b"VBSP":
        raise ValueError(f"Archivo BSP incompleto: {path}")
    version = struct.unpack_from("<i", header, 4)[0]
    for index, name in ((0, "entidades"), (4, "visibilidad"), (14, "modelos")):
        offset, size = struct.unpack_from("<2i", header, 8 + index * 16)
        if offset < len(header) or size <= 0 or offset + size > path.stat().st_size:
            raise ValueError(f"Lump de {name} incompleto en el BSP.")
    light_size = sum(struct.unpack_from("<i", header, 12 + index * 16)[0] for index in (8, 53))
    if light_size <= 0:
        raise ValueError("El BSP carece de datos de iluminación.")
    if packed_names:
        offset, size = struct.unpack_from("<2i", header, 8 + 40 * 16)
        with path.open("rb") as handle:
            handle.seek(offset)
            pak_data = handle.read(size)
        with zipfile.ZipFile(io.BytesIO(pak_data)) as pak:
            packed = {entry.replace("\\", "/").lower() for entry in pak.namelist()}
        missing = {name.lower() for name in packed_names} - packed
        if missing:
            raise ValueError(f"Faltan recursos en el BSP: {', '.join(sorted(missing))}")
    return version


def compile_map(args):
    gmod = find_gmod(args.gmod)
    tools = find_tools(gmod)
    source = args.vmf.resolve(strict=True)
    if source.suffix.lower() != ".vmf":
        raise ValueError("Indica un archivo de origen .vmf.")
    output = (args.output or source.with_suffix(".bsp")).resolve()
    if output.suffix.lower() != ".bsp" or output.stem != source.stem:
        raise ValueError("El BSP de salida debe conservar el nombre del archivo VMF.")
    log = (args.log or output.with_suffix(".compile.log")).resolve()
    if log in (source, output):
        raise ValueError("Indica un archivo independiente para el registro.")
    output.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(f"Origen: {source}\nHerramientas: {tools}\n", encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="source_", dir=output.parent) as temp:
        build = Path(temp)
        vmf = build / source.name
        bsp = vmf.with_suffix(".bsp")
        shutil.copyfile(source, vmf)
        game_directory = (args.game or gmod / "garrysmod").resolve()
        items = []
        if args.pack:
            resources = args.pack.resolve(strict=True)
            items = [
                (path.relative_to(resources).as_posix(), path)
                for path in sorted(resources.rglob("*"))
                if path.is_file()
                and path.relative_to(resources).parts[0] in {"materials", "models", "sound", "scripts"}
            ]
            if not items:
                raise ValueError("El directorio --pack no contiene recursos compatibles.")
            if args.game is None:
                # The compilers read custom assets from their game directory. Keep that
                # directory in the temporary build and use the installed VPKs for stock assets.
                game_directory = build / "game"
                game_directory.mkdir()
                shutil.copyfile(gmod / "garrysmod/gameinfo.txt", game_directory / "gameinfo.txt")
                for relative, path in items:
                    destination = game_directory / relative
                    destination.parent.mkdir(exist_ok=True, parents=True)
                    shutil.copyfile(path, destination)
        game = ["-game", game_directory]
        try:
            run_stage(tools / "vbsp.exe", [*game, vmf], build, log)
        finally:
            if vmf.with_suffix(".lin").exists():
                shutil.copyfile(vmf.with_suffix(".lin"), output.with_suffix(".lin"))
                raise ValueError(f"Fuga del mapa. Revisa {output.with_suffix('.lin')}")
        if not bsp.is_file() or not vmf.with_suffix(".prt").is_file():
            raise ValueError(f"VBSP no produjo un BSP con portales válidos. Revisa {log}")
        run_stage(tools / "vvis.exe", [*game, *(["-fast"] if args.fast else []), bsp], build, log)
        lighting = ["-fast", "-ldr"] if args.fast else ["-final", "-both"]
        run_stage(tools / "vrad.exe", [*game, *lighting, bsp], build, log)

        if items:
            manifest = build / "pack.txt"
            manifest.write_text(
                "".join(f"{relative}\n{path}\n" for relative, path in items), encoding="utf-8"
            )
            packed = build / "packed.bsp"
            run_stage(tools / "bspzip.exe", [*game, "-addlist", bsp, manifest, packed], build, log)
            bsp = packed
        version = verify_bsp(bsp, [relative for relative, path in items])
        bsp.replace(output)
    print(f"{output} | VBSP v{version} | {output.stat().st_size:,} bytes")
    print(f"Registro: {log}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vmf", type=Path)
    parser.add_argument("--gmod", type=Path, help="raíz de GarrysMod. Se detecta Steam por defecto")
    parser.add_argument("--game", type=Path, help="directorio gameinfo.txt para compilar con recursos locales")
    parser.add_argument("--output", type=Path, help="destino BSP. Por defecto, junto al VMF")
    parser.add_argument("--log", type=Path, help="destino del registro de los compiladores")
    parser.add_argument("--fast", action="store_true", help="VVIS y VRAD rápidos con iluminación LDR")
    parser.add_argument("--pack", type=Path, help="raíz de los materiales y modelos originales que se empotran")
    try:
        compile_map(parser.parse_args())
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
