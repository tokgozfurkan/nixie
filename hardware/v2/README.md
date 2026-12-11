# Nixie clock v2: single board, cost-reduced

Status: **schematic complete, footprints assigned, PCB not laid out yet.**
ERC: 0 errors / 0 warnings. Schematic ↔ PCB parity: 0 issues (162 footprints, 199 nets).

v2 merges the v1 power and signal boards into one board. Compared with the work-in-progress
`combined/` design, it replaces the K155ID1 drivers and the DS3231, removes parts that weren't needed,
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

- **JLCPCB assembles:** all cheap passives as *basic* parts, 74HC595D, 32.768 kHz crystal, TVS, 1N4148W, LED;
  MMBTA42 and ATmega328P (*preferred*, no fee); USB-C (the only *extended* part, ~$3 fee, kept on JLCPCB because
  its 0.5 mm pins are hard to hand-solder). About $5.40 of parts per board for 2 boards.
- **You hand-solder, bought from LCSC (same C-numbers, ship with the JLCPCB order):** CH340C (C84681),
  PCF8563T (C22396389), 1.1 A polyfuse (C126818). About $1 per board.
- **You hand-solder from your v1 stock:** LT3757, DA2032, IRLR3110Z, RFN1LAM6S, 20 mΩ sense, 2× 220 nF/250 V,
  140 kΩ (RT, kept identical to v1), 16 MHz HC-49S crystal, 4-pin MSF header.
- **Bought separately:** IN-12A ×4, Eaton KR-5R5V224-R supercap (0.22 F 5.5 V, 5 mm pitch; RS 180-4260,
  Farnell 2909048), 2×3 ISP pin header, Canaduino MSF receiver module.

Only parts whose Source starts with "JLCPCB" go into the JLCPCB BOM/placement files.
Every part has `LCSC`, `MPN` and `Source` fields in the schematic and on its footprint (hidden on the PCB).

## Not done yet / to decide

1. **PCB layout.** All footprints are in `nixie-v2.kicad_pcb` with nets, but not placed or routed.
   Recommended: flyback in one corner with a 170 V net class (≥ 0.6 mm clearance), tubes in a row,
   J3 at the opposite edge from T1.
2. **Firmware changes for v2:** 40-bit shift-out instead of 16 GPIOs, `HV_EN` and the start-up order above,
   PCF8563 driver (and disabling CLKOUT, which defaults to 32.768 kHz), LED on PD7, receiver PDN
   power-cycling, shift-chain self-test on PB0.
3. **Supercap footprint:** `CP_Radial_D12.5mm_P5.00mm` fits common 11.5 mm coin supercaps with
   5.0/5.08 mm pitch. Check against the part you buy.
4. **Tube current:** 180.8 V with 12 kΩ anode resistors gives ~2.5–3.3 mA per tube (~0.5 A from USB with all
   tubes lit): use a USB charger rather than a PC port. Measure on the first board.
