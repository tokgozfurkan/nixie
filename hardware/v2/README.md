# Nixie clock v2: single board, cost-reduced

Status: **schematic complete, footprints assigned, PCB not laid out yet.**
ERC: 0 errors / 0 warnings. Schematic ↔ PCB parity: 0 issues (159 footprints, 195 nets).

v2 merges the v1 power and signal boards into one board. Compared with the work-in-progress
`combined/` design, it replaces the K155ID1 drivers and the DS3231, removes parts that weren't needed,
and adds what the board needs to be built, programmed and debugged easily.

## Sheets

| Sheet | Contents |
|---|---|
| `power.kicad_sch` | USB-C input (polyfuse, TVS, CC pull-downs) and the 5 V → 171.7 V LT3757 flyback |
| `signal.kicad_sch` | CH340C USB serial, ATmega328P with crystal, MSF receiver connector, LED and ISP header, PCF8563 RTC, 74HC595 + MMBTA42 display drivers and the four IN-12A tubes |

Between the sheets: `USB_DP`, `USB_DM` and `HV_EN` (global labels), plus `+5V`, `GND` and `+170V` (power symbols).

## What changed and why

| Area | v1 | v2 | Why |
|---|---|---|---|
| Boards | Two boards joined by a 16-pin header and single-pin jumpers | One board | Fewer connectors, shared ground, one USB-C |
| Tube drivers | 4× K155ID1 (Soviet DIP, new-old stock) driven by 16 MCU pins | 5× 74HC595 + 40× MMBTA42 (300 V NPN), all SMD | Machine-assembled, no obsolete parts, uses 3 MCU pins, PWM dimming via `~OE` |
| RTC | DS3231 module (v1) / DS3231MZ + CR1220 (combined) | PCF8563 + 32.768 kHz crystal + 0.22 F supercap | About $0.5 instead of $4–8, nothing to replace. MSF corrects the drift every day |
| Programming | No header. Nano-as-ISP plus a wire to RESET | CH340C on the USB-C + DTR auto-reset → normal Arduino upload. 2×3 ISP header to burn Optiboot once (and for recovery) | Firmware updates through the case |
| HV on/off | SW2 slide switch, HV on at power-up | `HV_EN` from the MCU (PD5) into LT3757 `SHDN`, 100 kΩ pull-down | HV stays off until the firmware is running; allows night-off. SW2 removed |
| HV setpoint | 1 MΩ + 100 kΩ trimmer (162–178 V) | Fixed 1 MΩ + 63.4 kΩ over 10 kΩ → **171.7 V** | Uses your 63.4 kΩ stock, no extended trimmer part. Change R8 to retune |
| USB-C | 6-pin, CC open (C-to-C cables give no power) | 16-pin, 5.1 kΩ on CC1/CC2, polyfuse, SMBJ6.5CA TVS | Works with every USB-C source, protected |
| Decoupling / pull-ups | Missing on the signal board | 100 nF at every IC, 10 kΩ reset and `~OE` pull-ups, 4.7 kΩ I²C pull-ups | Reliability next to a 170 V flyback |
| MSF receiver | Canaduino on the board, next to the flyback | Off-board on J3 (filtered 5 V, GND, /OUT, PDN), 100 Ω + 47 µF RC filter, 1 kΩ series, PDN pull-down | Keep the antenna away from switching noise; PDN lets the firmware power-cycle it |
| MCU pins 3/6 | Unconnected (328PB pinout) but a 328P is fitted | Tied to GND/VCC | Correct for a 328P; a 328PB also works (PE0/PE1 stay inputs) |
| Removed | — | DS1302, second battery holder, 16-pin header, SW2, single-pin test headers | Not needed. Test points are now bare pads (TP1 HV, TP2 5 V, TP3 GND) |

The flyback itself (LT3757, IRLR3110Z, DA2032, RFN1LAM6S, 20 mΩ sense, compensation, 140 kΩ RT,
2× 220 nF/250 V output, 4× 47 µF input) is the v1 circuit with the same values. The LT3757 now has a
cleanly drawn symbol in `nixie_v2.kicad_sym`, with the same pins and footprint.

## MCU pin map (ATmega328P, for the firmware)

| Pin | Function | Pin | Function |
|---|---|---|---|
| PB3 (MOSI) | `SR_DATA` → U5 SER | PC2 | MSF /OUT in (via R19 1 kΩ) |
| PB5 (SCK) | `SR_CLK` → all SRCLK | PC3 | MSF PDN out (R20 100 kΩ pull-down = receiver on) |
| PB2 | `SR_LATCH` → all RCLK | PC4/PC5 | SDA/SCL → PCF8563 (address 0x51) |
| PB1 (OC1A) | `SR_OE_N` → all `~OE` (R14 pull-up = off) | PD5 | `HV_EN` → LT3757 SHDN (high = HV on) |
| PB0 | `SR_LOOP` ← U9 QH' (chain self-test) | PD7 | Status LED (R13 1 kΩ) |
| PB4 (MISO) | ISP only | PD0/PD1 | UART ↔ CH340C |
| PC6 | RESET (R12 pull-up, DTR auto-reset, ISP) | PB6/PB7 | 16 MHz crystal |

Free pins: PD2, PD3, PD4, PD6, PC0, PC1, ADC6, ADC7.

**Display bit order:** shift 40 bits. Bit `b = 8·chip + Q` (U5 QA = bit 0 … U9 QH = bit 39) drives
tube `N(b/10 + 1)`, digit `b % 10`. Exactly one bit per tube is set for a digit; all bits off blanks
the tube.

## Bill of materials

`bom-v2.csv` is grouped by the **Source** field on every part:

- **Owned (v1 stock):** LT3757, DA2032, IRLR3110Z, RFN1LAM6S, 20 mΩ, all 1206 passives, 47 µF, 220 nF/250 V,
  0603 LED/1 kΩ/22 pF, 16 MHz HC-49S, 4-pin header. Hand-solder these, or let JLCPCB fit them from the same LCSC numbers.
- **JLCPCB:** 74HC595D, 32.768 kHz crystal, TVS, B5819W, 5.1k/4.7k/100k/1k/100 Ω are basic parts; MMBTA42 and
  ATmega328P are preferred parts (no fee); CH340C, PCF8563, USB-C and the polyfuse are extended parts.
- **Hand-sourced:** IN-12A ×4, 0.22 F 5.5 V coin supercap (JLCPCB stocks no supercaps), 2×3 pin header.

Every part has `LCSC`, `MPN` and `Source` fields in the schematic and on its footprint (hidden on the PCB).

## Not done yet / to decide

1. **PCB layout.** All footprints are in `nixie-v2.kicad_pcb` with nets, but not placed or routed.
   Recommended: flyback in one corner with a 170 V net class (≥ 0.6 mm clearance), tubes in a row,
   J3 at the opposite edge from T1.
2. **Firmware changes for v2:** 40-bit shift-out instead of 16 GPIOs, `HV_EN`, `~OE` PWM dimming,
   PCF8563 driver (and disabling CLKOUT, which defaults to 32.768 kHz), LED on PD7, receiver PDN
   power-cycling, shift-chain self-test on PB0.
3. **Supercap footprint:** `CP_Radial_D12.5mm_P5.00mm` fits common 11.5 mm coin supercaps with
   5.0/5.08 mm pitch. Check against the part you buy.
4. **Tube current:** 171.7 V with 10 kΩ anode resistors, as on v1. Measure on the first board.
