"""Shape the tail's roll shoes as three overlapping dinosaur scales per side."""

import argparse
import json
from pathlib import Path
import runpy

import numpy as np
from manifold3d import Manifold


HERE = Path(__file__).resolve().parent
SOURCE = runpy.run_path(str(HERE / 'cover.py'))
TAIL = SOURCE['tail']
FORK = SOURCE['rails']
TO_TRUNK = runpy.run_path(str(HERE.parent / 'tail_physics.py'))['trunk']
DESIGNS = ('full-scales', 'short-scales', 'rounded-heel', 'tucked-lip', 'low-scales')


def seated(sign, fore, lateral, height):
    return np.array([sign * lateral + .00628, height + 39.25512, fore + 57.33226])


def scale_panel(a, b, c, relief_scale=1.):
    def point(span, edge, relief=0):
        return ((1 - span) * ((1 - edge) * a + edge * c) + span * b) - [0, 0, relief * relief_scale]

    shell = []
    crests = []
    for back, crown, tip in ((.02, .22, .43), (.27, .48, .69), (.54, .72, .92)):
        # Flattened, overlapping leaves taper toward the rounded outer skid.
        stations = ((back, .57, (2.2, 5.4, 1.30)),
                    (crown - .02, .12, (3.1, 5.2, 1.65)),
                    (crown + .06, .92, (2.8, 4.4, 1.48)),
                    (tip, .47, (2.9, 2.9, 1.55)))
        def bead(x, y, depth, radii):
            return TAIL['egg'](point(x, y, depth), np.array(radii) * [1, relief_scale, relief_scale])

        leaf = Manifold.batch_hull([bead(x, y, .65, radii) for x, y, radii in stations])
        ridge = Manifold.batch_hull([bead(x, y, depth, radii) for x, y, depth, radii in (
            (back + .06, .52, 1.25, (2.1, 3.8, .94)),
            (crown, .46, 2.45, (4.1, 5.3, 1.20)),
            (tip - .025, .39, 1.28, (1.6, 2.0, .95)),
        )])
        shell.append(leaf)
        crests.append(ridge)
    return TAIL['join'](shell), TAIL['join'](crests)


def guard_side(design, sign):
    foot = seated(sign, -64, 39, -66.5)
    root = np.array([sign * 37.8, -26, -2.4])
    if design == 'full-scales':
        return scale_panel(seated(sign, -60, 39, -8), seated(sign, -62, 67, -69), foot)
    if design == 'short-scales':
        top, outside = seated(sign, -63, 41, -27), seated(sign, -62, 58, -68)
        radius = 3.25
        capsule = SOURCE['capsule']
        edge = capsule(top, outside, radius) + capsule(outside, foot, radius)
        panel, ridge = scale_panel(top, outside, foot, .78)
        return edge + panel + capsule(foot, root, 2.25), ridge
    if design == 'rounded-heel':
        crown = seated(sign, -61, 41, -47)
        tip = seated(sign, -62, 54.4, -63)
        pads = ((foot, (4.2, 4.4, 3.4)),
                (crown, (4.4, 5.6, 2.8)), (tip, (4., 4.8, 3.25)))
        heel = Manifold.batch_hull([TAIL['egg'](point, radii) for point, radii in pads])
        inset = TAIL['egg'](seated(sign, -60.5, 45, -60), (5.5, 6.7, 1.5))
        return (heel - inset) + SOURCE['capsule'](foot, root, 2.25), Manifold()
    if design == 'low-scales':
        # Retain the original lateral roll point and remove the high sail.
        top, outside = seated(sign, -62, 41, -44), seated(sign, -62, 67, -69)
        panel, ridge = scale_panel(top, outside, foot, .59)
        capsule = SOURCE['capsule']
        pad = TAIL['egg'](outside, (4.5, 4.5, 4.5))
        edge = capsule(top, outside, 3.25) + capsule(outside, foot, 3.25)
        return panel + pad + edge + capsule(foot, root, 2.25), ridge
    lip = Manifold.batch_hull([TAIL['egg'](point, radii) for point, radii in (
        (seated(sign, -62, 43, -52), (3.6, 3.6, 2.6)),
        (seated(sign, -64, 48.5, -63), (3.5, 4.4, 3.)), (foot, (3., 3.9, 3.)),
    )])
    return lip + SOURCE['capsule'](foot, root, 2.25), Manifold()


def build(design='full-scales'):
    if design not in DESIGNS:
        raise ValueError(f'Unknown tail guard design {design!r}')
    if design == 'full-scales':
        cover, released, yoke, fixed, runners = SOURCE['build']()
    else:
        _, fixed, cover, released, yoke = TAIL['base'](.25)
        runners = Manifold()
    both = [guard_side(design, sign) for sign in (-1, 1)]
    panels, ridges = (TAIL['join'](pieces) for pieces in zip(*both))
    # Fold the scales into the original rounded shoes and clear all service geometry.
    keepout = TAIL['block'](-38.4, 38.4, 22.9, 30.1, -14, -3.1)
    keepout += TAIL['join'](Manifold.cylinder(21, 3.6, 3.6, 48).translate((sign * 34.5, 26.5, -18))
                            for sign in (-1, 1))
    panels, ridges = panels - keepout, ridges - keepout
    plates = runners + panels
    guard = plates + ridges
    greens = {
        'full-scales': ('#386f60', '#a5c97b'),
        'short-scales': ('#3a7163', '#7a9c73'),
        'rounded-heel': ('#527067', '#527067'),
        'tucked-lip': ('#4c655e', '#4c655e'),
        'low-scales': ('#426f63', '#82a47b'),
    }
    parts = zip((plates - cover, guard - plates - cover), greens[design])
    return cover, released, yoke, fixed, guard, tuple((solid, color) for solid, color in parts if not solid.is_empty())


def preview(parts):
    output = []
    for solid, color in parts:
        mesh = solid.to_mesh()
        output.append(dict(vertices_m=TO_TRUNK(mesh.vert_properties[:, :3]).round(7).reshape(-1).tolist(),
                           triangles=mesh.tri_verts.reshape(-1).tolist(), color=color))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--design', choices=DESIGNS, default='full-scales')
    parser.add_argument('--preview', type=Path, help='Write the seated guard mesh for Duck Lab')
    parser.add_argument('--physics', action='store_true', help='Export mass, inertia and contact hulls for simulation')
    args = parser.parse_args()
    cover, released, yoke, fixed, guard, parts = build(args.design)
    _, host, rail, _, _, _ = FORK['build']()
    receiver = host + rail + FORK['left_rail'](rail)
    swept = TAIL['CAD']['sweep'](released + guard, 76)
    screws = list(TAIL['metal']().values())
    checks = {key: max(0., (a ^ b).volume()) for key, a, b in (
        ('fixed rails', swept, fixed), ('removable rails', swept, receiver),
        ('root yoke', guard, yoke), ('yoke fasteners', guard, screws[0] + screws[1]),
    )}
    if max(checks.values()) > .0001:
        raise ValueError(f'Interference in cubic millimetres: {checks}')
    fitted = cover + guard
    TAIL['checked'](fitted)
    bed = fitted.rotate((180, 0, 0))
    bed = bed.translate((0, 0, -bed.bounding_box()[2]))
    args.output.mkdir(parents=True, exist_ok=True)
    filename = 'dinosaur-scale' if args.design == 'full-scales' else args.design
    stl = args.output / f'{filename}-tail-cover.stl'
    TAIL['write_stl'](stl, bed)
    verify = runpy.run_path(str(HERE.parents[1] / 'v5-dino-beak/verify-fit.py'))
    verify['check_export'](stl)
    min_x, min_y, min_z, max_x, max_y, max_z = guard.bounding_box()
    report = dict(design=args.design, service_travel_mm=76, overlap_mm3={key: round(v, 6) for key, v in checks.items()},
                  printed_guard_g=round((fitted - cover).volume() * .0012, 3),
                  width_mm=round(max_x - min_x, 2), height_mm=round(max_y - min_y, 2),
                  depth_mm=round(max_z - min_z, 2))
    (args.output / f'{filename}-tail-fit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if args.preview is not None:
        args.preview.write_text(json.dumps(preview(parts), separators=(',', ':')) + '\n', encoding='utf-8')
    if args.physics:
        check = runpy.run_path(str(HERE / 'check-cover.py'))
        profile = check['profile'](lambda: (cover, released, yoke, fixed, guard))
        (args.output / 'physics.json').write_text(json.dumps(profile, separators=(',', ':')) + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
