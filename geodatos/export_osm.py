"""Convert a cached OSM XML extract to EPSG:25831 for Source generation."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from pyproj import Transformer


def tags_of(element):
    return {tag.get('k'): tag.get('v') for tag in element.findall('tag')}


def main():
    base = Path(__file__).parent
    osm = ET.parse(base / 'osm.xml').getroot()
    project = Transformer.from_crs(4326, 25831, always_xy=True)
    nodes = {}
    points = []
    for node in osm.findall('node'):
        node_id = int(node.get('id'))
        xy = project.transform(float(node.get('lon')), float(node.get('lat')))
        nodes[node_id] = [round(xy[0], 3), round(xy[1], 3)]
        tags = tags_of(node)
        if tags:
            points.append({'id': node_id, 'xy': nodes[node_id], 'tags': tags})

    buildings, streets, areas = [], [], []
    for way in osm.findall('way'):
        way_id = int(way.get('id'))
        line = [nodes[int(ref.get('ref'))] for ref in way.findall('nd')]
        tags = tags_of(way)
        is_ring = len(line) > 3 and line[0] == line[-1]
        is_building = 'building' in tags or 'building:part' in tags
        if is_ring and is_building:
            buildings.append({'id': way_id, 'ring': line, 'tags': tags})
        elif 'highway' in tags and tags.get('area') != 'yes':
            streets.append({'id': way_id, 'line': line, 'tags': tags})
        elif is_ring and tags:
            areas.append({'id': way_id, 'ring': line, 'tags': tags})

    result = {'crs': 'EPSG:25831', 'buildings': buildings, 'streets': streets,
              'points': points, 'areas': areas}
    (base / 'osm_features.json').write_text(json.dumps(result, ensure_ascii=False) + '\n', encoding='utf-8')
    print({key: len(value) for key, value in result.items() if isinstance(value, list)})


if __name__ == '__main__':
    main()
