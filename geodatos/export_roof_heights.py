"""Estimate roof heights for the locally cached massing footprints from ICGC LiDAR."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json

import cv2
import numpy as np
import tifffile

from icgc_height_checks import BASE, X0, Y1, point


LAYER = 'model-alcaries-catalunya-lidar-1m-2021-2023'


def calibrate(shades):
    path = BASE / 'icgc-roof-height-points.json'
    if path.exists():
        controls = json.loads(path.read_text(encoding='utf-8'))
    else:
        # Select a spread of intensities across the local tile.
        rng = np.random.default_rng(57683)
        pixels = []
        for value in (0, 3, 10, 25, 45, 70, 90, 110, 130, 170, 200):
            matches = np.argwhere(shades == value)
            for idx in rng.choice(len(matches), size=min(3, len(matches)), replace=False):
                row, column = matches[idx]
                pixels.append((int(column), int(row)))
        command = partial(point, layer=LAYER, width=400, height=420, property_name='Alçària')
        with ThreadPoolExecutor(max_workers=3) as pool:
            controls = list(pool.map(command, pixels))
        path.write_text(json.dumps(controls, indent=2) + '\n', encoding='utf-8')
    samples = np.array([shades[int(Y1 - control['y']), int(control['x'] - X0)] for control in controls])
    heights = np.array([control['z'] for control in controls])
    validation = np.arange(len(heights)) % 4 == 2
    train = np.polyfit(samples[~validation], heights[~validation], 1)
    error = heights[validation] - np.polyval(train, samples[validation])
    rms = round(float(np.sqrt(np.mean(error**2))), 4)
    if rms > 0.15:
        raise ValueError(f'No se pudo calibrar el modelo de alturas. RMS {rms} m.')
    coefficients = np.polyfit(samples, heights, 1)
    print('Validación independiente de alturas, RMS', rms, 'm')
    return np.polyval(coefficients, shades), rms


def footprint_samples(geometry, terrain):
    outer = np.array(geometry['ring'], dtype=float) - np.array((X0, Y1))
    outer[:, 1] *= -1
    holes = [np.array(hole, dtype=float) - np.array((X0, Y1)) for hole in geometry['holes']]
    for hole in holes:
        hole[:, 1] *= -1
    contours = [ring.astype(np.float32) for ring in [outer, *holes]]
    column_start, row_start = np.maximum(0, np.floor(outer.min(axis=0)).astype(int))
    column_end, row_end = np.minimum((terrain.shape[1], terrain.shape[0]), np.ceil(outer.max(axis=0)).astype(int))
    samples = []
    for row in range(row_start, row_end):
        for column in range(column_start, column_end):
            position = (column + 0.5, row + 0.5)
            if cv2.pointPolygonTest(contours[0], position, False) < 0:
                continue
            if any(cv2.pointPolygonTest(hole, position, False) >= 0 for hole in contours[1:]):
                continue
            samples.append(terrain[row, column])
    return np.array(samples)


def main():
    shades = tifffile.imread(BASE / 'wms-building-heights.tif')[:, :, 0]
    terrain, rms = calibrate(shades)
    original = json.loads((BASE / 'catastro_features.json').read_text(encoding='utf-8'))
    coverage = 0
    for building in original['buildings']:
        values = footprint_samples(building, terrain)
        roof_heights = values[values >= 1.2]
        if len(roof_heights) >= 4 and len(roof_heights) >= len(values) * 0.5:
            for percentile in (25, 50, 90):
                building[f'roof_p{percentile}_m'] = round(float(np.percentile(roof_heights, percentile)), 2)
            building['roof_lidar_points'] = len(roof_heights)
            coverage += 1
    original['roof_source'] = 'ICGC model of building heights 1 m, LiDAR 2021–2023. WMS calibrated to point heights.'
    original['roof_calibration_holdout_rms_m'] = rms
    output = BASE / 'catastro_lidar.json'
    output.write_text(json.dumps(original) + '\n', encoding='utf-8')
    print(output.name, coverage, 'de', len(original['buildings']), 'partes con estimación LiDAR')


if __name__ == '__main__':
    main()
