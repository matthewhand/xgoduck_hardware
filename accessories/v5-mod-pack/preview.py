"""Export a compact, non-printable turntable in the V1.1 enclosure frame."""

import argparse
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from curve import PIVOTS, parts, joint, cad
from optics import widened
from rear import BACK, SIM, TAIL, receiver
from stock import registered

# One indexed stream of signed positions in hundredths of a millimetre and
# unsigned triangle indices. The slicing files are never derived from this mesh.
class Scene:
    def __init__(self):
        self.meshes = []
        self.stream = bytearray()
        self.pivots = {}

    def add(self, group, color, vertices, faces, skin='', hinge=''):
        if np.max(np.abs(vertices)) >= 327 or len(vertices) >= 65536:
            raise ValueError((group, len(vertices), vertices.min(0), vertices.max(0)))
        self.meshes.append(dict(group=group, color=color, offset=len(self.stream), count=len(vertices),
                                indices=faces.size, skin=skin, hinge=hinge))
        self.stream.extend(np.rint(vertices * 100).astype('<i2').tobytes())
        self.stream.extend(faces.astype('<u2').tobytes())

    def solid(self, group, color, solid, transform=None, **kwargs):
        mesh = solid.simplify(.07).to_mesh()
        points = mesh.vert_properties[:, :3]
        self.add(group, color, transform(points) if transform else points, mesh.tri_verts, **kwargs)

    def save(self, directory):
        directory.mkdir(exist_ok=True, parents=True)
        (directory / 'v5-parts.bin').write_bytes(self.stream)
        meta = dict(meshes=self.meshes, pivots=self.pivots, bytes=len(self.stream))
        (directory / 'v5-parts.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf8')
        print(len(self.meshes), 'meshes', len(self.stream), 'bytes')


def robot(scene, read):
    import mujoco as mj
    for rolling, file in [(True, 'roller/robot.xml'), (False, 'robot_walk.xml')]:
        model = mj.MjModel.from_xml_path(str(SIM / 'model' / file))
        data = mj.MjData(model)
        mj.mj_forward(model, data)
        trunk = data.body('trunk_base').xpos
        def world(points):
            return ((points - trunk) * 1000)[..., [1,2,0]] + [.00628,39.25512,57.33226]
        for i in range(model.ngeom):
            if model.geom_group[i] != 2 or model.geom_dataid[i] < 0:
                continue
            k = model.geom_dataid[i]
            name = model.mesh(k).name
            foot = name.endswith(('ankle', 'tire'))
            if (rolling and not foot) or name == 'head_roll':
                continue
            v = model.mesh_vert[model.mesh_vertadr[k]:model.mesh_vertadr[k]+model.mesh_vertnum[k]]
            f = model.mesh_face[model.mesh_faceadr[k]:model.mesh_faceadr[k]+model.mesh_facenum[k]]
            color = 'shell' if name.endswith(('hip_pitch', 'trunk_base')) else 'joint'
            if foot:
                color = 'dark' if 'tire' in name else 'bill'
            group = ('skates' if rolling else 'feet') if foot else 'body'
            scene.add(group, color, world(v @ data.geom_xmat[i].reshape(3,3).T + data.geom_xpos[i]), f, name)

    def link(name, points):
        q = data.body(name)
        return world((points / 1000) @ q.xmat.reshape(3,3).T + q.xpos)

    rot = Rotation.from_quat([-.5, .5, -.5, .5]).as_matrix()
    collar = runpy.run_path(str(TAIL / 'necklace/necklace.py'))
    for solid in collar['build']():
        scene.solid('arms', 'green', solid, lambda p: link('neck', p @ rot.T + [20,0,14.5]))

    beak = BACK.parent / 'v5-dino-beak'
    d = runpy.run_path(str(beak / 'export-preview.py'))
    teeth = runpy.run_path(str(beak / 'coprint/coprint.py'))
    brow = runpy.run_path(str(BACK.parent / 'v5-face-plates/magnetic/brow.py'))
    for name, _, _, v, f in d['stock_head'](SIM.parents[1]):
        scene.add('body', 'shell' if name == 'head-shell' else 'dark', link('jaw_soft', v), f)
    scene.pivots['jaw'] = link('jaw_soft', np.array(d['HINGE'])).tolist()
    for side, pad in [('upper', read('MOUTH_UP_TPU').rotate((180,0,0)).translate((0,-43.840,11))),
                      ('lower', read('MOUTH_BOTTOM_TPU').translate((0,-15.54,2.8)))]:
        def position(p):
            return link('jaw_soft', d['registered'](p, side))
        hinge = 'jaw' if side == 'lower' else ''
        item = teeth['build'](side, read)
        scene.solid('body', 'bill', item['stock'], position, hinge=hinge,
                    skin='head_roll' if side == 'upper' else '')
        scene.solid('body', 'dark', pad, position, hinge=hinge)
        scene.solid('teeth', 'ivory', item['soft'], position, hinge=hinge)
        if side == 'lower':
            beard = teeth['CHIN']['build'](item['stock'])['beard']
            scene.solid('beard', 'green', beard, position, hinge=hinge)
        else:
            scene.solid('mask', 'gold', brow['front'](widened()), position)
            tusks = teeth['CAD']['build'](item['stock'], 'upper', teeth=False, tusks=True)
            scene.solid('tusks', 'ivory', tusks, position)


def rear(scene, read):
    scene.solid('stock', 'joint', read('ENCLOSURE_FOR_V1P1'))
    scene.solid('receiver', 'joint', receiver())
    guard = runpy.run_path(str(BACK / 'rounded-guard/rounded.py'))
    _, _, rails, plain, _, _ = guard['base']()
    scene.solid('rails', 'gold', rails)
    scene.solid('plain', 'green', plain)
    scene.solid('guard', 'green', guard['rounded'](4,12,25,5.92,-10,-3)[0])
    scene.solid('contact', 'green', guard['rails']['build']()[4])
    scute = runpy.run_path(str(TAIL / 'roll-shoe-cover/scute-cover.py'))
    cover, _, yoke, _, pads, _ = scute['build']('low-scales')
    scene.solid('tail-base', 'green', cover)
    scene.solid('scales', 'scale', pads - cover)
    scene.solid('runners', 'scale', scute['SOURCE']['build']()[4] - cover)
    scene.solid('yoke', 'dark', yoke)
    scene.pivots['short'] = [cad['ROOT'].tolist(), cad['KNEE'].tolist()]
    for name, (group, solid) in cad['components']().items():
        if name in ('rail-addition', 'tail-cover', 'root-yoke') or 'screw' in name:
            continue
        key = 'long-tip' if name == 'distal-link' else 'short-tail'
        hinge = dict(mount='', proximal='short1', distal='short2')[group]
        scene.solid(key, 'gold' if 'link' in name else 'dark', solid, hinge=hinge)
    scene.solid('short-tip', 'gold', cad['components']('short')['distal-link'][1], hinge='short2')
    scene.pivots['curve'] = [v.tolist() for v in PIVOTS]
    for i, solid in enumerate(parts()):
        hinge = f'curve{i}' if i else ''
        scene.solid('curve', 'gold' if i else 'dark', solid, hinge=hinge)
        if i < 3:
            scene.solid('curve', 'dark', joint(i, cad['join'](cad['shaft']())), hinge=hinge)
    stack = runpy.run_path(str(BACK / 'stack/stack.py'))
    scene.solid('deck', 'dark', stack['deck'](camera_only=True))
    scene.solid('stack', 'dark', stack['deck']())
    scene.solid('stack', 'bill', stack['cartridge']())
    step = (0, stack['STEP'], 0)
    scene.solid('second', 'green', stack['cartridge']().translate(step))
    scene.solid('second', 'gold', stack['pin'](30).translate(step))
    scene.solid('lock', 'gold', stack['pin']())
    scene.solid('m3', 'steel', stack['fasteners'](12))
    scene.solid('bolts', 'steel', stack['fasteners'](8, seat=-6.2))
    camera = runpy.run_path(str(BACK / 'grove-shoulder/duckling.py'))
    _, pieces, cap, hardware = camera['design']()
    for key, color in [('pack','green'), ('face','shell'), ('bill','bill'), ('eyes','dark')]:
        scene.solid('camera', color, pieces[key])
    scene.solid('camera', 'shell', cap)
    for name, part in hardware.items():
        scene.solid('camera', 'dark' if name != 'lens' else 'lens', part)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stock', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    sys.path.append(str(SIM.parents[1] / '.cache/qualification-deps'))
    scene = Scene()
    read = registered(args.stock)
    robot(scene, read)
    rear(scene, read)
    scene.save(args.output)
