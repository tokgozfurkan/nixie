# v3 case: carved wooden block with brass feet, made with hand tools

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
cover with the transformer pocket.)

## Design

Two wooden parts, both hand work: the **body**, carved from one solid block, and the **back cover**. The MSF
receiver sits in a **3D-printed cradle** inside.

- **Size:** block 120 W × 91 H × 54 D mm; on its feet, 122 × 103 × 65 mm, tilted back 8°.
- **Body:** one block, grain left to right, with a single rectangular pocket from the back (walls 8 mm at
  the sides, bottom and front, 12 mm at the top).
  - Front corners rounded to R12 (seen from the front) and a 3 mm round-over on all front and back edges.
  - Two windows through the front wall, one per tube pair, 41.3 × 30.8 mm with R2.5 corners and a 2 mm × 45°
    chamfer on the face, so they read as a bezel. The glass tops sit 1 mm behind the face, with 0.75 mm
    round the glass.
  - Two brass dome pins in the 4.4 mm web between the windows form the colon.
- **Why it is this tall:** the tubes are 12 mm from the top edge of the 67 mm board, so there are about
  48 mm of face below them. With the tubes in the middle of the board it could be about 70 mm tall.
- **PCB on the back cover:** four M3 × 8 mm standoffs go from the cover to the back of the board and put
  the glass tops 1 mm behind the face. The board and the cover slide in together from the back.
- **Back cover:** an 8 mm board with R2.85 corners that fits the pocket and sits flush with the back face.
  Four brass dome-head screws through the sides go into its edges. The transformer T1 is the tallest part on
  the back of the board (8.89 mm, Coilcraft's model), so a 17.0 × 19.2 × 2 mm pocket in the cover's inside
  face clears it. The pocket opens onto the cover's bottom edge, out of sight, and lets the standoffs stay
  short. The supercap C21 lies flat and is 6 mm tall, and the rest of the back (SOICs, resistors, trimmed
  leads) stays under 7.5 mm, so nothing else needs a pocket.
- **USB:** J1 is the 15 mm tall vertical USB-C (SHOU HAN LTH15.0, C32713014) on the back of the board, on
  the centre line. It reaches through a 10 × 5 mm slot in the cover, and its mouth is only 1 mm below the
  outside face, inside a 14 × 8 × 2 mm recess that takes the plug's moulding, so the plug goes straight in.
  Any plug with a moulding up to about 13 × 7.5 mm fits. (J1 is 5 mm from the cover's bottom edge, so the
  recess is a rounded rectangle, not round: it leaves 1 mm of wood at the edge.)
- **Feet:** Ø10 brass. The front pair is 9.7 mm and the rear pair 5 mm, which gives the 8° tilt; set
  `TILT = 0` for a level clock. They screw into M3 inserts in the bottom.

## MSF receiver: Canaduino 60 kHz V3

The receiver is the V3 module, as on the v1 signal board (see the v3 README's wiring section). Its
**loop stick is 60 mm long with a 10 mm core, 15 mm across at the coil and capacitor**, and the **board is
21 × 24 mm**. Both sit in one printed cradle (`print/MSF_cradle.stl`, PETG), screwed to the floor of the
pocket with two M2 screws, in front of the PCB and below the tubes:

- **The loop stick** lies left to right and snaps into two saddles near the ends of the core, with the coil
  hanging free between them. It runs right from just past T1's right edge, so it doesn't overlap the
  transformer, and its coil is 2 mm below the tube glass.
- **The receiver board** stands upright between two slotted posts on the left of the cradle, gripped by its
  edges, so its mounting holes aren't needed.
- **Distances:** 10.5 mm from the loop stick to the PCB and 20 mm to T1, with the board between them. The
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
| IN-12 glass top above the PCB surface, as fitted | `TUBE_H` = 35 mm | Sellers give 26–35 mm | Depth (each mm less is a mm off the depth) |
| IN-12 bulb size in plan | 19.5 × 29.3 mm | JLC 3D-model size in the footprint | Windows |
| V3 receiver board: size, thickness, which edge has the header | 21 × 24 × 1.6 mm, header on top | Seller listing | Cradle posts (`RX_*`) |
| Coil and capacitor position on the loop stick | Middle, 16 mm long | Guess | Saddle positions in the cradle |
| DA2032 body and height | 15.0 × 17.2 × 8.89 mm | Coilcraft STEP model (`nixie_v3.3dshapes`) | T1 pocket in the cover (10 mm room: 8 mm standoff + 2 mm pocket) |
| Supercap height on the back, as fitted | 6.0 mm (EECS0HD224H, H type, lying flat) | Panasonic data | Must stay under 7.5 mm, or the cover needs a pocket |
| USB-C receptacle body size | fits a 10 × 5 mm slot | SHOU HAN drawing | `USB_HOLE` |
| USB-C plug moulding that will be used | ≤ 13 × 7.5 mm | Typical | `USB_RECESS` |

The tubes, the USB plug, the receiver and the J3 lead in the model are placeholder shapes, and T1 has a
box the size of its body for the fit check. The PCB is
the real KiCad STEP export of the current board (`ref/nixie-v3-pcb.step`).

## Making it

### Wood

A block of about 125 × 95 × 58 mm for the body (walnut matches the reference clocks; any close-grained
hardwood works: cherry, oak, maple, beech) and an 8 mm board of about 105 × 75 mm for the cover. If the block is glued up from thinner boards, keep the glue
lines horizontal and match the grain, so they almost disappear.

`wood/dimensions.csv` lists everything to mark out; `wood/*.step` has the two parts.

### Tools

Saw (tenon or dovetail), coping saw, block plane, rasp and files, chisels (6, 12 and 25 mm), marking gauge,
square, hand drill or brace with Forstner bits (20 mm and larger, for hogging out the pocket) and twist
drills (1.6, 2.5, 3.4, 4.2, 5, 6 and 8 mm; a pin vice for the 1.6 mm holes), clamps.

### Body

1. **Square the block** to 120.0 × 91.4 × 53.6 mm with the grain running left to right.
2. **Pocket from the back:** mark 104.0 × 71.4 mm, centred left to right, with its bottom edge 8 mm and its
   top edge 12 mm from the outside. Drill a 6 mm hole in each corner, 45.6 mm deep (leaving an 8 mm front
   wall: put a depth stop on the bit). Hog out the waste with Forstner bits to the same depth, then pare
   the walls and the floor flat with chisels.
3. **Windows:** mark them on the face (41.3 × 30.8 mm each, the left one starting 16.5 mm from the left
   edge and the right one 62.2 mm, bottom edges 48.1 mm up). Drill a 5 mm hole in each corner, saw between
   them with the coping saw from inside the pocket, and file to the line. Check each window with the tube
   pair. Then file a 2 mm × 45° chamfer round each on the face. The 4.4 mm web between them is short grain,
   so pare it with light cuts and support it from behind.
4. **Outside shape:** saw off the four front corners and rasp to R12, then round the front and back edges
   by about 3 mm with the block plane and sandpaper.
5. **Holes:** two 1.6 mm × 4 mm colon-pin holes in the web (58.5 and 68.5 mm up), four 3.4 mm cover-screw
   holes through the sides (4 mm in from the back face, 16 mm from the top and bottom), and four
   4.2 mm × 6 mm holes underneath for the feet's M3 inserts (16 mm in from the sides, 10 mm in from the
   front and back).

### Back cover

Plane it to a light push fit in the pocket and round the corners to match. Mark the four standoff holes and
the USB hole from the PCB (or a 1:1 print of the board outline and holes). Drill the standoff holes 4.2 mm ×
6 mm deep and fit M3 inserts. On the inside face, cut the 17.0 × 19.2 mm pocket for the transformer 2 mm
deep (Forstner bits, then chisel the corners), open at the bottom edge. For the USB, cut the 14 × 8 mm recess 2 mm deep on the outside first (two
8 mm Forstner holes 6 mm apart, pare the corners), then drill two 5 mm holes 5 mm apart through its floor and
file them out to a 10 × 5 mm slot.
Put the cover in the pocket and drill the 2.5 mm pilots through the side holes into its edges, 10 mm deep.

### MSF cradle

Print `print/MSF_cradle.stl` in PETG, flat on its base. Screw it to the floor of the pocket with two
M2 × 8 mm wood screws where the model has it (`hand_inside.png`): its front edge 0.5 mm behind the front
wall, its left end 4 mm from the left wall.

### Finish and brass

Sand, then oil or wax. Fit the M3 inserts, the colon pins (a dab of epoxy) and the feet.
`brass/*.step`: four Ø10 feet on M3 studs (front 9.7 mm, rear 5 mm), two Ø3.5 dome pins for the colon,
and four M3 dome-head screws through the sides into the cover.

### Other hardware

- 4× M3 × 8 mm female-female standoffs, 4× M3 × 6 mm screws, 8× M3 threaded inserts (cover and feet)
- 6-way 2.54 mm ribbon lead, 30 cm (LCSC C385827), one housing cut off, from the receiver to J3
- 2× M2 × 8 mm wood screws for the MSF cradle

### Assembly

1. Screw the standoffs to the cover and the PCB to the standoffs. Solder the receiver lead into J3 and lay
   it flat. Snap the loop stick into the cradle's saddles, slide the receiver board between its posts, and
   plug the lead onto the receiver.
2. Slide the cover and board in from the back, so the tubes go into the windows, and fit the four side
   screws.
3. Plug the USB-C cable into the recess in the back cover.

## Rebuilding

**Model:** open FreeCAD, then in its Python console:

```python
exec(open(r"D:/Git/nixie/hardware/v3/case/build_case.py").read(),
     {"__file__": r"D:/Git/nixie/hardware/v3/case/build_case.py", "__name__": "__main__"})
```

or without the GUI, with that line in a small script: `freecadcmd run_case.py`. It builds the `NixieCase`
document and prints the fit checks (overlaps between the wooden parts, and between the case and the PCB,
tubes, standoffs, plug, receiver and J3 lead; loop-stick distances; foot lengths) and the dimensions to mark
out. It then rewrites the FCStd, `wood/*.step`, `wood/dimensions.csv`, `brass/*.step`, `print/MSF_cradle.stl`
and the render meshes
(`render/meshes/`, not in git). Set the environment variable `CASE_EXPORT=0` to build and check only.

**PCB model:** after a board change, re-export it with
`kicad-cli pcb export step --subst-models -o case/ref/nixie-v3-pcb.step nixie-v3.kicad_pcb` (from
`hardware/v3`), then rebuild.

**Renders:** `blender -b --python render/render_case.py -- hero front back` (with the Microsoft Store
Blender, call `blender-launcher.exe`). It reads the meshes and `render/scene.json` and writes the PNGs into
`renders/`.
