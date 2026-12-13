"""Check the actual U1 receiver against both hands and the removable covers."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
from zipfile import ZipFile

from stock import component

HERE = Path(__file__).resolve().parent
BACK = HERE.parent / 'v5-slide-on-backpack'
TAIL = HERE.parent / 'v5-raptor-tail'
SIM = HERE.parents[2] / 'xgoduck_runtime_arduino/assets/sim'
PLATE = 'v5-receiver-rail-fit-u1.3mf'
DIGEST = 'b260917fb5ccda04302b966a4f2d6473fd9977bf2a6b6ac114d4973ef9ef236b'


def receiver():
    path = SIM / PLATE
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Re-register the revised receiver before use')
    with ZipFile(path) as archive:
        host = component(archive, '03-v1p1-recessed-receiver_1')
    # Invert centring in the saved U1 project. This is the V1.1 enclosure
    # frame shared by charging-pack.py and the independent rail studies.
    return host.translate((-.00011253, 0, 18.0646472))


def main():
    out = HERE / 'print'
    out.mkdir(exist_ok=True)
    r = runpy.run_path(str(BACK / 'removable-rails/rail-cartridges.py'))
    guard = runpy.run_path(str(BACK / 'rounded-guard/rounded.py'))
    scales = runpy.run_path(str(TAIL / 'roll-shoe-cover/scute-cover.py'))
    host = receiver()
    _, _, right, opened, contact, free = r['build']()
    left = r['left_rail'](right)
    sweep = r['C']['sweep']
    rig = host + right + left
    checks = {}

    def check(name, a, b, *, engagement=False):
        overlap = max(0., (a ^ b).volume())
        if (overlap < .1 if engagement else overlap > .0001):
            raise ValueError(f'{name}: {overlap} mm³')
        checks[name] = round(overlap, 6)

    for hand, rail, sign in [('right', right, 1), ('left', left, -1)]:
        moving = opened if sign > 0 else r['left_rail'](opened)
        lateral = r['x_sweep'](opened.translate((0, r['TRAVEL'], 0)), 14)
        check(hand + '_seated', rail, host)
        check(hand + '_unlocked', sweep(moving, r['TRAVEL']), host)
        check(hand + '_withdraw', lateral if sign > 0 else lateral.mirror((1, 0, 0)), host)
        check(hand + '_detent', rail.translate((0, 1.2, 0)), host, engagement=True)
        check(hand + '_heads', rail.translate((sign * .8, 0, 0)), host, engagement=True)

    def test_cover(name, part, released):
        check(name + '_seated', part, rig)
        check(name + '_released', sweep(released, 76), rig)
        check(name + '_latch', part.translate((0, 1.5, 0)), rig, engagement=True)
        check(name + '_stop', released.translate((0, -.5, 0)), rig, engagement=True)

    test_cover('contact', contact, free)
    _, _, _, plain, rigid, latch = guard['base']()
    unlocked = rigid + latch.translate((0, 0, -.85))
    test_cover('plain', plain, unlocked)
    rounded, extra = guard['rounded'](4, 12, 25, 5.92, -10, -3)
    test_cover('rounded_5p92', rounded, unlocked + extra)
    cover, released, yoke, _, pads, _ = scales['build']('low-scales')
    tail = scales['TAIL']
    screws = tail['join'](tail['metal']().values())
    test_cover('tail', cover, released)
    test_cover('low_scales', cover + pads, released + pads)
    check('scale_yoke', pads, yoke)
    check('scale_bolts', pads, screws)
    check('bolts_and_yoke_service', sweep(yoke + screws, 76), rig)
    _, _, _, _, runners = scales['SOURCE']['build']()
    test_cover('open_runners', cover + runners, released + runners)
    file = out / 'low-scales-tail-cover.stl'
    tail['write_stl'](file, tail['bed'](cover + pads, (180, 0, 0)))
    runpy.run_path(str(HERE.parent / 'v5-dino-beak/verify-fit.py'))['check_export'](file)
    results = dict(receiver_sha256=DIGEST, released_slide_mm=76, cartridge_travel_mm=r['TRAVEL'],
                   lateral_withdrawal_mm=14, overlap_mm3=checks)
    (out / 'rear-fit.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf8')
    print(checks)


if __name__ == '__main__':
    main()
