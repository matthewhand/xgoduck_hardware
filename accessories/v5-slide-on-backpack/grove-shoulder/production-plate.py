"""Export the full Duckling and rear cap with four Snapmaker Orca filament slots."""
import argparse
import json
from pathlib import Path
import runpy
from xml.etree import ElementTree as ET

import numpy as np

HERE = Path(__file__).resolve().parent
PLATE = runpy.run_path(str(HERE / "fit-test-plate.py"))
OUTPUT = HERE / "duckling-u1-four-colour.3mf"
COLOURS = (
    ("Teal", "#319990"),
    ("Yellow", "#FBCE57"),
    ("Orange", "#F37C30"),
    ("Dark", "#293239"),
)
PARTS = (
    ("Mount", "duckling-colours/pack.stl", 1),
    ("Head", "duckling-colours/head.stl", 2),
    ("Bill", "duckling-colours/bill.stl", 3),
    ("Eye bezel", "duckling-colours/eyes.stl", 4),
    ("Rear cap", "duckling-rear-cap.stl", 2),
)
GROUPS = (("Duckling head", (1, 2, 3, 4)), ("Duckling rear cap", (5,)))


def export_plate(path):
    meshes = [PLATE["read_stl"](HERE / filename, on_bed=False) for _, filename, _ in PARTS]
    model = ET.Element("model", {"unit": "millimeter", "xmlns": PLATE["CORE"]})
    ET.SubElement(model, "metadata", name="Title").text = "XGO Duckling four-colour plate"
    # Snapmaker Orca uses the Application marker to load project and part settings.
    ET.SubElement(model, "metadata", name="Application").text = "Snapmaker_Orca-01.10.01.50"
    resources = ET.SubElement(model, "resources")
    palette = ET.SubElement(resources, "basematerials", id="10")
    for name, rgb in COLOURS:
        ET.SubElement(palette, "base", name=name, displaycolor=rgb)
    for part_id, ((name, _, tool), mesh) in enumerate(zip(PARTS, meshes), 1):
        PLATE["add_mesh"](resources, part_id, f"{name} · {COLOURS[tool-1][0]}", *mesh,
                          pid="10", pindex=str(tool-1))

    config = ET.Element("config")
    build = ET.SubElement(model, "build")
    bed = PLATE["BED_SIZE"]
    gap = 22.
    points = [np.concatenate([meshes[p-1][0] for p in parts]) for _, parts in GROUPS]
    x = (bed - sum(np.ptp(v[:, 0]) for v in points) - gap) / 2
    for group_id, ((name, parts), vertices) in enumerate(zip(GROUPS, points), 6):
        obj = ET.SubElement(resources, "object", id=str(group_id), type="model", name=name)
        instances = ET.SubElement(obj, "components")
        obj_settings = ET.SubElement(config, "object", id=str(group_id))
        ET.SubElement(obj_settings, "metadata", key="name", value=name)
        ET.SubElement(obj_settings, "metadata", key="extruder", value="2")
        for part in parts:
            ET.SubElement(instances, "component", objectid=str(part))
            part_name, _, tool = PARTS[part-1]
            volume = ET.SubElement(obj_settings, "part", id=str(part), subtype="normal_part")
            ET.SubElement(volume, "metadata", key="name", value=part_name)
            ET.SubElement(volume, "metadata", key="extruder", value=str(tool))
        low, high = vertices.min(axis=0), vertices.max(axis=0)
        dx, dy, dz = (x - low[0], (bed - low[1] - high[1]) / 2, -low[2])
        ET.SubElement(build, "item", objectid=str(group_id),
                      transform=f"1 0 0 0 1 0 0 0 1 {dx:.9f} {dy:.9f} {dz:.9f}")
        x += high[0] - low[0] + gap

    colors = [rgb for _, rgb in COLOURS]
    project = {
        "printer_model": "Snapmaker U1",
        "printer_variant": "0.4",
        "printer_settings_id": "Snapmaker U1 (0.4 nozzle)",
        "print_settings_id": "0.20mm Standard @Snapmaker U1 (0.4 nozzle)",
        "nozzle_diameter": ["0.4"] * 4,
        "layer_height": "0.2",
        "filament_settings_id": ["Generic PLA"] * 4,
        "filament_type": ["PLA"] * 4,
        "filament_colour": colors,
        "extruder_colour": colors,
        "enable_support": "1",
        "support_type": "tree(auto)",
    }
    PLATE["write_3mf"](path, model, (
        ("model_settings.config", ET.tostring(config, encoding="utf-8")),
        ("project_settings.config", json.dumps(project, ensure_ascii=False)),
    ))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    export_plate(args.output)
