# MSF radio-controlled Nixie clock

A four-tube IN-12 Nixie clock that sets itself from the UK MSF 60 kHz time signal, with a real-time
clock chip keeping time between syncs.

The current board is **[v4.1](hardware/v4.1/README.md)**: one 110 × 68 mm PCB with USB-C power, a 200 V
supply, four multiplexed tubes, an ATmega328P and a PCF8563. Five boards, two of them assembled, were
ordered from JLCPCB on 22 December 2026. The design has not been tested on hardware yet.

> **Don't flash the sketch in `firmware/nixieClock` to v4.1.** It was written for the v1 boards, and on
> v4.1 it would switch on the 200 V supply.

## Repository layout

```
hardware/
  v4.1/           Current board: KiCad 10 project, BOM, checks, JLCPCB order files
  archive/        Earlier versions, kept for reference
firmware/
  nixieClock/     Clock firmware for the v1 boards (Arduino sketch)
  experiments/    Test sketches
docs/
  FLASHING.md                    Programming the v1 signal board
  firmware-and-design-review.md  Review notes for the v1 firmware and the combined board
  kicad-workflow.md              KiCad setup, commands, JLCPCB rules and known pitfalls
  IN-12A_IN-12B_03.pdf           Tube datasheet
```

## Still to do

- Firmware for v4.1, starting from its [connection table](hardware/v4.1/README.md#firmware-connections).
- A case for v4.1. The [v3 case](hardware/archive/v3/case/README.md) has different windows, mounting
  holes and USB opening.
- Bring-up and the [open hardware checks](hardware/v4.1/README.md#open-validation).

## Earlier versions

See [hardware/archive](hardware/archive/README.md) for what each version was and how far it got.
