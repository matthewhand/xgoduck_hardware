"""Index vendor geometry only. The original project stays on the user's computer."""

from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from zlib import crc32

import numpy as np

from stock import STOCK_SHA


def transform(element):
    frame = np.eye(4)
    frame[:3] = np.fromstring(element.get('transform'), sep=' ').reshape(4,3).T
    return frame


def byte_range(raw, member):
    """The export reads only these compressed bytes, never a user-supplied path."""
    header = member.header_offset
    name, extra = unpack_from('<HH', raw, header + 26)
    offset = header + 30 + name + extra
    if member.compress_type not in (0, 8):
        raise ValueError(member.filename)
    return dict(offset=offset, size=member.compress_size, method=member.compress_type,
                bytes=member.file_size, crc=member.CRC)


def index(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != STOCK_SHA:
        raise ValueError('Wrong V5 stock project')
    result = dict(sha256=STOCK_SHA, crc=crc32(data), bytes=len(data), plates=[])
    with ZipFile(path) as archive:
        model = ET.fromstring(archive.read('3D/3dmodel.model'))
        settings = ET.fromstring(archive.read('Metadata/model_settings.config'))
        for i, plate in enumerate(settings.findall('plate'), 1):
            parts = []
            for instance in plate.findall('model_instance'):
                key = instance.find("metadata[@key='object_id']").get('value')
                meta = settings.find(f"object[@id='{key}']")
                name = meta.find("metadata[@key='name']").get('value')
                slot = int(meta.find("metadata[@key='extruder']").get('value'))
                child, = model.findall(f".//{{*}}object[@id='{key}']//{{*}}component")
                item, = model.findall(f".//{{*}}item[@objectid='{key}']")
                source, = (v.lstrip('/') for k, v in child.attrib.items() if k.endswith('}path'))
                member = archive.getinfo(source)
                xml = archive.read(member)
                if xml.count(b'<mesh>') != 1 or b':' in xml.split(b'<mesh>')[1].split(b'</mesh>')[0]:
                    raise ValueError(f'Unexpected mesh format for {name}')
                # Bake both transforms, including the skate supports' rotations.
                frame = transform(item) @ transform(child)
                vertices = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', xml), float)
                if len(vertices) != xml.count(b'<vertex ') or not len(vertices):
                    raise ValueError(f'Incomplete geometry for {name}')
                actual = vertices @ frame[:3,:3].T + frame[:3,3]
                bottom = actual.min(0)
                if abs(bottom[2]) > .02:
                    raise ValueError(f'Check bed contact of {name}: {bottom}')
                frame[2,3] -= bottom[2]
                parts.append(dict(id=int(key), name=name, slot=slot, frame=frame,
                                  low=bottom[:2], high=actual.max(0)[:2],
                                  triangles=xml.count(b'<triangle '), **byte_range(data, member)))
            low = np.min([p['low'] for p in parts], axis=0)
            high = np.max([p['high'] for p in parts], axis=0)
            centre = (low + high) / 2
            if np.max(high - low) > 260:
                raise ValueError(f'Plate {i} too wide for U1')
            for part in parts:
                frame = part.pop('frame')
                frame[:2,3] += 135 - centre
                part['transform'] = ' '.join(f'{v:.10g}' for v in frame[:3].T.flat)
                part['bounds'] = np.round(np.array([part.pop('low'), part.pop('high')]) + 135 - centre, 4).tolist()
            result['plates'].append(parts)
    if [len(p) for p in result['plates']] != [8,11,7,4,1,1,5,10,3]:
        raise ValueError('Unexpected bed layout')
    return result


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stock', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    args.output.write_text(json.dumps(index(args.stock), indent=2) + '\n', encoding='utf8')
