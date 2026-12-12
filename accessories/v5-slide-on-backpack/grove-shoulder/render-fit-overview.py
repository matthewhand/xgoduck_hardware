"""Show the installed Duckling, the fit-test loop, and the exported U1 layout."""
from pathlib import Path
import runpy
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageSequence

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from cad_figure import bg, label, render

WIDTH = 1024
PALETTE = ((68, 152, 144), (230, 172, 65), (193, 100, 228))


def installed_view():
    runtime = HERE.parents[3] / "xgoduck_runtime_arduino"
    views = runpy.run_path(str(HERE / "render.py"))
    sim_type = runpy.run_path(str(runtime / "tools" / "check-duck-hardware.py"))["WalkSimulation"]
    sim = sim_type(0, 0, configure=lambda spec: views["configure"](spec, duckling=True))
    mj.mj_forward(sim.model, sim.data)
    camera = mj.MjvCamera()
    camera.lookat[:] = sim.data.xpos[sim.trunk] + sim.data.xmat[sim.trunk].reshape(3, 3) @ [-.02, -.018, .003]
    camera.distance, camera.azimuth, camera.elevation = .46, 143, -12
    with mj.Renderer(sim.model, height=300, width=330) as renderer:
        renderer.update_scene(sim.data, camera=camera)
        return Image.fromarray(renderer.render())


def print_plate():
    with ZipFile(HERE / "duckling-u1-fit-test.3mf") as plate:
        model = ET.fromstring(plate.read("3D/3dmodel.model"))
    names = ["Fit frame", "Rear cap", "0.8 mm", "1.1 mm", "1.4 mm"]
    meshes = []
    for index, item in enumerate(model.findall("{*}build/{*}item")):
        obj = model.find(f'{{*}}resources/{{*}}object[@id="{item.get("objectid")}"]')
        points = np.array([[float(v.get(k)) for k in "xyz"]
                           for v in obj.findall("{*}mesh/{*}vertices/{*}vertex")])
        faces = np.array([[int(f.get(k)) for k in ("v1", "v2", "v3")]
                          for f in obj.findall("{*}mesh/{*}triangles/{*}triangle")])
        t = np.fromstring(item.get("transform"), sep=" ")
        vertices = points @ t[:9].reshape(3, 3) + t[9:]
        meshes.append((vertices[faces], PALETTE[min(index, 2)]))
    image, project = render(meshes, WIDTH, 232, (0, -.35, 1), (0, 1, 0), (135, 133.8, 18), 3.72)
    font = runpy.run_path(str(HERE / "render.py"))["base"]["font"](18, True)
    draw = ImageDraw.Draw(image)
    for name, (tris, _) in zip(names, meshes):
        x = (tris[:, :, 0].min() + tris[:, :, 0].max()) / 2
        draw.text((project((x, 135, 0))[0], 226), name, anchor="ms", font=font, fill="#23333a")
    return image


def main():
    canvas = Image.new("RGB", (WIDTH, 625), bg)
    canvas.paste(installed_view(), (12, 46))
    canvas.paste(print_plate(), (0, 387))
    label(canvas, (12, 13), "Duckling installed on the V5", 23, True)
    label(canvas, (360, 13), "Case, shim and USB-C fit", 23, True)
    label(canvas, (12, 356), "Snapmaker U1 plate", 23, True)
    label(canvas, (749, 362), "TPU shims, thinnest first", 18)
    ImageDraw.Draw(canvas).line((12, 350, WIDTH-12, 350), fill="#cbd3cd")
    frames, times = [], []
    with Image.open(HERE / "duckling-fit-test.gif") as loop:
        for i, frame in enumerate(ImageSequence.Iterator(loop)):
            duration = frame.info["duration"]
            if i % 2 and duration < 300:
                times[-1] += duration
                continue
            picture = canvas.copy()
            picture.paste(frame.convert("RGB").resize((652, 282), Image.Resampling.LANCZOS), (360, 48))
            frames.append(picture)
            times.append(duration)
    samples = Image.new("RGB", (512, 312*5), bg)
    for j, k in enumerate((0, len(frames)//4, 2*len(frames)//3, len(frames)-1)):
        samples.paste(frames[k].resize((512, 312)), (0, 312*j))
    # Give the small purple shim enough weight to survive GIF quantization.
    shim_detail = frames[len(frames)//4].crop((475, 148, 570, 206))
    samples.paste(shim_detail.resize((512, 312)), (0, 312*4))
    palette = samples.quantize(colors=224)
    indexed = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames]
    indexed[0].save(HERE / "duckling-fit-overview.gif", save_all=True, append_images=indexed[1:],
                    loop=0, duration=times, optimize=True, disposal=1)


if __name__ == "__main__":
    main()
