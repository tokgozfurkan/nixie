"""Carved-block case for the v3 nixie clock, made with hand tools (FreeCAD 26 script).

Two wooden parts: the body, carved from one solid block, and the back cover; a printed cradle holds the MSF
receiver. The body is hollowed from the back as a single rectangular pocket (drill out with Forstner
bits, square up with a chisel). Two windows, one per tube pair, go through its front wall, with a 45 degree
chamfer round each so they read as a bezel; the tube glass sits 1 mm behind the face. The front corners
are rounded to R12 and all front and back edges are rounded over by 3 mm, all of it rasp-and-plane work.
Two brass pins between the windows form the colon. The PCB is screwed to the back cover with four
short standoffs (a shallow pocket in the cover clears the transformer) and slides in with it; four brass screws through the sides hold the cover. Short brass feet,
longer at the front, tilt it back a little. The USB-C cable plugs straight into a vertical receptacle on
the back of the board, through a hole in the cover.

Run inside FreeCAD (GUI or freecadcmd):
    exec(open(r"<repo>/hardware/v3/case/build_case.py").read(),
         {"__file__": r"<repo>/hardware/v3/case/build_case.py", "__name__": "__main__"})

Builds the document "NixieCase", prints the fit checks and the making dimensions, and unless CASE_EXPORT=0
writes
  nixie-v3-case.FCStd      the assembly
  wood/<part>.step         the two wooden parts
  print/MSF_cradle.stl     the printed MSF cradle
  wood/dimensions.csv      the dimensions to mark out
  brass/*.step             feet, colon pins, screw heads
  render/meshes, scene.json  for render/render_case.py (Blender)

Block frame: X right, Y away from the viewer (front face at y = 0), Z up, bottom of the block at z = 0.
The assembly is then tilted back on its feet.
"""
import csv
import math
import os

import FreeCAD as App
import Part
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
PCB_STEP = os.path.join(HERE, "ref", "nixie-v3-pcb.step")
EXPORT = os.environ.get("CASE_EXPORT", "1") == "1"   # CASE_EXPORT=0: build and check only

# ---------------------------------------------------------------- parameters (mm, degrees)
T_SIDE, T_BOT, T_TOP = 8.0, 8.0, 12.0   # walls of the block
T_FRONT = 8.0                   # front wall, through which the windows are cut
PCB_GAP = 2.0                   # PCB edge to side wall
R_FACE = 12.0                   # corner radius of the block seen from the front (rasp)
R_EDGE = 3.0                    # round-over on the front and back edges (block plane, sandpaper)
R_IN = 3.0                      # inside corners of the pocket (drill 6 mm holes there, chisel between)
WIN_R = 2.5                     # window corners (a 5 mm drill)
WIN_CHAMFER = 2.0               # 45 degree chamfer round the windows on the face
BACK_T = 8.0                    # back cover, flush with the back face
COVER_SCREW_Z = 16.0            # side screws into the cover edge: this far from the top and bottom
PCB_STANDOFF = 8.0              # M3 standoffs from the cover to the back of the PCB
POCKET_DEPTH = 2.0              # pocket in the inside of the cover over T1 (8.89 mm tall on 8 mm standoffs)
T1_POCKET_MARGIN = 1.0          # all round the transformer body
# The supercap C21 (EECS0HD224H, D10.5 x 6.0 mm, lying flat on the back) needs no pocket: 2 mm to the cover.

TILT = 8.0                      # tilt back on the feet (0 = level)
FOOT_D, FOOT_REAR = 10.0, 5.0   # brass feet: diameter, rear length (front ones are longer)
FOOT_IN_X, FOOT_IN_Y = 16.0, 10.0

# IN-12 as mounted (placeholder: the EasyEDA model is not in the repo). MEASURE YOUR TUBES.
TUBE_W, TUBE_L, TUBE_R = 19.5, 29.3, 8.0   # plan size across / along the digit, corner radius
TUBE_H = 35.0                   # top of the glass above the PCB top surface
TUBE_TOP_Y = 1.0                # glass top this far behind the face
WIN_GAP = 0.75                  # clearance round the glass in the windows
COLON_D, COLON_DZ = 3.5, 5.0    # brass dome pins between the windows

# PCB (KiCad page coordinates, from nixie-v3.kicad_pcb)
PCB_X0, PCB_X1, PCB_Y0, PCB_Y1 = 98.0, 198.0, 100.0, 167.0
PCB_CX = (PCB_X0 + PCB_X1) / 2
TUBE_Y = 112.0
TUBES_X = (115.0, 135.3, 160.7, 181.0)
HOLES = ((102.0, 104.0), (194.0, 104.0), (102.0, 163.5), (194.0, 163.5))
J1_XY, J1_H = (148.0, 162.3), 15.0   # vertical USB-C (SHOU HAN LTH15.0) on the back of the board: it goes
                                     # through the cover, its mouth 1 mm below the outside
J3_XY = (193.8, 113.3)          # MSF lead soldered flat into J3's holes (front, top-right corner)
USB_HOLE = (10.0, 5.0)          # through the back cover round the receptacle: across, up, R1 corners
USB_RECESS, USB_RECESS_DEPTH = (14.0, 8.0), 2.0   # recess on the outside for the plug's moulding, R1.5 corners
                                                 # (J1 is only 5 mm from the cover's bottom edge, so not round)
T1_XY, T1_SIZE = (129.15, 157.75), (15.0, 17.2, 8.89)   # DA2032-AL body on the back (Coilcraft STEP: 14.98 x 17.2 x 8.89;
                                                         # the gull-wing leads, 22 mm over, are only 4.6 mm tall)

# MSF receiver: Canaduino 60 kHz V3 (loop stick 60 mm, 10 mm core, 15 mm over coil + capacitor;
# board 21 x 24 mm). Both sit in one printed cradle screwed to the floor, in front of the PCB.
ANT_L, ANT_D, ANT_COIL_D, ANT_COIL_L = 60.0, 10.0, 15.0, 16.0
ANT_X0 = -10.5                  # left end of the loop stick: it runs right from just past T1's right edge
RX_W, RX_H, RX_T = 21.0, 24.0, 1.6   # receiver board standing upright, header edge on top: CHECK
RX_X0 = -44.0                   # left edge of the receiver board
CRADLE_T = 2.5                  # printed cradle base

# ---------------------------------------------------------------- derived
IW = (PCB_X1 - PCB_X0) + 2 * PCB_GAP                  # pocket width
W = IW + 2 * T_SIDE
IN_BOT = T_BOT                                        # floor of the pocket
PCB_BOT_Z = IN_BOT + 0.5
TUBE_Z = PCB_BOT_Z + (PCB_Y1 - TUBE_Y)                # tube centre height
WIN_Z0, WIN_Z1 = TUBE_Z - TUBE_L / 2 - WIN_GAP, TUBE_Z + TUBE_L / 2 + WIN_GAP
IN_TOP = WIN_Z1 + 0.5                                 # pocket ceiling, just above the windows
H = IN_TOP + T_TOP
PCB_FRONT_Y = TUBE_TOP_Y + TUBE_H
PCB_BACK_Y = PCB_FRONT_Y + 1.6
COVER_IN = PCB_BACK_Y + PCB_STANDOFF
D = COVER_IN + BACK_T
PCB_PL = App.Placement(V(-PCB_CX, PCB_BACK_Y, TUBE_Z + TUBE_Y), App.Rotation(V(1, 0, 0), 90))
# KiCad STEP (x, -y, z up = tube side) -> block: X = x - cx, Y = PCB_BACK_Y - z, Z = y + TUBE_Y + TUBE_Z
ANT_Z = TUBE_Z - TUBE_L / 2 - 2.0 - ANT_COIL_D / 2     # loop-stick axis: coil 2 mm below the tube glass
ANT_Y = T_FRONT + 1.0 + ANT_COIL_D / 2
WINDOWS = [((TUBES_X[a] - TUBE_W / 2 - WIN_GAP) - PCB_CX, (TUBES_X[b] + TUBE_W / 2 + WIN_GAP) - PCB_CX)
           for a, b in ((0, 1), (2, 3))]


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


def block(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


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
def build_body():
    body = xz_box(W, H, R_FACE, 0, D, cz=H / 2)
    body = body.makeFillet(R_EDGE, edges_at_y(body, 0))
    body = body.makeFillet(R_EDGE, edges_at_y(body, D))
    # windows through the front wall, chamfered on the face
    for a, b in WINDOWS:
        body = body.cut(xz_box(b - a, WIN_Z1 - WIN_Z0, WIN_R, -1, T_FRONT + 2, cx=(a + b) / 2, cz=TUBE_Z))
    try:
        body = body.makeChamfer(WIN_CHAMFER, [
            e for e in edges_at_y(body, 0)
            if e.BoundBox.ZMin >= WIN_Z0 - 1e-3 and e.BoundBox.ZMax <= WIN_Z1 + 1e-3
            and max(abs(e.BoundBox.XMin), abs(e.BoundBox.XMax)) <= W / 2 - R_EDGE - 1])
    except Exception as ex:
        print("window chamfer skipped:", ex)
    # one pocket from the back
    body = body.cut(xz_box(IW, IN_TOP - IN_BOT, R_IN, T_FRONT, D, cz=(IN_TOP + IN_BOT) / 2))
    xm = (WINDOWS[0][1] + WINDOWS[1][0]) / 2
    for sz in (-1, 1):              # colon pin holes, 1.6 mm x 4 mm deep
        body = body.cut(Part.makeCylinder(0.8, 4 + WIN_CHAMFER, V(xm, -0.01, TUBE_Z + sz * COLON_DZ), V(0, 1, 0)))
    for x, y, z, d in cover_screws():   # 3.4 mm clearance through the side walls
        body = body.cut(Part.makeCylinder(1.7, T_SIDE + 4, V(x - 2 * d, y, z), V(d, 0, 0)))
    for x, y in feet_positions():   # feet: M3 inserts from below
        body = body.cut(Part.makeCylinder(2.1, 6, V(x, y, 0)))
    return body


def build_cover():
    cover = xz_box(IW - 0.3, IN_TOP - IN_BOT - 0.3, R_IN - 0.15, COVER_IN, BACK_T, cz=(IN_TOP + IN_BOT) / 2)
    for x, y, z, d in cover_screws():   # 2.5 mm pilots in the cover edge, 10 mm deep
        cover = cover.cut(Part.makeCylinder(1.25, T_SIDE + 10, V(x, y, z), V(d, 0, 0)))
    for hx, hy in HOLES:            # PCB standoffs: M3 inserts in the cover, 6 mm deep
        p = pcb_point(hx, hy)
        cover = cover.cut(Part.makeCylinder(2.1, 6, V(p.x, COVER_IN - 0.01, p.z), V(0, 1, 0)))
    t = pcb_point(*T1_XY)           # shallow pocket over the transformer
    cover = cover.cut(xz_box(T1_SIZE[0] + 2 * T1_POCKET_MARGIN, T1_SIZE[1] + 2 * T1_POCKET_MARGIN, 3.0,
                             COVER_IN - 0.01, POCKET_DEPTH + 0.01, cx=t.x, cz=t.z))
    j = pcb_point(*J1_XY)           # USB-C: a slot through, in a round recess on the outside
    cover = cover.cut(xz_box(USB_HOLE[0], USB_HOLE[1], 1.0, COVER_IN - 1, BACK_T + 2, cx=j.x, cz=j.z))
    return cover.cut(xz_box(USB_RECESS[0], USB_RECESS[1], 1.5, D - USB_RECESS_DEPTH, USB_RECESS_DEPTH + 1, cx=j.x, cz=j.z))


def build_print():
    """Printed MSF cradle (PETG), screwed to the floor of the pocket: two saddles the loop stick snaps into,
    with the coil between them, and two slotted posts that hold the receiver board upright."""
    x1 = ANT_X0 + ANT_L
    y0 = T_FRONT + 0.5
    top = IN_BOT + CRADLE_T
    cradle = Part.makeBox(x1 - 1 - (RX_X0 - 4), 2 * (ANT_Y - y0), CRADLE_T, V(RX_X0 - 4, y0, IN_BOT))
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


def build_wood():
    return {"Body": build_body(), "Back_cover": build_cover()}


def dimensions():
    """What to mark out on the wood, in the block frame."""
    (a0, a1), (b0, b1) = WINDOWS
    return [
        ("Body", "block", f"{W:.1f} W x {H:.1f} H x {D:.1f} D", "grain left to right"),
        ("Body", "front corners", f"R{R_FACE:.0f}", "seen from the front; saw off the waste, rasp to the line"),
        ("Body", "edge round-over", f"R{R_EDGE:.0f}", "front and back perimeter, block plane and sandpaper"),
        ("Body", "pocket from the back", f"{IW:.1f} W x {IN_TOP - IN_BOT:.1f} H x {D - T_FRONT:.1f} deep",
         f"walls {T_SIDE:.0f} mm at the sides and bottom, {T_TOP:.0f} mm at the top, front wall {T_FRONT:.0f} mm; "
         f"R{R_IN:.0f} inside corners (6 mm drill holes, then chisel)"),
        ("Body", "windows", f"2 x {a1 - a0:.1f} W x {WIN_Z1 - WIN_Z0:.1f} H, R{WIN_R:.1f} corners",
         f"left window from {a0 + W / 2:.1f} mm, right window from {b0 + W / 2:.1f} mm (from the left edge); "
         f"bottom edge {WIN_Z0:.1f} mm up from the bottom; {WIN_CHAMFER:.0f} mm x 45 deg chamfer on the face"),
        ("Body", "colon pins", "2 holes 1.6 mm x 4 mm deep",
         f"centred between the windows, {TUBE_Z - COLON_DZ:.1f} and {TUBE_Z + COLON_DZ:.1f} mm up"),
        ("Body", "cover screws", "4 holes 3.4 mm through the sides",
         f"{BACK_T / 2:.0f} mm in from the back face, {COVER_SCREW_Z:.0f} mm from the top and bottom"),
        ("Body", "feet", "4 holes 4.2 mm x 6 mm deep underneath", f"{FOOT_IN_X:.0f} mm in from the sides, "
         f"{FOOT_IN_Y:.0f} mm in from the front and back; M3 inserts"),
        ("Back_cover", "board", f"{IW - 0.3:.1f} x {IN_TOP - IN_BOT - 0.3:.1f} x {BACK_T:.0f}, R{R_IN - 0.15:.2f} corners",
         "fits the pocket, flush with the back face"),
        ("Back_cover", "holes", "4 x 4.2 mm x 6 mm deep (standoff inserts); 4 pilots 2.5 mm x 10 mm in the side edges; "
         f"{USB_HOLE[0]:.0f} x {USB_HOLE[1]:.0f} mm USB slot (R1 corners) in a {USB_RECESS[0]:.0f} x {USB_RECESS[1]:.0f} mm x "
         f"{USB_RECESS_DEPTH:.0f} mm deep recess (R1.5 corners) on the outside", "mark the standoffs and the USB hole from the PCB"),
        ("Back_cover", "pocket inside", f"{T1_SIZE[0] + 2 * T1_POCKET_MARGIN:.1f} x {T1_SIZE[1] + 2 * T1_POCKET_MARGIN:.1f} mm "
         f"x {POCKET_DEPTH:.0f} mm deep over the transformer",
         "mark from the PCB; Forstner bits, then chisel the corners"),
    ]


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
    xm = (WINDOWS[0][1] + WINDOWS[1][0]) / 2
    for sz in (-1, 1):
        c = V(xm, 0, TUBE_Z + sz * COLON_DZ)
        pins.append(Part.makeSphere(COLON_D / 2, c).common(Part.makeBox(5, 2, 5, c - V(2.5, 2, 2.5))))
    parts["Colon_pins"] = Part.makeCompound(pins)
    heads = []
    for x, y, z, d in cover_screws():   # dome heads standing 1.6 mm off the side faces
        heads.append(Part.makeSphere(2.9, V(x, y, z)).common(
            Part.makeBox(1.6, 7, 7, V(x - (1.6 if d > 0 else 0), y - 3.5, z - 3.5))))
    parts["Cover_screws"] = Part.makeCompound(heads)
    return parts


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
    lead = Part.makeBox(4.0, 12.0, 3.0, V(J3_XY[0] - 2.0, -J3_XY[1] - 6.0, 1.6))   # wires soldered flat in J3
    for name, shp in (("PCB", pcb), ("Tubes", Part.makeCompound(tubes)), ("T1_placeholder", t1),
                      ("Standoffs_M3", Part.makeCompound(stand)), ("J3_lead", lead)):
        s = shp.copy()
        s.Placement = PCB_PL.multiply(s.Placement)
        refs[name] = s
    j = pcb_point(*J1_XY)           # USB-C plug from behind, through the cover into the vertical receptacle
    ym = j.y + J1_H                 # receptacle mouth
    plug = Part.makeBox(8.3, 6.5, 2.4, V(j.x - 4.15, ym - 6.5, j.z - 1.2))       # shell, inside the receptacle
    plug = plug.fuse(Part.makeBox(12, 22, 6.5, V(j.x - 6, ym, j.z - 3.25)))     # overmold
    refs["USB_plug"] = plug.fuse(Part.makeCylinder(2, 30, V(j.x, ym + 22, j.z), V(0, 1, 0)))
    core = Part.makeCylinder(ANT_D / 2, ANT_L, V(ANT_X0, ANT_Y, ANT_Z), V(1, 0, 0))
    refs["Loop_stick"] = core
    refs["Loop_coil"] = Part.makeCylinder(ANT_COIL_D / 2, ANT_COIL_L,
                                          V(ANT_X0 + ANT_L / 2 - ANT_COIL_L / 2, ANT_Y, ANT_Z), V(1, 0, 0)).cut(core)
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
    names = list(wood)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if wood[a].BoundBox.intersect(wood[b].BoundBox):
                v = wood[a].common(wood[b]).Volume
                if v > 1e-3:
                    print(f"  CLASH {a} x {b}: {v:.1f}")
    solid = dict(wood)
    solid.update(brass)
    solid.update(prints)
    movers = ["PCB", "Tubes", "T1_placeholder", "Standoffs_M3", "USB_plug", "Loop_stick", "Loop_coil", "Rx_board",
              "J3_lead"]
    by_design = [{"PCB", "Tubes"}, {"PCB", "Standoffs_M3"}, {"PCB", "T1_placeholder"}, {"PCB", "USB_plug"},
                 {"PCB", "J3_lead"}, {"Standoffs_M3", "Back_cover"}, {"Loop_stick", "Loop_coil"},
                 {"Rx_board", "MSF_cradle"}, {"Loop_stick", "MSF_cradle"}]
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
    print(f"  coil to the cradle {refs['Loop_coil'].distToShape(prints['MSF_cradle'])[0]:.1f} mm; "
          f"cradle to the body {prints['MSF_cradle'].distToShape(wood['Body'])[0]:.1f} mm")
    print(f"  loop stick to PCB {refs['Loop_stick'].distToShape(refs['PCB'])[0]:.1f} mm, "
          f"coil to PCB {refs['Loop_coil'].distToShape(refs['PCB'])[0]:.1f} mm, "
          f"loop stick to T1 {refs['Loop_stick'].distToShape(refs['T1_placeholder'])[0]:.1f} mm, "
          f"coil to tubes {refs['Loop_coil'].distToShape(refs['Tubes'])[0]:.1f} mm")
    print(f"  tube glass to the window walls {refs['Tubes'].distToShape(wood['Body'])[0]:.2f} mm; "
          f"J3 lead to the body {refs['J3_lead'].distToShape(wood['Body'])[0]:.1f} mm; "
          f"web between the windows {WINDOWS[1][0] - WINDOWS[0][1]:.1f} mm")
    j = pcb_point(*J1_XY)
    print(f"  USB-C mouth {D - (j.y + J1_H):.1f} mm in from the back face, wood under the recess "
          f"{j.z - USB_RECESS[1] / 2 - (IN_BOT + 0.15):.1f} mm, "
          f"{(j.y + J1_H) - (D - USB_RECESS_DEPTH):.1f} mm proud of the floor of the {USB_RECESS_DEPTH:.0f} mm recess; standoffs M3 x {PCB_STANDOFF:.0f} "
          f"(cover to PCB); feet front {front_foot_length():.1f} / rear {FOOT_REAR:.1f} mm")


def main():
    if "NixieCase" in App.listDocuments():
        App.closeDocument("NixieCase")
    doc = App.newDocument("NixieCase")
    wood = build_wood()
    brass = build_brass()
    prints = build_print()
    refs = build_refs()
    check(wood, brass, prints, refs)
    print("--- dimensions to mark out")
    for p, what, size, notes in dimensions():
        print(f"  {p:10s} {what:20s} {size}  {notes}")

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
              "USB_plug": (0.15, 0.15, 0.15), "J3_lead": (0.8, 0.1, 0.1)}
    for n, s in refs.items():
        add("Reference", n, s, refcol.get(n, (0.5, 0.5, 0.6)), 35 if n == "Tubes" else 0)
    doc.recompute()
    bb = doc.getObject("Body").Shape.BoundBox.united(doc.getObject("Feet").Shape.BoundBox)
    print(f"  block {W:.0f} W x {D:.1f} D x {H:.1f} H mm; on its feet {bb.XLength:.0f} x {bb.YLength:.0f} x "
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
    for sub in ("wood", "brass", "print"):
        os.makedirs(os.path.join(HERE, sub), exist_ok=True)
    for f in os.listdir(os.path.join(HERE, "wood")):        # parts of earlier designs
        if f.endswith(".step") and f[:-5] not in wood or f == "cut_list.csv":
            os.remove(os.path.join(HERE, "wood", f))
    with open(os.path.join(HERE, "wood", "dimensions.csv"), "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(["Part", "Feature", "Size (mm)", "Notes"])
        cw.writerows(dimensions())
    for n, s in wood.items():
        s.exportStep(os.path.join(HERE, "wood", f"{n}.step"))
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
