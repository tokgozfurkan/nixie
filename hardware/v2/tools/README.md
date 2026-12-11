# v2 generator scripts

These scripts produced the v2 schematic and the initial PCB. Run them with KiCad 10's Python where
`pcbnew` is needed (`%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe`); the schematic scripts run on
any Python 3.

| Script | What it does | Overwrites |
|---|---|---|
| `build_sch.py` | Writes `nixie-v2.kicad_sch`, `power.kicad_sch` and `signal.kicad_sch` from the part and net descriptions in the script, then checks wiring | All three schematic files |
| `draw.py` | Drawing library used by `build_sch.py`: parts, orthogonal wires, automatic junctions, power symbols, labels, field placement, and a check for wires overlapping or touching pins | — |
| `gensheet.py` | Low-level helpers: loads symbols from KiCad's libraries (and `nixie_v2.kicad_sym`), pin positions, S-expression output | — |
| `mkpcb.py` | Builds `nixie-v2.kicad_pcb` from a KiCad XML netlist (`v2.xml`): footprints, nets, schematic links, hidden custom fields | **The whole PCB, including placement and routing** |

Once the schematic or PCB has been edited by hand in KiCad, don't rerun these scripts unless you
want to throw those edits away. Make further changes in KiCad, or with Konnect.

## Full rebuild (only before layout)

```sh
python -I tools/build_sch.py
# Re-embed the MMBTA42 symbol (else ERC reports 40 lib_symbol_mismatch warnings):
#   Konnect: update_symbols_from_library(signal.kicad_sch, references=["Q2"])
kicad-cli sch export netlist --format kicadxml -o v2.xml nixie-v2.kicad_sch
"%LOCALAPPDATA%/Programs/KiCad/10.0/bin/python.exe" tools/mkpcb.py
rm v2.xml
kicad-cli sch erc --severity-all nixie-v2.kicad_sch
kicad-cli pcb drc --schematic-parity nixie-v2.kicad_pcb
```

After a rebuild, check that the netlist has every component (162). A sub-sheet that fails to load
gives a falsely clean ERC.
