"""Rebuild changed mod hosts from the pinned nine-bed V5 project."""

import argparse
import json
from pathlib import Path
import runpy

from stock import registered, STOCK_SHA

HERE = Path(__file__).resolve().parent
ACC = HERE.parent


def build_head(read, output):
    teeth = runpy.run_path(str(ACC / 'v5-dino-beak/coprint/coprint.py'))
    brow = runpy.run_path(str(ACC / 'v5-face-plates/magnetic/brow.py'))
    parts = {side: teeth['build'](side, read) for side in ('upper', 'lower')}
    # FACE_TOF carrier holes moved 0.50 mm left on this revision.
    tof_x = 24.193
    report, _ = teeth['fit'](parts, read, tof_x)
    upper = parts['upper']
    teeth['export_3mf'](output / 'head_bottom-keyed-teeth.3mf', upper['rigid'], upper['soft'])
    print('Jaw', report['minimum_clearance_mm_capped_at_2'], flush=True)
    mask = brow['check'](read, tof_x)
    host = brow['magnetic_face'](read)
    face = brow['BASE']['seat'](host)
    # Retain the supplied mounting plane without the cuff exporter's decimation.
    writer = runpy.run_path(str(ACC / 'v5-slide-on-backpack/charging-pack.py'))
    writer['write_stl'](output / 'face-blind-steel-pockets.stl', face)
    carrier = read('FACE_TOF').transform(((1,0,0,tof_x), (0,0,-1,-48.048), (0,1,0,30.627)))
    assembled = host.transform(((0,-1,0,0), (0,0,1,-54.848), (-1,0,0,33.258)))
    mask['tof_carrier_x_mm'] = tof_x
    mask['tof_carrier_overlap_mm3'] = round(max(0, (assembled ^ carrier).volume()), 7)
    if mask['tof_carrier_overlap_mm3'] > .0001:
        raise ValueError('ToF carrier interferes with the new face')
    teeth['FIT']['check_export'](output / 'face-blind-steel-pockets.stl')
    print('Brow', mask, flush=True)
    return upper, {'teeth': report, 'mask': mask}


def build_art(read, upper, output):
    art = runpy.run_path(str(ACC / 'v5-shell-art/shell-art.py'))
    reports = {}
    # The left body and thighs match the retained host geometry. Keep their
    # original files and generate only the replacements and new combined head.
    for style, color in art['COLORS'].items():
        pattern = art['artwork'](style)
        for name in ('BODY_SHELL_RIGHT', 'HEAD_BOTTOM'):
            for keyed in ([False, True] if name == 'HEAD_BOTTOM' else [False]):
                host = upper['rigid'] if keyed else read(name)
                tpu = upper['soft'] if keyed else None
                slug = name.lower() + ('-keyed-teeth' if keyed else '') + f'-{style}-flush'
                base, accent, delta = art['decorate'](host, pattern, art['PARTS'][name][0], 'flush', .4)
                if tpu is not None and (tpu ^ accent).volume() > .0001:
                    raise ValueError('Inlay cuts a tooth key')
                art['write_3mf'](output / (slug + '.3mf'), base, accent, color, tpu)
                reports[slug] = {'accent_mm3': round(accent.volume(), 4), 'delta_mm3': round(delta, 6)}
                print(slug, reports[slug], flush=True)
    return reports


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stock', type=Path)
    cli.add_argument('--output', type=Path, default=HERE / 'print')
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError('Do not disable the CAD assertions')
    read = registered(args.stock)
    args.output.mkdir(exist_ok=True, parents=True)
    upper, report = build_head(read, args.output)
    report['art'] = build_art(read, upper, args.output)
    report['stock_sha256'] = STOCK_SHA
    (args.output / 'head-fit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
