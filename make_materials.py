"""Generate original tileable Source materials used by Santa Oliva."""
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image


SIZE = 256
PALETTES = {
    "gelosia": ((146, 78, 56), 14, "lattice"),
    "llosa": ((170, 166, 149), 15, "slab"),
    "tapia": ((152, 127, 105), 21, "render"),
    "llamborda": ((87, 94, 103), 13, "brick"),
    "franja": ((171, 166, 152), 10, "brick"),
    "vorera": ((159, 100, 79), 12, "brick"),
    "xapa": ((146, 150, 145), 15, "corrugated"),
    "corten": ((126, 70, 42), 25, "plaster"),
    "asphalt": ((105, 103, 95), 14, "gravel"),
    "asphalt_red": ((145, 83, 72), 15, "gravel"),
    "saulo": ((164, 143, 111), 17, "gravel"),
    "grass": ((89, 107, 53), 28, "grass"),
    "grass_dry": ((114, 110, 67), 28, "grass"),
    "hill": ((90, 100, 64), 29, "grass"),
    "rock_hill": ((120, 115, 93), 26, "grass"),
    "walk": ((172, 168, 152), 10, "pavers"),
    "terrace": ((163, 145, 137), 11, "tiles"),
    "court": ((181, 176, 162), 8, "plaster"),
    "coping": ((174, 167, 146), 12, "plaster"),
    "masonry": ((125, 102, 83), 24, "stone"),
    "brick": ((148, 105, 76), 17, "brick"),
    "historic_brick": ((155, 118, 89), 24, "historic_brick"),
    "arch_brick": ((165, 121, 86), 23, "historic_brick"),
    "portal_pavers": ((139, 137, 128), 13, "tiles"),
    "walk_brick": ((147, 106, 90), 13, "brick"),
    "plaster_sand": ((178, 153, 113), 12, "plaster"),
    "plaster_light": ((188, 175, 151), 10, "plaster"),
    "plaster_rose": ((167, 129, 111), 12, "plaster"),
    "plaster_ochre": ((178, 142, 93), 12, "plaster"),
    "plaster_gray": ((149, 144, 126), 11, "plaster"),
    "roof": ((133, 87, 67), 17, "roof"),
    "roof_aged": ((114, 84, 66), 17, "roof"),
    "wood": ((91, 67, 45), 15, "wood"),
    "shutter": ((63, 71, 51), 8, "wood"),
    "metal": ((85, 86, 81), 7, "plaster"),
    "dark": ((41, 43, 42), 4, "plaster"),
    "glass": ((63, 76, 80), 7, "plaster"),
}


def noise(rng, size):
    lattice = rng.normal(0, 1, (size + 1, size + 1))
    lattice[-1] = lattice[0]
    lattice[:, -1] = lattice[:, 0]
    # Interpolate a periodic lattice without duplicating its last sample.
    coords = np.arange(SIZE) * size / SIZE
    index = coords.astype(int)
    frac = coords - index
    frac = frac * frac * (3 - 2 * frac)
    top = lattice[index[:, None], index] * (1 - frac) + lattice[index[:, None], index + 1] * frac
    lower = lattice[index[:, None] + 1, index] * (1 - frac) + lattice[index[:, None] + 1, index + 1] * frac
    return top * (1 - frac[:, None]) + lower * frac[:, None]


def stone(rng, x, y):
    columns, rows = 8, 11
    # Roughly coursed rubble with chipped edges and visible pale lime joints.
    x = x + noise(rng, 22)*1.6 + noise(rng, 62)*.82
    y = y + noise(rng, 18)*1.8 + noise(rng, 73)*.74
    first = np.full(x.shape, np.inf)
    second = first.copy()
    colour = np.zeros(x.shape)
    for cy in range(rows):
        for cx in range(columns):
            px = (cx + rng.uniform(.16, .84)) * SIZE / columns
            py = (cy + rng.uniform(.18, .82)) * SIZE / rows
            dx = (x - px + SIZE / 2) % SIZE - SIZE / 2
            dy = (y - py + SIZE / 2) % SIZE - SIZE / 2
            distance = (abs(dx)**2.7 + abs(dy * 1.55)**2.7)**(1/2.7)
            colour = np.where(distance < first, rng.normal(0, 19), colour)
            second = np.minimum(second, np.maximum(first, distance))
            first = np.minimum(first, distance)
    seam = second - first
    mortar = 30 + 8*noise(rng, 85)
    rock = colour + 9*noise(rng, 40) + 10*noise(rng, 126) - 30*np.exp(-abs(seam-3.)/2.3)
    return np.where(seam < 2.45, mortar, rock)


def texture(name, palette, strength, pattern):
    seed = sum((index + 1) * ord(char) for index, char in enumerate(name))
    rng = np.random.default_rng(seed)
    y, x = np.indices((SIZE, SIZE))
    broad = noise(rng, 8)
    detail = noise(rng, 32)
    grain = rng.normal(0, 1, (SIZE, SIZE))
    variation = strength * (.37 * broad + .29 * detail + .22 * grain)
    if pattern == "slab":
        # The joints of the concrete slabs are partly colonised by grass.
        k = (x + .42*detail + .52*grain) % 128
        variation += np.where(k<4.2, -97+12*grain, np.where(k<6, 12, 0))
        variation += np.where(x<128, 3.5, -3.5)
    if pattern == "render":
        eroded = noise(rng,5)+noise(rng,18)*.39+grain*.19
        variation += np.where(eroded>.48,stone(rng,x,y)*.84-26,3*grain)
    if pattern == "corrugated":
        variation += 21*np.sin(x*math.tau/8) - 12*(x%8 == 3)
    if name == "corten":
        variation += 8*detail + 6*np.cos(x*math.tau/11 + broad) + 10*noise(rng, 62)
    if pattern == "lattice":
        a,b = abs(x%16-8),abs(y%16-8)
        hole = (a<7)&(b<7)&(abs(a-b)>1)
        variation += np.where(hole, -72, 18)
    if pattern == "stone":
        variation += stone(rng, x, y)
    elif pattern in ("pavers", "tiles", "brick", "historic_brick"):
        width, height = {"pavers": (16, 16), "tiles": (64, 32), "brick": (32, 16),
                         "historic_brick": (32, 8)}[pattern]
        row = y // height
        pos = x + (row % 2) * (width // 2)
        grid = rng.normal(0, 7, (SIZE // height, SIZE // width))
        variation += grid[row, (pos // width) % (SIZE // width)]
        mortar = (pos % width < 1.1) | (y % height < 1.2)
        joint = 10 if pattern == "historic_brick" else -23
        variation = np.where(mortar, joint + detail * (4 if pattern == "historic_brick" else 3), variation)
        if pattern == "historic_brick":
            variation += np.maximum(0, broad + detail * .35) * 11
    elif pattern == "roof":
        row = y // 32
        pos = (x + (row % 2) * 4) % 16
        variation += -19 * np.cos(pos * math.tau / 16) + 10 * np.cos(pos * math.tau / 16 + 1.2)
        variation -= np.where(y % 32 < 2, 27, 0)
    elif pattern == "wood":
        variation += 5 * np.sin(y * math.tau / 16 + broad * .5)
        variation += 3 * np.sin(y * math.tau / 4 + detail * .3)
    elif pattern == "grass":
        if name == "grass":
            variation += 10*noise(rng, 74) + 7*noise(rng, 118)
        variation += 9 * np.sign(grain) * np.minimum(1, np.abs(grain))
    rgb = np.asarray(palette)[None, None, :] + variation[:, :, None]
    return Image.fromarray(np.uint8(rgb.clip(0, 255)))


def vtf(image):
    header = bytearray(80)
    header[:4] = b"VTF\x00"
    alpha = image.mode == "RGBA"
    struct.pack_into("<IIIHHIHH", header, 4, 7, 2, 80, SIZE, SIZE, 0x200C if alpha else 0, 1, 0)
    struct.pack_into("<3f", header, 32, .35, .35, .35)
    # RGB888, all mip levels, no low-resolution thumbnail, depth 1.
    struct.pack_into("<fIBiBBH", header, 48, 1.0, 0 if alpha else 2, 9, -1, 0, 0, 1)
    mips = [
        image.resize((1 << mip, 1 << mip), Image.Resampling.BOX).tobytes()
        for mip in range(9)
    ]
    return bytes(header) + b"".join(mips)


def main():
    assets = Path(__file__).parent / "assets" / "materials" / "santa_oliva"
    assets.mkdir(parents=True, exist_ok=True)
    for name, (palette, strength, pattern) in PALETTES.items():
        (assets / f"{name}.vtf").write_bytes(vtf(texture(name, palette, strength, pattern)))
        surface = {
            "grass": "grass", "gravel": "gravel", "stone": "rock", "wood": "wood"
        }.get(pattern, "concrete")
        (assets / f"{name}.vmt").write_text(
            f'LightmappedGeneric\n{{\n "$basetexture" "santa_oliva/{name}"\n'
            f' "$surfaceprop" "{surface}"\n}}\n', encoding="ascii",
        )


if __name__ == "__main__":
    main()
