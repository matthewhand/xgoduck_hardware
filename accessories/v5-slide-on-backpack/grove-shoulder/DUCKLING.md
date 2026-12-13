# Duckling camera backpack

Use the [camera-only deck and long pin](../stack/README.md) from the [V5 Mod Pack](../../v5-mod-pack/README.md). Reuse the cap from the fit test and exclude the second cap in the four-colour project.

![V5 on the left and the Grove lens in the miniature V5 head on the right](duckling-pocket.png)

The V5-derived head forms a compartment around the Grove case. Its exterior is approximately **57 mm wide × 45 mm deep × 41 mm high**, excluding the shoulder mount. The Grove's lens sits in the eye above the orange bill. A recess on the short side gives the USB-C plug a straight path into the port.

With the cassette off the robot, slide the housed Grove Vision AI V2 in from behind. Route the Grove lead through the bottom notch, then slide the rear cap in on its two tapered tongues. The split at the cap lets you remove the module for service. Check how firmly the cap grips on your print before fitting the cassette to the shoulder deck.

[Watch the assembly loop](duckling-assembly.gif) to see the rear slide, eye alignment, cap closure and side USB-C connection. The animation reads the exported enclosure and cap STLs. The Grove case, lens and cable use the estimated geometry below.

## Check the housing before printing

The lens looks through the **49.5 × 30.5 mm** face. USB-C projects **0.5 mm** from the **30.5 × 31.5 mm** end nearest the lens, giving **50.0 mm** total length over the socket. The cassette carries the long axis horizontally and puts that short end on the outside of the Duck's right shoulder. Case depth in the direction of view is **31.5 mm**.

The eye uses an estimated lens centre **12 mm from the USB-C end** of the plastic and **15.25 mm above the base**. With a 4.8 mm model lens radius, the CAD clears a 62° forward cone throughout a **±2 mm horizontal and vertical** offset around this estimate. The slide leaves room for the projecting socket. The side recess clears a 13 × 8 mm plug body with 28 mm of straight approach at the modelled socket centre. The actual socket centre, plug dimensions and separate Grove lead still need a bench check.

The compartment allows **0.45 mm per side** of the bare housing, plus space for the socket projection. The **9 mm bottom notch** is sized for the modeled lead. Check its exit and bend radius with the cap fitted.

Centre the head before fitting. The Duckling housing intersects the main head in a simulated +40° neck pitch pose. Remove Duckling before neck movement or recovery. The current Mod Pack pairs a head-only four-colour project with the reusable fit-test cap.

## Print options

Use the [U1 fit-test frame](FIT-TEST.md) to check the case, USB-C cable and rear cap on a small print before slicing the full head.

- **One filament.** Import `duckling-pocket.stl` and `duckling-rear-cap.stl` as separate objects.
- **Four tools.** Open [`duckling-u1-four-colour.3mf`](duckling-u1-four-colour.3mf) as a project in Snapmaker Orca. The head is one object with four registered parts. The cap is a separate object on the same plate. The saved slots are **1 teal** for the mount, **2 yellow** for the head and cap, **3 orange** for the bill, and **4 dark** for the eye bezel.

The four-colour project starts with the U1 0.4 mm nozzle, 0.20 mm layers and Generic PLA in the four slots. Match the nozzle, filament and fit compensation settings to the ones you used for your fit test. The STLs in `duckling-colours/` are also available if you want to import the head as a multipart object into another profile.

Preview the supports in the open compartment and USB-C recess, where they can be removed before fitting the cap. The enclosure, colour parts and cap passed closed-edge checks. At 100% fill the enclosure and cap would be about **54 g at 1.24 g/cm³**, excluding the Grove, cables and deck. Use the slicer's mass estimate for your wall and infill settings. Check cap retention, plug fit and real footage on the bench before mounting the cassette.

With the runtime checkout next to this repository, run `python duckling.py --width 49.5 --height 30.5 --depth 31.5 --lens-from-usb-end 12 --lens-height 15.25` to regenerate the kit in millimetres. Supply the bare housing dimensions. The generator reads the registered head meshes in the runtime's `assets/sim/dino-head` preview and models the USB-C projection separately. `python render.py --duckling` renders the default dimensions on the V5. The [bare-board variant and electrical notes](README.md) cover the exposed-camera cassette and the Grove interface.

Run `python render-assembly.py` after exporting the default-dimension parts to rebuild the GIF.

Run `python fit-test.py` and then `python render-assembly.py --fit-test` to rebuild the fit-test frame and its preview.
Run `python fit-test-plate.py duckling-u1-fit-test.3mf` from this directory to place the frame, cap and three shims on one U1 plate. Run `python render-fit-overview.py` after generating the plate and fit-test loop to rebuild the overview.

Run `python production-plate.py` and `python render-production-plate.py` to rebuild the four-colour plate and preview.
