# Nixie clock v2: single board, cost-reduced

Status: **schematic complete, PCB placed (115 × 87 mm, single-sided, 4× M3), not routed yet.**
ERC: 0 errors / 0 warnings. Schematic ↔ PCB parity: 0 issues (162 footprints, 199 nets).

v2 merges the v1 power and signal boards into one board. Compared with the work-in-progress
[combined](../v1/combined) design, it replaces the K155ID1 drivers and the DS3231, removes parts that weren't needed,
and adds what the board needs to be built, programmed and debugged easily.

## Sheets

| Sheet | Contents |
|---|---|
| `power.kicad_sch` | USB-C input (polyfuse, TVS, CC pull-downs) and the 5 V → 180.8 V LT3757 flyback |
| `signal.kicad_sch` | CH340C USB serial, ATmega328P with crystal, MSF receiver connector, LED and ISP header, PCF8563 RTC, 74HC595 + MMBTA42 display drivers and the four IN-12A tubes |

Between the sheets: `USB_DP`, `USB_DM` and `HV_EN` (global labels), plus `+5V`, `GND` and `+170V` (power symbols).

## What changed and why

| Area | v1 | v2 | Why |
|---|---|---|---|
| Boards | Two boards joined by a 16-pin header and single-pin jumpers | One board | Fewer connectors, shared ground, one USB-C |
| Tube drivers | 4× K155ID1 (Soviet DIP, new-old stock) driven by 16 MCU pins | 5× 74HC595 + 40× MMBTA42 (300 V NPN), all SMD, `~OE` tied to GND | Machine-assembled, no obsolete parts, uses 3 MCU pins. No PWM dimming (with `~OE` high the transistor bases would float); blank by shifting zeros, HV_EN keeps tubes dark until the firmware runs |
| RTC | DS3231 module (v1) / DS3231MZ + CR1220 (combined) | PCF8563 + 32.768 kHz crystal + 0.22 F supercap | About $0.5 instead of $4–8, nothing to replace. MSF corrects the drift every day |
| Programming | No header. Nano-as-ISP plus a wire to RESET | CH340C on the USB-C + DTR auto-reset → normal Arduino upload. 2×3 ISP header to burn Optiboot once (and for recovery) | Firmware updates through the case |
| HV on/off | SW2 slide switch, HV on at power-up | `HV_EN` from the MCU (PD5) into LT3757 `SHDN`, 100 kΩ pull-down | HV stays off until the firmware is running; allows night-off. SW2 removed |
| HV setpoint | 1 MΩ + 100 kΩ trimmer (162–178 V) | Fixed 1 MΩ + 120 kΩ over 10 kΩ → **180.8 V** | Reliable ignition (IN-12 needs up to ~170 V to strike), basic parts only. Change R8 to retune |
| Anode resistors | 10 kΩ | 10 kΩ + 2 kΩ in series (12 kΩ, two 1206 basic parts) | ~2.5–3.3 mA per tube at 180.8 V; splitting keeps each resistor well inside its voltage rating |
| USB-C | 6-pin, CC open (C-to-C cables give no power) | 16-pin, 5.1 kΩ on CC1/CC2, polyfuse, SMBJ6.5CA TVS | Works with every USB-C source, protected |
| Decoupling / pull-ups | Missing on the signal board | 100 nF at every IC, 10 kΩ reset pull-up, 4.7 kΩ I²C pull-ups | Reliability next to a 170 V flyback |
| MSF receiver | Canaduino on the board, next to the flyback | Off-board on J3 (filtered 5 V, GND, /OUT, PDN), 100 Ω + 47 µF RC filter, 1 kΩ series, PDN pull-down | Keep the antenna away from switching noise; PDN lets the firmware power-cycle it |
| MCU pins 3/6 | Unconnected (328PB pinout) but a 328P is fitted | Tied to GND/VCC | Correct for a 328P; a 328PB also works (PE0/PE1 stay inputs) |
| Removed | — | DS1302, second battery holder, 16-pin header, SW2, single-pin test headers | Not needed. Test points are now bare pads (TP1 HV, TP2 5 V, TP3 GND) |

The flyback itself (LT3757, IRLR3110Z, DA2032, RFN1LAM6S, 20 mΩ sense, compensation, 140 kΩ RT,
2× 220 nF/250 V output) is the v1 circuit with the same values, except the output voltage (180.8 V) and the input
capacitors (4× 22 µF 1206 basic instead of 4× 47 µF 1210). The LT3757 now has a
cleanly drawn symbol in `nixie_v2.kicad_sym`, with the same pins and footprint.

## Architectural decisions

Goal: a clock that sets itself from MSF with no buttons, is cheap to have assembled, and recovers on its own.
Each decision lists the options that were considered and why they were rejected.

### System

| Decision | Considered instead | Why |
|---|---|---|
| **Time source: MSF radio, no buttons.** The RTC keeps time; MSF only corrects it | ESP32-C3 + Wi-Fi NTP | MSF has no setup and no Wi-Fi credentials. NTP stays an option if reception is poor where the clock lives |
| **Keep the v1 LT3757 + DA2032 flyback unchanged** (except the setpoint and input caps) | MC34063 / UC3843 boost with a plain inductor (≈ $6–10 cheaper) | 5 V → 180 V is the hardest part of the design and the v1 supply is proven. The parts are already owned. A cheaper boost should be prototyped on its own board first |
| **Keep ATmega328P at 16 MHz** | ATmega32U4, RP2040, CH32V003 | The firmware (MSF decoder, sync logic) already runs on it. The alternatives mean porting or rewriting for a saving of about $2 |
| **One board** | Keep the two v1 boards | Removes the 16-pin header and jumpers, gives one ground and one USB-C |

### Subsystems

| Decision | Considered instead | Why |
|---|---|---|
| **Display: 5× 74HC595 + 40× MMBTA42, static drive** | K155ID1 direct (16 pins); K155ID1 + 2× 595; HV5622; multiplexing | All parts are JLCPCB basic or preferred, nothing obsolete, nothing to hand-solder, 3 MCU pins. HV5622 costs more and availability varies. Multiplexing adds high-side HV switching, flicker and timing-critical firmware |
| **No `~OE` PWM dimming** (`~OE` tied to GND) | PWM on `~OE`; 40 base pull-downs | With `~OE` high the 595 outputs float and so do the transistor bases (unpredictable glow). Blanking by shifting zeros plus night-off with `HV_EN` covers it |
| **RTC: PCF8563 + crystal + 0.22 F supercap** | DS3231 chip; DS3231 module on a header; no RTC | Time is right straight after a power cut, with no coin cell to replace. Accuracy doesn't matter because MSF corrects it daily. Without an RTC the display blinks until the next MSF fix |
| **Supercap charged through 1N4148W + 1 kΩ** | Schottky (B5819W) | A Schottky's reverse leakage would empty the supercap in about a day |
| **HV switched by the MCU (`HV_EN` → `SHDN`, 100 kΩ pull-down)** | SW2 slide switch | HV stays off until the firmware has cleared the shift registers. Allows night-off, which also gives the receiver quiet conditions to sync |
| **Fixed 180.8 V setpoint, single 1 MΩ + 120 kΩ / 10 kΩ chain** | Trimmer; 171.7 V; split top resistor | IN-12 needs up to ~170 V to strike, so 171.7 V had no margin. A fixed divider uses basic parts; retune by changing R8. A split top resistor (fail-safe against an open 1 MΩ) was offered and declined |
| **Anode resistors 12 kΩ as 10 kΩ + 2 kΩ 1206** | Single 12 kΩ 0805 (basic); single 12 kΩ 1206 (extended) | The 0805 runs near its power limit. A 1206 12 kΩ costs a $3 extended fee |
| **MSF receiver off-board on J3** with RC-filtered 5 V, series 1 kΩ and PDN | Receiver on the board (v1) | The ferrite antenna needs distance from the 100 kHz flyback. PDN lets the firmware power-cycle a hung receiver |
| **CH340C + DTR auto-reset on the same USB-C, plus 2×3 ISP header** | ISP-only; native-USB MCU | Normal Arduino upload through the case. ISP burns Optiboot once and is there for recovery |
| **USB-C: 16-pin, 5.1 kΩ CC pull-downs, 1.1 A polyfuse, SMBJ6.5CA** | v1 6-pin with CC open | v1 gets no power from C-to-C cables or USB-C chargers |
| **MCU pins 3/6 tied to GND/VCC** | Leave unconnected (328PB pinout) | Required for a 328P; a 328PB still works |

### Manufacturing

| Decision | Considered instead | Why |
|---|---|---|
| **JLCPCB economic PCBA, 5 PCBs with 2 assembled; only basic or preferred parts placed by JLCPCB** | Let JLCPCB place everything | Each extended part type costs $3 per order. Moving to basic values took the fees from 17 types to 0 |
| **Hand-solder the expensive or extended parts** (LT3757, DA2032, IRLR3110Z, RFN1LAM6S, sense resistor, 250 V caps from v1 stock; USB-C, CH340C, PCF8563, polyfuse from LCSC) | JLCPCB assembles them | Parts already owned; no extended fees |
| **All parts on the top side** | Parts on both sides | Economic PCBA assembles one side only; standard PCBA for two sides costs more than the area saved. One-sided probing and rework |
| **Hand-solder footprints** (`_HandSolder` pads) | Standard pads | Many parts are hand-fitted or reworked |

### Layout (placement)

| Decision | Why |
|---|---|
| **115 × 87 mm, tubes along the top at 20.3 mm pitch with a 25.4 mm gap between hours and minutes** | The tube row with its drivers sets the width. Pitch is the same as v1 |
| **Each tube's 10 base resistors + MMBTA42 in a block directly under it**, in bit order | Short, parallel cathode traces |
| **74HC595 chain in a row under the drivers**, 100 nF beside each | Short output fan-out to the base resistors |
| **Flyback in the bottom-left corner; MSF connector J3 in the top-right corner** | Maximum distance between the noise source and the receiver lead |
| **Q1 drain tab against T1's drain pins; sense resistor at Q1's source; U2 GATE/SENSE pins facing Q1** | Small switching loop; gate trace 6.5 mm |
| **Input caps under T1**, between its +5V pins and the sense resistor's GND | The primary current loop closes beneath the transformer (v1 had the caps ~55 mm away) |
| **Feedback divider's low end (R8/R9) at U2; the 1 MΩ high end runs to the HV output** | The high-impedance FBX node stays short; v1 had it 54 mm from the IC |
| **USB-C on the bottom edge between the flyback and the CH340C** | +5V reaches the flyback input caps and the logic directly |

Routing still to apply: an HV net class for `+170V` and the 40 cathode nets (the reviewer recommends
≥ 1.5 mm clearance where space allows, at least 0.6 mm), a GND pour, and an HV warning on the silkscreen.

## How v2 was generated

The schematic sheets were generated by `tools/build_sch.py` and the PCB footprints by `tools/mkpcb.py`
(see [tools/README.md](tools/README.md)). The placement was then done with Konnect. Both scripts overwrite
files: rerunning `build_sch.py` replaces the schematic, and `mkpcb.py` replaces the whole PCB, placement included.

## MCU pin map (ATmega328P, for the firmware)

| Pin | Function | Pin | Function |
|---|---|---|---|
| PB3 (MOSI) | `SR_DATA` → U5 SER | PC2 | MSF /OUT in (via R19 1 kΩ) |
| PB5 (SCK) | `SR_CLK` → all SRCLK | PC3 | MSF PDN out (R20 100 kΩ pull-down = receiver on) |
| PB2 | `SR_LATCH` → all RCLK | PC4/PC5 | SDA/SCL → PCF8563 (address 0x51) |
| PB1 | free | PD5 | `HV_EN` → LT3757 SHDN (high = HV on) |
| PB0 | `SR_LOOP` ← U9 QH' (chain self-test) | PD7 | Status LED (R13 1 kΩ) |
| PB4 (MISO) | ISP only | PD0/PD1 | UART ↔ CH340C |
| PC6 | RESET (R12 pull-up, DTR auto-reset, ISP) | PB6/PB7 | 16 MHz crystal |

Free pins: PB1, PD2, PD3, PD4, PD6, PC0, PC1, ADC6, ADC7.

**Start-up order (firmware):** shift 40 zeros and latch, then raise `HV_EN`. The shift-register outputs are
undefined at power-up, but the tubes stay dark because `HV_EN` is pulled low until the firmware drives it.

**Display bit order:** shift 40 bits. Bit `b = 8·chip + Q` (U5 QA = bit 0 … U9 QH = bit 39) drives
tube `N(b/10 + 1)`, digit `b % 10`. Exactly one bit per tube is set for a digit; all bits off blanks
the tube.

## Bill of materials and ordering

Plan: order **5 PCBs from JLCPCB with 2 assembled** (economic PCBA). `bom-v2.csv` is grouped by the
**Source** field on every part:

- **JLCPCB assembles (no extended-part fees):** all cheap passives as *basic* parts, 74HC595D, 32.768 kHz crystal,
  TVS, 1N4148W, LED; MMBTA42 and ATmega328P (*preferred*, no fee). About $5.20 of parts per board for 2 boards.
- **You hand-solder, bought from LCSC (same C-numbers, ship with the JLCPCB order):** USB-C TYPE-C-31-M-12
  (C165948), CH340C (C84681), PCF8563T (C22396389), 1.1 A polyfuse (C126818). About $1.20 per board.
- **You hand-solder from your v1 stock:** LT3757, DA2032, IRLR3110Z, RFN1LAM6S, 20 mΩ sense, 2× 220 nF/250 V,
  140 kΩ (RT, kept identical to v1), 16 MHz HC-49S crystal, 4-pin MSF header.
- **Bought separately:** IN-12A ×4, Eaton KR-5R5V224-R supercap (0.22 F 5.5 V, 5 mm pitch; RS 180-4260,
  Farnell 2909048), 2×3 ISP pin header, Canaduino MSF receiver module.

Only parts whose Source starts with "JLCPCB" go into the JLCPCB BOM/placement files.
Every part has `LCSC`, `MPN` and `Source` fields in the schematic and on its footprint (hidden on the PCB).

## Not done yet / to decide

1. **PCB routing.** Placement is done: tubes in a row along the top, each with its 10 base resistors +
   MMBTA42 below it, the 74HC595 chain under the drivers, the flyback in the bottom-left corner, USB-C
   on the bottom edge, CH340C and MCU bottom-right, RTC and the MSF connector J3 in the top-right corner
   (the corner furthest from T1). The flyback input caps sit under T1 so the primary current loop closes
   beneath the transformer. All parts are on the top side: JLCPCB economic PCBA assembles one side only.
   Still to do: routing, with a 170 V net class (≥ 0.6 mm clearance) and a GND pour.
2. **Firmware changes for v2:** 40-bit shift-out instead of 16 GPIOs, `HV_EN` and the start-up order above,
   PCF8563 driver (and disabling CLKOUT, which defaults to 32.768 kHz), LED on PD7, receiver PDN
   power-cycling, shift-chain self-test on PB0.
3. **Supercap footprint:** `CP_Radial_D12.5mm_P5.00mm` fits common 11.5 mm coin supercaps with
   5.0/5.08 mm pitch. Check against the part you buy.
4. **Tube current:** 180.8 V with 12 kΩ anode resistors gives ~2.5–3.3 mA per tube (~0.5 A from USB with all
   tubes lit): use a USB charger rather than a PC port. Measure on the first board.
