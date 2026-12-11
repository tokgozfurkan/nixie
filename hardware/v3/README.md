# Nixie clock v3: single board, multiplexed K155ID1 display

Status: **schematic complete, PCB placed (96 × 63 mm, parts on both sides, 4× M3), not routed yet.**
ERC: 0 errors / 0 warnings. Schematic ↔ PCB parity: 0 issues (90 footprints + 4 board-only holes, 97 nets).

v3 is [v2](../v2/README.md) with a different display driver. v2 drove each tube statically with
5× 74HC595 + 40× MMBTA42 + 40 base resistors (90 parts). v3 **multiplexes** the tubes: one K155ID1
(in a DIP socket, from stock) drives the cathodes of all four tubes, and four high-side switches pick
which tube is lit. The display goes from 90 parts to 26, and the board from 115 × 87 mm to 96 × 63 mm (bulky hand-soldered parts moved to the back). Everything
else (USB-C, flyback, MCU, RTC, MSF connector) is the v2 circuit.

## Sheets

| Sheet | Contents |
|---|---|
| `power.kicad_sch` | USB-C input (polyfuse, TVS, CC pull-downs) and the 5 V → 180.8 V LT3757 flyback (unchanged from v2) |
| `signal.kicad_sch` | CH340C USB serial, ATmega328P with crystal, MSF receiver connector, LED and ISP header, PCF8563 RTC, the K155ID1 cathode driver, four anode switches and the four IN-12A tubes |

Between the sheets: `USB_DP`, `USB_DM` and `HV_EN` (global labels), plus `+5V`, `GND` and `+170V` (power symbols).

## What changed from v2 and why

| Area | v2 | v3 | Why |
|---|---|---|---|
| Display drive | Static: 5× 74HC595 + 40× MMBTA42 + 40 base resistors, 3 MCU pins | Multiplexed: 1× K155ID1 for all cathodes + 4 anode switches (MMBTA42 + MMBTA92 + 3 resistors each), 8 MCU pins | 26 parts instead of 90; one through-hole IC in a socket; 10 cathode nets instead of 40 |
| Anode resistors | 10 kΩ + 2 kΩ per tube (~2.5–3.3 mA continuous) | 10 kΩ per tube (~4 mA peak, ~1 mA average) | One tube is lit at a time, so each runs at a higher peak current for a quarter of the time |
| HV load | ~12 mA (all four tubes lit) | ~4 mA (one tube lit) | Lighter load on the flyback and on USB |
| Dimming | Not possible (`~OE` tied low) | Free: shorten each tube's on-time | Night dimming without blanking |
| MCU pins | PB3/PB5/PB2 shift registers, PB0 chain loop-back | PB0–PB3 BCD to the K155ID1, PD2/PD3/PD4/PD6 anodes | See the pin map below |
| Board | 115 × 87 mm, all parts on top | 96 × 63 mm, hand-soldered parts on the back | 40% less area; see Layout |
| Signal sheet | A1 | A2 | Smaller display section |

## How the display works

```
                 +170 V
                   │
  AN1 ──► [anode switch 1] ── 10k ── anode, tube N1 (hours tens)
  AN2 ──► [anode switch 2] ── 10k ── anode, tube N2
  AN3 ──► [anode switch 3] ── 10k ── anode, tube N3
  AN4 ──► [anode switch 4] ── 10k ── anode, tube N4 (minutes units)

  Cathode "0" of all four tubes on net K0, "1" on K1, … "9" on K9
                   │ (10 shared lines)
             ┌─────┴─────┐
  BCD_A–D ──►│  K155ID1  │  BCD > 9 turns every output off (blank)
             └───────────┘
```

The firmware lights one tube at a time and steps through the four tubes about 100 times a second,
so all four look steadily lit. The K155ID1 picks the digit, and the anode switches pick the tube. Only the tube
whose anode is switched on conducts, even though its cathodes are shared with the other three.

**Anode switch (one per tube).** Q2–Q5 (MMBTA42) with a 4.7 kΩ emitter resistor sink a fixed
(5 V − 0.7 V) / 4.7 kΩ ≈ 0.9 mA when the MCU pin is high. That current flows through 100 kΩ (R25–R28)
out of the base of Q6–Q9 (MMBTA92, 300 V PNP), which turns on and connects +170 V to the tube through
its 10 kΩ anode resistor (R33–R36). 100 kΩ from base to emitter (R29–R32) holds the PNP off otherwise.

| Quantity | Value | Note |
|---|---|---|
| Sink current | ≈ 0.9 mA | Set by the 4.7 kΩ emitter resistor, independent of the HV |
| PNP base drive | ≈ 0.9 mA | Forced β ≈ 4.5 at 4 mA: saturated |
| Drop across R25–R28 | ≈ 90 V, 80 mW while on | 1206 is rated 200 V / 250 mW |
| MMBTA42 V<sub>CE</sub> / power while on | ≈ 86 V / 80 mW | 300 V / 350 mW part (C20069138); ~20 mW average |
| Tube current | (180.8 V − ~140 V) / 10 kΩ ≈ 4 mA peak | ~1 mA average per tube at ¼ duty |

**IN-12A current limits** (datasheet): 2–3.5 mA for DC drive; **1–2 mA average** for pulsed drive.
Multiplexed at ¼ duty, v3 runs ~1 mA average, inside the pulsed range. The peak depends on the tube's
maintaining voltage (≤ 150 V, typically 130–150 V): (180.8 V − V<sub>m</sub>) / 10 kΩ ≈ 3–5 mA, so
~0.75–1.25 mA average. Cathodes settle in ~80 µs, well inside a 2.5 ms slot.

If a switch is stuck on (firmware hang), the transistors and resistors stay within their ratings, but that
tube runs at ~4 mA DC, about 15% over its 3.5 mA DC maximum. That shortens tube life but doesn't kill it
quickly. **Enable the watchdog** so a hang blanks the display. If the tubes are too dim, 6.8–8.2 kΩ
anode resistors give 1.5–2 mA average (still in spec), but a stuck tube then runs at 5–6 mA, so the
watchdog becomes essential. Measure on the first board.

**Why it fails safe.**
- While the MCU is in reset (power-up, programming, DTR auto-reset), its pins float. The K155ID1's TTL
  inputs then read high (BCD 15 = blank), the MMBTA42 bases float (anodes off), and `HV_EN` is pulled
  low (HV off).
- The K155ID1 outputs are rated 60 V with internal clamping, so the off cathodes of the lit tube
  are handled exactly as on v1.

## Architectural decisions

Goal: a clock that sets itself from MSF with no buttons, is cheap to have assembled, can be built by hand,
and recovers on its own. Each decision lists the options considered and why they were rejected. Decisions
unchanged from v2 are repeated here so this file stands on its own.

### System

| Decision | Considered instead | Why |
|---|---|---|
| **Time source: MSF radio, no buttons.** The RTC keeps time; MSF only corrects it | ESP32-C3 + Wi-Fi NTP | MSF has no setup and no Wi-Fi credentials. NTP stays an option if reception is poor where the clock lives |
| **Keep the v1 LT3757 + DA2032 flyback unchanged** (except the setpoint and input caps) | MC34063 / UC3843 boost with a plain inductor (≈ $6–10 cheaper) | 5 V → 180 V is the hardest part of the design and the v1 supply is proven. The parts are already owned |
| **Keep ATmega328P at 16 MHz** | ATmega32U4, RP2040, CH32V003 | The firmware (MSF decoder, sync logic) already runs on it |
| **One board** | Keep the two v1 boards | Removes the 16-pin header and jumpers, gives one ground and one USB-C |

### Subsystems

| Decision | Considered instead | Why |
|---|---|---|
| **Display: multiplexed, 1× K155ID1 (socketed) + 4 anode switches** | v2's static 5× 74HC595 + 40× MMBTA42; multiplexed with 2× 74HC595 + 10 cathode NPNs; static 4× K155ID1 + 2× 74HC595; 2× HV5622 | Fewest parts (26) and the easiest hand build, using K155ID1s already owned. The v2 drivers were the cheapest in parts (~$1.50) but took 90 of 162 parts and most of the board. The 2× 595 multiplex needs ~44 parts. Static K155ID1 needs four obsolete chips. HV5622 costs ~$12–15 |
| **K155ID1 in a DIP-16 socket** | Soldered directly | Obsolete part from stock: easy to swap, and it goes in after the HV section has been tested |
| **Anode switch: MMBTA42 current sink (4.7 kΩ emitter) + MMBTA92, 100 kΩ / 100 kΩ** | Saturated NPN with a collector resistor; HV-rated level shifter IC | Drive current set by the emitter resistor, not by the HV; low dissipation; all JLCPCB basic/preferred parts |
| **10 kΩ anode resistors (~4 mA peak, ~1 mA average)** | 6.8–8.2 kΩ (brighter, 5–6 mA peak) | Inside the IN-12A's 1–2 mA average pulsed rating. A tube left on by a hung MCU runs ~15% over the 3.5 mA DC maximum, not 50–70% over. 8.2 kΩ 1206 is an extended part |
| **BCD on PB0–PB3, anodes on PD2/PD3/PD4/PD6** | Avoid the ISP pins entirely | One port write sets the digit. PB3 doubles as MOSI; ISP still works because the MCU is in reset and HV is off |
| **RTC: PCF8563 + crystal + 0.22 F supercap** | DS3231 chip; DS3231 module on a header; no RTC | Time is right straight after a power cut, with no coin cell to replace. MSF corrects the drift daily |
| **Supercap charged through 1N4148W + 1 kΩ** | Schottky (B5819W) | A Schottky's reverse leakage would empty the supercap in about a day |
| **HV switched by the MCU (`HV_EN` → `SHDN`, 100 kΩ pull-down)** | Slide switch | HV stays off until the firmware runs. Allows night-off, which also gives the receiver quiet conditions to sync |
| **Fixed 180.8 V setpoint, single 1 MΩ + 120 kΩ / 10 kΩ chain** | Trimmer; 171.7 V; split top resistor | IN-12 needs up to ~170 V to strike, so 171.7 V had no margin. Retune by changing R8 |
| **MSF receiver off-board on J3** with RC-filtered 5 V, series 1 kΩ and PDN | Receiver on the board (v1) | The ferrite antenna needs distance from the 100 kHz flyback. PDN lets the firmware power-cycle a hung receiver |
| **CH340C + DTR auto-reset on the same USB-C, plus 2×3 ISP header** | ISP-only; native-USB MCU | Normal Arduino upload through the case. ISP burns Optiboot once and is there for recovery |
| **USB-C: 16-pin, 5.1 kΩ CC pull-downs, 1.1 A polyfuse, SMBJ6.5CA** | v1 6-pin with CC open | v1 gets no power from C-to-C cables or USB-C chargers |
| **MCU pins 3/6 tied to GND/VCC** | Leave unconnected (328PB pinout) | Required for a 328P; a 328PB still works |

### Manufacturing

| Decision | Considered instead | Why |
|---|---|---|
| **JLCPCB economic PCBA, 5 PCBs with 2 assembled; only basic or preferred parts placed by JLCPCB** | Let JLCPCB place everything | Each extended part type costs $3 per order. The MMBTA92 (C20069146) is a preferred part, so v3 still has no extended fees |
| **Hand-solder the expensive or extended parts** (K155ID1 socket, LT3757, DA2032, IRLR3110Z, RFN1LAM6S, sense resistor, 250 V caps from stock; USB-C, CH340C, PCF8563, polyfuse from LCSC) | JLCPCB assembles them | Parts already owned; no extended fees |
| **JLCPCB parts on the top only; hand-soldered parts on either side** | Everything on top (v2, 115 × 87 mm) | Economic PCBA assembles the top only; the hand-soldered parts are fitted by hand anyway, so putting the bulky ones on the back costs nothing in assembly fees |
| **Mounting standoffs taller than the back-side parts** | — | T1 is the tallest part on the back: check its height and the supercap's before choosing standoffs |
| **Hand-solder footprints** (`_HandSolder` pads) | Standard pads | Many parts are hand-fitted or reworked; the whole board can be built by hand if needed |

### Layout (placement)

| Decision | Why |
|---|---|
| **96 × 63 mm, tubes along the top at 20.3 mm pitch with a 25.4 mm gap between hours and minutes** | The tube row with the corner holes sets the width; everything else fits under the tubes on two sides |
| **JLCPCB-assembled parts on the top; bulky hand-soldered parts on the back** | Economic PCBA places the top only, and you solder the rest by hand anyway. Moving T1, D2, C9/C10, R10, USB-C, CH340C, PCF8563, the supercap, the 16 MHz crystal and the ISP header to the back took the board from 115 × 78 to 96 × 63 mm |
| **Each tube's anode switch (6 parts) directly under it**, anode resistor below the anode pin | Short HV anode path. Two rows: emitter resistor, base-emitter resistor, anode resistor; then MMBTA42, collector resistor, MMBTA92 |
| **K155ID1 socket standing vertically in the gap between hours and minutes**, C23 below it | Middle of the cathode bus: the 10 cathode nets reach the two left and two right tubes equally |
| **Flyback in the bottom-left; MSF connector J3 in the top-right corner beside N4** | Maximum distance between the noise source and the receiver lead |
| **T1 on the back with its drain pins under Q1's tab; Q1, U2 and their passives on the top** | Q1's gate and source leads face away from T1, so Q1 and U2 stay on top: the gate trace is ~6 mm, as on v2. The drain joins T1 through vias beside the tab |
| **Input caps C11–C14 on the top, directly over T1's +5V pins**; sense resistor R10 on the back under Q1's source lead | The primary loop closes through the board, over the transformer, instead of around it |
| **D2, C9, C10 on the back beside T1's secondary pin** | Short secondary loop; +170 V goes up to the anode switches through a via |
| **USB-C on the back at the bottom edge, CH340C and polyfuse beside it**; their JLCPCB passives (CC resistors, TVS, decoupling) on the top above them | The cable plugs in from the bottom edge; the connector side faces the case floor |
| **RTC: PCF8563 and supercap on the back; crystal, pull-ups, diode and resistor on the top** | The supercap sits between the N3 and N4 anode switches, its pins clear of both |
| **16 MHz crystal on the back under the MCU; ISP header on the back at the right edge** | Short crystal traces; the header is reached from below |

Routing still to apply: an HV net class for `+170V`, the four anode nets and the PNP base/collector
nets (≥ 1.5 mm clearance where space allows, at least 0.6 mm), a cathode net class for `K0`–`K9`
(they see up to ~60 V, the K155ID1's clamp), a GND pour, and an HV warning on the silkscreen.

## How v3 was generated

- **Schematic:** written by `tools/build_sch.py` (a copy of the v2 generator with the new display
  section). `tools/draw.py` now reuses each symbol's UUID from the sheet it replaces (matched by
  reference), so a rerun keeps the schematic ↔ PCB links. See [tools/README.md](tools/README.md).
- **PCB:** built once by `tools/mkpcb.py` from the netlist, then placed with Konnect: the v2 positions
  first, then a compact two-sided layout (`flip_component`, `set_component_placements`, `set_board_size`,
  live in KiCad). The one exception is U5's first position. Konnect's file mode refuses the KiCad 10
  DIP-socket footprint (it contains a `point` item), so U5 was placed with KiCad's own Python while KiCad
  was closed.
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
- **Enable the watchdog**, so a hang can't leave one tube lit at peak current.
- Also needed (as for v2): the PCF8563 driver (disable CLKOUT, which defaults to 32.768 kHz), the LED on
  PD7 and receiver PDN power-cycling. The v1 firmware's BCD output maps directly onto the K155ID1.
  v2's shift-chain self-test no longer exists.

## Bill of materials and ordering

Plan: order **5 PCBs from JLCPCB with 2 assembled** (economic PCBA). `bom-v3.csv` is grouped by the
**Source** field on every part (87 BOM parts, v2 had 159):

- **JLCPCB assembles (no extended-part fees):** 66 parts: passives as *basic* parts, 32.768 kHz crystal, TVS,
  1N4148W, LED; MMBTA42, MMBTA92 and ATmega328P (*preferred*). About **$3.50 of parts per board** for 2
  boards (v2: $5.20).
- **You hand-solder, bought from LCSC (same C-numbers, ship with the JLCPCB order):** USB-C TYPE-C-31-M-12
  (C165948), CH340C (C84681), PCF8563T (C22396389), 1.1 A polyfuse (C126818). About $1.20 per board.
- **You hand-solder from stock:** K155ID1 (in its socket), LT3757, DA2032, IRLR3110Z, RFN1LAM6S, 20 mΩ sense,
  2× 220 nF/250 V, 140 kΩ (RT), 16 MHz HC-49S crystal, 4-pin MSF header.
- **Bought separately:** DIP-16 IC socket (7.62 mm row spacing; JLCPCB doesn't stock sockets), IN-12A ×4,
  Eaton KR-5R5V224-R supercap (0.22 F 5.5 V, 5 mm pitch; RS 180-4260, Farnell 2909048), 2×3 ISP pin header,
  Canaduino MSF receiver module.

Only parts whose Source starts with "JLCPCB" go into the JLCPCB BOM/placement files.
Every part has `LCSC`, `MPN` and `Source` fields in the schematic and on its footprint (hidden on the PCB).

## Not done yet / to decide

1. **PCB routing**, with the net classes listed under Layout, a GND pour and an HV warning.
2. **Firmware changes for v3:** the multiplex interrupt above, `HV_EN` and the start-up order, PCF8563 driver,
   LED on PD7, receiver PDN power-cycling, watchdog.
3. **Tube current:** 4 mA peak with 10 kΩ. Measure brightness on the first board and lower R33–R36 if needed.
4. **Supercap footprint:** `CP_Radial_D12.5mm_P5.00mm` fits common 11.5 mm coin supercaps with
   5.0/5.08 mm pitch. Check against the part you buy.
