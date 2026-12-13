"""Luwu V5 3MF component meshes in the original accessory design frames (mm)."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from manifold3d import Error, Manifold, Mesh

STOCK_SHA = '978f205377949235f62bcc8dc282aa19d9ecb1b07d98c4c4557652ea00c93116'
# Signed, one-based axes in the component file, then translation. The build
# items place parts on separate printer beds, so do not apply those transforms.
FRAMES = {
    'ENCLOSURE_FOR_V1P1': ((2, 3, 1), (-.00011015, 0, 18.0646486)),
    'HEAD_BOTTOM': ((1, 3, -2), (0, -.0000048, 8)),
    'FACE': ((3, -1, -2), (0, -.0000114, 8.576400756835938)),
    'BODY_SHELL_RIGHT': ((2, 3, 1), (.0000012, -.0000019, 17.5)),
    'BODY_SHELL_LEFT': ((3, 2, -1), (0, 0, 16)),
    'THIGH_LEFT_SHELL': ((3, 2, -1), (0, 0, 14.5009995)),
    'THIGH_RIGHT_SHELL': ((-3, 2, 1), (0, 0, 14.5)),
    'JAW': ((1, -3, 2), (0, 0, 15.0500002)),
    'MOUTH_UP_TPU': ((1, 2, 3), (0, 0, 1.2000008)),
    'MOUTH_BOTTOM_TPU': ((1, -3, 2), (0, 0, 3.4999999)),
    'FACE_TOF': ((1, -3, 2), (0, 0, 2.6500015)),
}


def component(archive, name):
    settings = ET.fromstring(archive.read('Metadata/model_settings.config'))
    obj, = (o for o in settings.findall('object')
            if o.find("metadata[@key='name']").get('value') == name)
    top = ET.fromstring(archive.read('3D/3dmodel.model'))
    child, = top.findall(f".//{{*}}object[@id='{obj.get('id')}']//{{*}}component")
    path, = (v for k, v in child.attrib.items() if k.endswith('}path'))
    raw = ET.fromstring(archive.read(path.lstrip('/')))
    shape = raw.find(f".//{{*}}object[@id='{child.get('objectid')}']")
    points = np.array([[v.get(a) for a in 'xyz'] for v in shape.iterfind('.//{*}vertex')], np.float32)
    faces = np.array([[t.get(a) for a in ('v1', 'v2', 'v3')]
                      for t in shape.iterfind('.//{*}triangle')], np.uint32)
    solid = Manifold(Mesh(points, faces))
    if solid.status() != Error.NoError or solid.volume() <= 0:
        raise ValueError(f'Invalid component {name}')
    return solid


def registered(project: Path):
    if sha256(project.read_bytes()).hexdigest() != STOCK_SHA:
        raise ValueError('Re-register the component frames before using another V5 project')

    @lru_cache(maxsize=None)
    def read(name):
        with ZipFile(project) as archive:
            source = component(archive, 'MOUTH_UP_TPU_ASM' if name == 'MOUTH_UP_TPU' else name)
        axes, offset = FRAMES[name]
        matrix = np.array([np.eye(3)[abs(i) - 1] * np.sign(i) for i in axes])
        if np.linalg.det(matrix) != 1:
            raise ValueError(f'Reflected frame for {name}')
        return source.transform(np.column_stack((matrix, offset)))

    return read
