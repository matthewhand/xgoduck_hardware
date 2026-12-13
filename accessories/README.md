# V5 accessories and fit tests

**[Current V5 Mod Pack](v5-mod-pack/README.md)** · [Assembly and print order](v5-mod-pack/PRINT.md). Choose a single build in Duck Lab before slicing. The studies below retain their earlier meshes for comparison.

The original CAD studies in this fork use Luwu revision `4496fad`. For a new V1.1 build use the matched projects below. The U1 fit plates incorporate the newer body, holder and enclosure meshes from `2150167`. Keep the older CAD reference files separate from this set.

1. Open the [stock V5 project](https://raw.githubusercontent.com/LuwuDynamics/xgoduck_hardware/71f294bdab26a8165b1837bdd7ae1d5ef75745ba/3DManufacturingFormat/xgoduckV5.3mf). Select your printer and start with plate 4 in 90A TPU for two foot pads and both mouth parts.
2. Slice the [PLA receiver and rails](https://raw.githubusercontent.com/matthewhand/xgoduck_runtime_arduino/d74e965cf0df507a1471e31898b54b9ce3e3eb74/assets/sim/v5-receiver-rail-fit-u1.3mf) on the U1 with the 0.4 mm nozzle, 0.20 mm layers and normal build-plate-only supports. Inspect all four T-slots for sagging. [Fit the cartridges](v5-slide-on-backpack/removable-rails/README.md) through the side openings and slide them down until the tongues seat.
3. After both cartridges latch and release, print the [torso, battery holder and charging shell](https://raw.githubusercontent.com/matthewhand/xgoduck_runtime_arduino/d74e965cf0df507a1471e31898b54b9ce3e3eb74/assets/sim/v5-torso-backpack-fit-u1.3mf). Dry-fit unpowered. Lower the shell from above and check removal with the cables in place.

The modular receiver replaces plate 6. Plate 5 belongs to V1. For the dry-fit, omit BODY and BATTERY from plate 7 and keep FACE, HEAD_SHELL and HEAD_SERVO_SUPPORT. Record any final-material reprints separately. Physical retention, charging and motion still need bench verification.

## Optional prototypes

- [Duckling camera fit frame and reusable cap](v5-slide-on-backpack/grove-shoulder/FIT-TEST.md) and [four-colour head](v5-slide-on-backpack/grove-shoulder/DUCKLING.md)
- [Co-printed side teeth](v5-dino-beak/coprint/README.md) and [magnetic face parts](v5-face-plates/magnetic/README.md)
- [Articulated tail](v5-raptor-tail/README.md) and [low guard scales](v5-raptor-tail/roll-shoe-cover/README.md)
- [Shell textures](v5-shell-art/README.md) and [mouth tools](v5-mouth-tools/README.md)
