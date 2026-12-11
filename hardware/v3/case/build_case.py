"""Walnut block case for the v3 nixie clock (FreeCAD 26 script).

Style: a solid walnut block with soft rounded edges. The tubes stand in a recessed band behind a frame,
with the glass about level with the frame and two brass pins between the pairs as a colon. The PCB is
screwed to the back cover and slides in with it; four brass screws through the sides hold the cover.
Short brass feet, longer at the front, tilt it back a little. The USB-C cable plugs straight into the
board through the left side. The MSF loop stick and receiver (Canaduino V3) lie in a printed cradle in
the lower front of the case, in front of the board and below the tubes.

Run inside FreeCAD (GUI or freecadcmd):
    exec(open(r"<repo>/hardware/v3/case/build_case.py").read(),
         {"__file__": r"<repo>/hardware/v3/case/build_case.py", "__name__": "__main__"})

Builds the document "NixieCase", prints fit checks, and unless CASE_EXPORT=0 writes
  nixie-v3-case.FCStd      the assembly
  cnc/Body.step            the block as one part
  cnc/Body_layer*.step     the same block split into glue-up layers, each laid flat, front face up
  cnc/Back_cover.step
  brass/*.step             feet, colon pins, screw heads
  print/*.stl              MSF cradle

Block frame (used for all CNC files): X right, Y away from the viewer (front of the frame at y = 0),
Z up, bottom of the block at z = 0. The assembly is then tilted back on its feet.
"""
import math
import os

import FreeCAD as App
import Part
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
PCB_STEP = os.path.join(HERE, "ref", "nixie-v3-pcb.step")
EXPORT = os.environ.get("CASE_EXPORT", "1") == "1"   # CASE_EXPORT=0: build and check only

# ---------------------------------------------------------------- parameters (mm, degrees)
T_SIDE, T_BOT, T_FRONT = 7.0, 7.0, 7.0   # walls (front: below the tube band)
PCB_GAP = 2.0                   # PCB edge to side wall (also makes room for the 60 mm loop stick)
R_FACE = 20.0                   # corner radius of the block seen from the front
R_FRONT, R_BACK = 5.0, 5.0      # round-overs on the front and back perimeter
RIM = 8.0                       # frame at the sides and top of the tube band
BAND_MARGIN = 5.0               # band margin above and below the glass
RECESS, T_PANEL = 14.0, 5.0     # band depth (frame front to panel), panel thickness
R_RECESS_EDGE = 1.5
R_IN = 3.0                      # inside corner radius of the hollow (cutter radius)

BACK_T, REBATE_W = 8.0, 2.0     # back cover thickness; it sits on a 2 mm shoulder
COVER_SCREW_Z = 16.0            # side screws into the cover edge: this far from the top and bottom
PCB_STANDOFF = 15.0             # M3 standoffs from the cover to the back of the PCB

TILT = 8.0                      # tilt back on the feet (0 = level)
FOOT_D, FOOT_REAR = 10.0, 5.0   # brass feet: diameter, rear length (front ones are longer)
FOOT_IN_X, FOOT_IN_Y = 16.0, 10.0

# IN-12 as mounted (placeholder: the EasyEDA model is not in the repo). MEASURE YOUR TUBES.
TUBE_W, TUBE_L, TUBE_R = 19.5, 29.3, 8.0   # plan size across / along the digit, corner radius
TUBE_H = 35.0                   # top of the glass above the PCB top surface
TUBE_TOP_Y = 1.0                # glass top this far behind the front of the frame
WIN_GAP = 0.75                  # clearance round the glass in the panel openings
COLON_D, COLON_DZ = 3.5, 5.0    # brass dome pins between the pairs

# PCB (KiCad page coordinates, from nixie-v3.kicad_pcb)
PCB_X0, PCB_X1, PCB_Y0, PCB_Y1 = 100.0, 196.0, 100.0, 163.0
PCB_CX = (PCB_X0 + PCB_X1) / 2
TUBE_Y = 112.0
TUBES_X = (115.0, 135.3, 160.7, 181.0)
HOLES = ((104.0, 104.0), (192.0, 104.0), (104.0, 159.5), (192.0, 159.5))
J1_XY, J1_H = (104.2, 129.0), 3.26   # USB-C on the back of the board, mouth at the left edge
USB_HOLE = (13.0, 8.0)          # through the left wall: along the board edge, across it (plug overmold)
T1_XY, T1_SIZE = (129.2, 154.0), (16.3, 17.8, 11.5)   # DA2032 body on the back (model not in repo)

# MSF receiver: Canaduino 60 kHz V3 (loop stick 60 mm, 10 mm core, 15 mm over coil + capacitor;
# board 21 x 24 mm). Both sit in one printed cradle on the floor, in front of the PCB.
ANT_L, ANT_D, ANT_COIL_D = 60.0, 10.0, 15.0
ANT_X0 = -10.5                  # left end of the loop stick: it runs right from just past T1's right edge
RX_W, RX_H, RX_T = 21.0, 24.0, 1.6   # board standing upright, header edge on top: CHECK
RX_X0 = -44.0                   # left edge of the receiver board
CRADLE_T = 2.5

# ---------------------------------------------------------------- derived
W = (PCB_X1 - PCB_X0) + 2 * (PCB_GAP + T_SIDE)
IN_BOT = T_BOT
PCB_BOT_Z = IN_BOT + 0.5
TUBE_Z = PCB_BOT_Z + (PCB_Y1 - TUBE_Y)               # tube centre height
BAND_Z0, BAND_Z1 = TUBE_Z - TUBE_L / 2 - BAND_MARGIN, TUBE_Z + TUBE_L / 2 + BAND_MARGIN
H = math.ceil(BAND_Z1 + RIM)
IN_TOP = TUBE_Z + TUBE_L / 2 + 0.5                    # hollow ceiling just above the glass (2.65 mm above the PCB)
PCB_FRONT_Y = TUBE_TOP_Y + TUBE_H
PCB_BACK_Y = PCB_FRONT_Y + 1.6
COVER_IN = PCB_BACK_Y + PCB_STANDOFF
D = COVER_IN + BACK_T
PANEL_BACK = RECESS + T_PANEL
PCB_PL = App.Placement(V(-PCB_CX, PCB_BACK_Y, TUBE_Z + TUBE_Y), App.Rotation(V(1, 0, 0), 90))
# KiCad STEP (x, -y, z up = tube side) -> block: X = x - cx, Y = PCB_BACK_Y - z, Z = y + TUBE_Y + TUBE_Z
ANT_Z = BAND_Z0 - 2.0 - 1.0 - ANT_COIL_D / 2          # loop-stick axis: as high as the space under the band allows
ANT_Y = T_FRONT + 1.0 + ANT_COIL_D / 2


def pcb_point(kx, ky, kz=0.0):
    return PCB_PL.multVec(V(kx, -ky, kz))


def rrect(w, h, r, z0=0.0, cx=0.0, cy=0.0):
    """Rounded rectangle face in the plane z = z0."""
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    e = [Part.LineSegment(V(x0 + r, y0, z0), V(x1 - r, y0, z0)),
         Part.LineSegment(V(x1, y0 + r, z0), V(x1, y1 - r, z0)),
         Part.LineSegment(V(x1 - r, y1, z0), V(x0 + r, y1, z0)),
         Part.LineSegment(V(x0, y1 - r, z0), V(x0, y0 + r, z0))]
    for ccx, ccy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        e.append(Part.ArcOfCircle(Part.Circle(V(ccx, ccy, z0), V(0, 0, 1), r),
                                  math.radians(a0), math.radians(a0 + 90)))
    return Part.Face(Part.Wire(Part.__sortEdges__([s.toShape() for s in e])))


def rbox(w, h, r, t, z0=0.0, cx=0.0, cy=0.0):
    return rrect(w, h, r, z0, cx, cy).extrude(V(0, 0, t))


def xz_box(w, h, r, y0, depth, cx=0.0, cz=0.0):
    """Rounded rectangle in the XZ plane centred on (cx, cz), extruded from y0 toward +Y."""
    s = rbox(w, h, r, depth)
    s.rotate(V(0, 0, 0), V(1, 0, 0), -90)          # XY face -> XZ, +Z extrusion -> +Y
    s.translate(V(cx, y0, cz))
    return s


def edges_at_y(shape, y):
    return [e for e in shape.Edges if all(abs(v.Point.y - y) < 1e-6 for v in e.Vertexes)]


def feet_positions():
    x = W / 2 - FOOT_IN_X
    return [(-x, FOOT_IN_Y), (x, FOOT_IN_Y), (-x, D - FOOT_IN_Y), (x, D - FOOT_IN_Y)]


def front_foot_length():
    return FOOT_REAR + (D - 2 * FOOT_IN_Y) * math.tan(math.radians(TILT))


def cover_screws():
    """Side screws into the cover edge: (x of the outside face, y, z, inward direction)."""
    y = COVER_IN + BACK_T / 2
    return [(sx * W / 2, y, z, -sx) for sx in (-1, 1) for z in (COVER_SCREW_Z, H - COVER_SCREW_Z)]


# ---------------------------------------------------------------- wood
def build_wood():
    body = xz_box(W, H, R_FACE, 0, D, cz=H / 2)
    body = body.makeFillet(R_FRONT, edges_at_y(body, 0))
    body = body.makeFillet(R_BACK, edges_at_y(body, D))

    band = xz_box(W - 2 * RIM, BAND_Z1 - BAND_Z0, R_FACE - RIM, -1, RECESS + 1, cz=(BAND_Z0 + BAND_Z1) / 2)
    body = body.cut(band)
    try:
        body = body.makeFillet(R_RECESS_EDGE, [
            e for e in edges_at_y(body, 0)
            if max(abs(e.BoundBox.XMin), abs(e.BoundBox.XMax)) <= W / 2 - RIM + 1e-3
            and e.BoundBox.ZMin >= BAND_Z0 - 1e-3 and e.BoundBox.ZMax <= BAND_Z1 + 1e-3])
    except Exception as ex:
        print("band edge round-over skipped:", ex)

    # hollow from the back: behind the panel in the band, behind the front wall below the band
    iw = W - 2 * T_SIDE
    split = BAND_Z0 - 2.0
    upper = xz_box(iw, IN_TOP - IN_BOT, R_IN, PANEL_BACK, D, cz=(IN_TOP + IN_BOT) / 2)
    lower = xz_box(iw, split - IN_BOT, R_IN, T_FRONT, PANEL_BACK + 1 - T_FRONT, cz=(IN_BOT + split) / 2)
    rebate = xz_box(iw + 2 * REBATE_W, IN_TOP - IN_BOT + 2 * REBATE_W, R_IN + REBATE_W, COVER_IN, D,
                    cz=(IN_TOP + IN_BOT) / 2)
    body = body.cut(upper.fuse(lower).removeSplitter()).cut(rebate)

    for a, b in ((TUBES_X[0], TUBES_X[1]), (TUBES_X[2], TUBES_X[3])):   # one opening per tube pair
        body = body.cut(xz_box((b - a) + TUBE_W + 2 * WIN_GAP, TUBE_L + 2 * WIN_GAP, TUBE_R + WIN_GAP,
                               RECESS - 1, T_PANEL + 2, cx=(a + b) / 2 - PCB_CX, cz=TUBE_Z))
    for sz in (-1, 1):              # colon pin holes
        body = body.cut(Part.makeCylinder(0.8, 4, V(0, RECESS, TUBE_Z + sz * COLON_DZ), V(0, 1, 0)))

    j = pcb_point(*J1_XY)           # USB-C: hole through the left wall in line with J1
    hole = rbox(USB_HOLE[0], USB_HOLE[1], 2.0, T_SIDE + 10)
    hole.rotate(V(0, 0, 0), V(0, 1, 0), 90)       # local x -> -Z, y -> Y, extrusion -> +X
    hole.translate(V(-W / 2 - 5, j.y + J1_H / 2, j.z))
    body = body.cut(hole)

    for x, y, z, d in cover_screws():   # 3.4 mm clearance through the side walls
        body = body.cut(Part.makeCylinder(1.7, T_SIDE + 4, V(x - 2 * d, y, z), V(d, 0, 0)))
    for x, y in feet_positions():   # feet: M3 inserts from below
        body = body.cut(Part.makeCylinder(2.1, 6, V(x, y, 0)))

    cover = xz_box(iw + 2 * REBATE_W - 0.3, IN_TOP - IN_BOT + 2 * REBATE_W - 0.3, R_IN + REBATE_W - 0.15,
                   COVER_IN, BACK_T, cz=(IN_TOP + IN_BOT) / 2)
    for x, y, z, d in cover_screws():   # 2.5 mm pilots in the cover edge, 10 mm deep
        cover = cover.cut(Part.makeCylinder(1.25, T_SIDE + REBATE_W + 10, V(x, y, z), V(d, 0, 0)))
    for hx, hy in HOLES:            # PCB standoffs: M3 inserts in the cover, 6 mm deep
        p = pcb_point(hx, hy)
        cover = cover.cut(Part.makeCylinder(2.1, 6, V(p.x, COVER_IN - 0.01, p.z), V(0, 1, 0)))
    return {"Body": body, "Back_cover": cover}


# ---------------------------------------------------------------- brass
def build_brass():
    parts = {}
    feet = []
    for x, y in feet_positions():
        L = front_foot_length() if y < D / 2 else FOOT_REAR
        f = Part.makeCylinder(FOOT_D / 2, L, V(x, y, -L))
        feet.append(f.makeFillet(1.0, [e for e in f.Edges if abs(e.Vertexes[0].Point.z + L) < 1e-6]))
    parts["Feet"] = Part.makeCompound(feet)
    pins = []
    for sz in (-1, 1):
        c = V(0, RECESS, TUBE_Z + sz * COLON_DZ)
        pins.append(Part.makeSphere(COLON_D / 2, c).common(Part.makeBox(5, 2, 5, c - V(2.5, 2, 2.5))))
    parts["Colon_pins"] = Part.makeCompound(pins)
    heads = []
    for x, y, z, d in cover_screws():   # dome heads standing 1.6 mm off the side faces
        p = V(x, y, z)
        heads.append(Part.makeSphere(2.9, p).common(Part.makeBox(1.6, 7, 7, V(x - (1.6 if d > 0 else 0), y - 3.5, z - 3.5))))
    parts["Cover_screws"] = Part.makeCompound(heads)
    return parts


# ---------------------------------------------------------------- printed MSF cradle
def build_print():
    x1 = ANT_X0 + ANT_L
    y0 = T_FRONT + 0.5
    top = IN_BOT + CRADLE_T
    cradle = Part.makeBox(x1 + 2 - (RX_X0 - 4), 2 * (ANT_Y - y0), CRADLE_T, V(RX_X0 - 4, y0, IN_BOT))
    r_in = ANT_D / 2 + 0.2
    for sx in (ANT_X0 + 4, x1 - 4):  # saddles near the ends of the core, snap in from above
        s = Part.makeBox(6, 2 * r_in + 4, ANT_Z - IN_BOT, V(sx - 3, ANT_Y - r_in - 2, IN_BOT))
        s = s.fuse(Part.makeCylinder(r_in + 2, 6, V(sx - 3, ANT_Y, ANT_Z), V(1, 0, 0)))
        s = s.cut(Part.makeCylinder(r_in, 8, V(sx - 4, ANT_Y, ANT_Z), V(1, 0, 0)))
        s = s.cut(Part.makeBox(8, 8.6, 10, V(sx - 4, ANT_Y - 4.3, ANT_Z + 3)))
        cradle = cradle.fuse(s)
    for px in (RX_X0 - 3.5, RX_X0 + RX_W + 0.5):   # receiver board upright between two slotted posts
        cradle = cradle.fuse(Part.makeBox(3, 6, 14, V(px, ANT_Y - 3, top)))
    slot_t = RX_T + 0.3
    cradle = cradle.cut(Part.makeBox(RX_W + 3, slot_t, 20, V(RX_X0 - 1.5, ANT_Y - slot_t / 2, top - 0.8)))
    for sx in (RX_X0 + RX_W + 7, ANT_X0 + ANT_L / 2):   # two M2 screws into the floor
        cradle = cradle.cut(Part.makeCylinder(1.1, 10, V(sx, ANT_Y - 5, IN_BOT - 1)))
    return {"MSF_cradle": cradle.removeSplitter()}


# ---------------------------------------------------------------- reference parts (not made)
def build_refs():
    refs = {}
    pcb = Part.Shape()
    if os.path.exists(PCB_STEP):
        pcb.read(PCB_STEP)
    tubes = [rbox(TUBE_W, TUBE_L, TUBE_R, TUBE_H, z0=1.6, cx=tx, cy=-TUBE_Y) for tx in TUBES_X]
    t1 = Part.makeBox(T1_SIZE[0], T1_SIZE[1], T1_SIZE[2],
                      V(T1_XY[0] - T1_SIZE[0] / 2, -T1_XY[1] - T1_SIZE[1] / 2, -T1_SIZE[2]))
    stand = [Part.makeCylinder(2.75, PCB_STANDOFF, V(hx, -hy, -PCB_STANDOFF)) for hx, hy in HOLES]
    for name, shp in (("PCB", pcb), ("Tubes", Part.makeCompound(tubes)), ("T1_placeholder", t1),
                      ("Standoffs_M3", Part.makeCompound(stand))):
        s = shp.copy()
        s.Placement = PCB_PL.multiply(s.Placement)
        refs[name] = s
    j = pcb_point(*J1_XY)           # USB-C plug through the left wall; the receptacle mouth is at the board edge
    yc, xm = j.y + J1_H / 2, PCB_X0 - PCB_CX
    plug = Part.makeBox(6.5, 2.4, 8.3, V(xm, yc - 1.2, j.z - 4.15))          # shell, inside the receptacle
    plug = plug.fuse(Part.makeBox(22, 6.5, 12, V(xm - 22, yc - 3.25, j.z - 6)))  # overmold
    refs["USB_plug"] = plug.fuse(Part.makeCylinder(2, 30, V(xm - 22, yc, j.z), V(-1, 0, 0)))
    core = Part.makeCylinder(ANT_D / 2, ANT_L, V(ANT_X0, ANT_Y, ANT_Z), V(1, 0, 0))
    refs["Loop_stick"] = core
    refs["Loop_coil"] = Part.makeCylinder(ANT_COIL_D / 2, 16, V(ANT_X0 + ANT_L / 2 - 8, ANT_Y, ANT_Z),
                                          V(1, 0, 0)).cut(core)
    refs["Rx_board"] = Part.makeBox(RX_W, RX_T, RX_H, V(RX_X0, ANT_Y - RX_T / 2, IN_BOT + CRADLE_T - 0.8))
    return refs


# ---------------------------------------------------------------- assembly, checks, export
WALNUT, BRASS_C, PRINT_C = (0.36, 0.22, 0.13), (0.85, 0.67, 0.32), (0.15, 0.15, 0.15)


def assembly_placement():
    rot = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), -TILT))
    tips = [rot.multVec(V(x, y, -(front_foot_length() if y < D / 2 else FOOT_REAR))) for x, y in feet_positions()]
    return App.Placement(V(0, 0, -min(p.z for p in tips)), App.Rotation()).multiply(rot)


def check(wood, brass, prints, refs):
    print("--- fit checks (overlap volume in mm^3; 0 is clear)")
    solid = dict(wood)
    solid.update(brass)
    solid.update(prints)
    movers = ["PCB", "Tubes", "T1_placeholder", "Standoffs_M3", "USB_plug", "Loop_stick", "Loop_coil", "Rx_board"]
    by_design = [{"PCB", "Tubes"}, {"PCB", "Standoffs_M3"}, {"PCB", "T1_placeholder"}, {"PCB", "USB_plug"},
                 {"Standoffs_M3", "Back_cover"}, {"Loop_stick", "MSF_cradle"}, {"Rx_board", "MSF_cradle"},
                 {"Loop_stick", "Loop_coil"}]
    done = set()
    for m in movers:
        others = dict(solid)
        others.update({k: refs[k] for k in movers if k != m})
        for n, s in others.items():
            key = frozenset((m, n))
            if key in done or set(key) in by_design:
                continue
            done.add(key)
            if refs[m].BoundBox.intersect(s.BoundBox):
                v = refs[m].common(s).Volume
                if v > 1e-3:
                    print(f"  CLASH {m} x {n}: {v:.1f}")
    print(f"  loop stick to PCB {refs['Loop_stick'].distToShape(refs['PCB'])[0]:.1f} mm, "
          f"coil to PCB {refs['Loop_coil'].distToShape(refs['PCB'])[0]:.1f} mm, "
          f"loop stick to T1 {refs['Loop_stick'].distToShape(refs['T1_placeholder'])[0]:.1f} mm")
    j = pcb_point(*J1_XY)
    print(f"  USB-C mouth {PCB_GAP + T_SIDE:.1f} mm in from the left face; standoffs M3 x {PCB_STANDOFF:.0f} "
          f"(cover to PCB); tubes stand {RECESS - TUBE_TOP_Y:.0f} mm out of the panel; "
          f"feet front {front_foot_length():.1f} / rear {FOOT_REAR:.1f} mm")


def main():
    if "NixieCase" in App.listDocuments():
        App.closeDocument("NixieCase")
    doc = App.newDocument("NixieCase")
    wood = build_wood()
    brass = build_brass()
    prints = build_print()
    refs = build_refs()
    check(wood, brass, prints, refs)

    pl = assembly_placement()
    groups = {g: doc.addObject("App::DocumentObjectGroup", g) for g in ("Wood", "Brass", "Printed", "Reference")}

    def add(group, name, shape, color, transp=0):
        o = doc.addObject("Part::Feature", name)
        s = shape.copy()
        s.Placement = pl.multiply(s.Placement)
        o.Shape = s
        groups[group].addObject(o)
        if App.GuiUp:
            o.ViewObject.ShapeColor = color
            o.ViewObject.Transparency = transp
        return o

    for n, s in wood.items():
        add("Wood", n, s, WALNUT)
    for n, s in brass.items():
        add("Brass", n, s, BRASS_C)
    for n, s in prints.items():
        add("Printed", n, s, PRINT_C)
    refcol = {"PCB": (0.05, 0.25, 0.10), "Tubes": (0.95, 0.50, 0.20), "Loop_stick": (0.2, 0.2, 0.2),
              "Loop_coil": (0.75, 0.25, 0.1), "Rx_board": (0.1, 0.5, 0.2), "Standoffs_M3": BRASS_C,
              "USB_plug": (0.15, 0.15, 0.15)}
    for n, s in refs.items():
        add("Reference", n, s, refcol.get(n, (0.5, 0.5, 0.6)), 35 if n == "Tubes" else 0)
    doc.recompute()
    bb = doc.getObject("Body").Shape.BoundBox.united(doc.getObject("Feet").Shape.BoundBox)
    print(f"  block {W:.0f} W x {D:.1f} D x {H:.0f} H mm; on its feet {bb.XLength:.0f} x {bb.YLength:.0f} x "
          f"{bb.ZLength:.0f}, tilted {TILT:.0f} deg")
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
    if EXPORT:
        export(doc, wood, brass, prints)
    return doc


def export(doc, wood, brass, prints):
    import MeshPart
    for sub in ("cnc", "brass", "print"):
        os.makedirs(os.path.join(HERE, sub), exist_ok=True)
    wood["Body"].exportStep(os.path.join(HERE, "cnc", "Body.step"))
    # glue-up layers: 1 = frame, band, panel and front wall; the 2/3 boundary splits the USB hole into two
    # notches; 3 carries the cover shoulder
    j = pcb_point(*J1_XY)
    cuts = [0.0, PANEL_BACK + 1.0, j.y + J1_H / 2, D]
    for i in range(len(cuts) - 1):
        y0, y1 = cuts[i], cuts[i + 1]
        sl = wood["Body"].common(Part.makeBox(W + 20, y1 - y0, H + 20, V(-W / 2 - 10, y0, -10)))
        sl.rotate(V(0, 0, 0), V(1, 0, 0), 90)
        bb = sl.BoundBox
        sl.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
        sl.exportStep(os.path.join(HERE, "cnc", f"Body_layer{i + 1}.step"))
        print(f"  cnc/Body_layer{i + 1}.step  y {y0:.1f}-{y1:.1f} mm ({y1 - y0:.1f} thick)")
    c = wood["Back_cover"].copy()
    c.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    bb = c.BoundBox
    c.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    c.exportStep(os.path.join(HERE, "cnc", "Back_cover.step"))
    for n, s in brass.items():
        s.exportStep(os.path.join(HERE, "brass", f"{n}.step"))
    for n, s in prints.items():
        MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.3).write(
            os.path.join(HERE, "print", f"{n}.stl"))
    doc.saveAs(os.path.join(HERE, "nixie-v3-case.FCStd"))
    print("  saved", os.path.join(HERE, "nixie-v3-case.FCStd"))
    export_render(doc)


def export_render(doc):
    """Meshes (mm, as placed on the desk) and scene data for render/render_case.py (Blender)."""
    import json
    import MeshPart
    out = os.path.join(HERE, "render", "meshes")
    os.makedirs(out, exist_ok=True)
    for name in ("Body", "Back_cover", "Feet", "Colon_pins", "Cover_screws", "Tubes", "PCB", "USB_plug"):
        shp = doc.getObject(name).Shape
        fine = name != "PCB"
        MeshPart.meshFromShape(Shape=shp, LinearDeflection=0.02 if fine else 0.08,
                               AngularDeflection=0.08 if fine else 0.3).write(os.path.join(out, name + ".stl"))
    pl = assembly_placement()
    m = pl.toMatrix()
    scene = {
        "block_matrix": [[m.A11, m.A12, m.A13, m.A14], [m.A21, m.A22, m.A23, m.A24],
                         [m.A31, m.A32, m.A33, m.A34], [0, 0, 0, 1]],
        "tubes": [[tx - PCB_CX, TUBE_TOP_Y, TUBE_Z] for tx in TUBES_X],   # block frame, glass top centre
        "tube_size": [TUBE_W, TUBE_L, TUBE_H],
        "block": [W, D, H],
    }
    with open(os.path.join(HERE, "render", "scene.json"), "w") as f:
        json.dump(scene, f, indent=1)
    print("  render meshes in", out)


if __name__ == "__main__":
    main()
