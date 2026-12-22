"""Carved-block case for the v3 nixie clock, made with hand tools (FreeCAD 26 script).

Two wooden parts: the body, carved from one solid block, and the back cover; a printed cradle holds the MSF
receiver. The body is hollowed from the back as a single rectangular pocket (drill out with Forstner
bits, square up with a chisel). Two windows, one per tube pair, go through its front wall, with a 45 degree
chamfer on their outer edges so they read as a bezel (the web between them stays square); the tube glass
sits 1.5 mm behind the face. The front corners are rounded to R12 and the front edges rounded over by 3 mm,
all of it rasp-and-plane work. The PCB is mounted on the back cover with four 10 mm M3 standoffs on brass
inserts set in blind holes (the transformer clears the cover), and slides in with it. The cover is a 5 mm
panel over the whole back, with a small V-groove at the seam, held by four countersunk brass screws into the
long-grain top and bottom walls. Black rubber feet, the rear pair sunk into counterbores,
tilt it back a little. The USB-C cable plugs straight into a vertical receptacle on
the back of the board, through a hole in the cover.

Run inside FreeCAD (GUI or freecadcmd):
    exec(open(r"<repo>/hardware/archive/v3/case/build_case.py").read(),
         {"__file__": r"<repo>/hardware/archive/v3/case/build_case.py", "__name__": "__main__"})

Builds the document "NixieCase", prints the fit checks and the making dimensions, and unless CASE_EXPORT=0
writes
  nixie-v3-case.FCStd      the assembly
  wood/<part>.step         the two wooden parts
  print/MSF_cradle.stl     the printed MSF cradle
  wood/dimensions.csv      the dimensions to mark out
  brass/*.step             feet, screw heads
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
T_SIDE, T_BOT, T_TOP = 8.0, 10.0, 12.0  # walls of the block (bottom 10: it takes the lower cover screws)
T_FRONT = 8.0                   # front wall, through which the windows are cut
PCB_GAP = 2.0                   # PCB edge to side wall
R_FACE = 12.0                   # corner radius of the block seen from the front (rasp)
R_EDGE = 3.0                    # round-over on the front edges (block plane, sandpaper)
R_BACK = 1.0                    # round-over on the back panel's outside edges
R_IN = 3.0                      # inside corners of the pocket (drill 6 mm holes there, chisel between)
WIN_R = 2.5                     # window corners (a 5 mm drill)
WIN_CHAMFER = 2.0               # 45 degree chamfer round the windows on the face, outer edges only: the
                                # 4.4 mm web between the windows stays square (short grain, too thin to chamfer)
SEAM_CHAMFER = 0.5              # 45 degree chamfer on both edges at the cover seam: a crisp V-line
BACK_T = 5.0                    # back cover: a panel over the whole back, the block's outline
COVER_SCREW_X = 35.0            # 4 brass No.3 (2.5 mm) x 1/2" countersunk screws from the back, through the
                                # cover into the middle of the top and bottom walls (long grain), at x = +-35
COVER_SCREW_D, COVER_PILOT_D, COVER_CSK_D = 2.8, 1.8, 5.0   # clearance and countersink in the cover, pilot
PCB_STANDOFF = 10.0             # M3 standoffs from the cover to the back of the PCB: T1 (8.89) clears the
                                # cover and J1 (15) ends flush with its outside. Trim the tube height with
                                # 0.5 mm shim washers here, not by changing the body
POCKET_DEPTH = 0.0              # pocket in the inside of the cover over T1: not needed on 10 mm standoffs
T1_POCKET_MARGIN = 1.0          # all round the transformer body
# The supercap C21 (EECS0HD224H, D10.5 x 6.0 mm, lying flat on the back) needs no pocket: 2 mm to the cover.

FOOT_D, FOOT_D_LOW, FOOT_H = 15.0, 12.0, 8.0   # black rubber feet (tapered, Ø15 at the wood, Ø12 on the desk)
                                # with a moulded-in steel washer, each held by one wood screw (no inserts)
FOOT_FRONT, FOOT_REAR = 8.0, 4.1 # how far they stand out: the rear pair sits in 3.9 mm deep counterbores, which
                                # tilts the clock back. FOOT_REAR = FOOT_H for a level clock
FOOT_PILOT_D = 2.0              # pilot for the feet's wood screws
FOOT_IN_X, FOOT_IN_Y = 24.0, 12.0   # front feet: centres this far in from the sides and the front, so they sit
                                    # on the flat, clear of the R12 corners and the front round-over; the rear
                                    # feet stop 1 mm short of the cover seam, so the cover stays a plain panel

# IN-12 as mounted (placeholder: the EasyEDA model is not in the repo). MEASURE YOUR TUBES.
TUBE_W, TUBE_L, TUBE_R = 19.5, 29.3, 8.0   # plan size across / along the digit, corner radius
TUBE_H = 35.0                   # top of the glass above the PCB top surface
TUBE_TOP_Y = 1.5                # glass top this far behind the face (room for tube-to-tube height spread)
WIN_GAP = 0.75                  # clearance round the glass in the windows

# PCB (KiCad page coordinates, from nixie-v3.kicad_pcb)
PCB_X0, PCB_X1, PCB_Y0, PCB_Y1 = 98.0, 198.0, 100.0, 167.0
PCB_CX = (PCB_X0 + PCB_X1) / 2
TUBE_Y = 112.0
TUBES_X = (115.0, 135.3, 160.7, 181.0)
HOLES = ((102.0, 104.0), (194.0, 104.0), (102.0, 163.5), (194.0, 163.5))
J1_XY, J1_H = (148.0, 162.3), 15.0   # vertical USB-C (SHOU HAN LTH15.0) on the back of the board: it goes
                                     # through the cover, its mouth flush with the outside
J3_XY = (193.8, 113.3)          # MSF lead soldered flat into J3's holes (front, top-right corner)
USB_HOLE = (9.3, 3.6)           # slot through the cover, R1 corners: the receptacle shell (8.94 x 3.26) + 0.3,
                                # filed to a push fit on the real part, so cable loads go into the wood
USB_CBORE_D, USB_CBORE_DEPTH = 16.0, 1.0   # counterbore on the outside: the mouth stands 1 mm proud of its
                                           # floor, so the plug latches even if the cover ends up a little thick
PCB_PILOT_D, PCB_PILOT_DEPTH = 4.0, 4.0   # PCB mounting, no glue: M3 x 4 knurled brass inserts (4.2 mm across)
                                # pressed into blind 4.0 mm holes in the cover (1 mm of wood behind), M3 x 6 grub
                                # screws in them, M3 x 10 female-female standoffs, M3 x 6 screws through the PCB
INSERT_HOLE_D = 4.0             # press fit for the 4.2 mm knurled inserts in the cover
T1_XY, T1_SIZE = (129.15, 157.75), (15.0, 17.2, 8.89)   # DA2032-AL body on the back (Coilcraft STEP: 14.98 x 17.2 x 8.89;
                                                         # the gull-wing leads, 22 mm over, are only 4.6 mm tall)

# MSF receiver: Canaduino 60 kHz V3 (loop stick 60 mm, 10 mm core, 15 mm over coil + capacitor;
# board 21 x 24 mm). Both sit in one printed cradle screwed to the floor, in front of the PCB.
ANT_L, ANT_D, ANT_COIL_D, ANT_COIL_L = 60.0, 10.0, 15.0, 16.0
ANT_X0 = -10.5                  # left end of the loop stick: it runs right from just past T1's right edge
RX_W, RX_H, RX_T = 21.0, 24.0, 1.6   # receiver board standing upright, header edge on top: CHECK
RX_X0 = -44.0                   # left edge of the receiver board
CRADLE_T = 2.5                  # printed cradle base
CRADLE_SCREWS = 2.5, 16.0, 7.0  # cradle screwed down from under the block (no glue): screw size, length and
                                # the printed bosses' diameter; countersunk 5 mm on the underside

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
TILT = math.degrees(math.atan((FOOT_FRONT - FOOT_REAR) / (COVER_IN - FOOT_D / 2 - 1.0 - FOOT_IN_Y)))   # tilt back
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
    yr = COVER_IN - FOOT_D / 2 - 1.0
    return [(-x, FOOT_IN_Y), (x, FOOT_IN_Y), (-x, yr), (x, yr)]


def front_foot_length():
    return FOOT_FRONT


def cradle_screws():
    """Screws holding the MSF cradle, up through the bottom wall: (x, y)."""
    return [(RX_X0 + RX_W + 7, ANT_Y - 5), (ANT_X0 + ANT_L / 2, ANT_Y - 5)]


def cover_screws():
    """Cover screws from the back, on the middle of the top and bottom walls: (x, z)."""
    return [(sx * COVER_SCREW_X, z) for sx in (-1, 1) for z in (T_BOT / 2, H - T_TOP / 2)]



# ---------------------------------------------------------------- wood
def build_body():
    body = xz_box(W, H, R_FACE, 0, COVER_IN, cz=H / 2)   # the back panel covers its back face
    body = body.makeFillet(R_EDGE, edges_at_y(body, 0))
    body = body.makeChamfer(SEAM_CHAMFER, edges_at_y(body, COVER_IN))   # seam V-groove, body half
    # windows through the front wall, chamfered on the face (not on the web between them)
    for a, b in WINDOWS:
        body = body.cut(xz_box(b - a, WIN_Z1 - WIN_Z0, WIN_R, -1, T_FRONT + 2, cx=(a + b) / 2, cz=TUBE_Z))
    try:
        body = body.makeChamfer(WIN_CHAMFER, [
            e for e in edges_at_y(body, 0)
            if e.BoundBox.ZMin >= WIN_Z0 - 1e-3 and e.BoundBox.ZMax <= WIN_Z1 + 1e-3
            and max(abs(e.BoundBox.XMin), abs(e.BoundBox.XMax)) <= W / 2 - R_EDGE - 1
            and not (e.BoundBox.XMin >= WINDOWS[0][1] - WIN_R - 1e-3 and e.BoundBox.XMax <= WINDOWS[1][0] + WIN_R + 1e-3)])
    except Exception as ex:
        print("window chamfer skipped:", ex)
    # one pocket from the back
    body = body.cut(xz_box(IW, IN_TOP - IN_BOT, R_IN, T_FRONT, D, cz=(IN_TOP + IN_BOT) / 2))
    for x, z in cover_screws():     # pilots in the back of the top and bottom walls, 12 mm deep
        body = body.cut(Part.makeCylinder(COVER_PILOT_D / 2, 12.01, V(x, COVER_IN - 12, z), V(0, 1, 0)))
    for x, y in feet_positions():   # feet: a counterbore for the rear pair, and a pilot for each screw
        recess = FOOT_H - (FOOT_FRONT if y < D / 2 else FOOT_REAR)
        if recess > 0:
            body = body.cut(Part.makeCylinder(FOOT_D / 2 + 0.25, recess + 0.5, V(x, y, -0.5)))
        body = body.cut(Part.makeCylinder(FOOT_PILOT_D / 2, recess + 5, V(x, y, -0.5)))
    d, _, _ = CRADLE_SCREWS
    for x, y in cradle_screws():    # cradle screws up through the bottom wall, countersunk underneath
        body = body.cut(Part.makeCylinder((d + 0.3) / 2, T_BOT + 1, V(x, y, -0.5)))
        body = body.cut(Part.makeCone(2.5 + 0.01, (d + 0.3) / 2, 2.5 - (d + 0.3) / 2, V(x, y, -0.01)))
    return body


def build_cover():
    cover = xz_box(W, H, R_FACE, COVER_IN, BACK_T, cz=H / 2)
    cover = cover.makeFillet(R_BACK, edges_at_y(cover, D))
    cover = cover.makeChamfer(SEAM_CHAMFER, edges_at_y(cover, COVER_IN))   # seam V-groove, cover half
    for x, z in cover_screws():     # countersunk clearance holes for the cover screws
        cover = cover.cut(Part.makeCylinder(COVER_SCREW_D / 2, BACK_T + 2, V(x, COVER_IN - 1, z), V(0, 1, 0)))
        h = (COVER_CSK_D - COVER_SCREW_D) / 2
        cover = cover.cut(Part.makeCone(COVER_SCREW_D / 2, COVER_CSK_D / 2 + 0.01, h + 0.01, V(x, D - h, z), V(0, 1, 0)))
    for hx, hy in HOLES:            # PCB: blind holes for the inserts in the inside face, nothing shows at the back
        p = pcb_point(hx, hy)
        cover = cover.cut(Part.makeCylinder(PCB_PILOT_D / 2, PCB_PILOT_DEPTH + 0.01, V(p.x, COVER_IN - 0.01, p.z), V(0, 1, 0)))
    t = pcb_point(*T1_XY)           # shallow pocket over the transformer, if the standoffs are short
    if POCKET_DEPTH > 0:
        cover = cover.cut(xz_box(T1_SIZE[0] + 2 * T1_POCKET_MARGIN, T1_SIZE[1] + 2 * T1_POCKET_MARGIN, 3.0,
                             COVER_IN - 0.01, POCKET_DEPTH + 0.01, cx=t.x, cz=t.z))
    j = pcb_point(*J1_XY)           # USB-C: a slot through, in a shallow counterbore on the outside
    cover = cover.cut(xz_box(USB_HOLE[0], USB_HOLE[1], 1.0, COVER_IN - 1, BACK_T + 2, cx=j.x, cz=j.z))
    if USB_CBORE_DEPTH > 0:
        cover = cover.cut(Part.makeCylinder(USB_CBORE_D / 2, USB_CBORE_DEPTH + 1, V(j.x, D - USB_CBORE_DEPTH, j.z), V(0, 1, 0)))
    return cover


def build_print():
    """Printed MSF cradle (PETG), screwed down from under the block: two saddles the loop stick snaps into,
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
    d, _, boss = CRADLE_SCREWS
    for x, y in cradle_screws():    # bosses for the screws from below: 2.1 mm pilots for 2.5 mm screws
        cradle = cradle.fuse(Part.makeCylinder(boss / 2, 6, V(x, y, top)))
        cradle = cradle.cut(Part.makeCylinder(1.05, CRADLE_T + 6 + 1, V(x, y, IN_BOT - 0.5)))
    return {"MSF_cradle": cradle.removeSplitter()}


def build_wood():
    return {"Body": build_body(), "Back_cover": build_cover()}


def dimensions():
    """What to mark out on the wood, in the block frame."""
    (a0, a1), (b0, b1) = WINDOWS
    return [
        ("Body", "block", f"{W:.1f} W x {H:.1f} H x {COVER_IN:.1f} D", f"grain left to right; {D:.1f} deep with the back panel"),
        ("Body", "front corners", f"R{R_FACE:.0f}", "seen from the front; saw off the waste, rasp to the line"),
        ("Body", "edge round-over", f"R{R_EDGE:.0f}", "front perimeter, block plane and sandpaper; the back edges stay square"),
        ("Body", "pocket from the back", f"{IW:.1f} W x {IN_TOP - IN_BOT:.1f} H x {COVER_IN - T_FRONT:.1f} deep",
         f"walls {T_SIDE:.0f} mm at the sides, {T_BOT:.0f} mm at the bottom, {T_TOP:.0f} mm at the top, front wall {T_FRONT:.0f} mm; "
         f"R{R_IN:.0f} inside corners (6 mm drill holes, then chisel)"),
        ("Body", "windows", f"2 x {a1 - a0:.1f} W x {WIN_Z1 - WIN_Z0:.1f} H, R{WIN_R:.1f} corners",
         f"left window from {a0 + W / 2:.1f} mm, right window from {b0 + W / 2:.1f} mm (from the left edge); "
         f"bottom edge {WIN_Z0:.1f} mm up from the bottom; {WIN_CHAMFER:.0f} mm x 45 deg chamfer on the face round the "
         f"outer edges only (web between the windows left square)"),
        ("Body", "cover screw pilots", f"4 holes {COVER_PILOT_D} mm x 12 mm deep in the back face",
         f"{W / 2 - COVER_SCREW_X:.0f} mm in from the sides, {T_BOT / 2:.0f} mm up from the bottom and {T_TOP / 2:.0f} mm down from "
         "the top (middle of those walls); drill through the cover"),
        ("Body", "seam chamfer", f"{SEAM_CHAMFER} mm x 45 deg", "back outside edge, to meet the cover's"),
        ("Body", "cradle screws", f"2 holes {CRADLE_SCREWS[0] + 0.3:.1f} mm through the bottom, countersunk 5 mm underneath",
         ", ".join(f"{x + W / 2:.1f} mm from the left side" for x, _ in cradle_screws()) +
         f"; both {cradle_screws()[0][1]:.1f} mm from the front face"),
        ("Body", "feet", f"4 pilots {FOOT_PILOT_D:.0f} mm x 5 mm deep underneath; the rear two in Ø{FOOT_D + 0.5:.1f} x "
         f"{FOOT_H - FOOT_REAR:.1f} mm counterbores", f"centres {FOOT_IN_X:.0f} mm in from the sides; front pair {FOOT_IN_Y:.0f} mm in from the front face, rear pair "
         f"{FOOT_D / 2 + 1:.1f} mm in from the back of the block (1 mm clear of the cover); Ø{FOOT_D:.0f} x {FOOT_H:.0f} mm black rubber feet (Ø{FOOT_D_LOW:.0f} on the desk), one screw each"),
        ("Back_cover", "panel", f"{W:.1f} x {H:.1f} x {BACK_T:.0f}, R{R_FACE:.0f} corners, R{R_BACK:.0f} round-over outside",
         f"the block's outline, grain left to right like the body (best: resawn from the same block); "
         f"{SEAM_CHAMFER} mm x 45 deg chamfer on the inside edge; oil both faces"),
        ("Back_cover", "holes", f"4 blind holes {PCB_PILOT_D} mm x {PCB_PILOT_DEPTH:.0f} mm deep in the inside face (M3 x 4 "
         f"knurled inserts pressed in); 4 x {COVER_SCREW_D} mm countersunk {COVER_CSK_D:.0f} mm for the cover screws, "
         f"{W / 2 - COVER_SCREW_X:.0f} mm in from the sides, {T_BOT / 2:.0f} mm from the bottom edge and {T_TOP / 2:.0f} mm from the top edge; "
         f"{USB_HOLE[0]} x {USB_HOLE[1]} mm USB slot (R1 corners) through, filed to a push fit on the receptacle, "
         f"in a {USB_CBORE_D:.0f} mm x {USB_CBORE_DEPTH:.0f} mm counterbore on the outside",
         "mark the inserts and the USB slot from the board itself, located by the tubes in the windows"),
    ] + ([] if POCKET_DEPTH <= 0 else [
        ("Back_cover", "pocket inside", f"{T1_SIZE[0] + 2 * T1_POCKET_MARGIN:.1f} x {T1_SIZE[1] + 2 * T1_POCKET_MARGIN:.1f} mm "
         f"x {POCKET_DEPTH:.0f} mm deep over the transformer",
         "mark from the PCB; Forstner bits, then chisel the corners"),
    ])


# ---------------------------------------------------------------- brass
def build_brass():
    parts = {}
    feet = []
    for x, y in feet_positions():   # tapered rubber feet, the rear pair partly sunk
        L = front_foot_length() if y < D / 2 else FOOT_REAR
        f = Part.makeCone(FOOT_D_LOW / 2, FOOT_D / 2, FOOT_H, V(x, y, -L))
        f = f.cut(Part.makeCylinder(3.0, 3.0, V(x, y, -L - 0.01)))   # recess for the screw head and washer
        feet.append(f)
    parts["Feet"] = Part.makeCompound(feet)
    heads = []
    h = (COVER_CSK_D - COVER_SCREW_D) / 2
    for x, z in cover_screws():     # M2.5 countersunk heads, flush with the back
        heads.append(Part.makeCone(COVER_SCREW_D / 2, COVER_CSK_D / 2, h, V(x, D - h, z), V(0, 1, 0)))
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
    for a in brass:                 # brass in the wood (feet in their counterbores, screw heads in countersinks)
        for b in wood:
            if brass[a].BoundBox.intersect(wood[b].BoundBox):
                v = brass[a].common(wood[b]).Volume
                if v > 0.05:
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
    print(f"  USB-C mouth {D - (j.y + J1_H):.1f} mm in from the back face (0 = flush), "
          f"{USB_CBORE_DEPTH:.0f} mm proud of the counterbore floor; counterbore to the cover's bottom edge "
          f"{j.z - USB_CBORE_D / 2:.1f} mm; standoffs {PCB_STANDOFF:.0f} mm "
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
        add("Brass", n, s, (0.08, 0.08, 0.08) if n == "Feet" else BRASS_C)
    for n, s in prints.items():
        add("Printed", n, s, PRINT_C)
    refcol = {"PCB": (0.05, 0.25, 0.10), "Tubes": (0.95, 0.50, 0.20), "Loop_stick": (0.2, 0.2, 0.2),
              "Loop_coil": (0.75, 0.25, 0.1), "Rx_board": (0.1, 0.5, 0.2), "Standoffs_M3": BRASS_C,
              "USB_plug": (0.15, 0.15, 0.15), "J3_lead": (0.8, 0.1, 0.1)}
    for n, s in refs.items():
        add("Reference", n, s, refcol.get(n, (0.5, 0.5, 0.6)), 35 if n == "Tubes" else 0)
    doc.recompute()
    bb = Part.makeCompound([doc.getObject(n).Shape for n in ("Body", "Feet", "Back_cover")]).optimalBoundingBox()
    print(f"  block {W:.0f} W x {D:.1f} D x {H:.1f} H mm; on its feet {bb.XLength:.0f} x {bb.YLength:.0f} x "
          f"{bb.ZLength:.0f}, tilted {TILT:.1f} deg")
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
    for name in ("Body", "Back_cover", "Feet", "Cover_screws", "Tubes", "PCB", "USB_plug"):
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
