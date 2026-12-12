"""Capture numerical ICGC point checks and validate a WMS display raster."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
import tifffile


BASE = Path(__file__).parent
SERVICE = 'https://geoserveis.icgc.cat/servei/catalunya/elevacions-territorial/wms'
LAYER = 'model-elevacions-terreny-catalunya-lidar-50cm-2021-2023'
X0, Y1 = 407560.0, 4600300.0
TILE_STEP = 0.5


def point(pixel, layer=LAYER, width=800, height=840, property_name='Elevació'):
    column, row = pixel
    params = {
        'SERVICE': 'WMS', 'VERSION': '1.3.0', 'REQUEST': 'GetFeatureInfo',
        'CRS': 'EPSG:25831', 'BBOX': '407560,4599880,407960,4600300',
        'WIDTH': width, 'HEIGHT': height, 'LAYERS': layer, 'QUERY_LAYERS': layer,
        'STYLES': '', 'FORMAT': 'image/png', 'INFO_FORMAT': 'application/json',
        'I': column, 'J': row,
    }
    with urlopen(f'{SERVICE}?{urlencode(params)}', timeout=20) as response:
        feature = json.load(response)['features'][0]
    x, y = feature['geometry']['coordinates']
    return {'x': x, 'y': y, 'z': float(feature['properties'][property_name])}


def main():
    output = BASE / 'icgc-height-points.json'
    if output.exists():
        controls = json.loads(output.read_text(encoding='utf-8'))
    else:
        pixels = [(column, row) for row in (75, 220, 335, 410, 500, 575, 720)
                  for column in (100, 280, 390, 510, 700)]
        with ThreadPoolExecutor(max_workers=3) as pool:
            controls = list(pool.map(point, pixels))
        output.write_text(json.dumps(controls, indent=2) + '\n', encoding='utf-8')
    gray = tifffile.imread(BASE / 'wms-height.tif')[:, :, 0]
    z = [control['z'] for control in controls]
    i = np.floor([(control['x'] - X0) / TILE_STEP for control in controls]).astype(int)
    j = np.floor([(Y1 - control['y']) / TILE_STEP for control in controls]).astype(int)
    shades = gray[j, i]
    held_out = np.arange(len(shades)) % 4 == 2
    train = np.polyfit(shades[~held_out], np.array(z)[~held_out], 1)
    error = np.array(z)[held_out] - np.polyval(train, shades[held_out])
    validation_rms = round(float(np.sqrt(np.mean(error ** 2))), 4)
    validation_max = round(float(np.max(np.abs(error))), 4)
    if validation_max > 0.15:
        raise ValueError(f'La rampa del WMS no coincide con los puntos de control: {validation_max} m')
    coefficients = np.polyfit(shades, z, 1)
    elevation = np.polyval(coefficients, gray)
    # Native pixel centers at 0.25 + 0.5*k metres. To sample the 1 m UTM
    # lattice, average the four adjacent centers and extend the outer edge.
    elevated = np.pad(elevation, 1, mode='edge')
    values = (elevated[:-1:2, :-1:2] + elevated[1::2, :-1:2] +
              elevated[:-1:2, 1::2] + elevated[1::2, 1::2]) * 0.25
    values = values[::-1]
    payload = {
        'crs': 'EPSG:25831', 'x0': X0, 'y0': Y1 - TILE_STEP * gray.shape[0],
        'step': 1, 'width': values.shape[1], 'height': values.shape[0],
        'source': 'ICGC MDT LiDAR 50 cm 2021–2023. Cotas estimadas de la escala gris WMS mediante controles numéricos.',
        'gray_to_m_coefficients': coefficients.tolist(), 'holdout_count': int(np.count_nonzero(held_out)),
        'holdout_rms_m': validation_rms, 'holdout_max_error_m': validation_max,
        'rows': values.round(3).tolist(),
    }
    output = BASE / 'terrain-icgc.json'
    output.write_text(json.dumps(payload, ensure_ascii=False) + '\n', encoding='utf-8')
    print(output.name, values.shape, (round(values.min(), 2), round(values.max(), 2)))
    print('Error RMS independiente', validation_rms, 'error máximo', validation_max, 'm')


if __name__ == '__main__':
    main()
