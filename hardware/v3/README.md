# Nixie clock v3: single board, multiplexed K155ID1 display

Status: **schematic complete, PCB placed (96 × 63 mm, parts on both sides, 4× M3), not routed yet.**
ERC: 0 errors / 0 warnings. DRC: no errors; silkscreen warnings and two missing LCSC fields (on C25/C26)
are open until the final cleanup pass before routing. 99 footprints + 4 board-only holes.

v3 is [v2](../v2/README.md) with a different display driver. v2 drove each tube statically with
5× 74HC595 + 40× MMBTA42 + 40 base resistors (90 parts). v3 **multiplexes** the tubes: one K155ID1
(in a DIP socket, from stock) drives the cathodes of all four tubes, and four high-side switches pick
which tube is lit. The display goes from 90 parts to 30, and the board from 115 × 87 mm to 96 × 63 mm
(bulky hand-soldered parts on the back). The HV supply runs at **200 V**, as the IN-12A datasheet
recommends, with a drain snubber and a split feedback divider.

Case: a walnut block with brass feet and the MSF antenna inside, designed in FreeCAD; see [case/README.md](case/README.md).

## Sheets

| Sheet | Contents |
|---|---|
| `power.kicad_sch` | USB-C input (polyfuse, TVS, CC pull-downs) and the 5 V → 200 V LT3757 flyback with drain RC snubber and local VIN/INTVCC bypass |
| `signal.kicad_sch` | CH340C USB serial, ATmega328P with crystal, MSF receiver connector, LED and ISP header, PCF8563 RTC, the K155ID1 cathode driver, four anode switches and the four IN-12A tubes |

Between the sheets: `USB_DP`, `USB_DM` and `HV_EN` (global labels), plus `+5V`, `GND` and `+200V` (power symbols).

## What changed from v2 and why

| Area | v2 | v3 | Why |
|---|---|---|---|
| Display drive | Static: 5× 74HC595 + 40× MMBTA42 + 40 base resistors, 3 MCU pins | Multiplexed: 1× K155ID1 for all cathodes + 4 anode switches (MMBTA42 + MMBTA92 + 3 resistors, plus 10k + 4.7k anode resistors, per tube), 8 MCU pins | 30 parts instead of 90; one through-hole IC in a socket; 10 cathode nets instead of 40 |
| HV | 180.8 V | **200 V** (R7 + R41 = 2× 510k, R8 = 220k, R9 = 10k) | The IN-12A datasheet asks for ≥ 200 V; more strike margin, which matters when each tube strikes ~100 times a second |
| Anode resistors | 10 kΩ + 2 kΩ per tube (~2.5–3.3 mA continuous) | 10 kΩ + 4.7 kΩ per tube (~4 mA peak, ~1 mA average) | One tube is lit at a time; see "Tube current and lifetime" |
| Flyback | No snubber; single 1 MΩ top resistor | 22 Ω + 220 pF snubber on Q1 drain; top resistor split in two | As in the LT3757 datasheet's own 350 V flyback (p.32) |
| HV load | ~12 mA (all four tubes lit) | ~5 mA (one tube + anode-switch drive + divider) | Lighter load on the flyback and on USB |
| Dimming | Not possible (`~OE` tied low) | Free: shorten each tube's on-time | Night dimming without blanking |
| MCU pins | PB3/PB5/PB2 shift registers, PB0 chain loop-back | PB0–PB3 BCD to the K155ID1, PD2/PD3/PD4/PD6 anodes | See the pin map below |
| Board | 115 × 87 mm, all parts on top, USB-C on the bottom edge | 96 × 63 mm, hand-soldered parts on the back, USB-C on the left edge, HV area outlined on the silkscreen | 40% less area; see Layout |
| Signal sheet | A1 | A2 | Smaller display section |

## How the display works

```
                 +200 V
                   │
  AN1 ──► [anode switch 1] ── 4.7k ── 10k ── anode, tube N1 (hours tens)
  AN2 ──► [anode switch 2] ── 4.7k ── 10k ── anode, tube N2
  AN3 ──► [anode switch 3] ── 4.7k ── 10k ── anode, tube N3
  AN4 ──► [anode switch 4] ── 4.7k ── 10k ── anode, tube N4 (minutes units)

  Cathode "0" of all four tubes on net K0, "1" on K1, … "9" on K9
                   │ (10 shared lines)
             ┌─────┴─────┐
  BCD_A–D ──►│  K155ID1  │  BCD > 9 turns every output off (blank)
             └───────────┘
```

The firmware lights one tube at a time and steps through the four tubes about 100 times a second,
so all four look steadily lit. The K155ID1 picks the digit, and the anode switches pick the tube. Only the tube
whose anode is switched on conducts, even though its cathodes are shared with the other three.

**Anode switch (one per tube).** Q2–Q5 (MMBTA42) with a 4.7 kΩ emitter resistor (R21–R24) sink a fixed
(5 V − 0.7 V) / 4.7 kΩ ≈ 0.9 mA when the MCU pin is high. That current flows through 100 kΩ (R25–R28)
out of the base of Q6–Q9 (MMBTA92, 300 V PNP), which turns on and connects +200 V to the tube through
10 kΩ (R33–R36) + 4.7 kΩ (R37–R40). 100 kΩ from base to emitter (R29–R32) holds the PNP off otherwise.

| Quantity | Value | Note |
|---|---|---|
| Sink current | ≈ 0.9 mA | Set by the 4.7 kΩ emitter resistor, independent of the HV |
| PNP base drive | ≈ 0.9 mA | Forced β ≈ 4.5 at 4 mA: saturated |
| Drop across R25–R28 | ≈ 90 V, 80 mW while on | 1206 is rated 200 V / 250 mW |
| MMBTA42 V<sub>CE</sub> / power while on | ≈ 105 V / 95 mW | 300 V / 350 mW part (C20069138); ~25 mW average |
| Tube current | (200 V − ~140 V) / 14.7 kΩ ≈ 4.1 mA peak | ~1 mA average per tube at ¼ duty |

**Why it fails safe.**
- While the MCU is in reset (power-up, programming, DTR auto-reset), its pins float. The K155ID1's TTL
  inputs then read high (BCD 15 = blank), the MMBTA42 bases float (anodes off), and `HV_EN` is pulled
  low (HV off).
- The K155ID1 outputs are rated 60 V with internal clamping, so the off cathodes of the lit tube
  are handled exactly as on v1.

## Tube current and lifetime

**IN-12A current limits** (datasheet): 2–3.5 mA for DC drive; **1–2 mA average** for pulsed drive.

| Case | Current | |
|---|---|---|
| Normal multiplex | (200 V − V<sub>m</sub>) / 14.7 kΩ = 3.4–4.8 mA peak for V<sub>m</sub> = 150–130 V; 0.85–1.2 mA average | Peak above the DC range, so the glow covers the whole digit; average in the lower half of the pulsed range, for long life |
| Tube stuck on (firmware hang) | ~4.1 mA DC | ~15% over the 3.5 mA DC maximum: shortens life, doesn't kill quickly. The watchdog blanks it |

What keeps the tubes healthy, in hardware and firmware:
- **Peak current high enough for full coverage, average low.** Partial glow (too little current) is
  what starts cathode poisoning; too much average current sputters the cathodes. 14.7 kΩ at 200 V sits
  between the two.
- **Blank between tubes** (~100–200 µs with BCD 15 and all anodes off). Without it the previous digit
  glows faintly on the next tube, which sputters cathodes that should be dark.
- **Anti-poisoning cycle:** run every digit of every tube regularly (the v1 firmware's hourly
  slot-machine cycle). Digits that rarely light (like the hours tens 3–9) poison first.
- **Night dimming or HV off** (`HV_EN` low) when nobody is looking.
- **Watchdog**, so a hang can't leave one tube on at DC.

If the tubes look too dim on the first board, 10k + 2k (12 kΩ, 5 mA peak, both basic parts) is the next
step, but a stuck tube then runs ~40% over its DC rating.

## HV supply (200 V)

The flyback is v1's LT3757 + DA2032 (1:10, 10 µH) circuit. Checked against the LT3757 datasheet (Rev. H):

| Item | Value | Datasheet |
|---|---|---|
| Output | 1.6 V × (1 + 1240k / 10k) = 200.0 V (196–204 V from the FBX tolerance) | V<sub>OUT</sub> = 1.6 V (1 + R2/R1), FBX 1.569–1.631 V (p.3, p.12) |
| Divider | R41 510k + R7 510k (0805, ~82 V each of 150 V) + R8 220k (0603, 35 V of 75 V) over R9 10k | R1 ≤ ~158k for < 1% error from the FBX current (p.12) |
| FBX overvoltage lockout | +8% → about 216 V | p.9 |
| Operating mode | ~1 W load: discontinuous, ~1.5 A peak primary, ~30% duty, 0.7 µs reset | DCM has no right-half-plane zero, so compensation is easy (p.17) |
| Compensation | 10k + 22 nF, 100 pF parallel (v1 values) | 5–50k, 470 pF–22 nF, 10–100 pF (p.13); the datasheet's 350 V flyback uses 6.8k / 22 nF / 100 pF (p.32) |
| VIN/INTVCC bypass | C25 10 µF 0805 + C26 100 nF 0603 at pins 10/8, C25's ground pad next to the exposed pad | INTVCC "must be bypassed with a minimum of 4.7 µF … placed close to pin"; VIN ≥ 0.22 µF close to the pin (p.7, p.10). The gate driver draws ~1 A pulses at each switching edge |
| Snubber | R42 22 Ω + C24 220 pF C0G 630 V from Q1 drain to GND | Same values as p.32. R ≈ √(L<sub>leak</sub>/C<sub>drain</sub>) = √(0.15 µH / ~300 pF) ≈ 22 Ω; loss ≈ C·V²·f ≈ 14 mW |
| Stresses | Q1 drain ~25 V + spike (100 V part); D2 ~250 V reverse (600 V); C9/C10 200 V (250 V) | |

Splitting the top resistor halves each resistor's voltage stress (R7 was at 80% of its rating). It does
**not** protect against an open divider: if any top resistor opens, FBX reads 0 V and the converter
drives the output up until something fails. A TVS clamp on +200V would be the fix if that ever matters.

**First-board checks:** scope Q1's drain (ringing after turn-off, peak well under 100 V) and +200V while the
display multiplexes (droop at each tube switch should be a few volts at most; add HV capacitance if not).

## Architectural decisions

Goal: a clock that sets itself from MSF with no buttons, is cheap to have assembled, can be built by hand,
and recovers on its own. Each decision lists the options considered and why they were rejected. Decisions
unchanged from v2 are repeated here so this file stands on its own.

### System

| Decision | Considered instead | Why |
|---|---|---|
| **Time source: MSF radio, no buttons.** The RTC keeps time; MSF only corrects it | ESP32-C3 + Wi-Fi NTP | MSF has no setup and no Wi-Fi credentials. NTP stays an option if reception is poor where the clock lives |
| **Keep the v1 LT3757 + DA2032 flyback** (setpoint, snubber, divider and input caps changed) | MC34063 / UC3843 boost with a plain inductor (≈ $6–10 cheaper) | 5 V → 200 V is the hardest part of the design and the v1 supply is proven. The parts are already owned |
| **Keep ATmega328P at 16 MHz** | ATmega32U4, RP2040, CH32V003 | The firmware (MSF decoder, sync logic) already runs on it |
| **One board** | Keep the two v1 boards | Removes the 16-pin header and jumpers, gives one ground and one USB-C |

### Subsystems

| Decision | Considered instead | Why |
|---|---|---|
| **Display: multiplexed, 1× K155ID1 (socketed) + 4 anode switches** | v2's static 5× 74HC595 + 40× MMBTA42; multiplexed with 2× 74HC595 + 10 cathode NPNs; static 4× K155ID1 + 2× 74HC595; 2× HV5622 | Fewest parts and the easiest hand build, using K155ID1s already owned. The v2 drivers took 90 of 162 parts and most of the board. Static K155ID1 needs four obsolete chips. HV5622 costs ~$12–15 |
| **K155ID1 in a DIP-16 socket** | Soldered directly | Obsolete part from stock: easy to swap, and it goes in after the HV section has been tested |
| **Anode switch: MMBTA42 current sink (4.7 kΩ emitter) + MMBTA92, 100 kΩ / 100 kΩ** | Saturated NPN with a collector resistor; HV-rated level shifter IC | Drive current set by the emitter resistor, not by the HV; low dissipation; all JLCPCB basic/preferred parts |
| **200 V supply with 10k + 4.7k (14.7 kΩ) anode resistors** | 180.8 V / 10k; 200 V / 12k or 10k | ≥ 200 V per the IN-12A datasheet; ~1 mA average (long life), ~4 mA if stuck on. No basic 15k 1206 exists; two 1206 parts also split the dissipation |
| **Drain snubber 22 Ω + 220 pF C0G 630 V** | No snubber (v1/v2) | Damps leakage ringing: less EMI near the MSF receiver, less stress on Q1. The cap is hand-soldered from LCSC (no 100 V+ cap is a JLCPCB basic part) |
| **Top divider resistor split, 2× 510k 0805** | Single 1M 1206 at 80% of its voltage rating | Half the voltage stress per resistor, as in the datasheet's 350 V design |
| **BCD on PB0–PB3, anodes on PD2/PD3/PD4/PD6** | Avoid the ISP pins entirely | One port write sets the digit. PB3 doubles as MOSI; ISP still works because the MCU is in reset and HV is off |
| **RTC: PCF8563 + crystal + 0.22 F supercap** | DS3231 chip; DS3231 module on a header; no RTC | Time is right straight after a power cut, with no coin cell to replace. MSF corrects the drift daily |
| **Supercap charged through 1N4148W + 1 kΩ** | Schottky (B5819W) | A Schottky's reverse leakage would empty the supercap in about a day |
| **HV switched by the MCU (`HV_EN` → `SHDN`, 100 kΩ pull-down)** | Slide switch | HV stays off until the firmware runs. Allows night-off, which also gives the receiver quiet conditions to sync |
| **MSF receiver off-board on J3** with RC-filtered 5 V, series 1 kΩ and PDN | Receiver on the board (v1) | The ferrite antenna needs distance from the 100 kHz flyback. PDN lets the firmware power-cycle a hung receiver |
| **CH340C + DTR auto-reset on the same USB-C, plus 2×3 ISP header** | ISP-only; native-USB MCU | Normal Arduino upload through the case. ISP burns Optiboot once and is there for recovery |
| **USB-C: 16-pin, 5.1 kΩ CC pull-downs, 1.1 A polyfuse, SMBJ6.5CA** | v1 6-pin with CC open | v1 gets no power from C-to-C cables or USB-C chargers |
| **MCU pins 3/6 tied to GND/VCC** | Leave unconnected (328PB pinout) | Required for a 328P; a 328PB still works |

### Manufacturing

| Decision | Considered instead | Why |
|---|---|---|
| **JLCPCB economic PCBA, 5 PCBs with 2 assembled; only basic or preferred parts placed by JLCPCB** | Let JLCPCB place everything | Each extended part type costs $3 per order. MMBTA92 (C20069146), 510k 0805 (C17733) and the ATmega are preferred parts, so v3 has no extended fees |
| **Hand-solder the expensive or extended parts** (K155ID1 socket, LT3757, DA2032, IRLR3110Z, RFN1LAM6S, sense resistor, 250 V caps from stock; USB-C, CH340C, PCF8563, polyfuse, snubber cap from LCSC) | JLCPCB assembles them | Parts already owned; no extended fees |
| **JLCPCB parts on the top only; hand-soldered parts on either side** | Everything on top (v2, 115 × 87 mm) | Economic PCBA assembles the top only; the hand-soldered parts are fitted by hand anyway, so putting the bulky ones on the back costs nothing in assembly fees |
| **Mounting standoffs taller than the back-side parts** | — | T1 is the tallest part on the back: check its height and the supercap's before choosing standoffs |
| **Hand-solder footprints** (`_HandSolder` pads) | Standard pads | Many parts are hand-fitted or reworked; the whole board can be built by hand if needed |

### Layout (placement)

| Decision | Why |
|---|---|
| **96 × 63 mm, tubes along the top, centred left-right, 20.3 mm pitch with a 25.4 mm gap between hours and minutes** | The tube row with the corner holes sets the width; everything else fits under the tubes on two sides |
| **JLCPCB-assembled parts on the top; hand-soldered parts on the back only where that saves space** | T1, C21 (supercap), R10, U4 (PCF8563), J1 (USB-C) and F1 are on the back; that took the board from 115 × 78 to 96 × 63 mm. The other hand-soldered parts are on the top. Sides can still change during routing |
| **Each tube's anode switch directly under it**: columns of emitter resistor + MMBTA42; base-emitter + collector resistor; 10k + 4.7k + MMBTA92 | Short HV anode path from the anode pin straight down the third column |
| **K155ID1 socket standing vertically in the gap between hours and minutes**, C23 below it | Middle of the cathode bus: the 10 cathode nets reach the two left and two right tubes equally |
| **Flyback in the bottom-left; MSF connector J3 in the top-right corner beside N4** | Maximum distance between the noise source and the receiver lead |
| **T1 on the back with its drain pins under Q1's tab; Q1, U2 and their passives on the top** | Q1's gate and source leads face away from T1, so Q1 and U2 stay on top: the gate trace is ~6 mm, as on v2. The drain joins T1 through vias beside the tab |
| **Snubber R42 + C24 beside Q1's tab, over T1's drain pins** | Shortest loop from the drain node to ground |
| **Input caps C11–C14 on the top, directly over T1's +5V pins**; sense resistor R10 on the back under Q1's source lead | The primary loop closes through the board, over the transformer, instead of around it |
| **D2, C9, C10 and TP1 on the top, over T1's secondary pin** | Short secondary loop through a via; +200 V goes up to the anode switches |
| **C25 (10 µF) directly below U2, C26 (100 nF) at its left edge** | VIN/INTVCC bypass with the shortest loop to the exposed-pad ground |
| **Divider R41 → R7 → R8 → R9 in a row ending at U2's FBX pin** | High-impedance FBX node stays short; the 200 V end points away from the IC |
| **USB-C on the back at the left edge, beside N1; polyfuse on the back next to it; TVS and CC resistors on the top above it** | The cable plugs in from the left side, next to the power section |
| **CH340C on the top at the bottom-centre, C1 at its VCC pin and C2 at its V3 pin** | Between the USB-C and the MCU; USB D+/D− run ~55 mm from J1 |
| **RTC: PCF8563 and supercap on the back; crystal, pull-ups, diode and resistor on the top** | The supercap sits between the N3 and N4 anode switches, its pins clear of both |
| **16 MHz crystal on the top just below the MCU; ISP header on the top at the right edge** | Short crystal traces |
| **HV area outlined on the top silkscreen** ("HV 200V"): from the top edge around the tubes, anode switches and K155ID1 socket, and a box round D2/C9/C10/TP1 | Shows where 200 V is present; J3, USB-C and the logic are outside |

Silkscreen: reference designators are 1.0 mm, upright, beside their parts and clear of pads, other
silkscreen and the board edge. The parts moved since the last cleanup pass need another pass. T1's footprint
outline was moved inside its pads.

Routing still to apply: an HV net class for `+200V`, the four anode nets and the PNP base/collector
nets (≥ 1.5 mm clearance where space allows, at least 0.6 mm), a cathode net class for `K0`–`K9`
(they see up to ~60 V, the K155ID1's clamp), and a GND pour.

## How v3 was generated

- **Schematic:** written by `tools/build_sch.py` (a copy of the v2 generator with the new display
  section). `tools/draw.py` reuses each symbol's UUID from the sheet it replaces (matched by
  reference), so a rerun keeps the schematic ↔ PCB links. See [tools/README.md](tools/README.md).
- **PCB:** built once by `tools/mkpcb.py` from the netlist, then placed with Konnect
  (`flip_component`, `set_component_placements`, `set_board_size`, `update_pcb_from_schematic`,
  `import_svg_logo`, live in KiCad). Konnect can't move reference text or copy custom fields, so those
  were done with KiCad's own Python while KiCad was closed: LCSC/MPN/Source/Description synced from the
  netlist, reference designators placed clear of everything, the HV outline drawn as line segments,
  the back-side label mirrored. U5's first position was also set that way (Konnect's file mode refuses
  its DIP-socket footprint).
- **K155ID1 symbol:** in `nixie_v3.kicad_sym`; pinout as SN74141 / v1 (A=3, B=6, C=7, D=4, VCC=5, GND=12).

Don't rerun `mkpcb.py`: it rebuilds the board from scratch and throws away the placement.

## MCU pin map (ATmega328P, for the firmware)

| Pin | Function | Pin | Function |
|---|---|---|---|
| PB0 | `BCD_A` → K155ID1 A (pin 3) | PD2 | `AN1` → anode switch, tube N1 (hours tens) |
| PB1 | `BCD_B` → K155ID1 B (pin 6) | PD3 | `AN2` → tube N2 (hours units) |
| PB2 | `BCD_C` → K155ID1 C (pin 7) | PD4 | `AN3` → tube N3 (minutes tens) |
| PB3 (MOSI) | `BCD_D` → K155ID1 D (pin 4); also ISP MOSI | PD6 | `AN4` → tube N4 (minutes units) |
| PB4 (MISO) | ISP only | PB5 (SCK) | ISP only |
| PC2 | MSF /OUT in (via R19 1 kΩ) | PC3 | MSF PDN out (R20 100 kΩ pull-down = receiver on) |
| PC4/PC5 | SDA/SCL → PCF8563 (address 0x51) | PD5 | `HV_EN` → LT3757 SHDN (high = HV on) |
| PD7 | Status LED (R13 1 kΩ) | PD0/PD1 | UART ↔ CH340C |
| PC6 | RESET (R12 pull-up, DTR auto-reset, ISP) | PB6/PB7 | 16 MHz crystal |

Free pins: PC0, PC1, ADC6, ADC7 (e.g. a light sensor for automatic dimming).

### MSF receiver wiring (J3 → Canaduino V3 module)

The module is the Canaduino 60 kHz receiver **V3** (6-pin: VCC, AON, PDN, OUT, /OUT, GND; the one on the v1
signal board). On the V3, PDN low = receiver on, high = power-down, which matches R20 (100 kΩ pull-down) and
PC3. The V4 module is different: its EN pin has the opposite polarity, so it would need the firmware and
R20 changed.

| J3 pin | Signal | Module pin |
|---|---|---|
| 1 | +5 V, RC-filtered (R18 100 Ω + C22 22 µF) | 1 VCC (3–15 V) |
| 2 | GND | 6 GND |
| 3 | /OUT → PC2 through R19 1 kΩ (high while the carrier is off) | 5 /OUT |
| 4 | PDN ← PC3, R20 100 kΩ pull-down | 3 PDN |
| — | not connected (AGC on) | 2 AON, 4 OUT |

## Firmware notes

- **Multiplex in a timer interrupt** every ~2.5 ms (≈ 100 Hz per tube). In each tick:
  1. Drive all `AN` pins low.
  2. Set BCD 15 (blank).
  3. Wait ~100–200 µs, so the previous digit does not ghost onto the next tube.
  4. Write the next tube's digit: `PORTB = (PORTB & 0xF0) | digit`.
  5. Drive that tube's `AN` pin high.

  The handler takes a few microseconds and does not disturb the MSF pin-change decoder.
- **Dimming:** turn the anode off early within the tick (e.g. after 0.5 ms instead of 2.5 ms).
- **Start-up order:** all `AN` low and BCD 15 first, then raise `HV_EN`.
- **Enable the watchdog** and kick it from `loop()`, not from the multiplex interrupt, so a hang can't
  leave one tube lit at DC.
- **Tube care:** keep the hourly anti-poisoning cycle; blank or dim at night.
- Also needed (as for v2): the PCF8563 driver (disable CLKOUT, which defaults to 32.768 kHz), the LED on
  PD7 and receiver PDN power-cycling. The v1 firmware's BCD output maps directly onto the K155ID1.

## Bill of materials and ordering

Plan: order **5 PCBs from JLCPCB with 2 assembled** (economic PCBA). `bom-v3.csv` is grouped by the
**Source** field on every part (96 BOM parts, v2 had 159):

- **JLCPCB assembles (no extended-part fees):** 74 parts: passives as *basic* parts, 32.768 kHz crystal, TVS,
  1N4148W, LED; MMBTA42, MMBTA92, 510k 0805 and ATmega328P (*preferred*). About **$3.60 of parts per board**
  for 2 boards (v2: $5.20).
- **You hand-solder, bought from LCSC (same C-numbers, ship with the JLCPCB order):** USB-C TYPE-C-31-M-12
  (C165948), CH340C (C84681), PCF8563T (C22396389), 1.1 A polyfuse (C126818), snubber cap 220 pF C0G 630 V
  1206 (C76654). About $1.20 per board.
- **You hand-solder from stock:** K155ID1 (in its socket), LT3757, DA2032, IRLR3110Z, RFN1LAM6S, 20 mΩ sense,
  2× 220 nF/250 V, 140 kΩ (RT), 16 MHz HC-49S crystal, 4-pin MSF header.
- **Bought separately:** DIP-16 IC socket (7.62 mm row spacing; JLCPCB doesn't stock sockets), IN-12A ×4,
  Eaton KR-5R5V224-R supercap (0.22 F 5.5 V, 5 mm pitch; RS 180-4260, Farnell 2909048), 2×3 ISP pin header,
  Canaduino MSF receiver module.

Only parts whose Source starts with "JLCPCB" go into the JLCPCB BOM/placement files.
Every part has `LCSC`, `MPN` and `Source` fields in the schematic and on its footprint (hidden on the PCB).

## Not done yet / to decide

1. **PCB routing**, with the net classes listed under Layout and a GND pour.
2. **Firmware changes for v3:** the multiplex interrupt above, `HV_EN` and the start-up order, PCF8563 driver,
   LED on PD7, receiver PDN power-cycling, watchdog.
3. **First-board measurements:** tube brightness at ~4 mA peak; Q1 drain ringing; +200V droop while multiplexing.
4. **Supercap footprint:** `CP_Radial_D12.5mm_P5.00mm` fits common 11.5 mm coin supercaps with
   5.0/5.08 mm pitch. Check against the part you buy.
