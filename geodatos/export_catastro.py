"""Extract residential massing footprints from public Catastro INSPIRE GML."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
import xml.etree.ElementTree as ET


GML = '{http://www.opengis.net/gml/3.2}'
BUILDING = '{http://inspire.jrc.ec.europa.eu/schemas/bu-ext2d/2.0}'
X0, Y0, X1, Y1 = 407560, 4599880, 407960, 4600300
SERVICE = 'https://ovc.catastro.meh.es/INSPIRE/wfsBU.aspx'


def ring_coordinates(element):
    values = list(map(float, element.text.split()))
    return [values[index:index + 2] for index in range(0, len(values), 2)]


def load_buildings(source, fetch):
    if source.exists() or not fetch:
        return ET.parse(source).getroot()
    bbox = f'{X0},{Y0},{X1},{Y1},urn:ogc:def:crs:EPSG::25831'
    params = {'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature',
              'TYPENAMES': 'bu:BuildingPart', 'BBOX': bbox,
              'SRSNAME': 'urn:ogc:def:crs:EPSG::25831', 'COUNT': 2000}
    with urlopen(f'{SERVICE}?{urlencode(params)}', timeout=60) as response:
        raw = response.read()
    root = ET.fromstring(raw)
    if root.tag != f'{GML}FeatureCollection':
        raise ValueError(f'El servidor WFS no devolvió edificios: {root.tag}')
    source.write_bytes(raw)
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='Descarga del WFS si falta la caché')
    args = parser.parse_args()
    base = Path(__file__).parent
    root = load_buildings(base / 'catastro-parts.gml', args.fetch)
    features = []
    for building in root.iter(f'{BUILDING}BuildingPart'):
        identifier = building.get(f'{GML}id')
        floor_count = building.findtext(f'{BUILDING}numberOfFloorsAboveGround')
        if not floor_count or int(floor_count) < 1:
            continue
        for index, polygon in enumerate(building.iter(f'{GML}PolygonPatch')):
            exterior = polygon.find(f'{GML}exterior//{GML}posList')
            if exterior is None:
                continue
            outer = ring_coordinates(exterior)
            if len(outer) < 4 or outer[0] != outer[-1]:
                raise ValueError(f'Anillo catastral inválido {identifier}')
            x, y = zip(*outer)
            if max(x) < X0 or min(x) > X1 or max(y) < Y0 or min(y) > Y1:
                continue
            holes = [ring_coordinates(hole) for hole in polygon.findall(f'{GML}interior//{GML}posList')]
            features.append({'id': f'{identifier}:{index}', 'ring': outer, 'holes': holes,
                             'levels': int(floor_count),
                             'tags': {'building': 'yes', 'building:levels': floor_count}})
    output = {'crs': 'EPSG:25831', 'source': 'Dirección General del Catastro, INSPIRE BuildingPart',
              'buildings': features}
    (base / 'catastro_features.json').write_text(json.dumps(output) + '\n', encoding='utf-8')
    print(len(features), 'huellas con plantas sobre rasante')


if __name__ == '__main__':
    main()
