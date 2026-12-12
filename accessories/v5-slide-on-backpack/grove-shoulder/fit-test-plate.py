"""Lay out the Duckling fit-test parts on a single U1 plate in millimetres."""
import argparse
from pathlib import Path
import struct
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
BED_SIZE = 270.
PART_GAP = 18.
PARTS = (
    ("Duckling fit frame", "duckling-fit-frame.stl"),
    ("Duckling rear cap", "duckling-rear-cap.stl"),
    ("TPU shim 0.8 mm", "duckling-tpu-shim-0p8.stl"),
    ("TPU shim 1.1 mm", "duckling-tpu-shim-1p1.stl"),
    ("TPU shim 1.4 mm", "duckling-tpu-shim.stl"),
)


def read_stl(path, *, on_bed=True):
    data = path.read_bytes()
    count, = struct.unpack_from("<I", data, 80)
    if not count or len(data) != 84 + 50*count:
        raise ValueError(f"Invalid binary STL: {path}")
    triangles = np.ndarray((count, 3, 3), dtype="<f4", buffer=data, offset=96, strides=(50, 12, 4))
    vertices, indices = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    if not np.isfinite(vertices).all() or (on_bed and abs(vertices[:, 2].min()) > .01):
        raise ValueError(f"Expected a print-oriented STL: {path}")
    return vertices, indices.reshape(-1, 3)


def add_mesh(resources, part_id, name, vertices, faces, **materials):
    obj = ET.SubElement(resources, "object", id=str(part_id), type="model", name=name, **materials)
    mesh = ET.SubElement(obj, "mesh")
    points = ET.SubElement(mesh, "vertices")
    for vx, vy, vz in vertices:
        ET.SubElement(points, "vertex", x=f"{vx:.9g}", y=f"{vy:.9g}", z=f"{vz:.9g}")
    triangles = ET.SubElement(mesh, "triangles")
    for a, b, c in faces:
        ET.SubElement(triangles, "triangle", v1=str(a), v2=str(b), v3=str(c))


def write_3mf(path, model, metadata=()):
    with ZipFile(path, "w", ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr("[Content_Types].xml",
                         '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                         '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
                         '<Default Extension="config" ContentType="application/octet-stream"/>'
                         '</Types>')
        archive.writestr("_rels/.rels",
                         '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                         '<Relationship Id="model" Target="/3D/3dmodel.model" '
                         'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
                         '</Relationships>')
        archive.writestr("3D/3dmodel.model", ET.tostring(model, encoding="utf-8", xml_declaration=True))
        for name, data in metadata:
            archive.writestr(f"Metadata/{name}", data)


def export_plate(path):
    meshes = [read_stl(HERE / filename) for _, filename in PARTS]
    width = sum(np.ptp(vertices[:, 0]) for vertices, _ in meshes) + PART_GAP*(len(meshes)-1)
    x = (BED_SIZE - width) / 2
    model = ET.Element("model", {"unit": "millimeter", "xmlns": CORE})
    ET.SubElement(model, "metadata", name="Title").text = "XGO Duckling fit test - Snapmaker U1"
    resources = ET.SubElement(model, "resources")
    build = ET.SubElement(model, "build")
    for part_id, ((name, _), (vertices, faces)) in enumerate(zip(PARTS, meshes), 1):
        low, high = vertices.min(axis=0), vertices.max(axis=0)
        dx, dy, dz = (x - low[0], (BED_SIZE - high[1] - low[1]) / 2, -low[2])
        x += high[0] - low[0] + PART_GAP
        add_mesh(resources, part_id, name, vertices, faces)
        ET.SubElement(build, "item", objectid=str(part_id),
                      transform=f"1 0 0 0 1 0 0 0 1 {dx:.9f} {dy:.9f} {dz:.9f}")

    write_3mf(path, model)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Path for the geometry-only 3MF")
    export_plate(parser.parse_args().output)
