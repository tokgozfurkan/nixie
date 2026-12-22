# MSF radio-controlled Nixie clock

A four-tube IN-12 Nixie clock that sets itself from the UK MSF 60 kHz time signal,
with an RTC keeping time between syncs. The [current v4.1 prototype](hardware/v4.1/README.md)
is a routed 110 × 68 mm single board with a PCF8563 and a multiplexed K155ID1 display.
The existing firmware targets the original v1 boards and must not be flashed to v4 or v4.1.

The original hardware used a DS3231 and two boards, followed by an experimental combined board.

- **Power board:** USB-C 5 V in, 160 V flyback supply (LT3757), four IN-12 tubes
  driven by K155ID1 BCD decoders.
- **Signal board:** ATmega328P, DS3231 RTC and a Canaduino MSF receiver. It drives
  the power board over a 16-pin header.
- **Combined board (work in progress):** power and signal stages on one PCB, with the
  schematic split into Power, Time and Process sheets.

## Repository layout

```
firmware/
  nixieClock/          v1 clock firmware (Arduino sketch; flash with MiniCore)
  experiments/         Older test sketches and bring-up code
hardware/
  power/               Power board: KiCad 10 project
    v1/                As-ordered v1 fab data: Gerbers, BOM, schematic PDF
  signal/              Signal board: KiCad 10 project
    v1/                As-ordered v1 fab data: Gerbers, BOM, schematic PDF
  combined/            Combined board (work in progress): KiCad 10 project
  v2/                  Single-board v2: shift-register drivers, PCF8563, USB programming
                       (schematic done, placed, not routed; see hardware/v2/README.md)
    tools/             Scripts that generated the v2 schematic and initial PCB
  v3/                  Multiplexed display and intermediate layout work
    tools/             Schematic and PCB generators, hand-routing scripts
    case/              Earlier carved wooden case and printed MSF cradle
  v4/                  Initial routed prototype with centred USB-C
  v4.1/                Lower-cost power revision, BOM, checks and 1:1 tube fit sheet
  easyeda/             Original EasyEDA Pro exports the KiCad projects were imported from
docs/
  FLASHING.md          How to flash the ATmega328P over ISP
  firmware-and-design-review.md
                       Firmware notes, bring-up steps and a hardware design review
  kicad-workflow.md    KiCad / Konnect / FreeCAD setup, CLI commands, JLCPCB rules, pitfalls
```

## Status

- The v1 boards were designed in EasyEDA and ordered from JLCPCB (power 2023-09,
  signal 2024-06). Each board's `v1/` folder holds exactly what was sent to the fab.
- Both boards have since been imported into KiCad 10 (`hardware/power`, `hardware/signal`)
  for further development. Run *Update PCB from Schematic* once after import (see below).
- The combined board (`hardware/combined`) is work in progress: parts are placed but not
  yet routed, and some parts (e.g. the B1 coin-cell holder) are not on the PCB yet.
- `hardware/v2` is the cost-reduced single-board successor: 74HC595 + MMBTA42 instead of
  K155ID1, PCF8563 + supercap instead of DS3231, USB-C programming via CH340C. Schematic is
  complete and the PCB is placed (115 × 87 mm), but it is superseded by v3.
- `hardware/v3` introduced multiplexing and the 200 V supply. The main PCB is an intermediate
  layout. The later routing work is in `hardware/v3/tools/relayout`.
- [V4.1](hardware/v4.1/README.md) uses a nominal 200 V supply and the Canaduino V3 receiver, with 23–28–23 mm
  tube spacing. The PCB is routed. Firmware, a matching case and hardware tests remain open.
- Known issues and planned changes for the combined board are listed in
  [docs/firmware-and-design-review.md](docs/firmware-and-design-review.md).

## KiCad import notes

The KiCad projects were imported from EasyEDA Pro with two corrections:

- EasyEDA Pro 4.x exports SMD pads with a bogus 0.001 mm hole, which KiCad imports
  as through-hole pads. These were converted back to SMD on the boards and in the
  project footprint libraries.
- The PCBs were imported separately from the schematics, so footprints were re-linked
  to their schematic symbols by reference designator. Mounting holes, the HV warning
  label and loose copper pads are marked *board only*.

EasyEDA drawing frames came across as schematic symbols; they are marked *not on board*
and *not in BOM*.

Each project keeps its own symbol and footprint library (`nixie_power`, `nixie_signal`,
`nixie_combined`),
so the projects open without any global library setup.
