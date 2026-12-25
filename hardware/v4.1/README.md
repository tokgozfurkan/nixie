# Nixie clock v4.1

[KiCad 10 project](nixie-v4.1.kicad_pro) · [PCB](nixie-v4.1.kicad_pcb) · [BOM](bom-v4.1.csv) · [Parts ordered](parts-ordered.md) · [Full-size tube fit sheet](tube-fit.pdf)

**Ordered from JLCPCB on 22 December 2026: five boards, two assembled. Untested on hardware.** The two-layer PCB combines USB-C power and serial programming, an LT3757 flyback, four multiplexed IN-12A tubes, an ATmega328P, a PCF8563 with supercapacitor backup and the Canaduino V3 receiver from v1.

**Keep the v1 sketch off this board.** It writes display data to PD4, which enables the flyback here. Use [firmware/nixieClock-v4.1](../../firmware/nixieClock-v4.1/README.md), which has only run in a simulator so far. A case for this board is still outstanding.

| Tube side | Back |
| --- | --- |
| ![Tube side with socket holes](top.png) | ![Back with J1, ISP and transformer](bottom.png) |

The renders omit the tubes, individual tube sockets and K155ID1 chip. J3 shows a header in place of the soldered lead. The USB model is 10.5 mm tall and the intended connector is 15 mm tall.

## Mechanical fit

Dimensions are in mm, viewed from the tube side. Measure right and down from the upper left of the board. The KiCad origin of that corner is (93, 96).

| Feature | Position or size |
| --- | --- |
| Board | 110 × 68 |
| N1 to N4 centres | X = 18, 41, 69, 92 at Y = 16 |
| Glass envelope | 21 × 31 maximum per tube, leaving 2, 7 and 2 between adjacent tubes and 0.5 above them at nominal placement |
| Mounting holes | Ø3.2 at X = 4 and 106, Y = 4 and 64 |
| J1 centre, on back | (55, 64.85), centred 3.15 above the bottom edge |
| J3 pin 1 | (107.6, 50), remaining pins at 2.54 pitch towards the bottom |

The dimensions use figure 1 in the 1988 IN-12A/IN-12B passport, PDF page 3. Print [tube-fit.pdf](tube-fit.pdf) at 100% and check the scale bar. Allow for socket alignment and tube tilt. Fit 11 sockets per IN-12A in the 1.7 mm holes and leave the decimal point hole empty. Check that the sockets hold the glass above the low components under its edges, especially R43, R44, R46, R52, R53 and R55. The v3 wooden case has different windows, mounting holes and USB cutout.

**USB-C fit.** J1 opens through the rear panel. Centre the opening on the cross in the fit sheet and allow room for the cable housing below it. The footprint matches the supplier's drawing for the [15 mm SHOU HAN C32713014](https://www.lcsc.com/product-detail/C32713014.html). Check the real connector against the case before cutting wood. Two 2.15 × 0.8 plated slots each take a shell leg and the locating peg beside it, so leave the pegs on. The slots follow the supplier's 3D model (0.9 × 0.3 legs, Ø0.7 pegs). Use paste and hot air for the hidden contacts.

## Changes from v3

This comparison uses the [main v3 PCB](../archive/v3/nixie-v3.kicad_pcb) for dimensions and the [v3 schematic](../archive/v3/nixie-v3.kicad_sch) for circuit intent. Both versions use the same nominal 200 V feedback divider, 14.7 kΩ anode resistors and USB-C input circuit. v3 has 109 fitted BOM references and v4.1 has 112.

| Feature | Main v3 | v4.1 |
| --- | --- | --- |
| Primary current shunt | R10, 20 mΩ, owned, on the rear | R10 and R14, 100 mΩ each in parallel, factory-fitted on top |
| Current-sense filter C8 | 22 nF | 4.7 nF |
| ADC divider R47 | Display side of R51 | Converter side of R51, still reads with R51 open |
| Canaduino /OUT and PDN | PC2 and PC3 | PC3 and PC2, same J3 pin order |
| Red LED | PB4 shared with MISO | PD7, replacing debug point TP6 |
| PCB and hole spacing | 108 × 67 mm, holes 100 × 59.5 mm apart | 110 × 68 mm, holes 102 × 60 mm apart |
| Tube centres | 12 mm from top | 16 mm from top, same 23 / 28 / 23 mm pitch |
| Rear USB-C centre | 4.7 mm above bottom edge | 3.15 mm above bottom edge, still centred |
| J2 ISP and J3 receiver | Front through-hole ISP, upper-right receiver | Rear SMD ISP, lower-right receiver |
| Assembly | 85 factory placements, 7 rear parts | 93 factory placements, 6 rear parts. U4 moved to the front and J2 to the rear. |

**Display wiring.** The main v3 PCB has 18 pad assignments that disagree with its schematic. The v4.1 PCB follows the v3 schematic for all 18. Use the firmware table below when porting code.

| Mapping | Main v3 PCB | v3 schematic and v4.1 |
| --- | --- | --- |
| Anodes N1 through N4 | PD2, PD3, PD5, PD6 | PD3, PD5, PD6, PD2 |
| Decoder inputs on PB0 through PB3 | A, D, B, C | C, B, D, A |
| U5 pin for each tube digit 0 through 9 | 16, 15, 8, 9, 13, 14, 11, 10, 1, 2 | 9, 16, 1, 10, 15, 11, 14, 13, 8, 2 |

The [alternate v3 routing plan](https://github.com/tokgozfurkan/nixie/blob/123ee50/hardware/v3/tools/relayout/spec_r.json) already included the display corrections, receiver and LED pin changes, TP6 removal, SMD ISP and smaller packages. C1–C3, C15–C17, C20, C23, R1, R2, R12, R15, R16 and R20 use 0603. R47 and R48 use 0805. That plan specified a 108 × 63 mm outline.

## Changes from [v4](../archive/v4/README.md)

The board keeps two copper layers and the 200 V setting. It has 121 footprints and 112 fitted BOM references. Factory placements rise from 82 to 93 and hand-fitted parts drop to 19, with no part that carries JLCPCB's Extended fee. The USB input circuit is unchanged apart from the smaller bulk capacitance.

| Reference | v4 | v4.1 | Sourcing |
| --- | --- | --- | --- |
| C8 | 22 nF | 4.7 nF | C1744, 0805, Basic |
| R10, R14 | R10, 20 mΩ 2512 on the rear | 2 × 100 mΩ in parallel, on top beside Q1 | C25334, 1206, Basic |
| R6 | 140 kΩ, owned | 130 kΩ, about 107 kHz | C22795, 0603, Preferred |
| C24 | 220 pF 630 V | 1 nF 2 kV | C9196, 1206, Basic |
| D2 | RFN1LAM6S, owned | ES2JF, 600 V, 2 A, 35 ns | C7420342, SMAF, Preferred. The RFN1LAM6S fits the same pads. |
| U4 | UMW PCF8563T, hand-fit | NXP PCF8563T | C7440, Preferred |
| R43–R46, R52–R55 | 4 × 1 MΩ 200 V | 4 pairs of 470 kΩ 150 V in series | C17709, 0805, Basic |
| C29 | not fitted | 22 pF | C1653, 0603, Basic, same part as C18 and C19 |
| C15 | 0603 | 100 nF 0402 on top at U3 pins 3 and 4 | C1525, Basic |
| C23 | 0603 on the rear | same part, on top beside U5 | C14663, Basic |
| C5, R4 | 1206 | 0603 | C14663 and C21190, both already in the BOM |
| C4, C14, C17 | 10 µF, 22 µF, 100 nF | removed | |

- **Flyback.** R8 is the original 220 kΩ (C22961). R41 + R7 + R8 = 1.24 MΩ above R9 (10 kΩ). The nominal regulation point is 1.6 × (1 + 124) = 200 V. The [IN-12A passport](../../docs/IN-12A_IN-12B_03.pdf#page=4) specifies a 200 V minimum supply. The 170 V figure is the maximum ignition voltage. Check the actual range under load and at startup. With an unlit tube, the anode pull-down can see about 197 V at nominal output. Each pull-down is two 150 V resistors in series, so each one sees about 98 V.
- **Clearances.** All copper meets IPC-2221B Table 6-1 for bare boards below 3050 m, with the solder mask not counted as insulation and no part exempt. The voltages allow for a 10% overshoot. Q2–Q9 use `SOT-23_HV`, with pads trimmed 0.1 mm on the inside, and the unused pad 11 of T1 is 0.19 mm narrower. The DRC rules enforce these values.

  | Voltage | Tracks, vias, copper areas and TP1 (B2) | Smallest | Part pads (A6) | Smallest |
  | --- | --- | --- | --- | --- |
  | 151–300 V | 1.25 mm | 1.25 mm | 0.8 mm | 0.80 mm |
  | 31–150 V | 0.6 mm | 0.60 mm | 0.4–0.5 mm, 0.8 mm above 100 V | 0.50 mm |
  | Up to 30 V | 0.1 mm | 0.21 mm | 0.13–0.25 mm | 0.20 mm |

- **RTC crystal.** The PCF8563 has a built-in capacitor on OSCO only. C29 loads OSCI, giving about 13 pF with stray capacitance against the crystal's 12.5 pF. Without it the clock would gain an estimated 17–29 s a day between radio syncs. Check the rate on hardware.
- **Current limit.** R11 and C8 give a 103 ns time constant. The [LT3757 datasheet, pp. 3 and 14](https://www.analog.com/media/en/technical-documentation/data-sheets/lt3757-3757a.pdf#page=14) gives a typical estimate of (108 mV − 65 µA × 22 Ω) / 50 mΩ ≈ 2.13 A. Applying the 100–120 mV limits and 1% shunt tolerance gives about 1.95–2.40 A before dynamic effects. At 1.95 A, 10 µH and 107 kHz the primary can take about 2 W, against a display load of about 0.9 W. [Coilcraft specifies T1 inductance at 3 A](https://www.coilcraft.com/en-us/products/transformers/power-transformers/capacitor-charging/da203x/da2032-al/). Verify startup, overload peaks and regulation under load.
- **Measurement.** R47 now connects to HV_RAW at the converter, upstream of R51. TP1 and ADC6 measure the same supply with or without the display connected. At 200 V the ADC input is about 2.18 V. The display rail is named +200V. R51 still disconnects the display. The feedback and measurement paths both remain connected to C9 and C10.
- **Ground.** On v4 the copper pour around U3, J2 and D1 reached the main ground through one 0.35 mm neck beside C20. Four vias and a 0.8 mm track over the USB pair now join them directly. One via beside U3 pin 5 ties the crystal ground to the MCU, so C18 and C19 return in 16 mm or less, and one beside D1 brings the clamp return to J1 down to 13 mm.
- **Snubber.** R42 and C24 lose about 75 mW with 1 nF. Check the drain ringing and the temperature of R42 on hardware.
- **Routing.** The +200V bus crosses the rear between the anodes and decoder. No vias sit in the Q1 or T1 solder pads. U2 retains its intentional exposed-pad solder holes.

## Assembly and checks

The BOM has 112 parts. The 93 references with a Source starting with `JLCPCB` go in the top-side assembly order. Hand-fitted parts on the tube side have no paste openings, so their pads arrive without solder paste.

Fit the 19 hand parts in this order:

1. **U2 and U3**, on top. Solder U2's ground pad through the holes in its rear pad and inspect it.
2. **Q1, C9 and C10**, on top. Leave R51 off.
3. **J1**, on the rear, with paste and hot air. Check all 16 contacts before the parts around it go on.
4. **F1, U1 and J2**, on the rear.
5. **T1**, on the rear, after J1.
6. **Y1 and the U5 socket**, from the top.
7. **C21 and the J3 connection.** Check C21's polarity and its 10 mm pin spacing first.
8. Test the 5 V supply, then load the firmware and test the 200 V supply at TP1 with R51 open. Follow the [first power-up steps](../../firmware/nixieClock-v4.1/README.md#first-power-up).
9. **R51**, then the tube sockets, K155ID1 and tubes.

J3 takes the C385827 lead with one housing cut off, or the 1 × 4 header C42431808. Confirm the SMD lead span of J2 (C32713283) and the USB connector fit against the purchased parts. Part choices use the local parts catalogue. Check availability before ordering.

### JLCPCB order

The December 2026 order used these three files from [jlcpcb/](jlcpcb/). Upload the same ones to reorder:

1. [nixie-clock-v4.1-gerbers.zip](jlcpcb/nixie-clock-v4.1-gerbers.zip): the board, with Gerbers and drill files.
2. [nixie-clock-v4.1-bom.csv](jlcpcb/nixie-clock-v4.1-bom.csv): the parts list for assembly.
3. [nixie-clock-v4.1-cpl.csv](jlcpcb/nixie-clock-v4.1-cpl.csv): the placement file for assembly.

| Setting | Choice |
| --- | --- |
| Board | 2 layers, 110 × 68 mm, 1.6 mm, 1 oz copper, HASL, 5 pieces |
| Assembly | Economic, top side, 2 pieces |
| Confirm Parts Placement | Yes |

- **Hand-fitted parts.** The BOM and CPL list only the 93 factory parts, so nothing should show as missing or unplaced.
- **Rotation.** JLCPCB draws D2 and Q2–Q9 turned 180° from KiCad. [jlcpcb-rotations.json](jlcpcb-rotations.json) corrects them and Konnect corrects U4. In the placement preview, check that D2's cathode band faces C9, that the single leg of Q2–Q5 points left and of Q6–Q9 points right, and that pin 1 of U4 is at the lower right.
- **Part fees.** C7420342, C20069138, C20069146, C22795, C17733 and C7440 are Preferred parts in the 10 December catalogue, with no loading fee. Check that the quote agrees.
- **After any board change,** refill the zones, save, run `check.py` and export the files again. Konnect's `export_manufacturing_package` needs the board open in KiCad, the rotation file, and a copy of the schematic with the 19 hand-fitted parts excluded from the BOM.

### Other parts

[parts-ordered.md](parts-ordered.md) lists everything bought for two boards, where each part goes, and what comes from stock.

Run `python hardware/v4.1/check.py` from the repo with KiCad 10 installed. It checks ERC, DRC on both the saved and the refilled copper, and schematic parity at all severities, 117 netlist components (including five test points), critical connections, BOM agreement and factory placements. Four board-only mounting holes bring the PCB to 121 footprints.

## Firmware connections

The firmware for this board is in [firmware/nixieClock-v4.1](../../firmware/nixieClock-v4.1/README.md).

| Function | ATmega328P connection |
| --- | --- |
| K155ID1 inputs | PB0 = C, PB1 = B, PB2 = D, PB3 = A (also ISP MOSI) |
| Anodes N1 to N4, left to right | PD3, PD5, PD6, PD2 |
| HV enable and measurement | PD4 active high, ADC6 through 2 × 1 MΩ over 22 kΩ |
| Receiver | PC3 reads /OUT via R19, PC2 drives PDN with R20 pulling it low |
| LEDs and button | PD7 red status, PC1 green MSF, PC0 button to ground |
| RTC | PC4 SDA, PC5 SCL |
| USB serial and ISP | PD0 RX, PD1 TX, PB4 MISO, PB5 SCK, PC6 RESET |

**Canaduino V3 lead.** Connect J3 pins 1 through 4 to module pins 1 (filtered VCC), 6 (GND), 5 (/OUT) and 3 (PDN), respectively. Leave AON and OUT unused. PDN low enables reception. Verify the module silkscreen before fitting the lead.

Both the BCD inputs and decoder outputs are permuted. For digits 0 through 9, the BCD codes are `3 0 8 7 1 6 5 4 2 9`. The corresponding low nibbles of PORTB are `A 0 4 B 8 3 9 1 2 C` in hex. Preserve the upper nibble. Any other firmware must blank all anodes between digits and start with anodes off, HV disabled and BCD blank.

## Open validation

- **USB-C.** C11–C13 and C25 place 76 µF nominal behind F1. There is no inrush control or reverse blocking. Treat USB host attachment as unvalidated. Use a dedicated current-limited supply for initial testing and check inrush against [USB guidance](https://www.ti.com/document-viewer/lit/html/SSZTAH2/important_notice) before connecting a computer. J2 pin 2 shares the 5 V rail. Disable target power on the ISP programmer when powering via USB. Verify plug clearance and serial operation in both orientations.
- **High voltage.** There is no independent hardware overvoltage cutoff. Firmware cannot guarantee protection if feedback fails. A zero ADC reading does not establish that the supply is discharged. Treat the board as live until verified. Check startup overshoot, ringing, regulation and shutdown before fitting tubes.
- **Tube current.** A 140 V burning voltage gives about 4.08 mA through 14.7 kΩ and roughly 3.94 mA through the lit tube after the 940 kΩ pull-down. At 25% duty that averages about 0.99 mA before blanking. The passport's 50 Hz half-wave specification does not validate four-way scanning. Check strike reliability, brightness, digit coverage and ghosting at the restored voltage.
- **Radio.** Compare MSF reception with the flyback disabled and with the display scanning in the intended enclosure. Check the antenna position before machining the case.

