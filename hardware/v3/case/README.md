# v3 case: walnut block with brass feet

Status: **first design, not built.** Some dimensions come from datasheets and seller listings, not from
parts in hand; see *Check before cutting*.

![front three-quarter](renders/hero.png)

| | |
|---|---|
| ![front](renders/front.png) | ![back](renders/back.png) |

(Blender renders with placeholder tubes; the digits are just for show.)

## Design

Styled after the walnut IN-12 clocks sold by SM Components: a solid walnut block with soft rounded edges,
and the tubes standing in a recessed band behind a frame.

- **Size:** block 118 W × 91 H × 61 D mm; on its feet, 121 × 104 × 72 mm, tilted back 8°.
  R20 corners seen from the front, 5 mm round-overs front and back.
- **Tubes:** the band is 14 mm deep with a 5 mm wooden panel at the back. The tubes come through one
  opening per pair (the tubes in a pair are 20.3 mm apart, with no room for wood between them) and stand
  13 mm out of the panel, with the glass 1 mm behind the frame. Two brass dome pins between the pairs form
  the colon.
- **PCB mounted on the back cover:** four M3 × 15 mm standoffs go from the cover to the back of the
  board. They clear the parts on the back (12.6 mm tallest) and keep the standoffs away from the tube
  glass on the front. The board and the cover slide in together from the back.
- **Back cover:** 8 mm walnut, no holes, sitting on a 2 mm shoulder. It's held by four brass dome-head
  screws through the side walls into its edges, like the side screws on the SM clock.
- **USB:** the cable comes in from behind, through a 13 × 8 mm hole in the middle of the back cover, 12 mm
  above the bottom of the block. J1 is a vertical USB-C on the back of the board, on the case's centre line;
  its mouth is 12.5 mm in from the cover's outside face, so the plug's moulded body goes 12.5 mm into the
  case. That works with plugs up to about 12 × 7 mm whose moulding is at least that long (most are 15 mm
  or more).
- **Feet:** Ø10 brass. The front pair is 10.7 mm and the rear pair 5 mm, which gives the 8° tilt; set
  `TILT = 0` for a level clock. They screw into M3 inserts.
- **Why it is this tall:** the tubes are 12 mm from the top edge of the 67 mm board, so the case needs
  about 49 mm of solid face below the tubes. With the tubes in the middle of the board it could be about
  60 mm tall, like the reference clocks.

## MSF receiver: Canaduino 60 kHz V3

The receiver is the V3 module, as on the v1 signal board (see the v3 README's wiring section). Its
**loop stick is 60 mm long with a 10 mm core, 15 mm across at the coil and capacitor**, and the **board is
21 × 24 mm**. Both go in one printed cradle (`print/MSF_cradle.stl`, PETG), screwed to the floor with two
M2 screws:

- **The loop stick lies horizontally, left to right, in the lower front of the case,** in front of the PCB
  and below the tubes. That space is empty anyway because of the board's height. It runs right from just
  past T1's right edge, so it doesn't overlap the transformer left to right, and it sits as high as the
  space allows. Two snap-in saddles hold the core near its ends, clear of the coil.
- **Distances:** 8 mm to the nearest part on the front of the PCB, 11 mm from the coil to the board, and
  18 mm to T1, with the board between them. The datasheet asks for as much distance as possible from
  ground planes and noise sources, so this is the weak point of a case this compact. In its favour: the
  rod runs parallel to the board, as the datasheet wants, and the firmware can switch the HV off
  (`HV_EN`) while it syncs, which stops the flyback altogether.
- **The receiver board** stands upright between two slotted posts on the left of the cradle, gripped by
  its edges, so its mounting holes aren't needed. A 6-way ribbon lead goes from its pins to J3 on the front
  of the PCB. J3 has no connector: the four wires are soldered into its holes and laid flat (under 3 mm),
  because the panel is only 17 mm above the board there and a plugged header would stand about 25 mm.
  The ribbon runs down the board's right-hand margin, below the tube band, then forward to the cradle. See
  the v3 README's *MSF receiver wiring*.
- **If reception is poor:** the receiver works on a long lead, so the cradle can move into a small
  separate walnut pod without any change to the case.
- **Orientation:** the loop stick picks up most at right angles to the transmitter. It runs left to right,
  so face the clock toward Anthorn (Cumbria) or directly away from it.

## Check before cutting

Change these in the parameter block at the top of `build_case.py`, then rebuild.

| What | Assumed | Source | Affects |
|---|---|---|---|
| IN-12 glass top above the PCB surface, as fitted | `TUBE_H` = 35 mm | Sellers give 26–35 mm | Depth (each mm less is a mm off the depth) |
| IN-12 bulb size in plan | 19.5 × 29.3 mm | JLC 3D-model size in the footprint | Panel openings, band |
| V3 receiver board: size, thickness, which edge has the header | 21 × 24 × 1.6 mm, header on top | Seller listing | Cradle slots (`RX_*`) |
| Coil and capacitor position on the loop stick | Middle, 16 mm long | Guess | Saddle positions |
| DA2032 height | 11.5 mm | Estimate (model not in the repo) | Standoff length |
| USB-C plug body that will be used | ≤ 12 × 7 mm, moulding ≥ 12.5 mm long | Typical | `USB_HOLE` |

The tubes, T1, the USB plug and the receiver in the model are placeholder shapes. The rest of the PCB is the
real KiCad STEP export (`ref/nixie-v3-pcb.step`).

## Making it

### Body: CNC, walnut glue-up

The block is cut as three layers, each laid flat with its front face up (`cnc/Body_layer*.step`), and then
glued up. `cnc/Body.step` is the whole block.

| Layer | Depth (mm) | Contents |
|---|---|---|
| 1 | 0–20 | Frame with its round-over, tube band, panel with the tube openings and colon-pin holes, and the front wall below the band. Machined from both sides |
| 2 | 20–39.2 | Ring |
| 3 | 39.2–60.6 | Ring with the cover shoulder and the back round-over |

Cut all the layers from one board and keep the grain running the same way, so the glue lines almost
disappear. After the glue-up, blend the R20 corners and the round-overs across the layers. Then drill the
four side-screw holes (3.4 mm) and fit four M3 inserts in the bottom for the feet.

`cnc/Back_cover.step`: 8 mm walnut. It has four M3 insert holes for the PCB standoffs and the 13 × 8 mm
USB hole (R2 corners) through it. The four 2.5 mm pilot holes in its edges for the side screws are
drilled by hand.

### Brass

`brass/*.step`: four Ø10 feet on M3 studs (front 10.7 mm, rear 5 mm), two Ø3.5 dome pins for the colon,
and four M3 dome-head screws through the sides into the cover.

### Other hardware

- 4× M3 × 15 mm female-female standoffs, 4× M3 × 6 mm screws, 8× M3 threaded inserts (cover and feet)
- 6-way 2.54 mm ribbon lead, 30 cm (LCSC C385827), one housing cut off, from the receiver to J3

### Assembly

1. Screw the standoffs to the cover and the PCB to the standoffs. Fit the cradle with the loop stick and
   the receiver in the case, and plug the lead (soldered to J3 beforehand) onto the receiver.
2. Slide the cover and board in from the back, so the tubes go through the panel openings, and fit the
   four side screws.
3. Plug the USB-C cable in through the hole in the back cover.

## Rebuilding

**Model:** open FreeCAD, then in its Python console:

```python
exec(open(r"D:/Git/nixie/hardware/v3/case/build_case.py").read(),
     {"__file__": r"D:/Git/nixie/hardware/v3/case/build_case.py", "__name__": "__main__"})
```

This builds the `NixieCase` document and prints the fit checks: overlaps between the case and the PCB,
tubes, standoffs, plug or receiver; loop-stick distances; standoff and foot lengths. It then rewrites the
FCStd, the STEP and STL files, and the render meshes (`render/meshes/`, not in git). Set the environment
variable `CASE_EXPORT=0` to build and check only. If the PCB moves, regenerate the reference STEP first:

```
kicad-cli pcb export step --subst-models --force -o hardware/v3/case/ref/nixie-v3-pcb.step hardware/v3/nixie-v3.kicad_pcb
```

**Renders:** Blender 4.2 or later. The Microsoft Store build runs through its launcher:

```
%LOCALAPPDATA%\Microsoft\WindowsApps\blender-launcher.exe -b --python hardware/v3/case/render/render_case.py -- hero front back
```

Options: `--samples N`, `--size 1600x1100`. The scene is saved as `render/nixie-v3-case.blend`, so you can
open it to change materials or the camera.
