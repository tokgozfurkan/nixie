#!/bin/bash
# run.sh tag : regenerate the spec, place, route, check -> work/tag.kicad_pcb
D="$(cd "$(dirname "$0")" && pwd -W)"; cd "$D"; mkdir -p work
PY="$LOCALAPPDATA/Programs/KiCad/10.0/bin/python.exe"
python -I gen_spec.py >/dev/null && "$PY" relayout.py base.kicad_pcb spec.json work/out.kicad_pcb > work/log.txt 2>&1 && python -I routes.py && "$PY" relayout.py base.kicad_pcb spec_r.json work/$1.kicad_pcb > work/log.txt 2>&1 || { grep -v leak work/log.txt | tail -5; exit 1; }
ONLY=${ONLY:-clearance,shorting_items,hole_clearance,courtyards_overlap,solder_mask_bridge,tracks_crossing,copper_edge_clearance} ./chk.sh work/$1.kicad_pcb $1 93 203 99 164
