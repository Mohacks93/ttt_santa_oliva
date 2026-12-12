"""Resample the cached public IGN elevation GeoTIFFs to ETRS89 / UTM 31N."""
import json
from pathlib import Path

import numpy as np
from pyproj import Transformer
import tifffile


def export(source, output, x0, y0, x1, y1, step, description):
    with tifffile.TiffFile(source) as tif:
        tiepoints = tif.pages[0].geotiff_tags['ModelTiepoint']
        x_scale, y_scale, _ = tif.pages[0].geotiff_tags['ModelPixelScale']
        crs = tif.pages[0].geotiff_tags.get('ProjectedCSTypeGeoKey', 4326)
        data = tif.asarray().astype(float)
    x, y = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step))
    lng, lat = Transformer.from_crs(25831, crs, always_xy=True).transform(x, y)
    ix = (lng - tiepoints[3]) / x_scale - 0.5
    iy = (tiepoints[4] - lat) / y_scale - 0.5
    if ix.min() < 0 or iy.min() < 0 or ix.max() >= data.shape[1] - 1 or iy.max() >= data.shape[0] - 1:
        raise ValueError(f'La cobertura de {source.name} no incluye toda la rejilla')
    ix0, iy0 = np.floor(ix).astype(int), np.floor(iy).astype(int)
    tx, ty = ix - ix0, iy - iy0
    values = (data[iy0, ix0] * (1 - tx) + data[iy0, ix0 + 1] * tx) * (1 - ty)
    values += (data[iy0 + 1, ix0] * (1 - tx) + data[iy0 + 1, ix0 + 1] * tx) * ty
    if not np.all(np.isfinite(values)) or np.any(values < -100):
        raise ValueError(f'Faltan datos válidos en {source.name}')
    payload = {'crs': 'EPSG:25831', 'x0': x0, 'y0': y0, 'step': step,
               'width': values.shape[1], 'height': values.shape[0],
               'source': description, 'rows': values.round(3).tolist()}
    output.write_text(json.dumps(payload) + '\n', encoding='utf-8')
    print(output.name, values.shape, (round(values.min(), 2), round(values.max(), 2)))


def main():
    base = Path(__file__).parent
    export(base / 'ign-near.tif', base / 'terrain.json', 407560, 4599870, 407960, 4600300, 5,
           'IGN, MDT05, servicio WCS INSPIRE Elevacion4258_5')
    export(base / 'ign-far.tif', base / 'terrain-far.json', 399945, 4592300, 415545, 4607900, 200,
           'IGN, MDT200, servicio WCS INSPIRE Elevacion4258_200')


if __name__ == '__main__':
    main()
