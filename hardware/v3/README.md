# Nixie clock v3: single board, multiplexed K155ID1 display

Status: **schematic complete, PCB routed (100 × 67 mm, two layers, parts on both sides, 4× M3) to IPC-2221
spacing.** ERC: 0 errors / 0 warnings. DRC: 0 errors, 0 warnings, 0 unconnected, schematic parity clean.
111 footprints + 4 board-only holes.

v3 is [v2](../v2/README.md) with a different display driver. v2 drove each tube statically with
5× 74HC595 + 40× MMBTA42 + 40 base resistors (90 parts). v3 **multiplexes** the tubes: one K155ID1
(in a DIP socket, from stock) drives the cathodes of all four tubes, and four high-side switches pick
which tube is lit. The display goes from 90 parts to 30, and the board from 115 × 87 mm to 100 × 67 mm
(bulky hand-soldered parts on the back). The HV supply runs at **200 V**, as the IN-12A datasheet
recommends, with a drain snubber and a split feedback divider.

Case: a block of hardwood carved out with hand tools, with a 5 mm back panel, rubber feet and the MSF receiver in a printed cradle inside, designed in FreeCAD; see [case/README.md](case/README.md).

## Sheets

| Sheet | Contents |
|---|---|
| `power.kicad_sch` | USB-C input (vertical receptacle; polyfuse, TVS, CC pull-downs) and the 5 V → 200 V LT3757 flyback with drain RC snubber and local VIN/INTVCC bypass |
| `signal.kicad_sch` | CH340C USB serial, ATmega328P with crystal, HV sense divider, MSF receiver connector, status and MSF LEDs, ISP header, PCF8563 RTC, the K155ID1 cathode driver, four anode switches with anode pull-downs and the four IN-12A tubes |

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
| Board | 115 × 87 mm, all parts on top, USB-C on the bottom edge | 100 × 67 mm, hand-soldered parts on the back, vertical USB-C on the back at the bottom centre, HV area outlined on the silkscreen | 40% less area; see Layout |
| Signal sheet | A1 | A2 | Smaller display section |

### Changes after the design review (2026-12-12)

| Change | Parts | Why |
|---|---|---|
| Anode pull-downs | R43–R46, 1 MΩ 1206, each tube's anode to GND | An off tube's anode used to float. It could re-strike on the next tube's digit or creep up on transistor leakage: a faint "ghost" digit. At the anode pin the resistor sees only the ~140 V burning voltage (70% of its 200 V rating); it pulls the anode to 0 V in ~10 µs and takes ~3% of the tube current |
| PNP base-emitter resistors 100 kΩ → 10 kΩ | R29–R32 (same part as R33–R36) | Pulls the MMBTA92 off ~10× faster (70 µA instead of 7 µA), well inside the blanking gap, and it now takes ~70 µA of leakage to turn a switch on. Base drive is still ~0.83 mA (forced β ≈ 5). The resistor only ever sees V<sub>BE</sub> |
| HV sense on ADC6 | R47 + R48 (2× 1 MΩ 1206), R49 22k, C27 10 nF | +200 V reads as 2.18 V. The firmware checks the HV before lighting a tube, can cut `HV_EN` on over-voltage, and shows the HV at bring-up. Independent of the LT3757 divider, so it also catches an open top resistor there |
| LT3757 hand-solder footprint | U2 `MSOP-10-1EP_LT3757_HandSolder` | Three 0.4 mm plated holes in the exposed pad (the LT3757's only ground) and a pad on the back: heat the back pad with an iron and feed solder through. No hot air needed |
| MSF LED | D5 green 0805 (KT-0805G), R50 1k, on PC1 | Shows the receiver's carrier/pulses or a valid frame, for finding a spot with good reception. Visible with the back cover off |
| Tube pin sockets | IN-12 footprint drill 1.1 → 1.7 mm (as on v1) | For gold-plated pin sockets (Ø1.5 mm body, Ø1.9 mm collar on the board, 1 mm tube pins): tubes can be swapped and stand at an even height |
| Vertical USB-C on the back, bottom centre | J1 SHOU HAN TYPE-C 16P LTH15.0 (C32713014, 15 mm tall), CH340C moved to the back beside it | The cable comes in from behind through the middle of the back cover. D+/D− are now ~10 mm long; VBUS reaches the flyback input in a few mm |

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
10 kΩ (R33–R36) + 4.7 kΩ (R37–R40). 10 kΩ from base to emitter (R29–R32) holds the PNP off otherwise,
and 1 MΩ from each anode to GND (R43–R46) pulls an off tube's anode down to 0 V.

| Quantity | Value | Note |
|---|---|---|
| Sink current | ≈ 0.9 mA | Set by the 4.7 kΩ emitter resistor, independent of the HV |
| PNP base drive | ≈ 0.83 mA | 0.07 mA goes to R29–R32; forced β ≈ 5 at 4 mA: saturated |
| Drop across R25–R28 | ≈ 90 V, 80 mW while on | 1206 is rated 200 V / 250 mW |
| MMBTA42 V<sub>CE</sub> / power while on | ≈ 105 V / 95 mW | 300 V / 350 mW part (C20069138); ~25 mW average |
| Tube current | (200 V − ~140 V) / 14.7 kΩ ≈ 4.1 mA peak | ~1 mA average per tube at ¼ duty |

**Why it fails safe.**
- While the MCU is in reset (power-up, programming, DTR auto-reset), its pins float. The K155ID1's TTL
  inputs then read high (BCD 15 = blank), the MMBTA42 bases float, and `HV_EN` is pulled low (HV off,
  C9/C10 drain through the dividers in about a second). Leakage into a floating MMBTA42 base would have
  to make it sink ~70 µA before R29–R32 let the PNP turn on, so the anodes stay off.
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
drives the output up until something fails. The HV sense on ADC6 (R47 + R48 + R49, a separate divider)
lets the firmware catch that: drop `HV_EN` as soon as it reads more than ~215 V. At ~1 W into C9/C10 the
output rises by roughly 10 V/ms, so checking every multiplex tick (2.5 ms) is fast enough. A TVS clamp on
+200V would be a hardware-only alternative.

| HV sense | Value |
|---|---|
| Ratio | 22k / (1M + 1M + 22k) = 1/91.9; 200 V → 2.18 V, full scale (5 V AVCC reference) ≈ 460 V, ≈ 0.45 V per count |
| Stress | ~100 V on each 1 MΩ 1206 (200 V rating); 0.1 mA, 20 mW total |
| Filter | C27 10 nF at the ADC pin: 0.2 ms with 22k, low impedance for the ADC's sample capacitor |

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
| **Anode switch: MMBTA42 current sink (4.7 kΩ emitter) + MMBTA92, 100 kΩ collector / 10 kΩ base-emitter** | Saturated NPN with a collector resistor; HV-rated level shifter IC; 100 kΩ base-emitter (first v3) | Drive current set by the emitter resistor, not by the HV; low dissipation; all JLCPCB basic/preferred parts. 10 kΩ turns the PNP off fast and ignores leakage |
| **Anode pull-down 1 MΩ at each anode pin** | None (first v3); pull-down at the PNP collector | Stops ghost digits on off tubes. At the anode pin it sees ~140 V instead of ~200 V |
| **HV sense: 2× 1 MΩ + 22k to ADC6, 10 nF** | TVS on +200V; reading the LT3757's FBX node | Independent check of the HV for the firmware (over-voltage cut-off, "HV good" before lighting tubes, bring-up). The FBX node is high-impedance and part of the control loop: no long trace to the MCU |
| **Tube pin sockets (1.7 mm holes)** | Tubes soldered straight in (1.1 mm holes) | Swappable tubes, even height. Same hole as v1 |
| **200 V supply with 10k + 4.7k (14.7 kΩ) anode resistors** | 180.8 V / 10k; 200 V / 12k or 10k | ≥ 200 V per the IN-12A datasheet; ~1 mA average (long life), ~4 mA if stuck on. No basic 15k 1206 exists; two 1206 parts also split the dissipation |
| **Drain snubber 22 Ω + 220 pF C0G 630 V** | No snubber (v1/v2) | Damps leakage ringing: less EMI near the MSF receiver, less stress on Q1. The cap is hand-soldered from LCSC (no 100 V+ cap is a JLCPCB basic part) |
| **Top divider resistor split, 2× 510k 0805** | Single 1M 1206 at 80% of its voltage rating | Half the voltage stress per resistor, as in the datasheet's 350 V design |
| **BCD on PB0–PB3 (bit order A, D, B, C), anodes on PD2/PD3/PD4/PD6** | Avoid the ISP pins entirely; PB0–PB3 = A–D in order | One port write sets the digit (through a 10-entry table). The order lets the four lines reach the K155ID1 pads without crossing on two layers. PB3 doubles as MOSI; ISP still works because the MCU is in reset and HV is off |
| **RTC: PCF8563 + crystal + 0.22 F supercap** | DS3231 chip; DS3231 module on a header; no RTC | Time is right straight after a power cut, with no coin cell to replace. MSF corrects the drift daily |
| **Supercap charged through 1N4148W + 1 kΩ** | Schottky (B5819W) | A Schottky's reverse leakage would empty the supercap in about a day |
| **I2C pull-ups to +5V while the PCF8563 runs from the diode-fed supply (~4.4 V)** | Pull-ups to the RTC supply | Allowed: SDA/SCL have a fixed limit of 6.5 V and V<sub>IH</sub> max 5.5 V whatever V<sub>DD</sub> is (NXP PCF8563 data sheet rev. 11.1, tables 28 and 29); V<sub>IH</sub> min 0.7·V<sub>DD</sub> ≈ 3.1 V is met by the 5 V MCU. With USB unplugged the pull-ups are unpowered, so the backup supply never feeds the bus |
| **HV switched by the MCU (`HV_EN` → `SHDN`, 100 kΩ pull-down)** | Slide switch | HV stays off until the firmware runs. Allows night-off, which also gives the receiver quiet conditions to sync |
| **MSF receiver off-board on J3** with RC-filtered 5 V, series 1 kΩ and PDN | Receiver on the board (v1) | The ferrite antenna needs distance from the 100 kHz flyback. PDN lets the firmware power-cycle a hung receiver |
| **CH340C + DTR auto-reset on the same USB-C, plus 2×3 ISP header** | ISP-only; native-USB MCU | Normal Arduino upload through the case. ISP burns Optiboot once and is there for recovery |
| **USB-C: 16-pin, 5.1 kΩ CC pull-downs, 1.1 A polyfuse, SMBJ6.5CA** | v1 6-pin with CC open | v1 gets no power from C-to-C cables or USB-C chargers |
| **Vertical USB-C (SHOU HAN TYPE-C 16P LTH15.0, C32713014, 15 mm tall) on the back, bottom centre; cable through the back cover** | Horizontal receptacle at the left edge (first v3); panel-mount socket with a pigtail | Clean cable exit at the back. Its signal pads are under the body, so it needs paste and hot air (a hotplate won't do: there are parts on both sides). 1.0 mm pitch, easier than the 0.8 mm alternatives. The footprint has no holes for the two plastic locating pegs (they would sit 0.14 mm from the shell-leg holes): snip the pegs off. The 15 mm tall version on 10 mm standoffs puts the mouth flush with the outside of the case's 5 mm back cover. The LTH10.5 (C32713011) fits the same footprint (one drawing for the series, only the height changes) but would leave the mouth 12.5 mm deep |
| **Green MSF LED on PC1** | Reuse the red LED | Separate "signal" indicator for finding a spot with good reception; the red LED stays a status LED |
| **MCU pins 3/6 tied to GND/VCC** | Leave unconnected (328PB pinout) | Required for a 328P; a 328PB still works |

### Manufacturing

| Decision | Considered instead | Why |
|---|---|---|
| **JLCPCB economic PCBA, 5 PCBs with 2 assembled; only basic or preferred parts placed by JLCPCB** | Let JLCPCB place everything | Each extended part type costs $3 per order. MMBTA92 (C20069146), 510k 0805 (C17733) and the ATmega are preferred parts, so v3 has no extended fees |
| **Hand-solder the expensive or extended parts** (K155ID1 socket, LT3757, DA2032, IRLR3110Z, RFN1LAM6S, sense resistor, 250 V caps from stock; USB-C, CH340C, PCF8563, polyfuse, snubber cap from LCSC) | JLCPCB assembles them | Parts already owned; no extended fees |
| **LT3757 footprint with plated holes in the exposed pad and a back-side pad** | Standard exposed pad (hot air only); KiCad's thermal-via MSOP (0.2 mm vias, too small to solder through) | The exposed pad is the LT3757's ground. Solder it from the back with an iron |
| **JLCPCB parts on the top only; hand-soldered parts on either side** | Everything on top (v2, 115 × 87 mm) | Economic PCBA assembles the top only; the hand-soldered parts are fitted by hand anyway, so putting the bulky ones on the back costs nothing in assembly fees |
| **Mounting standoffs taller than the back-side parts** | — | T1 is the tallest part on the back (8.89 mm); the case uses 10 mm standoffs, which also set J1's mouth flush with the back cover |
| **Hand-solder footprints** (`_HandSolder` pads) | Standard pads | Many parts are hand-fitted or reworked; the whole board can be built by hand if needed |

### Layout (placement)

| Decision | Why |
|---|---|
| **100 × 67 mm, tubes along the top, centred left-right, 20.3 mm pitch with a 25.4 mm gap between hours and minutes** | The tube row with the corner holes sets the width; everything else fits under the tubes on two sides. Placed at 96 × 63 mm first; grown by 4 mm each way so the strict IPC-2221 HV and cathode spacing could be routed on two layers (everything below the tube row moved down 4 mm) |
| **JLCPCB-assembled parts on the top; hand-soldered parts on the back only where that saves space** | T1, C21 (supercap), R10, U4 (PCF8563), U1 (CH340C), J1 (USB-C) and F1 are on the back; that took the board from 115 × 78 to 96 × 63 mm. The other hand-soldered parts are on the top. Sides can still change during routing |
| **Each tube's anode switch directly under it**: columns of emitter resistor + MMBTA42; base-emitter + collector resistor; 10k + 4.7k + MMBTA92 | Short HV anode path from the anode pin straight down the third column |
| **K155ID1 socket standing vertically in the gap between hours and minutes**, C23 below it | Middle of the cathode bus: the 10 cathode nets reach the two left and two right tubes equally |
| **Anode pull-downs R43–R46 in the gap to the right of each tube** (R46 between N4 and J3) | Next to each tube's anode pin, inside the HV outline. N4's silk outline reaches past its courtyard, so R46 and J3 sit 0.6 mm and 1.3 mm further right than the tube courtyard alone would need |
| **Flyback in the bottom-left; MSF connector J3 in the top-right corner beside N4** | Maximum distance between the noise source and the receiver lead |
| **T1 on the back with its drain pins under Q1's tab; Q1, U2 and their passives on the top** | Q1's gate and source leads face away from T1, so Q1 and U2 stay on top: the gate trace is ~6 mm, as on v2. The drain joins T1 through vias beside the tab |
| **Snubber R42 + C24 beside Q1's tab, over T1's drain pins** | Shortest loop from the drain node to ground |
| **Compensation row C7 → R5 → C6 east of U2, C7 first** | C7 (100 pF, the high-frequency pole) sits at the VC pin; the VC trace is ~4 mm to R5. R9's ground pad is no longer fenced in by a VC run |
| **Input caps C11–C14 on the top, over T1's body next to its +5V pins**, each with its own via down to the back +5V bus that feeds T1.7–T1.10; sense resistor R10 on the back under Q1's source lead | The primary loop closes through the board, over the transformer, instead of around it |
| **HV strip on the top between the input caps and J1: D2 (vertical, anode over T1's secondary pin), C9, C10, TP1, then the HV-sense divider R47/R48/R49** | Short secondary loop through a via. The strip lies between the 5 V input caps and J1's shell legs, ≥ 1.4 mm from both; +200 V goes up to the anode switches (on the back if the top is crowded). The divider's 200 V and 2 V pads sit 1.35 mm apart, and C27 is at the ADC6 pin |
| **C25 (10 µF) directly below U2, C26 (100 nF) at its left edge**; both ground pads solid to the pour, each with a ground via beside it | VIN/INTVCC bypass. The +5V bar to U2's supply pins runs between C25's ground pad and the exposed pad on the top, so C25's ground returns through its via and the back pour under the exposed pad (~4 mm) |
| **HV link R51 (0 Ω 1206, hand-fitted) at the top of the HV strip, between the supply (`HV_RAW`: D2, C9, C10, TP1, R41) and the display's +200V** | With R51 out the flyback runs on its own: its feedback divider R41 is on the supply side, so the output stays regulated, while the anode switches and the HV-sense divider R47 are dead. Also isolates a fault in the anode switches |
| **Divider R41 → R7 → R8 → R9 in a row ending at U2's FBX pin** | High-impedance FBX node stays short; the 200 V end points away from the IC |
| **Vertical USB-C on the back at the bottom centre (x = 48 mm, the board and case centre line), right of T1; polyfuse F1 on the back above it; TVS D1 and CC resistors R1/R2 on the top above it** | The cable plugs in from behind through the back cover. VBUS → F1 → T1's +5V pins and C11–C14 is a few mm, so the flyback's pulsed input current stays in the corner instead of crossing the logic ground |
| **CH340C on the back beside J1, turned so its pin 1 side faces the MCU; C1 (VCC) on the top over its supply pins, C2 (V3) and C3/R12 (auto-reset) beside it** | The serial lines arrive from the MCU on the side they leave from, and USB D+/D− (same side) run round the chip's far end to J1 without crossing them. A position next to the MCU was tried: it made D+/D− cross the far-west nets |
| **Green MSF LED D5 + R50 beside the red LED D3 + R13, top right** | Both LEDs together |
| **RTC: PCF8563 and supercap on the back; crystal, pull-ups, diode and resistor on the top** | The supercap sits between the N3 and N4 anode switches, its pins clear of both. Its pads are 10 mm apart on a 60° line, the only angle that clears the HV and cathode copper by the IPC gaps |
| **16 MHz crystal on the top just below the MCU; ISP header on the top at the right edge** | Short crystal traces |
| **HV area outlined on the top silkscreen** ("HV 200V"): from the top edge around the tubes, anode switches with their +200V emitters and the trunk's top-side stretch, anode pull-downs and K155ID1 socket, and down round the HV strip | Shows where 200 V is present on the top; J3, USB-C and the logic are outside. The line has short gaps where it would cross a pad or text |

Silkscreen: reference designators are 1.0 mm (0.8 mm where space is short), upright, beside their parts and
clear of pads, other silkscreen and the board edge. R5, C6, C7, C22, C25, C28 and R11 have no free spot and are hidden
on the silkscreen (they stay on the fab layer). T1's footprint outline was moved inside its pads. The test pads
are labelled by function instead of reference (200V, +5V, GND), plus G at Q1's gate lead, SNS at R11's sense pad,
STATUS and MSF at the LEDs. TP6 has no room for a label.

### Routing rules (net classes in `nixie-v3.kicad_pro`)

Fab: JLCPCB 2-layer FR-4, 1.6 mm, 1 oz outer copper, LPI solder mask. JLCPCB limits (capabilities page,
2026-12-12): 0.10/0.10 mm trace/space, 0.15 mm pad to pad, annular ring ≥ 0.18 mm (0.25 recommended),
pad holes ≥ 0.45 mm apart (via holes 0.2 mm), copper 0.2 mm from a routed edge.

| Class | Nets | Track | Clearance | Via | Why |
|---|---|---|---|---|---|
| Default | everything else | 0.25 | 0.2 | 0.7 / 0.3 | Logic, ≤ 5 V, mA. 0.25 mm carries 0.88 A at +10 °C |
| Power | GND, +5V, VBUS, Q1 source | 0.6 | 0.2 | 0.8 / 0.4 | ~0.35 A normal, 1.1 A at the polyfuse's hold current: 0.6 mm carries 1.65 A at +10 °C; 60 mm drops 54 mV at 1.1 A |
| SW | Q1 drain (switch node) and the snubber midpoint (R42/C24, it follows the drain at the ring frequency) | 1.0 | 0.5 pads / **0.6** conductors | 0.8 / 0.4 | 1.5 A peak / 0.47 A RMS primary current (2.4 A capacity); width is for low loop inductance. Rings to ~60–80 V: IPC-2221 51–100 V, A6 = 0.5 mm, B2 = 0.6 mm |
| HV | +200V, `HV_RAW` (supply side of the R51 link), anodes, PNP base/collector, NPN collector, 10k/4.7k junctions, D2 anode (up to ~250 V), R41/R47 divider midpoints | 0.3 | 0.8 pads / **1.25** conductors | 0.8 / 0.4 | IPC-2221 Table 6-1, 151–300 V: A6 (uncoated component leads and terminations) 0.8 mm, B2 (uncoated external conductors) 1.25 mm. Currents are ≤ 5 mA |
| Cathode | K0–K9 | 0.25 | 0.5 pads / **0.6** conductors | 0.7 / 0.3 | Off cathodes float up to the K155ID1's ~60 V clamp: IPC-2221 51–100 V, A6 = 0.5 mm, B2 = 0.6 mm |

The board is not conformally coated and the solder mask is not counted as a coating, so the uncoated
columns apply: B2 between conductors (tracks, vias, pours) and A6 for anything involving a pad. The net-class
clearance is the A6 value; `nixie-v3.kicad_dru` adds the B2 conductor-to-conductor rules. (v1's power board
kept its 160 V tracks ≥ 1.34 mm from other copper.)

Current capacity is IPC-2221's external-layer formula (I = 0.048·ΔT^0.44·A^0.725, A in mil², 1 oz = 35 µm).
The tightest HV pad gaps inside footprints pass 0.8 mm: tube anode to cathode 1.06 mm, SOT-23 pins ~1.0 mm,
C9/C10 1.8 mm, R47 1.6 mm. Board-wide minimums: clearance 0.15, track 0.2, via 0.7, hole 0.3,
hole-to-hole 0.25, copper to edge 0.5 mm. The LT3757's exposed-pad holes are 0.3 mm in 0.7 mm pads
(0.2 mm annular ring, and the exposed pad copper around them is wider still).

Ground: a GND pour on both layers, stitched with vias; kept 1.25 mm from HV conductors and 0.8 mm from HV
pads by the rules above. Every pour region that holds a ground pin reaches the rest of GND through at least
two vias or plated holes (the MCU, CH340C, RTC, supercap and crystal areas were checked one by one); the only
single link left is a 4.7 mm² sliver on U5 pin 12.

### Routing

| Decision | Why |
|---|---|
| **+200V trunk on the back from the HV strip west to Q6/Q7, south of the K155ID1, up its right-hand side and east along y = 139 mm to Q8/Q9; the stretch over the MCU's north side (x 170–181 mm) is on the top** | Kept out of the RTC/serial area (it used to pass between the PCF8563 and its crystal). On the top stretch the MCU's lines cross it on the back without vias |
| **MCU fan-out planned by hand** | The bottom-row pins (AN3, AN4, BCD) must go north and cross the west-bound serial, I2C, RESET, AN1, AN2 and HV_EN lines. They drop to the back through vias inside and just below the chip and run north under it; the west-bound lines leave the top row on the top in a 0.7 mm staircase and change to the back west of the chip |
| **BCD wired PB0 = A, PB1 = D, PB2 = B, PB3 = C** | The four lines then reach the K155ID1's pads (C, B, D, A from top to bottom) without crossing. See the pin map |
| **C15 is the +5V bulk cap near TP2; C28 (AREF) 7.5 mm and C23 (K155ID1) 15 mm from their pins** | No room closer: the AREF side of the MCU carries the button, LED and ISP lines, and the K155ID1's supply pin is boxed in by cathode lines on both layers. AREF is a DC node, and C23 sits on the K155ID1's +5V feed |
| **R44 (N2's anode pull-down) on N2's anode line below the tube** | Its old spot was a ground island fenced in by cathode lines |
| **No vias in SMD pads, except in the flyback power stage** | A via in a pad wicks solder away from the joint. The exceptions are deliberate: Q1's source lead and R10 (back) share vias, R10's ground end has two return vias, and Q1's drain reaches T1's drain pins (back) through vias in them, all hand-soldered with an iron, to keep the primary loop short |
| **USB D+/D− cross between J1's pad rows: D+ on the back, D− through one via in the gap between the rows** | The gap (1.14 mm) takes a 0.7 mm via 0.22 mm clear of the pads. D+ ≈ 20 mm (2 vias), D− ≈ 29 mm (3 vias); the 8.5 mm mismatch is ~50 ps, irrelevant at 12 Mb/s full speed |
| **Flyback controller's west side: R11 turned so its SENSE pad faces U2; SENSE runs on the back west of HV_SHDN** | SENSE (filtered by R11/C8, C8 at the pin) goes R11 → via → back → via → U2.6 with no crossing; HV_SHDN has 3 vias. The Kelvin tap from R10's top end reaches R11 with one back track |
| **HV_EN runs up x = 166.6 mm east of the CH340C's C2** | Leaves room for V3 (U1.4 → C2) to need one via |
| **USB-C VBUS tracks necked to 0.4 mm inside J1's pad field** | The 0.5 mm wide USB-C pads stay their own width in the mask opening; the 0.6 mm track resumes outside the rows |
| **R41's 200 V feed runs on the back from beside R41 to just west of the HV strip, north of the +200V trunk; the trunk steps 0.4 mm south under R41's via** | It must bypass R51, and on the top the +5V and AN1 lines to C11 wall R41 off from the strip. The step keeps the via 1.25 mm from the trunk |
| **K155ID1 ground (U5 pin 12): two stitching vias at x ≈ 141.5 mm and a track from the pin; K0 runs 0.36 mm further east on the back beside U5** | R51 sits in the neck that used to join U5 pin 12's strip of top pour to the main pour. Moving K0 made room for the vias into the back pour |
| **Branches of +5V to single ICs are 0.3–0.4 mm** | They carry tens of mA; 0.3 mm carries ~1 A at +10 °C. The input path (VBUS, F1, the flyback primary) keeps the Power and SW widths |

### Bring-up and debug aids

- **HV link R51:** leave it out for the first power-up. TP1 ("200V") then shows the flyback's output on its own, while
  `HV_SENSE` reads 0 because R47 is on the display side. Once TP1 reads about 200 V, fit R51 (0 Ω 1206).
- **Scope grounds:** TP4 (plated hole south of Q1) and TP5 (plated hole at the west edge beside R11) take a probe's
  ground spring or a soldered wire loop, for the drain, the gate ("G", Q1's gate lead) and the sense ramp
  ("SNS", R11's top pad). C10's ground pad sits beside TP1 for the HV ripple.
- **TP6:** PD7 (`DBG`), the small pad just below U3 pin 11. It sits inside U3's courtyard but beyond its pin tips;
  `nixie-v3.kicad_dru` exempts that one pair from the courtyard check.
- **TP2/TP3:** +5V and GND near the CH340C; also the ground point for the crystal and MCU area.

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
  its DIP-socket footprint). The 2026-12-12 changes were done the same way: footprints made with Konnect
  (`create_footprint`, `edit_footprint_pad`), the board updated with `update_pcb_from_schematic` and
  `update_footprints_from_library` and placed live, then one KiCad-Python pass for the fields, reference
  text and HV outline.
- **Footprints in `nixie_v3.pretty`:** `USB_C_Receptacle_SHOUHAN_TYPE-C-16P-LTH10.5_Vertical` (pads from the
  SHOU HAN drawing, shared by the whole series, so it also takes the LTH15.0 that is fitted; the 3D model is the 10.5 mm body; 3D model from easyeda2kicad in `nixie_v3.3dshapes/`, raised 6.15 mm so it sits on the
  board), `MSOP-10-1EP_LT3757_HandSolder`, `IN-12` (1.7 mm holes for pin sockets). The old
  `MSOP-10-1EP_LT3757` is no longer used.
- **K155ID1 symbol:** in `nixie_v3.kicad_sym`; pinout as SN74141 / v1 (A=3, B=6, C=7, D=4, VCC=5, GND=12).

Don't rerun `mkpcb.py`: it rebuilds the board from scratch and throws away the placement.

## MCU pin map (ATmega328P, for the firmware)

| Pin | Function | Pin | Function |
|---|---|---|---|
| PB0 | `BCD_A` → K155ID1 A (pin 3) | PD2 | `AN1` → anode switch, tube N1 (hours tens) |
| PB1 | `BCD_D` → K155ID1 D (pin 4) | PD3 | `AN2` → tube N2 (hours units) |
| PB2 | `BCD_B` → K155ID1 B (pin 6) | PD5 | `AN3` → tube N3 (minutes tens) |
| PB3 (MOSI) | `BCD_C` → K155ID1 C (pin 7); also ISP MOSI | PD6 | `AN4` → tube N4 (minutes units) |
| PB4 (MISO) | Status LED, red D3 (R13 1 kΩ; Arduino D12); also ISP MISO | PB5 (SCK) | ISP only |
| PC2 | MSF /OUT in (via R19 1 kΩ) | PC3 | MSF PDN out (R20 100 kΩ pull-down = receiver on) |
| PC4/PC5 | SDA/SCL → PCF8563 (address 0x51) | PD4 | `HV_EN` → LT3757 SHDN (high = HV on) |
| PD7 | `DBG` on test pad TP6 (just below U3 pin 11): spare, e.g. toggle it in an interrupt to time it on a scope | PD0/PD1 | UART ↔ CH340C |
| PC1 | `MSF_LED`, green D5 (R50 1 kΩ, ~2 mA) | ADC6 | `HV_SENSE`: +200V / 91.9 (2.18 V at 200 V), 10 nF filter |
| PC6 | RESET (R12 pull-up, DTR auto-reset, ISP) | PB6/PB7 | 16 MHz crystal |
| PC0 | `BTN`, SW1 to GND (use the internal pull-up; a developer button, not for the end user) | ADC7 | Free (analog only, e.g. a light sensor for automatic dimming) |

AN3 is on PD5 and HV_EN on PD4 (swapped during PCB routing so HV_EN leaves the MCU on the side facing the
LT3757). Both are plain on/off outputs, so no timer or interrupt feature is lost.

The status LED is on PB4/MISO, not PD7 (moved in the layout review: from PD7 its line ran 41 mm with four
vias, one of them between the 16 MHz crystal's pins; to J2.1 it is 5 mm on the top). An LED on an ISP line is
normal Arduino practice (D13 = SCK on an Uno). It flickers while a programmer is connected, and the 1 kΩ load
(~3 mA) is well within what an ISP programmer drives.

The BCD bits are wired out of order (PB0 = A, PB1 = D, PB2 = B, PB3 = C) so the four lines reach the K155ID1's
pads without crossing. All four were already BCD outputs, so nothing changes electrically: the ATmega328P
datasheet gives the same output levels for every port pin, PB0's CLKO only appears if the CKOUT fuse is
programmed (leave it unprogrammed), PB2's SS only matters with the SPI enabled, and PB3 is MOSI as before.
BCD 15 (all ones) is still blank in any order, so reset and programming still blank the tubes. The firmware
writes the digit through a table: `PORTB = (PORTB & 0xF0) | bcd_out[d]`, where `bcd_out[d]` puts bit 0 of
the digit on PB0, bit 3 on PB1, bit 1 on PB2 and bit 2 on PB3 (digits 0–9: 0x0, 0x1, 0x4, 0x5, 0x8, 0x9,
0xC, 0xD, 0x2, 0x3; blank 0xF).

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

J3 has no connector. In the carved case there are about 28 mm between the board and the front wall at J3,
so a header with a plug in it (about 25 mm) would only just fit; a right-angle 1×4 header with the plug lying
along the board is the option if you want the lead detachable. The soldered lead stays lowest: take the
6-way lead (C385827, 30 cm) and cut off one of its housings.
The other housing goes on the receiver's six pins. At the board end cut the AON (2) and OUT (4) wires short,
then solder VCC (1), GND (6), /OUT (5) and PDN (3) into J3 pins 1, 2, 3 and 4. Insert the wires from the top,
bend them flat along the board towards the bottom edge, and hold them down with Kapton tape for strain
relief (it peels off for repairs); the whole joint
stays under 3 mm. Run the ribbon down the right-hand margin (outside the HV outline) to below the tube band.
Check the pin order against the receiver's silkscreen before soldering.

## Firmware notes

- **Multiplex in a timer interrupt** every ~2.5 ms (≈ 100 Hz per tube). In each tick:
  1. Drive all `AN` pins low.
  2. Set BCD 15 (blank).
  3. Wait ~100–200 µs, so the previous digit does not ghost onto the next tube.
  4. Write the next tube's digit: `PORTB = (PORTB & 0xF0) | digit`.
  5. Drive that tube's `AN` pin high.

  The handler takes a few microseconds and does not disturb the MSF pin-change decoder.
- **Dimming:** turn the anode off early within the tick (e.g. after 0.5 ms instead of 2.5 ms).
- **Start-up order:** all `AN` low and BCD 15 first, then raise `HV_EN`, then wait until `HV_SENSE` reads
  ~190–210 V before lighting a tube.
- **HV watch:** read ADC6 (AVCC reference) every tick or two. Above ~215 V (count ≈ 480) drop `HV_EN` and
  blank: the LT3757 divider has failed. Persistently below ~170 V: flyback fault, also blank. The reading
  is also the bring-up check for the HV supply.
- **MSF LED (PC1):** e.g. follow the receiver output (blinks once a second with a good signal) while
  searching for reception, and stay lit once a full frame has decoded.
- **Enable the watchdog** and kick it from `loop()`, not from the multiplex interrupt, so a hang can't
  leave one tube lit at DC.
- **Tube care:** keep the hourly anti-poisoning cycle; blank or dim at night.
- Also needed (as for v2): the PCF8563 driver (disable CLKOUT, which defaults to 32.768 kHz), the LED on
  PB4 (D12) and receiver PDN power-cycling. The v1 firmware's BCD output needs the `bcd_out` table above (v3 wires
  the BCD bits out of order).

## Bill of materials and ordering

Plan: order **5 PCBs from JLCPCB with 2 assembled** (economic PCBA). `bom-v3.csv` is grouped by the
**Source** field on every part (109 BOM parts, v2 had 159):

- **JLCPCB assembles (no extended-part fees):** 85 parts: passives as *basic* parts, 32.768 kHz crystal, TVS,
  1N4148W, red and green LEDs, button; MMBTA42, MMBTA92 and 510k 0805 (*preferred*). About **$1.40 of
  parts per board** for 2 boards (v2: $5.20).
- **You hand-solder, bought from LCSC (same C-numbers, ship with the JLCPCB order):** vertical USB-C
  TYPE-C 16P LTH15.0 (C32713014; paste + hot air, snip the two locating pegs), CH340C (C84681), PCF8563T
  (C22396389), 1.1 A polyfuse (C126818), snubber cap 220 pF C0G 630 V 1206 (C76654), 2×3 ISP header J2
  (C42431837), and for J3 a 6-way 2.54 mm lead, 30 cm with a housing at each end (C385827; see *MSF receiver
  wiring*). About $1.95 per board. Also on the LCSC order, not on the board: a 1×4 2.54 mm pin header (C42431808).
- **You hand-solder from stock:** ATmega328P-AU (TQFP-32, see *MCU variant* below), K155ID1 (in its socket),
  LT3757, DA2032, IRLR3110Z, RFN1LAM6S, 20 mΩ sense,
  2× 220 nF/250 V, 140 kΩ (RT), 16 MHz HC-49S crystal, and the 0 Ω 1206 HV link R51
  (C280031, from the v1 power-board order; fit it after HV bring-up, see below).
- **Bought separately:** DIP-16 IC socket (7.62 mm row spacing; JLCPCB doesn't stock sockets), IN-12A ×4,
  44 nixie pin sockets for 1 mm tube pins (Ø1.5 mm body; 11 per IN-12A, the decimal-point hole stays empty),
  0.22 F 5.5 V coin supercap, Panasonic EECS0HD224H or a clone (H type: Ø10.5 × 6 mm, lies flat, 10 mm
  pitch; the Panasonic part is discontinued, clones are on AliExpress),
  Canaduino MSF receiver module (reuse the v1 one).

Only parts whose Source starts with "JLCPCB" go into the JLCPCB BOM/placement files: every other part is
marked "exclude from position files" on the board, so `kicad-cli pcb export pos` lists just the 85 JLCPCB
parts, all on the top.
Every part has `LCSC`, `MPN` and `Source` fields in the schematic and on its footprint (hidden on the PCB).

**MCU variant.** The v1 signal-board order has two ATmega328**PB**-AU (C132230); the board is drawn for the 328P.
Read the top marking, or the signature through the ISP header (`avrdude -c <programmer> -p m328p -v` prints it
even when it doesn't match): 1E 95 0F = 328P, 1E 95 16 = 328PB, 1E 95 14 = 328 (not P). The 328PB fits as is,
with three points:
- Its pins 3 and 6 are I/O (PE0, PE1) where the 328P has GND and VCC, and the board ties them to GND and VCC.
  They are inputs after reset, which is harmless; the firmware must never make PE0 or PE1 an output (and must not
  enable TWI1, which uses them).
- ADC6 (`HV_SENSE`) and ADC7 are on the same pins. Its USART1 is on PB3/PB4 (BCD_C, status LED) but is off
  unless enabled.
- Build for MiniCore's ATmega328PB and program with avrdude part `m328pb`. It has no full-swing crystal
  oscillator option; the low-power crystal setting runs the 16 MHz crystal.

## Not done yet / to decide

1. **Firmware changes for v3:** the multiplex interrupt above, `HV_EN` and the start-up order, HV watch on
   ADC6, PCF8563 driver, LEDs on PB4 and PC1, receiver PDN power-cycling, watchdog, and the `bcd_out` table
   for the BCD bit order.
2. **First-board measurements:** tube brightness at ~4 mA peak; Q1 drain ringing; +200V droop while multiplexing.
3. **Case:** the tubes stand higher in pin sockets (collar 1.8 mm + 5 mm socket under the tube base): measure a
   tube in its sockets and set `TUBE_H` in `case/build_case.py` before cutting.
4. **Supercap footprint:** `nixie_v3:C_Supercap_Coin_H_D10.5mm_P10.00mm` is for the EECS0HD224H H type
   (Ø10.5 × 6.0 mm, 0.8 mm leads at a 10.0 mm pitch, from Panasonic's data). Measure a clone's pitch before
   soldering: other coin supercaps have a 5 mm pitch or vertical leads.
