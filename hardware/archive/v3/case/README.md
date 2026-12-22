# v3 case: carved wooden block, made with hand tools

Status: **design, not built.** Some dimensions come from datasheets and seller listings, not from parts in
hand; see *Check before cutting*.

![front three-quarter](renders/hero.png)

| | |
|---|---|
| ![front](renders/front.png) | ![back](renders/back.png) |
| ![inside, see-through](renders/hand_inside.png) | ![back with the cover off](renders/hand_back_open.png) |
| ![inside face of the back cover](renders/hand_cover_inside.png) | |

(Top row: Blender renders with placeholder tubes; the digits are just for show. Bottom row: the FreeCAD
model: see-through to show the MSF cradle, from the back with the cover off, and the inside face of the
cover.)

## Design

Two wooden parts, both hand work: the **body**, carved from one solid block, and the **back cover**. The MSF
receiver sits in a **3D-printed cradle** inside.

- **Size:** block 120 W × 93.4 H × 48.1 D mm, 53.1 mm deep with the back cover; on its feet,
  120 × 103 × 65 mm, tilted back 8°.
- **Body:** one block, grain left to right, with a single rectangular pocket from the back (walls 8 mm at
  the sides and front, 10 mm at the bottom, 12 mm at the top).
  - Front corners rounded to R12 (seen from the front) and a 3 mm round-over on the front edges.
  - Two windows through the front wall, one per tube pair, 41.3 × 30.8 mm with R2.5 corners and a 2 mm × 45°
    chamfer round their outer edges, so they read as a bezel. The 4.4 mm web between them stays square: it
    is short grain, and chamfering both sides would leave a 0.4 mm knife edge. Square, it reads as the
    divider between hours and minutes. The glass tops sit 1.5 mm behind the face, with 0.75 mm round the
    glass.
- **Why it is this tall:** the tubes are 12 mm from the top edge of the 67 mm board, so there are about
  48 mm of face below them. With the tubes in the middle of the board it could be about 70 mm tall.
- **PCB on the back cover:** four M3 × 10 mm female-female standoffs go from the cover to the back of the
  board and put the glass tops 1.5 mm behind the face. In the cover they screw onto M3 grub screws in brass
  inserts, pressed into blind holes without glue, so nothing shows at the back and the board can come off and go back
  any number of times. The board and the cover slide in together from the back. The tallest part on the
  back of the board is the transformer T1 (8.89 mm, Coilcraft's model), so everything there clears the
  cover by at least 1.1 mm, and the cover needs no pockets.
- **Back cover:** a 5 mm panel the shape of the block (R12 corners, 1 mm round-over outside) over the whole
  back, its grain left to right like the body's. Four brass countersunk screws go through it into the middle
  of the top and bottom walls, which are long grain there and hold a screw far better than the end-grain
  side walls. A 0.5 mm × 45° chamfer on both edges at the seam makes a deliberate V-line, which hides small
  mismatches and seasonal movement and gives a fingernail grip when the cover comes off.
- **USB:** J1 is the 15 mm tall vertical USB-C (SHOU HAN LTH15.0, C32713014) on the back of the board, on
  the centre line. It goes through a 9.3 × 3.6 mm slot, filed to a push fit on the receptacle so sideways
  cable loads go into the wood and not into J1's solder joints. Its mouth is flush with the outside face,
  inside a Ø16 × 1 mm counterbore, so it stands 1 mm proud of the counterbore floor: the plug latches even
  if the cover ends up a little thick. An angled (left or right) USB-C plug takes the bending off J1; a
  down-angled one would hit the desk.
- **Feet:** four black rubber feet, Ø15 at the wood and Ø12 on the desk, 8 mm tall, so the clock doesn't
  slide. Each has a steel washer moulded in and is held by one wood screw (no inserts, no glue). The rear
  pair sits in 3.9 mm deep counterbores, so 8 mm shows at the front and 4.1 mm at the back, which tilts the
  clock back 8°. Skip the counterbores for a level clock (`FOOT_REAR = 8`). The feet's outer edges line up
  with the windows' outer edges, and the rear pair stops 1 mm short of the cover seam.

## MSF receiver: Canaduino 60 kHz V3

The receiver is the V3 module, as on the v1 signal board (see the v3 README's wiring section). Its
**loop stick is 60 mm long with a 10 mm core, 15 mm across at the coil and capacitor**, and the **board is
21 × 24 mm**. Both sit in one printed cradle (`print/MSF_cradle.stl`, PETG) on the floor of the pocket, in
front of the PCB and below the tubes, held by two screws up through the bottom of the block:

- **The loop stick** lies left to right and snaps into two saddles near the ends of the core, with the coil
  hanging free between them. It runs right from just past T1's right edge, so it doesn't overlap the
  transformer, and its coil is 2 mm below the tube glass.
- **The receiver board** stands upright between two slotted posts on the left of the cradle, gripped by its
  edges, so its mounting holes aren't needed.
- **Distances:** 11 mm from the loop stick to the PCB and 20 mm to T1, with the board between them. The
  datasheet asks for as much distance as possible from ground planes and noise sources, so this is the
  weak point of a case this compact. In its favour: the rod runs parallel to the board, as the datasheet
  wants, and the firmware can switch the HV off (`HV_EN`) while it syncs, which stops the flyback.
- **The lead** to J3 is the 6-way ribbon lead (LCSC C385827) with one housing cut off. The housing on the
  other end goes onto the receiver's pins. At the board end the four wires are soldered into J3's holes from
  the top and laid flat towards the bottom edge (under 3 mm, 4 mm clear of the wood), then run down the
  board's right-hand margin to below the tubes. See the v3 README's *MSF receiver wiring*.
- **If reception is poor:** the receiver works on a long lead, so it can move into a small separate wooden
  box on a longer lead without any change to this case.
- **Orientation:** the loop stick picks up most at right angles to the transmitter. It runs left to right,
  so face the clock toward Anthorn (Cumbria) or directly away from it.

## Check before cutting

Change these in the parameter block at the top of `build_case.py`, then rebuild: the dimensions are
recalculated.

| What | Assumed | Source | Affects |
|---|---|---|---|
| IN-12 glass top above the PCB surface, as fitted in the pin sockets | `TUBE_H` = 35 mm | Sellers give 26–35 mm; the sockets add about 7 mm | Depth (each mm less is a mm off the depth). **Measure all four tubes on the populated board and use the tallest.** Small differences later: 0.5 mm shim washers under the standoffs |
| IN-12 bulb size in plan | 19.5 × 29.3 mm | JLC 3D-model size in the footprint | Windows |
| V3 receiver board: size, thickness, which edge has the header | 21 × 24 × 1.6 mm, header on top | Seller listing | Cradle posts (`RX_*`) |
| Coil and capacitor position on the loop stick | Middle, 16 mm long | Guess | Saddle positions in the cradle |
| DA2032 body and height | 15.0 × 17.2 × 8.89 mm | Coilcraft STEP model (`nixie_v3.3dshapes`) | Room under the cover (10 mm standoffs) |
| Tallest part on the back, as fitted | T1, 8.89 mm (the supercap lies flat, 6.0 mm) | Datasheets | Must stay under 9.5 mm, or the cover needs a pocket |
| USB-C receptacle height | 15.0 mm (mouth flush with the cover) | SHOU HAN drawing | `J1_H`, `PCB_STANDOFF`, `BACK_T` |
| USB-C receptacle shell | 8.94 × 3.26 mm | USB-C standard | `USB_HOLE` (shell + 0.3; file to fit) |

The tubes, the USB plug, the receiver and the J3 lead in the model are placeholder shapes, and T1 has a
box the size of its body for the fit check. The PCB is
the real KiCad STEP export of the current board (`ref/nixie-v3-pcb.step`).

## Making it

### Wood

A block of about 125 × 97 × 63 mm (walnut matches the reference clocks; any close-grained hardwood works:
cherry, oak, maple, beech). Resaw the 5 mm cover from its back first, so the grain runs on across the seam
and both parts move together; plane the cover's sawn face, and oil both of its faces so it doesn't cup.
If the block is glued up from thinner boards, keep the glue lines horizontal and match the grain, so they
almost disappear.

`wood/dimensions.csv` lists everything to mark out; `wood/*.step` has the two parts.

### Tools

Saw (tenon or dovetail), coping saw, block plane, rasp and files, chisels (6, 12 and 25 mm), marking gauge,
square, hand drill or brace with Forstner bits (20 mm and larger, for hogging out the pocket), a drill guide
block or stand, brad-point and twist drills (1.8, 2.8, 3.5, 4.0, 5 and 6 mm), a 90° countersink, clamps.

### Order of work

Square the block and resaw the cover; pocket; windows; fit and drill the cover; mark and fit the board (see
*Back cover*); then shape the R12 corners and the front round-over **with the cover screwed on**, so the
outline is one shape; feet holes; finish.

### Body

1. **Square the block** to 120.0 × 93.4 × 48.1 mm with the grain running left to right.
2. **Pocket from the back:** mark 104.0 × 71.4 mm, centred left to right, with its bottom edge 10 mm and its
   top edge 12 mm from the outside. Drill a 6 mm hole in each corner, 40.1 mm deep (leaving an 8 mm front
   wall: put a depth stop on the bit and use a guide block so the holes stay square). Hog out the waste with
   Forstner bits to the same depth, stopping 0.5 mm short of the lines, then pare the walls and the floor
   flat with chisels. The side walls' inside faces are end grain: pare them with a sharp chisel and light
   cuts. Clamp a filler block in the pocket whenever the block goes in the vice.
3. **Windows:** mark them from the populated board if you can (press a card onto the tube tops), else from
   the drawing: 41.3 × 30.8 mm each, the left one starting 16.5 mm from the left edge and the right one
   62.2 mm, bottom edges 50.1 mm up. Drill a 5 mm hole in each corner. Saw between them with the coping
   saw, its frame over the top of the block and the blade through the open back, and file to the line.
   Check each window with the tube pair, and ease its inside edge by 0.5–1 mm as a lead-in for the glass.
   Then make the 2 mm × 45° chamfer on the outer edges only: countersink the two outer corner holes of
   each window from the face to Ø9 (a 90° countersink gives exactly 45°), then file the straight runs
   between them. Stop the chamfer square at the web's corners and leave the 4.4 mm web itself square.
4. **Seam:** a 0.5 mm × 45° chamfer round the back outside edge (and the same on the cover's inside edge).
5. **Outside shape** (with the cover screwed on, see *Order of work*): saw off the four front corners and
   rasp to R12, then round the front edges by about 3 mm with the block plane and sandpaper. Leave the back
   edges of the body square.
6. **Underneath:** the feet's centres are 24 mm in from the sides (on the flat, clear of the R12 corners), the
   front pair 12 mm from the front face and the rear pair 8.5 mm from the back of the block (not counting
   the cover). Counterbore the rear two Ø15.5 × 3.9 mm with a 15 mm Forstner bit (pare to 15.5), then drill
   a 2 mm × 5 mm pilot at each centre. Only 6 mm of wood are left above the rear counterbores, so the rear
   screws must not stand out of their feet by more than 5 mm (see *Other hardware*). Two 2.8 mm holes right through the bottom for the cradle
   screws, 44.0 and 79.5 mm from the left side and 11.5 mm from the front face, countersunk 5 mm underneath.

### Back cover

1. Saw and plane it to the block's outline, 120.0 × 93.4 mm with R12 corners, round its outside edges by
   1 mm and chamfer its inside edge 0.5 mm.
2. **Cover screws:** drill four 2.8 mm holes 25 mm in from the sides, 5 mm from the bottom edge and 6 mm
   from the top edge, and countersink them to 5 mm on the outside. Clamp the cover in place and drill the
   1.8 mm pilots through them into the top and bottom walls, 12 mm deep. Cut the threads first with a steel
   screw of the same size and wax the brass screws: brass shears off in walnut.
3. **Mark the board from the case**, not from the drawing, so the tubes line up with the windows: put the
   board on its standoffs into the pocket with the tubes in the windows (face down on a soft cloth), dab
   paint on the standoff ends and on J1's mouth, and lower the cover on.
4. **Insert holes:** 4.0 mm × 4 mm deep at the marks, from the inside face, with a brad-point bit and a depth
   stop (a twist drill's point goes about 0.6 mm deeper): they must not come through. Press the M3 × 4
   knurled inserts in flush with a clamp, a scrap block under the cover; no glue, so the knurl holds them
   and they can be drilled out if ever needed. Try one in a scrap of the same wood first: if it is loose,
   use a 3.8 mm hole.
5. **USB:** drill two 3.5 mm holes 5.8 mm apart at J1's mark and file them out to a 9.3 × 3.6 mm slot, then
   to a push fit on the receptacle. Counterbore the outside Ø16 × 1 mm with a Forstner bit.

### MSF cradle

Print `print/MSF_cradle.stl` in PETG, flat on its base, with 4 perimeters so the screw bosses are solid.
Stand it on the floor of the pocket where the model has it (`hand_inside.png`): its front edge 0.5 mm behind
the front wall, its left end 4 mm from the left wall. Screw it down from underneath with two 2.5 × 16 mm
countersunk self-tapping screws through the holes in the bottom of the block into its 2.1 mm pilots. No
glue: it comes out with two screws.

### Finish and brass

Sand, then oil or wax; the side faces are end grain and drink oil, so sand them a grade finer or seal them
first so they match. Screw on the feet. Clock the slots of the cover screws all the same way.
`brass/*.step`: the four feet (the file keeps its old name; they are rubber) and the heads of the four
countersunk cover screws.

### Other hardware

- PCB: 4× M3 × 4 mm knurled brass inserts (about 4.2 mm across), 4× M3 × 6 mm grub screws, 4× M3 × 10 mm
  female-female brass standoffs, 4× M3 × 6 mm screws, a few 0.5 mm M3 shim washers
- Cover: 4× No.3 (2.5 mm) × ½" slotted brass countersunk wood screws
- Feet: 4× black rubber feet, 15 × 12 × 8 mm, with moulded-in washers (sold in 8s). Screws aren't included:
  use four of the spare 2.5 × 12 mm cover screws. Check how far each stands out of its foot; at the rear it
  must be 5 mm or less, so file the two rear screws shorter if needed.
- 6-way 2.54 mm ribbon lead, 30 cm (LCSC C385827), one housing cut off, from the receiver to J3; shorten it
  to about 20 cm
- MSF cradle: 2× 2.5 × 16 mm countersunk self-tapping screws (for plastic)

### Assembly

1. Screw the grub screws halfway into the cover's inserts and the standoffs down onto them, so each standoff
   tightens against its insert (no threadlocker), then
   screw the PCB to the standoffs with the tubes out of their sockets. Fit the tubes. Solder the receiver
   lead into J3 and lay it flat. Snap the loop stick into the cradle's saddles, slide the receiver board
   between its posts, and plug the lead onto the receiver.
2. With the case face down on a soft cloth, lower the cover and board straight in, so the tubes go into the
   windows, and fit the four cover screws. Never push on the tubes through the windows to get the board
   out: lift the cover by the seam.
3. Plug the USB-C cable into J1, in the counterbore in the back cover.

## Rebuilding

**Model:** open FreeCAD, then in its Python console:

```python
exec(open(r"D:/Git/nixie/hardware/archive/v3/case/build_case.py").read(),
     {"__file__": r"D:/Git/nixie/hardware/archive/v3/case/build_case.py", "__name__": "__main__"})
```

or without the GUI, with that line in a small script: `freecadcmd run_case.py`. It builds the `NixieCase`
document and prints the fit checks (overlaps between the wooden parts, and between the case and the PCB,
tubes, standoffs, plug, receiver and J3 lead; brass parts in the wood; loop-stick distances; foot lengths) and the dimensions to mark
out. It then rewrites the FCStd, `wood/*.step`, `wood/dimensions.csv`, `brass/*.step`, `print/MSF_cradle.stl`
and the render meshes
(`render/meshes/`, not in git). Set the environment variable `CASE_EXPORT=0` to build and check only.

**PCB model:** after a board change, re-export it with
`kicad-cli pcb export step --subst-models -o case/ref/nixie-v3-pcb.step nixie-v3.kicad_pcb` (from
`hardware/archive/v3`), then rebuild.

**Renders:** `blender -b --python render/render_case.py -- hero front back` (with the Microsoft Store
Blender, call `blender-launcher.exe`). It reads the meshes and `render/scene.json` and writes the PNGs into
`renders/`.
