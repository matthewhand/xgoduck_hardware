# Lift-off roll-shoe cover

Both rounded runners are integral to this [replacement cover](tail-cover-with-runners.stl). Install the root yoke and tail on the cover, then slide the assembly onto the V1.1 rails until the latch seats. To remove the whole tail package, release the existing cover tongue and lift the cover toward the head. Both runners, the yoke and the attached tail travel together. Pulling only the root hinge pin removes just the tail. There is no separate shoe latch.

The revised runner roots cleared the separate yoke and both M3 fasteners. CAD checked the released cover through 76 mm of continuous travel on both the original fixed rails and the removable rail cartridges. The runners add an estimated 5.66 g of printed material. Use local support where the curved beams leave the bed. Physical latch force, runner strength and fingertip access need an unpowered fit check. The CAD slide check covers the enclosure and rails. Centre the head and keep wires clear while servicing the assembled robot.

In the flat-floor right-side test, the stock policies stood up in 3.26 s and walked another 2.45 m with the printed runner profile, removable cartridges and 167 mm, 90%-width curved tail. The test used one 90° start and a 12° reference. The Duck Lab before/after replay uses the earlier capsule approximation of the same two runners.

## Dinosaur scale cover

The alternative cover fills each open runner with three overlapping rounded
scales and raised crests. The guard and cover print as one piece. At the
assumed density of 1.20 g/cm³, the two guards add 11.01 g to the plain
cover, about 5.34 g more than the open runners. The 76 mm CAD slide check
cleared both rail versions, the separate yoke and its fasteners.

Run `python -B scute-cover.py OUTPUT` to generate the prototype STL and fit
report. Use `--preview PREVIEW.json` to export the seated guard mesh for
Duck Lab. In the matched nominal right-side simulation, the scale cover
stood up in 3.28 s and walked another 2.36 m. With skates, each style passed
five of eight reserved surface trials. The scale cover gained the 3°
downhill run and lost the low-grip flat start. Print stiffness and fit
still need a physical check.

### Lower-profile alternatives

| Design | Guard height | Width | Added guard mass | Right-side recoveries |
| --- | ---: | ---: | ---: | ---: |
| Full scales | 70.0 mm | 143.0 mm | 11.01 g | 3/3 |
| Short scales | 47.5 mm | 122.5 mm | 6.57 g | 0/3 |
| Rounded heels | 29.5 mm | 116.8 mm | 5.11 g | 0/3 |
| Tucked lips | 22.0 mm | 104.0 mm | 2.69 g | 0/3 |
| Low scales | 32.75 mm | 143.0 mm | 6.19 g | 3/3 |

The low scales keep the original width at the lower roll contact points.
They remove the tall part of the guard and keep shallow scale ridges.
The recovery screen starts at 85°, 90°, and 95° on the right, then checks the
walk-away. All variants passed the 76 mm CAD slide check. On stock feet,
the low scales also passed the nominal front, back and left-side recoveries.
The stronger walking reference raised measured trunk lean from 8.43° to
14.73° and reduced 20-second walking distance from 2.93 m to 1.55 m.

Generate a variant with `python -B scute-cover.py OUTPUT --design low-scales`.
The supported design names are `full-scales`, `short-scales`, `rounded-heel`,
`tucked-lip`, and `low-scales`. For a replay, generate each design into its
own subfolder and pass `--preview` with that folder's `mesh.json` path. From
the runtime checkout, pass the parent folder to
`python -B tools/check-tail-guards.py OUTPUT --publish-design low-scales`.
The benchmark uses the CAD dependencies and the runtime MuJoCo and ONNX
dependencies in the same Python environment.

For normal use with board protection, slide on the [plain guard](../../v5-slide-on-backpack/removable-rails/print/plain-protective-cover.stl). For the closest rear profile to stock, also remove the two cartridges, leaving the recessed receiver.

[Slide and hardware tests](fit.json) · [Motion test](right-recovery.json)
