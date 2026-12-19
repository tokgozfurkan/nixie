#!/bin/bash
# chk.sh board.kicad_pcb tag [x0 x1 y0 y1] : DRC with schematic parity, summary, plot with ratsnest.
# Parity needs the project next to the board: work/par holds a copy of the v3 project (.kicad_pro, .kicad_dru, *.kicad_sch).
export MSYS_NO_PATHCONV=1
D="$(cd "$(dirname "$0")" && pwd -W)"; P="$D/work/par"
K="$LOCALAPPDATA/Programs/KiCad/10.0/bin/kicad-cli.exe"; PY="$LOCALAPPDATA/Programs/KiCad/10.0/bin/python.exe"
mkdir -p "$P"; for f in "$D"/../../*.kicad_sch "$D"/../../nixie-v3.kicad_pro "$D"/../../nixie-v3.kicad_dru; do cp "$f" "$P/"; done
cp "$1" "$P/nixie-v3.kicad_pcb"
"$K" pcb drc --schematic-parity --severity-all --format json -o "$P/drc.json" "$P/nixie-v3.kicad_pcb" >/dev/null 2>&1
"$PY" "$D/dump.py" "$1" "$D/work/$2.json" 2>&1 | grep -v -iE 'image|leak' >/dev/null
python -I "$D/report.py" "$P/drc.json" "$D/work/$2.json" "$D/work/$2.png" ${3:-93} ${4:-203} ${5:-99} ${6:-164}
