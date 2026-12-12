"""Rear-loading V5 head enclosure for a housed Grove camera. Dimensions are in mm."""
import argparse
import json
from pathlib import Path
import runpy

import numpy as np
from manifold3d import Manifold as M

HERE = Path(__file__).resolve().parent
BASE = runpy.run_path(str(HERE / "carrier.py"))
box, route = BASE["box"], BASE["route"]
seated, stack = BASE["SEATED"], BASE["STACK"]
ANCHOR = np.array([-55., -48., 20.])
CASE_WIDTH, CASE_HEIGHT, CASE_DEPTH = 49.5, 30.5, 31.5
USB_PROJECTION = .5
LENS_FROM_USB_END = 12.  # Provisional until the lens centre is measured
LENS_RADIUS = 4.8
LENS_TOLERANCE = 2.
LENS_HALF_ANGLE = 31
HEAD_PREVIEW = HERE.parents[3] / "xgoduck_runtime_arduino" / "assets" / "sim"


def stock_head():
    """Read the neutral V5 exterior from the same CAD used by Duck Lab."""
    spec = json.loads((HEAD_PREVIEW / "dino-head.json").read_text(encoding="utf-8"))
    geometry = (HEAD_PREVIEW / "dino-head.bin").read_bytes()
    head = {}
    for part in spec["meshes"]:
        if part["name"] not in ("head-shell", "head-bottom", "lower-jaw"):
            continue
        points = np.frombuffer(geometry, "<i2", count=3 * part["vertices"],
                               offset=part["position_offset"]).reshape(-1, 3)
        # Convert jaw_soft axes to carrier axes (+X forward, +Z up).
        head[part["name"]] = points[:, [2, 0, 1]].astype(np.float32) * [-.01, -.01, .01]
    return head


def head_envelope(width, height, depth):
    """Wrap the stock crown and bill around the rectangular camera compartment."""
    head = stock_head()
    stock = head["head-shell"]
    scale = np.array([depth+7., width+7.2, height+10.]) / np.ptp(stock, axis=0)
    dome = (stock-stock.min(axis=0))*scale + [-depth-5.3, -(width+8.)/2-.3, -3.1]
    # The front of the dome is shallow at the eye. The rear follows the curved
    # V5 silhouette, with enough volume around the case and cap guides.
    surround = rounded_box((-depth/2-1.6, -.30, height/2+1.7),
                           (depth+9.2, width+7.4, height+10.5), 5.6)
    crown = M.batch_hull([M.hull_points(dome), surround])
    mouth = np.concatenate((head["head-bottom"], head["lower-jaw"]))
    mouth = (mouth-mouth.min(axis=0)) / np.ptp(mouth, axis=0)
    bill = M.hull_points(mouth*[22., width+4.4, 7.7]
                         + [-15., -(width+4.4)/2-.3, -3.05])
    bill = bill.minkowski_sum(M.sphere(.55, 20))
    return crown, bill


def optical_volume(lens_y, lens_height, margin):
    """Swept field of view when the lens is within the location tolerance."""
    depth = 45.
    tilt = np.tan(np.deg2rad(LENS_HALF_ANGLE))
    pupil = LENS_RADIUS + margin
    cone = M.cylinder(depth, pupil, pupil+depth*tilt,64).rotate((0,90,0))
    # Hull of the four parallel cones also clears every intermediate centre.
    return M.batch_hull([
        cone.translate((0,lens_y+dy,lens_height+dz))
        for dy in (-LENS_TOLERANCE,LENS_TOLERANCE)
        for dz in (-LENS_TOLERANCE,LENS_TOLERANCE)
    ])


def rounded_box(center, size, radius):
    core = M.cube(np.asarray(size)-2*radius, center=True)
    return core.minkowski_sum(M.sphere(radius,24)).translate(center)


def design(width=CASE_WIDTH, height=CASE_HEIGHT, depth=CASE_DEPTH, lens_height=None,
           lens_from_usb_end=LENS_FROM_USB_END):
    """Local front plane is x=0. Insert the case from negative x until it seats."""
    if lens_height is None:
        lens_height = height/2
    if min(width, height, depth) < 10 or not height*.40 < lens_height < height-6:
        raise ValueError("Check the dimensions and lens centre height above the case base")
    clearance = .45
    if not 0 < lens_from_usb_end < width/2:
        raise ValueError("Measure the lens centre from the short end carrying USB-C")
    lens_y = -width/2 + lens_from_usb_end
    socket_min_y = -width/2 - USB_PROJECTION - clearance
    socket = box(-depth-80, socket_min_y, -clearance, depth+80.18,
                 width+USB_PROJECTION+2*clearance, height+2*clearance)
    optics = optical_volume(lens_y, lens_height, 0.)
    lens_keepout = optical_volume(lens_y, lens_height, .3)
    bezel_region = optical_volume(lens_y, lens_height, 1.25)
    usb_access = rounded_box((-depth/2,-width/2-14.,height/2),(16.,32.,11.),1.5)
    cable_slot = box(-depth-15,-4.5,-8,15.75,9.,15.)
    rear = -depth-1.95
    crown, bill = head_envelope(width,height,depth)
    outer = crown + bill
    # The lid closes the rear opening. Two tapered tongues slide in guides
    # above and below the case, outside its insertion envelope.
    guides = M()
    tongues = M()
    for y, z in ((-7.,height+1.55),(10.,-1.65)):
        guides += box(rear-.3,y-5.2,z-.92,6.6,10.4,1.84)
        root = box(rear-.95,y-5.,z-.76,1.3,10.,1.52)
        tip = box(rear+5.65,y-4.45,z-.57,.55,8.9,1.14)
        tongues += M.batch_hull([root,tip])
    rear_cap = (outer.trim_by_plane((-1,0,0),-rear+.20) + tongues) - cable_slot
    front_shell = outer.trim_by_plane((1,0,0),rear)
    trim = socket + lens_keepout + cable_slot + usb_access + guides
    # Colour the lower lip and bezel within the same closed head shape.
    eyes = front_shell ^ bezel_region
    face = front_shell - bill - bezel_region
    bill = (front_shell ^ bill) - bezel_region
    def fitted(s):
        return seated(s.translate(ANCHOR))
    root = BASE["SHOULDER"]["ROOT"]
    support = route([root,root+[0,0,4],(-68,-38,18),ANCHOR+[-depth*.45,0,-3]],3.4)
    support += box(*(root+[-5.5,-3.2,-.65]),11,6.4,3.3)
    # Keep even the cassette neck outside the case's swept insertion envelope.
    clearances = fitted(trim)
    base = stack["cartridge"]() + seated(support)
    head = fitted(front_shell)
    solids = {
        "pack": base - head - clearances,
        "face": fitted(face) - clearances,
        "bill": fitted(bill) - clearances,
        "eyes": fitted(eyes) - clearances,
    }
    joined = (base + head) - clearances
    components = [s for s in joined.decompose() if abs(s.volume()) > 1e-6]
    assert len(components)==1 and all(v.volume()>0 for v in solids.values())
    whole = components[0].simplify(.002)
    assert max((components[0] ^ fitted(tool)).volume() for tool in (socket,lens_keepout,usb_access,guides)) < 1e-4
    assert (whole ^ fitted(optics)).volume() < 1e-4
    case = rounded_box((-depth/2,0,height/2),(depth,width,height),2.4)
    lens = M.cylinder(.85,LENS_RADIUS,LENS_RADIUS,48).rotate((0,90,0)).translate((-.3,lens_y,lens_height))
    side_end = box(-depth,-width/2-USB_PROJECTION,0,depth,USB_PROJECTION,height)
    usb = rounded_box((-depth/2,-(width+USB_PROJECTION)/2,height/2),(9,USB_PROJECTION,3.5),.2)
    usb -= rounded_box((-depth/2,-(width+USB_PROJECTION)/2,height/2),(7.3,1,2.1),.45)
    # Check a plug body and straight cable travel after rear-loading the case.
    plug_path = box(-depth/2-6.5,-width/2-28.,height/2-4.,13.,28.,8.)
    # Illustrative separate Grove lead. Its actual exit is still to be measured.
    lead = route([(-depth,0,5),(-depth-4,0,5),(-depth-9,1,2),(-depth-10,4,-4)],1.5)
    swing = box(-depth-80,socket_min_y,0.,depth+80,width+USB_PROJECTION+clearance,height)
    cap = fitted(rear_cap)
    assert len(cap.decompose())==1 and cap.volume()>0
    assert max(abs((whole ^ fitted(v)).volume()) for v in (case,lens,lead,side_end,plug_path,swing)) < .001
    assert max(abs((cap ^ v).volume()) for v in (whole,fitted(case),fitted(lead),fitted(plug_path))) < .001
    visual = {"housing": fitted(case), "lens": fitted(lens), "lead": fitted(lead), "usb_socket":fitted(usb)}
    return whole, solids, cap, visual


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for field,default in [('width',CASE_WIDTH),('height',CASE_HEIGHT),('depth',CASE_DEPTH),('lens-height',None),
                          ('lens-from-usb-end',LENS_FROM_USB_END)]:
        cli.add_argument('--'+field,type=float,default=default)
    whole, solids, cap, _ = design(**vars(cli.parse_args()))
    path = HERE / 'duckling-pocket.stl'
    stack['tail']['write_stl'](path,stack['print_pose'](whole))
    check_export = runpy.run_path(str(HERE.parents[1]/'v5-dino-beak/verify-fit.py'))['check_export']
    check_export(path)
    cap_path = HERE / 'duckling-rear-cap.stl'
    cap_print = cap.translate((0,0,-cap.bounding_box()[2]))
    stack['tail']['write_stl'](cap_path,cap_print)
    check_export(cap_path)
    # The four parts must share one transformation for a multi-tool import.
    lift = -whole.rotate((90,0,0)).bounding_box()[2]
    colours = {"pack": solids["pack"], "head": solids["face"],
               "bill": solids["bill"], "eyes": solids["eyes"]}
    assert abs(sum(p.volume() for p in colours.values())-whole.volume()) < 1
    folder = HERE / "duckling-colours"
    folder.mkdir(exist_ok=True)
    write_parts = runpy.run_path(str(HERE.parent/"rail-fit.py"))["write_stl"]
    for name, solid in colours.items():
        pieces = [p.simplify(.0005) for p in solid.decompose() if p.volume()>1e-6]
        placed = M.compose(pieces).rotate((90,0,0)).translate((0,0,lift))
        target=folder / (name+".stl")
        write_parts(target,placed)
        raw = target.read_bytes()
        count = int.from_bytes(raw[80:84],"little")
        triangles = np.ndarray((count,3,3),dtype="<f4",buffer=raw,offset=96,strides=(50,12,4))
        _, indices = np.unique(triangles.reshape(-1,3),axis=0,return_inverse=True)
        faces = indices.reshape(-1,3)
        edges = np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])
        assert np.all(np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1]==2), name
    print(f"Closed one-piece carrier, solid mass estimate {whole.volume()*.00124:.2f} g at 1.24 g/cm3")
