# MSF radio-controlled Nixie clock

A four-tube IN-12 Nixie clock that sets itself from the UK MSF 60 kHz time signal,
with a DS3231 RTC keeping time between syncs. The design is split across two boards:

- **Power board:** USB-C 5 V in, 160 V flyback supply (LT3757), four IN-12 tubes
  driven by K155ID1 BCD decoders.
- **Signal board:** ATmega328P, DS3231 RTC and a Canaduino MSF receiver. It drives
  the power board over a 16-pin header.

## Repository layout

```
firmware/
  nixieClock/          Current clock firmware (Arduino sketch; flash with MiniCore)
  experiments/         Older test sketches and bring-up code
hardware/
  power/               Power board: KiCad 10 project
    v1/                As-ordered v1 fab data: Gerbers, BOM, schematic PDF
  signal/              Signal board: KiCad 10 project
    v1/                As-ordered v1 fab data: Gerbers, BOM, schematic PDF
  easyeda/             Original EasyEDA Pro exports the KiCad projects were imported from
docs/
  FLASHING.md          How to flash the ATmega328P over ISP
  firmware-and-design-review.md
                       Firmware notes, bring-up steps and a hardware design review
```

## Status

- The v1 boards were designed in EasyEDA and ordered from JLCPCB (power 2023-09,
  signal 2024-06). Each board's `v1/` folder holds exactly what was sent to the fab.
- Both boards have since been imported into KiCad 10 (`hardware/power`, `hardware/signal`)
  for further development. Run *Update PCB from Schematic* once after import (see below).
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

Each project keeps its own symbol and footprint library (`nixie_power`, `nixie_signal`),
so the projects open without any global library setup.
