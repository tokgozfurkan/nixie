# v3 generator scripts

Copies of the v2 scripts, adapted for v3 (multiplexed K155ID1 display, `nixie_v3` library).
Run them with KiCad 10's Python where `pcbnew` is needed (`%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe`);
the schematic scripts run on any Python 3.

| Script | What it does | Overwrites |
|---|---|---|
| `build_sch.py` | Writes `nixie-v3.kicad_sch`, `power.kicad_sch` and `signal.kicad_sch` from the part and net descriptions in the script, then checks wiring | All three schematic files |
| `draw.py` | Drawing library used by `build_sch.py`: parts, orthogonal wires, automatic junctions, power symbols, labels, field placement, and a check for wires overlapping or touching pins. Reuses each symbol's UUID from the sheet it replaces (by reference), so a rerun keeps the PCB links | — |
| `gensheet.py` | Low-level helpers: loads symbols from KiCad's libraries (and `nixie_v3.kicad_sym`), pin positions, S-expression output | — |
| `mkpcb.py` | Builds `nixie-v3.kicad_pcb` from a KiCad XML netlist (`v3.xml`): footprints, nets, schematic links, hidden custom fields | **The whole PCB, including placement and routing** |

## Regenerating the schematic

The PCB is placed, so only the schematic may be regenerated. Symbol UUIDs are kept, so update the PCB
afterwards in KiCad (*Update PCB from Schematic*), or with Konnect `update_pcb_from_schematic` followed by a
field sync: Konnect's update does not copy the custom fields (LCSC, MPN, Source) or Description onto
new or changed footprints, so DRC parity then reports `footprint_symbol_field_mismatch`.

```sh
python -I tools/build_sch.py
# Re-embed the transistor symbols (else ERC reports 8 lib_symbol_mismatch warnings):
#   Konnect: update_symbols_from_library(schematic="signal.kicad_sch", references=["Q2", "Q6"])
kicad-cli sch erc --severity-all nixie-v3.kicad_sch
kicad-cli sch export netlist --format kicadxml -o net.xml nixie-v3.kicad_sch   # expect 109 components
kicad-cli pcb drc --schematic-parity nixie-v3.kicad_pcb
```

Don't run `mkpcb.py` again: it rebuilds the board from scratch and throws away the placement.
