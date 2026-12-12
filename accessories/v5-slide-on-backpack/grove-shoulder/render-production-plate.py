"""Render the two placed build items and four filament colours from the 3MF."""
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from cad_figure import bg, label, render


def plate_parts():
    with ZipFile(HERE / "duckling-u1-four-colour.3mf") as plate:
        model = ET.fromstring(plate.read("3D/3dmodel.model"))
    objects = {o.get("id"): o for o in model.findall("{*}resources/{*}object")}
    colors = [tuple(bytes.fromhex(base.get("displaycolor")[1:7]))
              for base in model.findall("{*}resources/{*}basematerials/{*}base")]
    parts = []
    for item in model.findall("{*}build/{*}item"):
        transform = np.fromstring(item.get("transform"), sep=" ")
        for component in objects[item.get("objectid")].findall("{*}components/{*}component"):
            obj = objects[component.get("objectid")]
            points = np.array([[float(v.get(axis)) for axis in "xyz"]
                               for v in obj.findall("{*}mesh/{*}vertices/{*}vertex")])
            faces = np.array([[int(f.get(key)) for key in ("v1", "v2", "v3")]
                              for f in obj.findall("{*}mesh/{*}triangles/{*}triangle")])
            vertices = points @ transform[:9].reshape(3, 3) + transform[9:]
            parts.append((vertices[faces], colors[int(obj.get("pindex"))]))
    return parts, colors


def main():
    parts, colors = plate_parts()
    points = np.concatenate([tri.reshape(-1, 3) for tri, _ in parts])
    low, high = points.min(axis=0), points.max(axis=0)
    x0, y0 = low[:2] - 8
    x1, y1 = high[:2] + 8
    corners = np.array([(x0,y0,-.4),(x1,y0,-.4),(x1,y1,-.4),(x0,y1,-.4)])
    parts.insert(0, (corners[[[0,1,2],[0,2,3]]], (215, 222, 217)))
    focus = (low + high) / 2 - [0, 0, 6]
    eyes = np.array([(-.34+.56*np.sin(a), -1, .94)
                     for a in np.linspace(0, 2*np.pi, 32, endpoint=False)])
    limits = []
    for eye in eyes:
        side = np.cross((0, 0, 1), eye)
        up = np.cross(eye, side)
        axes = np.array([side/np.linalg.norm(side), up/np.linalg.norm(up)])
        extent = np.abs((np.vstack([points, corners])-focus) @ axes.T)
        limits.append(np.min([450, 146] / extent.max(axis=0)))
    scale = min(3.9, min(limits))
    frames = []
    for eye in eyes:
        canvas = Image.new("RGB", (940, 425), bg)
        view, _ = render(parts, 940, 309, eye, (0, 0, 1), focus=focus, k=scale)
        canvas.paste(view, (0, 57))
        label(canvas, (24, 15), "Full Duckling and rear cap", 29, True)
        draw = ImageDraw.Draw(canvas)
        draw.line((24, 370, 916, 370), fill="#cbd3cd")
        for i, (name, color) in enumerate(zip(("Teal mount", "Yellow head and cap", "Orange bill", "Dark bezel"), colors), 1):
            x = 24+(i-1)*230
            draw.rounded_rectangle((x, 389, x+16, 405), radius=3, fill=color)
            label(canvas, (x+24, 386), f"{i} · {name}", 17, True)
        frames.append(canvas)
    samples = Image.new("RGB", (470, 212*4), bg)
    for i in range(4):
        samples.paste(frames[8*i].resize((470, 212)), (0, i*212))
    palette = samples.quantize(colors=224)
    indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    indexed[0].save(HERE / "duckling-u1-four-colour.gif", save_all=True, append_images=indexed[1:],
                    loop=0, duration=115, optimize=True, disposal=1)


if __name__ == "__main__":
    main()
