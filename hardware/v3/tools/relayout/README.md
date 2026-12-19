# v3 re-layout (work in progress)

Builds the re-laid-out v3 board (108 × 63 mm, hand-routed) from `base.kicad_pcb`: the widened board with the
tubes at 23-28-23 mm and the tube-row cathode bus already routed. Needs KiCad 10 (its Python for `pcbnew`) and a
system Python with matplotlib for the plots.

    ./run.sh tag      # -> work/tag.kicad_pcb, DRC with schematic parity, work/tag.png

- `gen_spec.py`: placement, footprint swaps, net changes, outline (`spec.json`). The flyback block and its
  routing are kept from the original board and moved up 3.6 mm.
- `routes.py`, `corner.py`: every hand route and via, by pad name (`spec_r.json`).
- `relayout.py base spec out`: applies a spec with KiCad's Python (rip-up below the tube row, place, route,
  outline, pour fill).
- `chk.sh`, `report.py`, `dump.py`, `plot2.py`, `q.py`: checks and plots. `islands.py`, `gconn.py`, `zdump.py`,
  `zplot.py`: ground-pour islands and connectivity.

State: DRC has no clearance or short errors. Open: the ground pour is split left/right of the riser
channel and U5 (needs a bridge), one starved thermal (C20), one 0.8 mm track overhang. Schematic changes
the layout assumes, not yet in `build_sch.py`: 0603 for C1-C3, C15-C17, C20, C23, R1, R2, R12, R15, R16, R20;
0805 for R47/R48; J2 as a 2×3 SMD header on the back; status LED (R13/D3) on PD7 and TP6 removed;
TCO on PC2 and PON on PC3.
