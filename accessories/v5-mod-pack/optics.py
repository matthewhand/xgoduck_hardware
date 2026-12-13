"""Keep the mask clear of the nominal sensor rays and the revised aperture centre."""

import json
from pathlib import Path
import runpy

from manifold3d import Manifold

HERE = Path(__file__).resolve().parent
BROW = runpy.run_path(str(HERE.parent / 'v5-face-plates/magnetic/brow.py'))
# Locations expressed in mask coordinates. The third cone is a sensitivity
# check. Its apex is not a measured optical centre of a populated board.
SITES = {'camera': (-.3805, 32.116), 'tof_model': (19.6195, 32.116),
         'tof_aperture': (24.523, 32.1015)}


def cone(site, radius):
    return Manifold.cylinder(20, radius, 20 + radius, 96).translate((*site, 4.67405))


def widened():
    tool = cone(SITES['tof_aperture'], .6)
    return BROW['mask_local']() - tool - tool.mirror((1, 0, 0))


def main():
    mask = widened()
    BROW['check_mask'](mask)
    out = HERE / 'print'
    out.mkdir(exist_ok=True)
    printed = BROW['BASE']['seat'](mask.rotate((180, 0, 0)))
    BROW['write_mask'](printed, out / 'magnetic-mask-wide.stl')
    before = BROW['mask_local']()
    results = {}
    for name, site in SITES.items():
        beam = cone(site, .1)
        gap = mask.min_gap(beam, 10)
        if gap < .1:
            raise ValueError(f'Insufficient nominal cone clearance at {name}')
        results[name] = dict(site=site, original_overlap_mm3=round(max(0, (before ^ beam).volume()), 5),
                             revised_gap_mm=round(gap, 4))
    report = {'assumed_half_angle_deg': 45, 'cone_apex_z_mm': 4.67405, 'sites': results,
              'solid_g_at_1p2': round(mask.volume() * .0012, 4),
              'magnet_roof_mm_from_bed': round(printed.bounding_box()[5] - .68, 3)}
    (out / 'optics-fit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report)


if __name__ == '__main__':
    main()
