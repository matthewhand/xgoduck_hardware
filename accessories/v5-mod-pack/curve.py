"""Printable 167 mm curved centreline study. Angles refer to a passive, dry joint."""

from itertools import product
import json
from pathlib import Path
import runpy

from manifold3d import Manifold
import numpy as np

HERE = Path(__file__).resolve().parent
TAIL = HERE.parent / 'v5-raptor-tail'
cad = runpy.run_path(str(TAIL / 'raptor-tail.py'))
# Centreline and joint stations from size-study.py and train-mixed-skate-tail.py.
# The print narrows at each fork and has no simulated yaw return springs.
STATIONS = np.array([0, .18, .42, .72, 1])
SLOPES = np.deg2rad([-63, -40, -18, 3])
BANDS = np.column_stack((np.zeros(4), np.sin(SLOPES), -np.cos(SLOPES)))
POINTS = cad['ROOT'] + np.vstack((np.zeros(3), np.cumsum(167 * np.diff(STATIONS)[:, None] * BANDS, axis=0)))
LIMITS = [8, 12, 12]
AXES = np.array([[1, 0, 0], [0, 1, 0], [0, 1, 0]])


def station(t):
    return np.array([np.interp(t, STATIONS, coords) for coords in POINTS.T])


PIVOTS = [station(t) for t in (.18, .48, .76)]
FRAMES = [np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
          if i == 0 else cad['KNEE_FRAME'] for i, a in enumerate([np.deg2rad(-51.5), 0, 0])]


def joint(i, solid):
    return cad['position'](solid, PIVOTS[i], FRAMES[i])


def parts():
    # Fixed spine attached by the existing 69 mm M3 pattern. The three
    # moving links share the short tail's headed pin and flexible retainer.
    plate = cad['block'](-38, 38, 23.3, 29.7, -6.2, -3.2)
    for x, y, _ in cad['BOLTS']:
        plate -= Manifold.cylinder(12, 1.68, 1.68, 36).translate((x, y, -9))

    def bulb(t, radii):
        return cad['egg'](station(t), radii)

    def joint_end(i, z, radius):
        return joint(i, cad['egg']((0, 0, z), (radius, radius, 2.4)))

    def skin(sections):
        return cad['join'](Manifold.batch_hull([a, b]) for a, b in zip(sections, sections[1:]))

    # Give the nominal working arc room for the 0.18 mm radial pin gap.
    elbows = [joint(i, cad['fork'](limit + 22)) for i, limit in enumerate(LIMITS)]
    root = plate + skin([cad['egg']((0, 26, -6.4), (8, 3, 2.6)), bulb(0, (7, 6, 5)),
                         bulb(.07, (11, 6, 6)), joint_end(0, 8, 3.3)]) + elbows[0]
    segments = [
        [joint_end(0, -3.1, 3), joint_end(0, -10, 3.3), bulb(.335, (16, 9, 8)),
         joint_end(1, 10, 3.3), joint_end(1, 7.8, 3)],
        [joint_end(1, -3.1, 3), joint_end(1, -10, 3.3), bulb(.62, (11, 7.4, 7)),
         joint_end(2, 10, 3.3), joint_end(2, 7.8, 3)],
        [joint_end(2, -3.1, 3), joint_end(2, -10, 3.3), bulb(.86, (6, 5.4, 4)), bulb(1, (2.8, 3, 3))]
    ]
    solids = [root]
    for i, nodes in enumerate(segments):
        link = joint(i, cad['knuckle']()) + skin(nodes)
        if i < 2:
            link += elbows[i + 1]
        solids.append(link - joint(i, cad['rodx'](-10, 10, 1.64)))
    for solid in solids:
        cad['checked'](solid)
    return solids


def pose(solid, i, angle):
    return cad['rotate'](solid, PIVOTS[i], AXES[i] * angle)


def check(solids):
    def overlap(a, b):
        return max(0., (a ^ b).volume())

    def clear(a, b, description):
        v = overlap(a, b)
        if v > .0001:
            raise ValueError(f'{description}: {v:.6f} mm³ at {(a ^ b).bounding_box()}')

    stops = []
    pin, cap = cad['shaft']()
    for i, limit in enumerate(LIMITS):
        fixed = solids[i]
        hardware = joint(i, pin + cap)
        clear(fixed, hardware, f'hardware {i}')
        for angle in np.arange(-limit, limit + .1, .5):
            moved = pose(solids[i + 1], i, angle)
            clear(fixed, moved, f'hinge {i} at {angle}')
            clear(hardware, moved, f'pin {i} at {angle}')
        # Ensure the printed tongue contacts the stop shortly beyond the
        # working angle, in both directions. No force or wear inference.
        blocked = []
        for sign in (-1, 1):
            onset = next((v for v in np.arange(limit + .25, limit + 3.01, .25)
                          if overlap(fixed, pose(solids[i + 1], i, v * sign)) > .0001), None)
            if onset is None:
                raise ValueError(f'Missing stop {i}')
            blocked.append(sign * onset)
        stops.append(blocked)
        print('Joint', i + 1, blocked, flush=True)

    scales = runpy.run_path(str(TAIL / 'roll-shoe-cover/scute-cover.py'))
    cover, _, _, _, pads, _ = scales['build']('low-scales')
    # Use exact seating planes here. The legacy simulation hull joins a
    # screw head to its shaft with a 0.005 mm overlap at that plane.
    stack = runpy.run_path(str(cad['BACKPACK'] / 'stack/stack.py'))
    fixture = cover + pads + stack['fasteners'](8, seat=-6.2)
    clear(solids[0], fixture, 'root and hardware')
    # Adjacent links are covered by the denser joint sweeps above.
    for angles in product(*[(-lim, 0, lim) for lim in LIMITS]):
        placed = [solids[0]]
        for j, solid in enumerate(solids[1:]):
            for i in range(j, -1, -1):
                solid = pose(solid, i, angles[i])
            clear(solid, fixture, f'cover {angles}')
            for prior in placed[:-1]:
                clear(prior, solid, f'nonadjacent links {angles}')
            placed.append(solid)
    return stops


def main():
    solids = parts()
    stops = check(solids)
    verify = runpy.run_path(str(TAIL.parent / 'v5-dino-beak/verify-fit.py'))
    masses = {}
    out = HERE / 'print'
    out.mkdir(exist_ok=True)
    for i, (name, solid) in enumerate(zip(('base', 'pitch', 'wave', 'tip'), solids)):
        # Put the flat fork ear down on the pitch link, not its rounded cheek.
        rotation = (180, 0, 0) if i == 0 else (90, 0, 0)
        file = out / f'curve-167-{i}-{name}.stl'
        cad['write_stl'](file, cad['bed'](solid.simplify(.005), rotation))
        verify['check_export'](file)
        masses[name] = round(solid.volume() * .00124, 3)
    report = dict(centreline_mm=167, pivot_mm=np.round(PIVOTS, 4).tolist(), travel_deg=LIMITS,
                  neutral_aft_tip_center_mm=round(-POINTS[-1, 2], 3), blocked_at_deg=stops,
                  solid_g_at_1p24_excluding_hardware=masses, combined_poses=27)
    (out / 'curve-fit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report)


if __name__ == '__main__':
    main()
