# V5 Mod Pack

Use this set with the **V5 audio/video kit and V1.1 expansion board**. [Print sequence and assembly](PRINT.md) · [Download the complete mod library](https://raw.githubusercontent.com/matthewhand/xgoduck_runtime_arduino/master/assets/sim/v5-mod-pack.zip) · [Stock V5 3MF](https://raw.githubusercontent.com/LuwuDynamics/xgoduck_hardware/71f294bdab26a8165b1837bdd7ae1d5ef75745ba/3DManufacturingFormat/xgoduckV5.3mf)

Open **Build & Test → Plan a modular build** on a Duck Lab installation. Choose a preset, then adjust the back, mouth, inlays, magnetic parts, collar and skates. The download includes a checklist and only your selected mod files. Supply the original vendor project for separate stock beds with the replaced parts omitted. The full library link above includes mutually exclusive options and no stock beds.

## Changes from Luwu

| Interface | Print decision | Evidence |
| --- | --- | --- |
| V1.1 enclosure | Use the 36.13 mm recessed receiver and both removable cartridges from [fit plate 01](https://raw.githubusercontent.com/matthewhand/xgoduck_runtime_arduino/master/assets/sim/v5-receiver-rail-fit-u1-242.3mf). Skip bed 6. | [Both cartridges and six cover slides](print/rear-fit.json) |
| Torso | [Fit plate 02](https://raw.githubusercontent.com/matthewhand/xgoduck_runtime_arduino/master/assets/sim/v5-torso-only-u1-242.3mf) supplies BODY and BATTERY from bed 7. Alternatively use [02 with contact shell](https://raw.githubusercontent.com/matthewhand/xgoduck_runtime_arduino/master/assets/sim/v5-torso-backpack-fit-u1-242.3mf) for the unpowered dry fit. Print only one version. | Older assembly registration, printed stack pending |
| Rear | Choose one guard, carrier or shell. Use the [camera deck](../v5-slide-on-backpack/stack/print/camera-deck.stl) directly on the two-hole carrier. The [stack deck](../v5-slide-on-backpack/stack/print/upper-deck.stl) uses the yoke. | [Recesses, screw approach, track and pin](../v5-slide-on-backpack/stack/stack-fit.json) |
| Art and teeth | New HEAD_BOTTOM and BODY_SHELL_RIGHT hosts preserve the revised service openings. Choose one combined head file when adding art and teeth. Unchanged lower jaws and the coupon come from the [keyed teeth set](../v5-dino-beak/coprint/print/). | [Jaw sweep and inlay volumes](print/head-fit.json) |
| Optics | The current FACE moves the ToF carrier 0.5 mm. Blind steel targets keep the exterior smooth. The revised detachable mask widens the openings. | [Three assumed sight lines](print/optics-fit.json) |
| Curved tail | Use the four numbered links, low-scale carrier and three pairs of the separate [pin and cap](../v5-raptor-tail/print/). The fixed base replaces the usual yoke. | [27 combined poses and nominal limits](print/curve-fit.json) |

**Scope of the checks.** The new physical links have the simulated 167 mm centreline and joint stations at 18%, 48% and 76%. Their sections and restoring forces differ. Recovery, gait, shock loads, strength, printed retention and real sensor visibility remain unverified. Historical motion trials describe their own models. The CAD checks use rigid nominal geometry. The first blocked angles are sampled in quarter-degree steps. Opposing bore play can reduce free travel.

## Reproduce

Keep the hardware and runtime forks side by side. Start in this directory with Python 3.11, NumPy, SciPy, Pillow and manifold3d 3.5.5. The interactive preview export also needs MuJoCo and the runtime model assets. Retain the original V5 enclosure STL in the hardware checkout. Supply the unchanged Luwu project with SHA-256 **978f205377949235f62bcc8dc282aa19d9ecb1b07d98c4c4557652ea00c93116**. A future V5 revision requires a new frame registration and bed audit.

```sh
python -B build.py /path/to/xgoduckV5.3mf
python -B optics.py
python -B rear.py
python -B curve.py
python -B ../v5-slide-on-backpack/stack/stack.py ../v5-slide-on-backpack/stack/print
python -B plate_index.py /path/to/xgoduckV5.3mf ../../../xgoduck_runtime_arduino/assets/sim/v5-stock-map.json
python -B preview.py /path/to/xgoduckV5.3mf ../../../xgoduck_runtime_arduino/assets/sim
```

Then run the [runtime packaging and regression checks](https://github.com/matthewhand/xgoduck_runtime_arduino/blob/master/docs/mod-pack.md). The original CAD studies remain available at their existing paths for reproducing previous trials. [Licensing and attribution](../../LICENSING.md).
