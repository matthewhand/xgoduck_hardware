"""Export a reduced Duckling frame for checking the case, cap, and USB-C fit."""
from pathlib import Path
import runpy

from manifold3d import CrossSection
import numpy as np

HERE = Path(__file__).resolve().parent
CAD = runpy.run_path(str(HERE / "duckling.py"))
FRAME_FILE = HERE / "duckling-fit-frame.stl"
SHIM_FILE = HERE / "duckling-tpu-shim.stl"
SHIM_LENGTH = 6.2
SHIM_WIDTH = 10.
SHIM_THICKNESS = 1.4
CASE_SIDE_SHIFT = .95
SHIMS = (
    (.8, HERE / "duckling-tpu-shim-0p8.stl"),
    (1.1, HERE / "duckling-tpu-shim-1p1.stl"),
    (SHIM_THICKNESS, SHIM_FILE),
)


def tpu_shim(thickness=SHIM_THICKNESS):
    """Print flat. The tapered end goes in first from the rear."""
    section = CrossSection([[(0., 0.), (SHIM_LENGTH, 0.), (SHIM_LENGTH, .4),
                             (4.5, thickness), (0., thickness)]])
    return section.extrude(SHIM_WIDTH).rotate((90, 0, 0)).translate((0., SHIM_WIDTH, 0.))


def shim_origin():
    # Inboard rear guide, clear of the cap seam and opposite the USB-C opening.
    return (-CAD["CASE_DEPTH"]-1.55, CAD["CASE_WIDTH"]/2+.45, 10.)


def fit_frame(whole):
    """Keep the production fit surfaces at their full size and spacing."""
    width, height, depth = (CAD[f"CASE_{axis}"] for axis in ("WIDTH", "HEIGHT", "DEPTH"))
    rear = -depth - 1.95
    box = CAD["box"]
    crown, bill = CAD["head_envelope"](width, height, depth)
    y_min, z_min = -width / 2 - 6., -5.
    span = width + 12.
    # A full ring retains both cap guides. The floor and lower front wall
    # hold the case at its original seated position.
    keep = box(rear-.2, y_min, z_min, 7.3, span, height+14.)
    keep += box(rear-.2, y_min, z_min, -rear+3.2, span, 6.8)
    keep += box(-1.1, y_min, z_min, 4.1, span, 11.)
    # Copy the full plug recess and the wall around it. The opposite wall
    # steadies the module as the plug is pushed in sideways.
    keep += box(-depth/2-11., y_min, z_min, 22., 7., height/2+13.)
    keep += box(-depth/2-3., width/2-1., z_min, 6., 7., height/2+11.)

    frame = whole ^ CAD["seated"]((keep ^ (crown + bill)).translate(CAD["ANCHOR"]))
    if len(frame.decompose()) != 1 or frame.volume() <= 0:
        raise ValueError("The reduced frame must be one connected solid")
    return frame.simplify(.002)


def main():
    whole, _, cap, _ = CAD["design"]()
    frame = fit_frame(whole)
    stack = CAD["stack"]
    placed = stack["print_pose"](frame)
    stack["tail"]["write_stl"](FRAME_FILE, placed)
    for thickness, path in SHIMS:
        stack["tail"]["write_stl"](path, tpu_shim(thickness))
    checks = runpy.run_path(str(HERE.parents[1] / "v5-dino-beak" / "verify-fit.py"))
    checks["check_export"](FRAME_FILE)
    checks["check_export"](HERE / "duckling-rear-cap.stl")
    for _, path in SHIMS:
        checks["check_export"](path)
    bounds = np.asarray(placed.bounding_box()).reshape(2, 3)
    print("Frame dimensions (mm):", np.round(bounds[1] - bounds[0], 1))
    print(f"Frame and production cap: {(frame.volume()+cap.volume())*.00124:.1f} g at 100% solid PLA")


if __name__ == "__main__":
    main()
