# Earlier versions

Superseded designs, kept for reference. The current board is [v4.1](../v4.1/README.md).

| Version | What it is | State |
| --- | --- | --- |
| [v1/power](v1/power), [v1/signal](v1/signal) | Original pair of boards: 160 V supply with one K155ID1 per tube, and an ATmega328P with a DS3231 | Built. `ordered/` holds the files sent to JLCPCB (power September 2023, signal June 2024) |
| [v1/combined](v1/combined) | Both v1 boards on one PCB | Placed, not routed |
| [v1/easyeda](v1/easyeda) | EasyEDA Pro exports that the v1 KiCad projects were imported from | Source files |
| [v2](v2/README.md) | Single board with shift-register drivers and USB programming | Placed, not routed |
| [v3](v3/README.md) | First multiplexed display and 200 V supply, with a carved wooden [case](v3/case/README.md) | Layout not finished |
| [v4](v4/README.md) | First fully routed single board | Routed, never ordered |

The scripts that turned v3 into v4 are in git history, in
[`hardware/v3/tools/relayout`](https://github.com/tokgozfurkan/nixie/tree/123ee50/hardware/v3/tools/relayout)
at commit `123ee50`.

## v1 KiCad import notes

The v1 projects were imported from EasyEDA Pro with two corrections:

- EasyEDA Pro 4.x exports SMD pads with a bogus 0.001 mm hole, which KiCad imports as through-hole pads.
  These were converted back to SMD on the boards and in the footprint libraries.
- The PCBs were imported separately from the schematics, so footprints were re-linked to their symbols by
  reference designator. Run *Update PCB from Schematic* once before working on them. Mounting holes, the
  HV warning label and loose copper pads are marked *board only*.

EasyEDA drawing frames came across as schematic symbols. They are marked *not on board* and *not in BOM*.
