# Nixie clock v4

[KiCad 10 project](nixie-v4.kicad_pro) · [PCB](nixie-v4.kicad_pcb) · [BOM](bom-v4.csv) · [Full-size tube fit sheet](tube-fit.pdf)

**Routed prototype, untested on hardware.** The two-layer PCB combines USB-C power and serial programming, an LT3757 flyback, four multiplexed IN-12A tubes, an ATmega328P, a PCF8563 with supercapacitor backup and the Canaduino V3 receiver from v1.

**Keep the v1 sketch off this board.** It writes display data to PD4, which controls the 200 V supply here. The matching multiplex firmware and the new case are still outstanding.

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

The dimensions use figure 1 in the 1988 IN-12A/IN-12B passport, PDF page 3. Print [tube-fit.pdf](tube-fit.pdf) at 100% and check the scale bar. Allow for socket alignment and tube tilt. Fit 11 sockets per IN-12A in the 1.7 mm holes and leave the decimal point hole empty. Check that the sockets hold the glass above the low components under its edges, especially R43, R44 and R46. The v3 wooden case has different windows, mounting holes and USB cutout.

**USB-C fit.** J1 opens through the rear panel. Centre the opening on the cross in the fit sheet and allow room for the cable housing below it. Check the [15 mm SHOU HAN C32713014](https://www.lcsc.com/product-detail/C32713014.html) against the footprint and case before cutting wood. The footprint has no holes for the two plastic locating pegs. Trim the pegs before fitting and use paste and hot air for the hidden contacts.

## Design review and changes

The starting point was the hand-routed v3 layout from [the v3 routing spec](https://github.com/tokgozfurkan/nixie/blob/123ee50/hardware/v3/tools/relayout/spec_r.json) at `123ee50`. The main v3 PCB at that commit had 27 unconnected items. Rebuilding the alternate layout left a split ground, an incomplete thermal connection at C20 and 21 differences from the schematic. V4 is a standalone KiCad project. Edit these sheets and board directly. The v3 generators target v3.

- Kept the socketed K155ID1, four anode switches, split feedback divider, HV shutdown pull-down, removable R51 link and separate voltage sampling divider. One decoder saves parts and the trade-off is timed scanning and blanking in firmware.
- Rerouted the 5 V feed beside U5 and the transformer secondary connection at D2 to open a continuous ground path. Added ground stitching, moved the via off C20 and trimmed the unused 5 V stub. Retained the v3 clearance rules including the intra-footprint exceptions for Q2–Q9 and T1. Review those exceptions before ordering. See the [LT3757 layout guidance, p. 26](https://www.analog.com/media/en/technical-documentation/data-sheets/lt3757-3757a.pdf#page=26).
- Moved U5 3.4 mm towards the tubes to clear the bottom centre for J1. Moved U1 towards J1 and rerouted the USB data pair and fused supply within the original v4 outline.
- Moved C15 and C17 to the back next to U3's supply vias and C23 beside U5 pin 5. C16 and C28 remain on the front at AVCC and AREF.
- Matched the smaller packages and the rear SMD ISP header to the schematic and BOM. D3 is now on PD7, freeing the ISP MISO line. The old TP6 is gone.

## Assembly and checks

The BOM has 109 parts. Only the 82 references with a Source starting with `JLCPCB` go in the top-side assembly order. Hand-fit the rest, including the three rear 0603 capacitors. R51 is a hand-fitted link. The v3 power stage retains vias in hand-soldered pads at Q1, R10 and T1. Inspect these joints and the U2 exposed ground pad. Confirm the SMD lead span of J2 (C32713283), actual 10 mm supercap pitch and USB connector fit against the purchased parts. Part choices use the local parts catalogue. Check availability before ordering.

Run `python hardware/archive/v4/check.py` from the repo with KiCad 10 installed. It checks ERC, refilled DRC and schematic parity at all severities, 114 netlist components (including five test points), critical connections, BOM agreement and factory placements. Four board-only mounting holes bring the PCB to 118 footprints.

## Firmware connections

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

Both the BCD inputs and decoder outputs are permuted. For digits 0 through 9, the BCD codes are `3 0 8 7 1 6 5 4 2 9`. The corresponding low nibbles of PORTB are `A 0 4 B 8 3 9 1 2 C` in hex. Preserve the upper nibble. Blank all anodes between digits. Initialise with anodes off, HV disabled and BCD blank. Include a watchdog and fault shutdown in the new firmware.

## Open validation

- **USB-C.** Check cable clearance in the case, then verify power, CH340C enumeration and serial communication in both plug orientations.
- **High voltage.** TP1 measures the converter side of R51. With the link absent the feedback divider remains connected and ADC6 cannot see the converter output. A zero ADC reading does not establish that the supply is discharged. Treat the board as live until the voltage is verified. Check startup overshoot, drain ringing, load regulation and shutdown on the prototype.
- **Tube current.** The 14.7 kΩ path gives about 4.1 mA before the anode pull-down at an assumed 140 V burning voltage and 200 V supply. The passport's 1–2 mA average specification applies to 50 Hz half-wave drive. It does not validate the proposed four-way scan. Measure current, brightness, full digit coverage and ghosting before finalising timing or resistance.
- **Radio.** Compare MSF reception with the flyback disabled and with the display scanning in the intended enclosure. Check the antenna position before machining the case.

