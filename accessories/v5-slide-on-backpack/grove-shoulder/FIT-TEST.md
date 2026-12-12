# Duckling fit test for the Snapmaker U1

Print the **fit frame** and the **production rear cap** first. The frame keeps the full-size Grove opening, case stop, two cap guides and side USB-C recess. The cap is the same file used on the finished Duckling.

## Slice

1. Select your U1 preset in Snapmaker Orca and open [`duckling-u1-fit-test.3mf`](duckling-u1-fit-test.3mf). The frame, cap and three optional shims are separate objects at full size in their print orientations. The plate uses your active slicer settings. The STLs are also supplied for separate import.
2. Use the filament, layer height and XY compensation you plan to use for the enclosure. Assign the three **TPU shim** objects to your TPU tool or exclude them before slicing. They print flat without supports. From left to right, they are **0.8, 1.1 and 1.4 mm** thick. Enable supports for the frame and check the preview under the rear crossbar and over the USB-C recess. Clear support material from the slide, guides and port before testing.

The frame measures **57.2 × 36.4 × 41.0 mm** in print orientation. Both parts together contain about **25 g** of PLA at 100% solid fill, compared with **54 g** for the full head and cap. Use the slicer estimate for your settings.

## Check the three fits

1. **Slide.** With the cap off, slide the Grove case in lens first. It should reach the front stop with light hand pressure. Note where it catches if the case binds or rocks.
2. **Cap.** Slide both tapered tongues into the guides. The cap should sit flush and stay in place when you gently tilt the frame over a bench. It should also pull out by hand. Note which tongue binds or whether the cap slips.
3. **USB-C.** With the cap on, plug your actual cable in through the side recess. Compare how far it seats with the case out of the frame. The plug should seat just as far, with room to grip its body when unplugging.

Keep a cap that passes the test for the finished enclosure. This frame checks the mechanical fit on your printer. Check the lens view after you print the full head.

If the case rattles, start with **0.8 mm**, then try **1.1 mm** and **1.4 mm** if you still feel play. All have a **10 × 6.2 mm** footprint and the same tapered lead-in. With the case fully seated and the cap off, gently move the case toward the USB-C side. Feed one strip in from the rear, tapered end first, between the case and the wall **opposite USB-C**, roughly halfway up the case. Keep the thinnest shim that stops the rattle while letting the cap close and the cable seat. Pull the shim out before sliding the case out.

The design uses the measured **49.5 × 30.5 × 31.5 mm** housing and the **0.5 mm** USB-C socket projection.
