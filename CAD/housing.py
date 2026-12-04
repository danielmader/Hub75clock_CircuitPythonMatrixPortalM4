"""Parametric 3D-printable housing for the HUB75 clock.

Parts: end cap with sensor pod (covers the MatrixPortal M4 that overhangs the panel),
two table feet (hold the panel magnets with steel washers), two spacer rings.
Run ./build.sh (FreeCAD 1.1, headless). Output goes to build/.

Coordinate system (rear view): origin = panel centre on the rear plane of the plastic
frame. X points right as seen from behind (the MatrixPortal end is at -X), Y up,
Z away from the rear face. The LED front face is at Z = -PANEL_T.
"""

import math
import os

import FreeCAD as App
import Import
import Mesh
import Part

V = App.Vector
HERE = os.getcwd()
REF = os.path.join(HERE, "ref")
OUT = os.path.join(HERE, "build")

# ---------------------------------------------------------------------------
# Sourced dimensions. "CHECK" marks values that are estimates; measure them.
# ---------------------------------------------------------------------------
PANEL_L = 256.0  # retailer 25.6 cm; shell drawing ref/RGB-Matrix-P4-64x32-2D.dwg: 255.7
PANEL_H = 128.0  # retailer 12.8 cm; drawing: 127.7
PANEL_T = 13.8  # caliper (retailer 1.4 cm; drawing: plastic shell alone 12.0)
INSERT_X, INSERT_Y = 120.0, 56.0  # M3 inserts at the corners, drawing (block screw_m3_g)
MAG_D = 14.0  # CHECK: magnet diameter, photo estimate
MAG_H = 12.25  # magnet top above frame, caliper
BOARD_OVERHANG = 10.5  # CHECK: USB edge of the board beyond the panel edge, photo estimate
BOARD_Z0 = 8.0 - 7.21  # capacitor top 8.0 above frame (caliper) - 7.21 (STEP)
BOARD_YC = 0.0  # board centred on the panel height (photo)

# MatrixPortal M4, Adafruit STEP 4745 (board-local: x from USB edge, y from STEMMA edge)
MP_L, MP_W = 63.5, 44.45
BTN_PROTRUDE = 0.81  # right-angle buttons stick out past the USB edge
USB_YC, USB_ZC = (3.79 + 12.73) / 2, (0.57 + 4.77) / 2
BTN_YC = (18.53, 28.31, 38.09)  # DOWN, UP, RESET
BTN_ZC = (0.57 + 5.07) / 2
STEMMA_X = (8.43 + 14.43) / 2

# SHT40 breakout, Adafruit STEP 4885
SHT_L, SHT_W, SHT_HOLES = 25.4, 17.78, ((2.54, 15.24), (22.86, 2.54))

# ---------------------------------------------------------------------------
# Design parameters
# ---------------------------------------------------------------------------
WALL = 1.6  # 4 perimeters at 0.4 mm
LID = 1.6
FLANGE_T = 1.6  # cap flange under each magnet (left magnets get spacer rings)
FIT = 0.3  # gap cap <-> panel
CL_BOARD = 1.5  # gap cap <-> board
RAIL_GAP = 0.8  # cap stays this far behind the magnet faces
WALL_Z0 = 0.5  # cap walls end this far above the frame (frame is not flat)
MAG_HOLE = MAG_D + 1.5
USB_W, USB_H, USB_R = 16.0, 10.0, 2.5  # opening for the plug overmould
BTN_HOLE = 3.0
POD_X_OFFSET = 4.0  # pod centre relative to the inner end of the cap
POD_GAP = 3.0  # air gap between panel bottom edge and pod
POD_WALL = 1.6
POST_H, POST_D, POST_HOLE = 4.0, 5.0, 2.1  # for M2.5 self-tapping screws
TILT = 15.0  # table feet: panel leans back by this angle
WASHER_D, WASHER_T = 15.0, 1.2  # DIN 9021 M5 steel washer (galvanised, not stainless)
FOOT_W, LEDGE_T, PLATE_T = 15.0, 3.0, 3.0
LIP_H, LIP_T = 1.0, 1.5  # lip in front of the LED face; LEDs start ~1.25 mm above the edge
BASE_T, BASE_W = 4.0, 22.0

# Derived
XE = -PANEL_L / 2  # panel edge at the MatrixPortal end
XU = XE - BOARD_OVERHANG  # USB edge of the board
XO = XU - BTN_PROTRUDE - 0.5 - WALL  # outer face of the end wall
XR = XU + MP_L + CL_BOARD + WALL  # inner end of the cap
MAG_TOP = FLANGE_T + MAG_H
ZT = MAG_TOP - RAIL_GAP  # rear face of the cap
YH = PANEL_H / 2
YE = YH + FIT + WALL  # end block half height


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(axis, c, a0, a1, d):
    """Cylinder along axis 'x'|'y'|'z' through centre c (other two coords) from a0 to a1."""
    if axis == "z":
        return Part.makeCylinder(d / 2, a1 - a0, V(c[0], c[1], a0), V(0, 0, 1))
    if axis == "x":
        return Part.makeCylinder(d / 2, a1 - a0, V(a0, c[0], c[1]), V(1, 0, 0))
    return Part.makeCylinder(d / 2, a1 - a0, V(c[0], a0, c[1]), V(0, 1, 0))


def rrect_x(x0, x1, yc, zc, w, h, r):
    """Prism along X with a rounded-rectangle section in the YZ plane."""
    s = box(x0, x1, yc - w / 2 + r, yc + w / 2 - r, zc - h / 2, zc + h / 2)
    s = s.fuse(box(x0, x1, yc - w / 2, yc + w / 2, zc - h / 2 + r, zc + h / 2 - r))
    for dy in (-1, 1):
        for dz in (-1, 1):
            s = s.fuse(cyl("x", (yc + dy * (w / 2 - r), zc + dz * (h / 2 - r)), x0, x1, 2 * r))
    return s


def fuse_all(shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out.fuse(s)
    return out.removeSplitter()


def mp_global(x, y, z=0.0):
    return V(XU + x, y - MP_W / 2 + BOARD_YC, BOARD_Z0 + z)


# ---------------------------------------------------------------------------
# Sensor pod geometry (shared by cap and checks)
# ---------------------------------------------------------------------------
POD_PLUG_ROOM = 7.0
POD_IN_L = POD_PLUG_ROOM + SHT_L + 1.0
POD_IN_H = SHT_W + 1.0
POD_CX = XR + POD_X_OFFSET
POD_X0 = POD_CX - POD_IN_L / 2  # inner -X face
POD_YT = -YH - POD_GAP  # outer top face
POD_Z0 = ZT - POD_WALL - POST_H - 1.57 - 4.53 - 1.0  # open front face
SHT_X0 = POD_X0 + POD_PLUG_ROOM
SHT_YTOP = POD_YT - POD_WALL - 0.5
SHT_ZB = ZT - POD_WALL - POST_H  # rear face of the sensor board


def sht_global(x, y, z=0.0):
    # board turned 180 deg about X: components face the open front (-Z)
    return V(SHT_X0 + x, SHT_YTOP - y, SHT_ZB - z)


def make_pod():
    xo0, xo1 = POD_X0 - POD_WALL, POD_X0 + POD_IN_L + POD_WALL
    yo0 = POD_YT - 2 * POD_WALL - POD_IN_H
    outer = box(xo0, xo1, yo0, POD_YT, POD_Z0, ZT)
    inner = box(POD_X0, POD_X0 + POD_IN_L, yo0 + POD_WALL, POD_YT - POD_WALL, POD_Z0 - 1, ZT - POD_WALL)
    pod = outer.cut(inner)
    posts = [sht_global(*h) for h in SHT_HOLES]
    for p in posts:
        pod = pod.fuse(cyl("z", (p.x, p.y), SHT_ZB, ZT - POD_WALL + 0.01, POST_D))
    # grille in the rear plate, keeping clear of the posts
    cuts = []
    for ix in range(int(POD_IN_L // 4)):
        for iy in range(int(POD_IN_H // 4)):
            x = POD_X0 + 2.5 + ix * 4
            y = POD_YT - POD_WALL - 2.5 - iy * 4
            if all(math.hypot(x - p.x, y - p.y) > POST_D / 2 + 2.0 for p in posts):
                cuts.append(cyl("z", (x, y), ZT - POD_WALL - 1, ZT + 1, 2.5))
    # grille in the bottom wall
    for ix in range(int(POD_IN_L // 4)):
        for iz in range(int((ZT - POD_WALL - POD_Z0) // 4)):
            x, z = POD_X0 + 2.5 + ix * 4, POD_Z0 + 2.5 + iz * 4
            cuts.append(cyl("y", (x, z), yo0 - 1, yo0 + POD_WALL + 1, 2.5))
    # cable entry in the top wall at the plug end
    cuts.append(box(POD_X0, POD_X0 + 6, POD_YT - POD_WALL - 1, POD_YT + 1, POD_Z0 - 1, ZT - POD_WALL))
    for p in posts:
        cuts.append(cyl("z", (p.x, p.y), SHT_ZB - 1, ZT - 0.6, POST_HOLE))
    pod = pod.cut(fuse_all(cuts))
    # bridge to the cap: a plate at the rear face, with room for the cable under it
    bridge = box(max(xo0, XR - 14), XR, POD_YT - POD_WALL, -YH + WALL, ZT - 3, ZT)
    return pod.fuse(bridge)


# ---------------------------------------------------------------------------
# End cap
# ---------------------------------------------------------------------------
def make_cap():
    end_outer = box(XO, XE - FIT, -YE, YE, -PANEL_T + FIT, ZT)
    end_inner = box(XO + WALL, XE - FIT + 0.01, -(YE - WALL), YE - WALL, -PANEL_T + FIT + WALL, ZT - LID)
    rear_outer = box(XE - FIT, XR, -YH, YH, WALL_Z0, ZT)
    rear_inner = box(XE - FIT - 0.01, XR - WALL, -YH + WALL, YH - WALL, WALL_Z0 - 1, ZT - LID)
    tubes = []
    for sy in (-1, 1):
        t = cyl("z", (-INSERT_X, sy * INSERT_Y), 0, ZT, MAG_HOLE + 2 * WALL)
        tubes.append(t.common(box(XO, XR, -YH, YH, -1, ZT + 1)))
    cap = fuse_all([end_outer, rear_outer] + tubes)
    cap = cap.cut(end_inner.fuse(rear_inner).cut(fuse_all(tubes)))

    cuts = []
    for sy in (-1, 1):
        c = (-INSERT_X, sy * INSERT_Y)
        cuts.append(cyl("z", c, FLANGE_T, ZT + 1, MAG_HOLE))
        cuts.append(cyl("z", c, -1, FLANGE_T + 1, 3.4))
    u = mp_global(0, USB_YC, USB_ZC)
    cuts.append(rrect_x(XO - 1, XO + WALL + 1, u.y, u.z, USB_W, USB_H, USB_R))
    for yc in BTN_YC:
        b = mp_global(0, yc, BTN_ZC)
        cuts.append(cyl("x", (b.y, b.z), XO - 1, XO + WALL + 1, BTN_HOLE))
    # power cable exit at the inner end, STEMMA cable exit at the bottom inner corner
    cuts.append(box(XR - WALL - 1, XR + 1, -MP_W / 2 - 2, MP_W / 2 + 2, WALL_Z0 - 1, ZT - LID))
    cuts.append(box(XR - 14, XR + 1, -YH - 1, -YH + WALL + 1, WALL_Z0 - 1, ZT - LID))
    # vents above the ESP32 module
    esp0, esp1 = mp_global(17.3, 18.5), mp_global(35.3, 44.0)
    x = esp0.x
    while x < esp1.x:
        cuts.append(box(x, x + 2, esp0.y, esp1.y, ZT - LID - 1, ZT + 1))
        x += 4.5
    cap = cap.cut(fuse_all(cuts))
    cap = cap.fuse(make_pod())
    # nothing may reach into the panel
    cap = cap.cut(box(XE - FIT, -XE + FIT, -YH - FIT, YH + FIT, -PANEL_T - 1, 0))
    return cap.removeSplitter()


# ---------------------------------------------------------------------------
# Table foot (one design, printed twice; placed under each bottom magnet)
# ---------------------------------------------------------------------------
def to_world(shape):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(1, 0, 0), TILT)
    return s


def world_y_min(shapes):
    return min(to_world(s).BoundBox.YMin for s in shapes)


def make_foot(xm, table_y):
    ym = -INSERT_Y
    w = FOOT_W / 2
    ledge = box(xm - w, xm + w, -YH - LEDGE_T, -YH, -PANEL_T - LIP_T, 0)
    lip = box(xm - w, xm + w, -YH - LEDGE_T, -YH + LIP_H, -PANEL_T - LIP_T, -PANEL_T - FIT)
    web = box(xm - w, xm + w, -YH - 200, -YH - FIT, 0, MAG_TOP + PLATE_T)
    column = box(xm - w, xm + w, -YH - 200, -YH - LEDGE_T, -PANEL_T - LIP_T, 0)
    pw = WASHER_D / 2 + 1.5
    plate = box(xm - pw, xm + pw, -YH - FIT - 5, ym + pw + 2, MAG_TOP, MAG_TOP + PLATE_T)
    pocket = cyl("z", (xm, ym), MAG_TOP - 1, MAG_TOP + WASHER_T, WASHER_D + 0.3)
    body = to_world(fuse_all([ledge, lip, web, column, plate]).cut(pocket))
    # cut at the table and add a base plate
    body = body.common(box(xm - 50, xm + 50, table_y, 500, -500, 500))
    bb = body.BoundBox
    base = box(xm - BASE_W / 2, xm + BASE_W / 2, table_y, table_y + BASE_T, bb.ZMin - 25, bb.ZMax + 10)
    return body.fuse(base).removeSplitter()


def make_spacer():
    return cyl("z", (0, 0), 0, FLANGE_T, MAG_D).cut(cyl("z", (0, 0), -1, FLANGE_T + 1, 3.4))


# ---------------------------------------------------------------------------
# Reference parts for checks and the assembly view
# ---------------------------------------------------------------------------
def load_step(name, transform):
    doc = App.newDocument("tmp")
    Import.insert(os.path.join(REF, name), doc.Name)
    solids = []
    for o in doc.Objects:
        if o.TypeId == "Part::Feature" and o.Shape.Solids:
            s = o.Shape.copy()
            s.Placement = o.getGlobalPlacement()
            solids.append(transform(s))
    App.closeDocument(doc.Name)
    return Part.makeCompound(solids)


def place_mp(s):
    s.translate(mp_global(0, 0) - V(0, 0, 0))
    return s


def place_sht(s):
    s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    s.translate(V(SHT_X0, SHT_YTOP, SHT_ZB))
    return s


def magnets():
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(cyl("z", (sx * INSERT_X, sy * INSERT_Y), FLANGE_T, MAG_TOP, MAG_D))
    return Part.makeCompound(out)


def overlap(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return a.common(b).Volume


def check(report, cap, feet, panel, mp, sht, mags, table_y):
    ok = True

    def item(name, value, good):
        nonlocal ok
        ok &= good
        report.append(f"{'OK  ' if good else 'FAIL'} {name}: {value}")

    item("cap / panel overlap mm3", round(overlap(cap, panel), 3), overlap(cap, panel) < 1e-3)
    mp_hit = sum(overlap(cap, s) for s in mp.Solids)
    item("cap / MatrixPortal overlap mm3", round(mp_hit, 3), mp_hit < 1e-3)
    sht_hit = sum(overlap(cap, s) for s in sht.Solids)
    item("cap / SHT40 overlap mm3", round(sht_hit, 3), sht_hit < 1e-3)
    item("cap / magnets overlap mm3", round(overlap(cap, mags), 3), overlap(cap, mags) < 1e-3)
    item("cap rear face below magnet faces (mm)", round(MAG_TOP - cap.BoundBox.ZMax, 2),
         cap.BoundBox.ZMax <= MAG_TOP - 0.5)
    u = mp_global(0, USB_YC, USB_ZC)
    plug = rrect_x(XU - 40, XU, u.y, u.z, 15.0, 9.0, 2.0)
    item("USB plug overmould 15x9 mm (r 2) fits", round(overlap(cap, plug), 3), overlap(cap, plug) < 1e-3)
    world = Part.makeCompound([to_world(s) for s in (cap, panel, mags)])
    for i, f in enumerate(feet):
        hit = overlap(f, world)
        item(f"foot {i} / panel+cap+magnets overlap mm3", round(hit, 3), hit < 1e-3)
    cog = to_world(Part.Vertex(V(0, 0, -PANEL_T / 2))).Point
    fz = feet[0].BoundBox
    item("panel centre of mass over the feet (world Z, base range)",
         f"{cog.z:.1f} in [{fz.ZMin:.1f}, {fz.ZMax:.1f}]", fz.ZMin + 5 < cog.z < fz.ZMax - 5)
    for name, shp in (("cap", cap), ("foot", feet[0])):
        item(f"{name} is one solid", len(shp.Solids), len(shp.Solids) == 1)
    item("lowest point of clock above table (mm)", round(world.BoundBox.YMin - table_y, 2),
         world.BoundBox.YMin > table_y)
    s0 = mp_global(STEMMA_X, 0, 3)
    s1 = sht_global(0, SHT_W / 2, -2)
    item("straight distance STEMMA plug -> sensor plug (mm, cable 100)",
         round((s1 - s0).Length, 1), (s1 - s0).Length < 85)
    for name, shp in (("cap", cap), ("foot", feet[0])):
        bb = shp.BoundBox
        item(f"{name} size x/y/z (mm)", f"{bb.XLength:.1f} / {bb.YLength:.1f} / {bb.ZLength:.1f}",
             max(bb.XLength, bb.YLength) < 250 and min(bb.XLength, bb.YLength, bb.ZLength) < 250)
    return ok


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
def print_pose(shape, kind):
    s = shape.copy()
    if kind == "cap":  # rear face on the bed
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    elif kind == "foot":  # standing on its base plate, as used
        s.rotate(V(0, 0, 0), V(1, 0, 0), 90)
    bb = s.BoundBox
    s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


def export(name, shape, kind):
    s = print_pose(shape, kind)
    s.exportStep(os.path.join(OUT, name + ".step"))
    mesh = Mesh.Mesh()
    mesh.addFacets(s.tessellate(0.05))
    mesh.write(os.path.join(OUT, name + ".stl"))


def main():
    os.makedirs(OUT, exist_ok=True)
    panel = box(XE, -XE, -YH, YH, -PANEL_T, 0)
    mags = magnets()
    cap = make_cap()
    table_y = world_y_min([cap, panel]) - 3.0
    feet = [make_foot(sx * INSERT_X, table_y) for sx in (-1, 1)]
    mp = load_step("MatrixPortalM4_4745.step", place_mp)
    sht = load_step("SHT40_4885.step", place_sht)

    report = []
    ok = check(report, cap, feet, panel, mp, sht, mags, table_y)
    report.append("RESULT: " + ("all checks passed" if ok else "CHECKS FAILED"))
    with open(os.path.join(OUT, "check_report.txt"), "w") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))

    export("endcap_with_sensor_pod", cap, "cap")
    export("foot_x2", feet[0], "foot")
    export("spacer_ring_x2", make_spacer(), "spacer")

    prev = os.path.join(OUT, "preview")
    os.makedirs(prev, exist_ok=True)
    for name, shp in (("panel", to_world(panel)), ("magnets", to_world(mags)), ("matrixportal", to_world(mp)),
                      ("sht40", to_world(sht)), ("cap", to_world(cap)), ("feet", Part.makeCompound(feet))):
        Mesh.Mesh(shp.tessellate(0.2)).write(os.path.join(prev, name + ".stl"))

    doc = App.newDocument("Hub75ClockHousing")
    for name, shp, world in (("Panel", panel, True), ("Magnets", mags, True), ("MatrixPortalM4", mp, True),
                             ("SHT40", sht, True), ("EndCap", cap, True),
                             ("FootLeft", feet[1], False), ("FootRight", feet[0], False)):
        o = doc.addObject("Part::Feature", name)
        o.Shape = to_world(shp) if world else shp
    doc.recompute()
    doc.saveAs(os.path.join(OUT, "housing_assembly.FCStd"))


main()
