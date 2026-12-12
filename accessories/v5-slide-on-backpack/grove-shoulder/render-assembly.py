"""Animate the exported Duckling STLs with nominal Grove housing and plug geometry."""
import argparse
from pathlib import Path
import runpy
import struct
import sys

from manifold3d import Manifold as M
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from cad_figure import bg, label, muted, render

COLOURS = {
    "pack": (49, 153, 144),
    "head": (251, 206, 87),
    "bill": (243, 124, 48),
    "eyes": (41, 50, 57),
    "housing": (88, 101, 110),
    "lens": (25, 47, 65),
    "usb_socket": (182, 198, 199),
}
STL_FACE = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attr", "<u2")])
BACK_TRAVEL = 39.
CAP_TRAVEL = 21.
PLUG_TRAVEL = 21.
SHIM_TRAVEL = 17.


def stl_triangles(path):
    content = path.read_bytes()
    count, = struct.unpack_from("<I", content, 80)
    if len(content) != 84 + STL_FACE.itemsize * count:
        raise ValueError(f"Invalid binary STL: {path}")
    return np.frombuffer(content, STL_FACE, count=count, offset=84)["vertices"]


def triangles(solid):
    mesh = solid.to_mesh()
    return mesh.vert_properties[mesh.tri_verts, :3]


def scene(fit_test=False):
    cad = runpy.run_path(str(HERE / "duckling.py"))
    whole, _, cap, outlines = cad["design"]()
    if fit_test:
        test = runpy.run_path(str(HERE / "fit-test.py"))
        body = test["fit_frame"](whole)
        print_parts = [(test["FRAME_FILE"], COLOURS["pack"])]
        printed_shim = stl_triangles(test["SHIM_FILE"])
        installed_shim = printed_shim[..., [0, 2, 1]] * [1., -1., 1.] + test["shim_origin"]()
        shim = (installed_shim, test["CASE_SIDE_SHIFT"])
    else:
        body = whole
        print_parts = [(HERE / "duckling-colours" / f"{name}.stl", COLOURS[name])
                       for name in ("pack", "head", "bill", "eyes")]
        shim = None
    lift = -body.rotate((90, 0, 0)).bounding_box()[2]
    seat_origin = cad["seated"](M.cube((1, 1, 1))).bounding_box()[:3]
    anchor = cad["ANCHOR"]

    def local(points):
        return (points - seat_origin)[..., [2, 0, 1]] - anchor

    fixed = []
    for path, colour in print_parts:
        printed = stl_triangles(path)
        seated = printed[..., [0, 2, 1]] * [1., 1., -1.] - [0., lift, 0.]
        fixed.append((local(seated), colour))

    width, height, depth = (cad[f"CASE_{axis}"] for axis in ("WIDTH", "HEIGHT", "DEPTH"))
    x, z = -depth / 2, height / 2
    socket_y = -width / 2 - cad["USB_PROJECTION"]
    rounded_box = cad["rounded_box"]
    # Give the modeled plug room to engage along +Y at the nominal socket.
    port = rounded_box((x, socket_y+2.75, z), (8.3, 8., 2.75), .8)
    outlines["housing"] -= cad["seated"](port.translate(anchor))
    moving = [(local(triangles(outlines[name])), COLOURS[name])
              for name in ("housing", "lens", "usb_socket")]
    lens_y = -width / 2 + cad["LENS_FROM_USB_END"]
    front_glass = M.cylinder(.08, 2.7, 2.55, 48).rotate((0, 90, 0)).translate((.55, lens_y, z))
    moving.append((triangles(front_glass), (67, 108, 127)))

    tip = rounded_box((x, socket_y+1.55, z), (7., 6.8, 1.95), .65)
    grip = rounded_box((x, socket_y-6.7, z), (12., 12.5, 6.8), 1.35)
    cable = cad["route"]([(x, socket_y-12.3, z), (x, socket_y-20., z),
                          (x+2.2, socket_y-28.5, z-1.2), (x+10., socket_y-34., z-3.)], 1.7)
    plug = [(triangles(s), colour) for s, colour in
            ((tip, (182, 198, 199)), (grip, (50, 63, 68)), (cable, (53, 73, 76)))]
    rear_cover = stl_triangles(HERE / "duckling-rear-cap.stl") + [0., 0., cap.bounding_box()[2]]
    return fixed, moving, plug, local(rear_cover), shim


def draw_frame(fixed, case, plug, cap, shim, back, cap_back, unplugged, shim_back, caption):
    case_shift = 0.
    parts = list(fixed)
    if shim_back is not None:
        vertices, side_shift = shim
        # Make room before the tapered end reaches the back edge of the case.
        case_shift = side_shift * np.clip((SHIM_TRAVEL-shim_back)/8., 0., 1.)
        parts.append((vertices - [shim_back, 0., 0.], (193, 100, 228)))
    parts += [(verts - [back, case_shift, 0.], colour) for verts, colour in case]
    if cap_back is not None:
        parts.append((cap - [cap_back, 0., 0.], (241, 193, 79)))
    if unplugged is not None:
        parts += [(verts - [0., unplugged+case_shift, 0.], colour) for verts, colour in plug]

    image = Image.new("RGB", (920, 398), bg)
    views = (
        (500, (-1., 1.15, .67), (-32., 12., 11.), 3.85, "Rear and shim side") if shim is not None
        else (500, (-1., -1.15, .65), (-31., -14., 11.), 3.85, "Rear and USB-C side"),
        (420, (1., -.65, .43), (-11., -12., 13.), 4.4, "Front and USB-C recess") if shim is not None
        else (420, (1., -.20, .20), (-5., -9., 14.), 5.4, "Eye from the front"),
    )
    left = 0
    for width, eye, focus, scale, title in views:
        panel, _ = render(parts, width, 290, eye, (0, 0, 1), focus, scale)
        image.paste(panel, (left, 43))
        label(image, (left + 20, 13), title, 19, True)
        left += width
    draw = ImageDraw.Draw(image)
    draw.line((500, 10, 500, 330), fill="#cbd3cd", width=1)
    draw.line((20, 337, 900, 337), fill="#cbd3cd", width=1)
    label(image, (20, 350), caption, 24, True)
    label(image, (655, 363), "Modeled Grove case and USB-C cable", 13, col=muted)
    return image


def easing(length):
    fraction = np.linspace(0, 1, length)
    return fraction * fraction * (3 - 2 * fraction)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit-test", action="store_true", help="Show the U1 fit-test frame")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or HERE / ("duckling-fit-test.gif" if args.fit_test else "duckling-assembly.gif")
    parts = scene(fit_test=args.fit_test)
    slide = "Slide in the Grove case" if args.fit_test else "Slide the case into the head"
    seated = "Case seated against the stop" if args.fit_test else "Lens seated in the eye"
    cap_closed = "Check that the cap grips" if args.fit_test else "Case concealed inside the head"
    shim_in = [(0., None, None, SHIM_TRAVEL*(1-t), "Slide the optional TPU shim in", 80)
               for t in easing(13)] if args.fit_test else []
    shim_out = [(0., None, None, SHIM_TRAVEL*t, "Remove the shim", 55)
                for t in easing(8)[1:]] if args.fit_test else []
    shim_seated = 0. if args.fit_test else None
    timeline = [
        *[(BACK_TRAVEL*(1-t), None, None, None, slide, 65)
          for t in easing(20)[:-1]],
        (0., None, None, None, seated, 720),
        *shim_in,
        *[(0., CAP_TRAVEL*(1-t), None, shim_seated, "Close the rear cap", 65)
          for t in easing(13)[:-1]],
        (0., 0., None, shim_seated, cap_closed, 650),
        *[(0., 0., PLUG_TRAVEL*(1-t), shim_seated, "Plug in USB-C from the side", 65)
          for t in easing(14)[:-1]],
        (0., 0., 0., shim_seated, "USB-C connected", 1300),
        *[(0., 0., PLUG_TRAVEL*t, shim_seated, "Unplug USB-C", 55)
          for t in easing(8)[1:]],
        *[(0., CAP_TRAVEL*t, None, shim_seated, "Open the rear cap", 55)
          for t in easing(8)[1:]],
        *shim_out,
        *[(BACK_TRAVEL*t, None, None, None, "Slide the case out", 55)
          for t in easing(11)[1:]],
    ]
    frames = [draw_frame(*parts, *frame[:-1]) for frame in timeline]
    samples = Image.new("RGB", (460, 199 * 4), bg)
    for i, j in enumerate((0, 24, 45, 59) if args.fit_test else (0, 19, 32, 46)):
        samples.paste(frames[j].resize((460, 199)), (0, i * 199))
    palette = samples.quantize(colors=224)
    indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    indexed[0].save(output, save_all=True, append_images=indexed[1:],
                    loop=0, duration=[delay for *_, delay in timeline], optimize=True, disposal=1)
    print(f"{output}: {len(frames)} frames")


if __name__ == "__main__":
    main()
