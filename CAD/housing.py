"""Parametric 3D-printable frame for the HUB75 clock.

A box frame around the panel, printed in two halves split at the panel centre. Each half
slides on from its end and carries a foot; the half at the MatrixPortal end also covers
the board and holds the SHT40 chamber. Screws in the panel's six M3 inserts clamp the
halves: magnet screws in the top three, plain M3 screws in the bottom three. The centre
screws press a half flange of each half, so they also close the seam.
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
# Sourced dimensions: drawing, retailer, Adafruit STEP models, danielmader's measurements
# ---------------------------------------------------------------------------
PANEL_L = 256.0  # retailer 25.6 cm; shell drawing ref/RGB-Matrix-P4-64x32-2D.dwg: 255.7
PANEL_H = 128.0  # retailer 12.8 cm; drawing: 127.7
PANEL_T = 13.8  # caliper
PANEL_MASS = 260.0  # g, retailer
INSERTS = [(sx * 120.0, sy * 56.0) for sx in (-1, 0, 1) for sy in (-1, 1)]  # M3, drawing
MAGNETS = [i for i in INSERTS if i[1] > 0]  # magnet screws (danielmader has three)
SCREWS = [i for i in INSERTS if i[1] < 0]  # plain M3 screws
MAG_D = 14.0  # danielmader: about 13 (2026-12-04); 14 keeps a margin
MAG_H = 12.25  # magnet top above frame, caliper
MAG_MASS = 8.0  # g per magnet screw; danielmader: plausible (2026-12-04)
SCREW_MASS = 1.0  # g per M3 screw, estimate
BOARD_OVERHANG = 11.1  # USB edge of the board beyond the panel edge; danielmader, about 11.1 (2026-12-04)
BOARD_Z0 = 8.0 - 7.21  # capacitor top 8.0 above frame (caliper) - 7.21 (STEP)

# MatrixPortal M4, Adafruit STEP 4745 (board-local: x from USB edge, y from STEMMA edge)
MP_L, MP_W, MP_MASS = 63.5, 44.45, 15.0
BTN_PROTRUDE = 0.81  # right-angle buttons stick out past the USB edge
USB_YC, USB_ZC = (3.79 + 12.73) / 2, (0.57 + 4.77) / 2
BTN_YC = (18.53, 28.31, 38.09)  # DOWN, UP, RESET
BTN_ZC = (0.57 + 5.07) / 2
STEMMA_X = (8.43 + 14.43) / 2
ESP_X, ESP_Y = (17.3, 35.3), (18.5, 44.0)

# SHT40 breakout, Adafruit STEP 4885
SHT_L, SHT_W, SHT_H, SHT_HOLES = 25.4, 17.78, 4.53, ((2.54, 15.24), (22.86, 2.54))

# ---------------------------------------------------------------------------
# Design parameters
# ---------------------------------------------------------------------------
FE, FT = 15.0, 8.0  # frame width seen from the front: ends, top/bottom
FRONT = 1.2  # front band thickness, in front of the LED face
LIP = 0.5  # front band overlaps the panel edge by this much
WALL = 1.6  # outer walls (4 perimeters at 0.4 mm)
RIM = 1.6  # rear rim thickness
FLANGE_T = 1.6  # flange under each magnet
FIT = 0.3  # gap frame <-> panel
RAIL_GAP = 0.8  # frame stays this far behind the magnet faces
WALL_Z0 = 0.5  # inner walls end this far above the panel's rear plane
MAG_HOLE = MAG_D + 1.5
SLOT = 0.75  # corner holes are slots +-SLOT along X, so the halves can close the seam
KEY_L, KEY_T, KEY_CL = 6.0, 1.2, 0.15  # alignment key across the seam: half length, thickness, play
USB_W, USB_H, USB_R = 16.0, 10.0, 2.5  # opening for the plug overmould
BTN_HOLE = 3.0
COVER_CL = 2.0  # gap cover <-> board
TILT = 7.0  # standing: the panel leans back by this angle
FOOT_D = 40.0  # foot depth from the front face
FOOT_TIP = 1.0  # foot height below the frame at its rear tip
CHAMBER_X = -58.0  # sensor chamber centre (rear view; 70 mm from the MatrixPortal end)
CHAMBER_TOP = -44.4  # outer face of the chamber's top wall
PARTITION_Z = 2.0  # air gap between panel rear and chamber partition
POST_H, POST_D, POST_HOLE = 2.0, 5.0, 2.1  # for M2.5 self-tapping screws
PETG_DENSITY = 1.27 * 0.8  # g/cm3, printed (estimate for thin walls)

# Derived
XP, YP = PANEL_L / 2, PANEL_H / 2
XF, YF = XP + FE, YP + FT
Z_FRONT = -PANEL_T - FIT - FRONT  # FIT: the pieces slide on; the flanges clamp from the rear
MAG_TOP = FLANGE_T + MAG_H
ZT = MAG_TOP - RAIL_GAP  # rear plane of the frame
XU = -XP - BOARD_OVERHANG  # USB edge of the board
TOE = FOOT_TIP + FOOT_D * math.tan(math.radians(TILT))  # foot height at the front


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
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


def prism_x(x0, x1, yz):
    """Prism along X over the polygon yz = [(y, z), ...]."""
    pts = [V(x0, y, z) for y, z in yz]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(V(x1 - x0, 0, 0))


def fuse_all(shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out.fuse(s)
    return out.removeSplitter()


def mp_global(x, y, z=0.0):
    return V(XU + x, y - MP_W / 2, BOARD_Z0 + z)


# ---------------------------------------------------------------------------
# Sensor chamber (in the bottom of the frame) geometry
# ---------------------------------------------------------------------------
CH_X0 = CHAMBER_X - (7.0 + SHT_L + 1.0) / 2  # inner -X face; 7 mm room for the plug
CH_X1 = CH_X0 + 7.0 + SHT_L + 1.0
PART_Z1 = PARTITION_Z + WALL  # rear face of the partition
SHT_X0, SHT_Y0, SHT_Z0 = CH_X0 + 7.0, -YF + WALL + 0.4, PART_Z1 + POST_H


def sht_global(x, y, z=0.0):
    return V(SHT_X0 + x, SHT_Y0 + y, SHT_Z0 + z)


def make_chamber():
    """Walls of the sensor chamber, and the cuts it needs in the frame."""
    zi = Z_FRONT + FRONT
    walls = [
        box(CH_X0 - WALL, CH_X0, -YF, -YP - FIT, zi, ZT),
        box(CH_X1, CH_X1 + WALL, -YF, -YP - FIT, zi, ZT),
        box(CH_X0 - WALL, CH_X0, -YP - FIT, CHAMBER_TOP, PARTITION_Z, ZT),  # behind the panel
        box(CH_X1, CH_X1 + WALL, -YP - FIT, CHAMBER_TOP, PARTITION_Z, ZT),
        box(CH_X0 - WALL, CH_X1 + WALL, CHAMBER_TOP - WALL, CHAMBER_TOP, PARTITION_Z, ZT),
        box(CH_X0, CH_X1, -YP - FIT - WALL, CHAMBER_TOP, PARTITION_Z, PART_Z1),  # behind panel
        box(CH_X0, CH_X1, -YP - FIT - WALL, -YP - FIT, zi, PART_Z1),  # under panel edge
    ]
    posts = [sht_global(*h) for h in SHT_HOLES]
    walls += [cyl("z", (p.x, p.y), PART_Z1 - 0.01, SHT_Z0, POST_D) for p in posts]
    cuts = [cyl("z", (p.x, p.y), PART_Z1 - 1.0, SHT_Z0 + 1, POST_HOLE) for p in posts]
    # cable entry in the top wall, at the plug end
    cuts.append(box(CH_X0, CH_X0 + 6, CHAMBER_TOP - WALL - 1, CHAMBER_TOP + 1, PART_Z1, ZT + 1))
    # vents: bottom face (slots along Z) and rear rim
    x = CH_X0 + 2
    while x + 2 < CH_X1:
        cuts.append(box(x, x + 2, -YF - 1, -YF + WALL + 1, zi + 1.5, ZT - RIM - 1.0))
        cuts.append(box(x, x + 2, -YF + WALL + 0.5, -YP - 0.5, ZT - RIM - 1, ZT + 1))
        x += 4
    return fuse_all(walls), fuse_all(cuts)


# ---------------------------------------------------------------------------
# Frame
# ---------------------------------------------------------------------------
def make_ring():
    """The full ring profile: outer wall, front band with lip, rear rim, magnet tubes."""
    outer = box(-XF, XF, -YF, YF, Z_FRONT, ZT)
    cavity = box(-XF + WALL, XF - WALL, -YF + WALL, YF - WALL, Z_FRONT + FRONT, ZT - RIM)
    window = box(-XP + LIP, XP - LIP, -YP + LIP, YP - LIP, Z_FRONT - 1, Z_FRONT + FRONT + 1)
    rear = box(-XP, XP, -YP, YP, ZT - RIM - 1, ZT + 1)
    ring = outer.cut(fuse_all([cavity, window, rear]))
    tubes = []
    for x, y in INSERTS:
        sy = 1 if y > 0 else -1
        t = [cyl("z", (x, y), 0, ZT, MAG_HOLE + 2 * WALL),
             box(x - 3, x + 3, y, sy * (YF - WALL / 2), 0, ZT)]  # web to the outer wall
        if x != 0:
            sx = 1 if x > 0 else -1
            t.append(box(x, sx * (XF - WALL / 2), y - 3, y + 3, 0, ZT))
        else:
            t.append(centre_gusset(y))
        tubes.append(fuse_all(t))
    ring = fuse_all([ring] + tubes)
    holes = []
    for x, y in INSERTS:
        holes.append(cyl("z", (x, y), FLANGE_T, ZT + 1, MAG_HOLE))
        hl = SLOT if x != 0 else 0.0
        holes += [cyl("z", (x + dx, y), -1, FLANGE_T + 1, 3.4) for dx in (-hl, hl)]
        if hl:
            holes.append(box(x - hl, x + hl, y - 1.7, y + 1.7, -1, FLANGE_T + 1))
    return ring.cut(fuse_all(holes))


def centre_gusset(y):
    """45-degree gusset from the centre tube to the outer wall. The halves print standing on
    their ends, so the tube halves at the seam would otherwise start in mid-air."""
    sy = 1 if y > 0 else -1
    r = (MAG_HOLE + 2 * WALL) / 2
    c = r * math.cos(math.radians(45))
    y0, yw = y - sy * c, sy * (YF - WALL)
    pts = [(-c - abs(yw - y0), yw), (-c, y0), (c, y0), (c + abs(yw - y0), yw)]
    face = Part.Face(Part.makePolygon([V(px, py, 0) for px, py in pts + [pts[0]]]))
    return face.extrude(V(0, 0, ZT))


def seam_key(sy):
    """L-shaped key on the +X half that reaches into the -X half along the outer wall and
    the front band, so both halves line up at the seam."""
    yw, yi, zf = sy * (YF - WALL), sy * (YP + FIT + 0.5), Z_FRONT + FRONT
    parts = []
    for x0, x1, cl in ((0, KEY_L, 0.0), (-KEY_L, 0, KEY_CL)):  # fused part, reaching part
        parts.append(box(x0, x1, yw - sy * cl, yw - sy * (KEY_CL + KEY_T), zf + cl, -1.0))
        parts.append(box(x0, x1, yi, yw - sy * cl, zf + cl, zf + KEY_CL + KEY_T))
    return fuse_all(parts)


def make_foot(sx):
    """Integrated foot under a frame end; its sole is level when the panel leans back TILT."""
    yz = [(-YF - TOE, Z_FRONT), (-YF - FOOT_TIP, Z_FRONT + FOOT_D), (-YP - FIT, Z_FRONT + FOOT_D),
          (-YP - FIT, Z_FRONT)]
    x0, x1 = (XP + FIT, XF) if sx > 0 else (-XF, -XP - FIT)
    return prism_x(x0, x1, yz)


def make_cover():
    """Cover over the MatrixPortal at the -X end, with openings."""
    xi = mp_global(MP_L, 0).x + COVER_CL + WALL
    yc = MP_W / 2 + COVER_CL
    cover = fuse_all([
        box(-XF + WALL, xi, -yc - WALL, yc + WALL, ZT - RIM, ZT),
        box(-XF + WALL, xi, -yc - WALL, -yc, WALL_Z0, ZT),
        box(-XF + WALL, xi, yc, yc + WALL, WALL_Z0, ZT),
    ])
    cuts = []
    s = mp_global(STEMMA_X, 0)
    cuts.append(box(s.x - 4, s.x + 4, -yc - WALL - 1, -yc + 1, WALL_Z0 - 1, 6.0))  # STEMMA cable
    e0, e1 = mp_global(ESP_X[0], ESP_Y[0]), mp_global(ESP_X[1], ESP_Y[1])
    x = e0.x
    while x < e1.x:
        cuts.append(box(x, x + 2, e0.y, e1.y, ZT - RIM - 1, ZT + 1))
        x += 4.5
    return cover.cut(fuse_all(cuts))


def end_openings():
    cuts = []
    u = mp_global(0, USB_YC, USB_ZC)
    cuts.append(rrect_x(-XF - 1, -XF + WALL + 1, u.y, u.z, USB_W, USB_H, USB_R))
    for yc in BTN_YC:
        b = mp_global(0, yc, BTN_ZC)
        cuts.append(cyl("x", (b.y, b.z), -XF - 1, -XF + WALL + 1, BTN_HOLE))
    return fuse_all(cuts)


def make_pieces():
    ring = make_ring()
    panel_cut = box(-XP - FIT, XP + FIT, -YP - FIT, YP + FIT, -PANEL_T, 0)
    chamber, chamber_cuts = make_chamber()
    big = 500
    pieces = {}
    left = ring.common(box(-big, 0, -big, big, -big, big))
    left = fuse_all([left, make_cover(), make_foot(-1), chamber])
    pieces["half_board"] = left.cut(end_openings()).cut(chamber_cuts)
    right = ring.common(box(0, big, -big, big, -big, big))
    pieces["half_plain"] = fuse_all([right, make_foot(1), seam_key(1), seam_key(-1)])
    return {k: v.cut(panel_cut).removeSplitter() for k, v in pieces.items()}


# ---------------------------------------------------------------------------
# Reference parts, checks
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
    s.translate(mp_global(0, 0))
    return s


def place_sht(s):
    s.translate(V(SHT_X0, SHT_Y0, SHT_Z0))
    return s


def magnets():
    return Part.makeCompound([cyl("z", c, FLANGE_T, MAG_TOP, MAG_D) for c in MAGNETS])


def overlap(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return a.common(b).Volume


SLIDE = {  # direction in which each piece comes off; it slides on in the opposite one
    "half_board": V(-1, 0, 0),
    "half_plain": V(1, 0, 0),
}


def slide_overlap(piece, direction, obstacles, step=1.0):
    """Worst overlap (mm3) while the piece slides off along direction until it is clear."""
    worst, s = 0.0, 0.0
    while True:
        s += step
        p = piece.copy()
        p.translate(direction * s)
        hits = [o for o in obstacles if p.BoundBox.intersect(o.BoundBox)]
        if not hits:
            return worst, s
        worst = max(worst, sum(overlap(p, o) for o in hits))


def stability(pieces):
    """Tipping angles (deg) when standing on the feet; mass estimates as noted above."""
    items = [(PANEL_MASS, V(0, 0, -PANEL_T / 2)), (MP_MASS, mp_global(MP_L / 2, MP_W / 2, 3))]
    items += [(MAG_MASS, V(x, y, FLANGE_T + MAG_H / 2)) for x, y in MAGNETS]
    items += [(SCREW_MASS, V(x, y, FLANGE_T)) for x, y in SCREWS]
    items += [(s.Volume / 1000 * PETG_DENSITY, s.CenterOfMass) for p in pieces.values() for s in p.Solids]
    m = sum(i[0] for i in items)
    g = sum((i[1] * i[0] for i in items), V(0, 0, 0)) * (1 / m)
    p1, p2 = (Z_FRONT, -YF - TOE), (Z_FRONT + FOOT_D, -YF - FOOT_TIP)
    u = V(p2[0] - p1[0], p2[1] - p1[1], 0)
    length = u.Length
    u = u * (1 / length)
    d = V(g.z - p1[0], g.y - p1[1], 0)
    along = d.dot(u)
    height = d.x * -u.y + d.y * u.x
    fwd = math.degrees(math.atan2(along, height))
    back = math.degrees(math.atan2(length - along, height))
    return m, fwd, back


def check(report, pieces, panel, mp, sht, mags):
    ok = True

    def item(name, value, good):
        nonlocal ok
        ok &= good
        report.append(f"{'OK  ' if good else 'FAIL'} {name}: {value}")

    frame = Part.makeCompound(list(pieces.values()))
    for name, ref in (("panel", panel), ("magnets", mags)):
        v = overlap(frame, ref)
        item(f"frame / {name} overlap mm3", round(v, 3), v < 1e-3)
    for name, ref in (("MatrixPortal", mp), ("SHT40", sht)):
        v = sum(overlap(frame, s) for s in ref.Solids)
        item(f"frame / {name} overlap mm3", round(v, 3), v < 1e-3)
    names = list(pieces)
    worst = max(overlap(pieces[a], pieces[b]) for i, a in enumerate(names) for b in names[i + 1:])
    item("pieces overlap each other mm3", round(worst, 3), worst < 1e-3)
    front = frame.common(box(-XF - 1, XF + 1, -YF - 50, YF + 1, Z_FRONT - 1, -PANEL_T / 2))
    gap = front.distToShape(panel)[0]
    item("gap frame front half <-> panel (mm)", round(gap, 2), gap >= FIT - 0.01)
    obstacles = [panel] + list(mp.Solids)  # magnets and SHT40 go in after the frame
    for name, p in pieces.items():
        v, s = slide_overlap(p, SLIDE[name], obstacles)
        item(f"{name} slides on along {tuple(SLIDE[name])} ({s:.0f} mm), overlap mm3", round(v, 3), v < 1e-3)
    rear = frame.cut(make_foot(-1).fuse(make_foot(1))).BoundBox.ZMax
    item("frame (without feet) behind magnet faces by (mm)", round(MAG_TOP - rear, 2), rear <= MAG_TOP - 0.5)
    u = mp_global(0, USB_YC, USB_ZC)
    plug = rrect_x(XU - 40, XU, u.y, u.z, 15.0, 9.0, 2.0)
    v = overlap(frame, plug)
    item("USB plug overmould 15x9 mm (r 2) fits", round(v, 3), v < 1e-3)
    m, fwd, back = stability(pieces)
    item("standing: tipping angle forward / back (deg), estimated mass (g)",
         f"{fwd:.1f} / {back:.1f}, {m:.0f}", fwd > 10 and back > 10)
    s0 = mp_global(STEMMA_X, 0, 3)
    s1 = sht_global(0, SHT_W / 2, 3)
    item("straight distance STEMMA plug -> sensor plug (mm, cable 100)", round((s1 - s0).Length, 1),
         (s1 - s0).Length < 85)
    for name, p in pieces.items():
        bb = print_pose(p, name).BoundBox
        item(f"{name}: one solid, print size x/y/z (mm)",
             f"{len(p.Solids)}, {bb.XLength:.1f} / {bb.YLength:.1f} / {bb.ZLength:.1f}",
             len(p.Solids) == 1 and max(bb.XLength, bb.YLength, bb.ZLength) < 250)
    return ok


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
POSE = {  # rotation that stands each half on its end face: (axis, degrees)
    "half_board": (V(0, 1, 0), -90),
    "half_plain": (V(0, 1, 0), 90),
}


def print_pose(shape, name):
    s = shape.copy()
    axis, deg = POSE[name]
    s.rotate(V(0, 0, 0), axis, deg)
    bb = s.BoundBox
    s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


def standing(shape):
    """World pose when standing: rotate about X so the foot sole is level."""
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(1, 0, 0), TILT)
    return s


def export(name, shape):
    s = print_pose(shape, name)
    s.exportStep(os.path.join(OUT, name + ".step"))
    Mesh.Mesh(s.tessellate(0.05)).write(os.path.join(OUT, name + ".stl"))


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith((".stl", ".step")):
            os.remove(os.path.join(OUT, f))
    panel = box(-XP, XP, -YP, YP, -PANEL_T, 0)
    mags = magnets()
    pieces = make_pieces()
    mp = load_step("MatrixPortalM4_4745.step", place_mp)
    sht = load_step("SHT40_4885.step", place_sht)

    report = []
    ok = check(report, pieces, panel, mp, sht, mags)
    report.append("RESULT: " + ("all checks passed" if ok else "CHECKS FAILED"))
    with open(os.path.join(OUT, "check_report.txt"), "w") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))

    for name, p in pieces.items():
        export(name, p)

    prev = os.path.join(OUT, "preview")
    os.makedirs(prev, exist_ok=True)
    for f in os.listdir(prev):
        if f.endswith(".stl"):
            os.remove(os.path.join(prev, f))
    refs = {"panel": panel, "magnets": mags, "matrixportal": mp, "sht40": sht}
    for name, shp in list(refs.items()) + [("frame_" + k, v) for k, v in pieces.items()]:
        Mesh.Mesh(standing(shp).tessellate(0.05)).write(os.path.join(prev, name + ".stl"))

    doc = App.newDocument("Hub75ClockFrame")
    for name, shp in list(refs.items())[:4] + list(pieces.items()):
        o = doc.addObject("Part::Feature", name)
        o.Shape = shp
    doc.recompute()
    doc.saveAs(os.path.join(OUT, "frame_assembly.FCStd"))


main()
