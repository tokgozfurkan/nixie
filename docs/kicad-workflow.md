# KiCad, Konnect and FreeCAD workflow notes

How this repo's hardware is worked on with KiCad 10, the Konnect EDA MCP server and FreeCAD, and
the problems already hit along the way. Written for whoever (person or AI agent) works on the
hardware next.

## Tools on the dev machine (Windows)

| Tool | Where / how |
|---|---|
| KiCad 10.0.8 | `%LOCALAPPDATA%\Programs\KiCad\10.0\`. CLI: `bin\kicad-cli.exe`. Python with `pcbnew`: `bin\python.exe` |
| Konnect EDA MCP (v0.25 beta) | KiCad plugin at `Documents\KiCad\10.0\3rdparty\plugins\com_github_mixelpixx_konnect\bin\konnect.exe`, registered in `.mcp.json` (gitignored). `konnect.exe init --project <repo>` installs its skills, agents and hooks into `.claude/` |
| JLCPCB parts database (Konnect) | `%APPDATA%\konnect\jlcpcb.db` (SQLite, table `components`: `LCSC`, `MFR_Part`, `Package`, `Library_Type` basic/preferred/extended, `Price`, `Stock`, `Price_Breaks` as `"lo-hi:price,..."`) |
| KiCad JLCPCB Tools (Bouni) | Installed from the release zip (*Plugin and Content Manager → Install from File*) because KiCad's package server was down |
| easyeda2kicad | `uv tool install easyeda2kicad`; `easyeda2kicad --full --lcsc_id C25804 --output <lib> --project-relative` |
| FreeCAD 26.3 + MCP | neka-nat/freecad-mcp: add-on in `%APPDATA%\FreeCAD\v26-3\Mod\FreeCADMCP`, server `uvx freecad-mcp`, RPC on `127.0.0.1:9875` (start it from the *MCP Addon* workbench, or tick Auto-Start). Parts Library in `%APPDATA%\FreeCAD\v26-3\Mod\parts_library` |

| Blender 5.3 (Microsoft Store) + MCP | Run headless through the execution alias `%LOCALAPPDATA%\Microsoft\WindowsApps\blender-launcher.exe -b --python <script>` (the `blender.exe` inside `WindowsApps` can't be run directly, and the launcher doesn't pass stdout through, so scripts log to a file). The Store app keeps its config under `%LOCALAPPDATA%\Packages\BlenderFoundation.Blender_*\LocalCache\Roaming\Blender Foundation\`. MCP: ahujasid/blender-mcp, add-on `blender_mcp_addon` (socket on `localhost:9876`, starts with Blender), server `uvx blender-mcp`. Case renders: `hardware/archive/v3/case/render/` |

MCP servers are read only when Claude Code starts: after editing `.mcp.json`, reload the window and
approve the server. FreeCAD must be running with its RPC server on before the `freecad` tools connect.

## Konnect

- **Toolsets load on demand.** Only the project and config tools are there at start. Load others with
  `load_toolset` (e.g. `pcb_board`, `pcb_components`, `placement`, `schematic`, `library`). After a while
  tools can drop out of the session; reload them with ToolSearch / `load_toolset`.
- **File mode vs live mode.** With KiCad's IPC API off or the board not open, Konnect edits the saved
  file (`"source": "file"`). That is fine, but reload the file in KiCad afterwards and never edit a
  board in KiCad and with Konnect at the same time.
- **Useful tools:** `set_component_placements` (batch x/y/rotation; one write), `set_board_size`
  (replaces the Edge.Cuts rectangle), `add_mounting_hole`, `score_placement` (runs DRC for courtyard
  and edge problems), `get_board_2d_view` (3D-render top view), `update_symbols_from_library`,
  `search_jlcpcb_parts` / `get_jlcpcb_part`, `run_erc`.
- **`score_placement` false positives:** it treats any 100 nF cap as decoupling and flags it when it is
  far from "its" IC, even when the cap is a soft-start, V3 or DTR cap. Connectors more than 10 mm
  from an edge are flagged even when they are internal headers (ISP). Hard failures (courtyard
  overlap, copper too close to the edge) are the ones that matter.

## kicad-cli commands

```sh
kicad-cli sch erc --severity-all --format json -o erc.json board.kicad_sch
kicad-cli pcb drc --schematic-parity --severity-error --format json -o drc.json board.kicad_pcb
kicad-cli sch export netlist --format kicadxml -o net.xml board.kicad_sch
kicad-cli sch export bom --fields 'Source,${QUANTITY},Value,Reference,Footprint,LCSC,MPN' \
    --group-by 'Source,Value,Footprint,LCSC' --exclude-dnp -o bom.csv board.kicad_sch
kicad-cli pcb import ...   # PCB only; kicad-cli cannot import schematics
```

The DRC JSON has `violations`, `unconnected_items` and `schematic_parity`. Unconnected items are
expected before routing.

## Pitfalls already hit

- **A broken symbol makes a sub-sheet fail to load, and ERC then reports 0 errors.** Always check
  the component count in the exported netlist after editing symbols or sheets.
- **Net names containing `/`** (KiCad auto-names such as `Net-(U3-XTAL1/PB6)`) caused schematic ↔ PCB
  parity errors. Give those nets explicit labels.
- **Field angles on rotated symbols:** KiCad stores a field's angle relative to the symbol, so the stored
  angle is `(display_angle + symbol_rotation) % 180`. Getting it wrong makes reference text vertical.
- **Embedded symbol drift:** the schematic embeds a copy of each library symbol. If the copy differs
  from the library, ERC raises `lib_symbol_mismatch` (40 warnings for the MMBTA42s in v2). Fix with
  Konnect `update_symbols_from_library` on one reference.
- **EasyEDA Pro import:** Pro 4.x saves `.epro2`, which KiCad 10 can't read; export the older `.epro`.
  EasyEDA Pro also exports SMD pads with a bogus 0.001 mm hole, which KiCad imports as through-hole pads;
  convert them back to SMD. Schematics import only from KiCad's project window, not `kicad-cli`.
- **KiCad's package server (`repository.kicad.org`) was down** (503). Third-party repos then fail to add
  too. Install the plugin zip from its GitHub release instead.
- **FreeCAD Parts Library on Windows:** one folder name contains `:`. Clone with that path skipped and
  `core.protectNTFS=false` for that repo only.
- **`pcbnew` scripts that create a board from scratch** (e.g. `hardware/archive/v2/tools/mkpcb.py`) wipe
  placement, routing and the outline. Use them only before layout.
- **Konnect file mode refuses footprints with a `point` item** (`set_component_placements`: "holds a
  `point` item, which this edit does not handle"). KiCad 10's `Package_DIP:*_Socket` footprints have one
  (U5 in v3). With KiCad closed, move such a part with KiCad's Python (`SetPosition`, `board.Save`), or
  open the board in KiCad so Konnect works live.
- **Some Konnect tools are live-only** (`get_component_list`, `edit_component`): they need KiCad running
  with the board open. With KiCad closed, read placements with KiCad's Python (read-only).
- **`add_mounting_hole` doesn't mark holes *board only*.** DRC parity then reports "Extra footprint"
  for each hole as a *warning*, which `--severity-error` hides (v2 has four). v3's holes are marked
  board-only, so its parity is 0 at every severity.
- **Konnect `create_symbol` writes each property on one line.** The generators' parser
  (`gensheet.lib_symbol`) expects KiCad's multi-line layout; reformat the symbol (as done for K155ID1
  in `nixie_v3.kicad_sym`) before using it from `build_sch.py`.
- **Back-side orientation** (Konnect `flip_component` and KiCad's own flip alike): at rotation 0 a back-side
  footprint is its top-side rotation-0 form mirrored top-to-bottom; at rotation 180 it is mirrored
  left-to-right. So a connector whose opening faces the bottom edge on top (J1) needs rotation 180 on
  the back. Check pad positions with `get_component_pads` after flipping.
- **Konnect `update_pcb_from_schematic` doesn't copy custom fields or Description.** New or changed
  footprints come without `LCSC`/`MPN`/`Source` (or keep old values), and DRC parity reports
  `footprint_symbol_field_mismatch`. Use KiCad's own *Update PCB from Schematic*, or sync the fields from
  the netlist with KiCad's Python while KiCad is closed.
- **Konnect can't move footprint reference text** (`edit_component` only sets the value). Silkscreen
  de-overlap was done with KiCad's Python with KiCad closed. Useful facts for that: a field's
  `GetBoundingBox()` is padded (1 mm text gives a 1.7 mm-tall box); `GetEffectiveTextShape().BBox()` is
  the real glyph extent. `min_silk_clearance` is 0 here, so DRC flags only true overlaps. Footprint text
  angles follow the footprint: a part placed at 180° gets upside-down text unless the angle is reset.
- **KiCad's Python loses `board.GetDrawings()` after `Remove`/`Add` in the same session**
  ("'SwigPyObject' object is not iterable"): save and reload the board before iterating again.
- **Silkscreen artwork through Konnect:** `import_svg_logo` imports filled shapes only (strokes are
  dropped), so draw lines as thin rectangles; it worked for the HV outline before it was replaced by
  real line segments.
- **Every schematic regeneration re-embeds library symbols**, so run `update_symbols_from_library`
  again after each `build_sch.py` run.
- **Konnect `update_pcb_from_schematic` refuses while the schematic editor has the project open.** Close it
  (without saving, after a `build_sch.py` run) and keep only the PCB editor open.
- **easyeda2kicad writes pre-6.0 `(module ...)` footprints**, which Konnect's library tools refuse. Upgrade a
  single file with `kicad-cli fp upgrade -o <scratch>.pretty <dir-with-just-that-file>` and copy it back, so
  the rest of the library isn't resaved.
- **easyeda2kicad STEP models can sit at a different height from their WRL twin** (the v3 USB-C STEP was
  6.15 mm low). Check with `kicad-cli pcb render --side front --zoom 2.5` and measure the STEP with FreeCAD
  (`freecadcmd`, `Part.read(path).BoundBox`); fix with a z offset via `set_footprint_models`.
- **Konnect footprint limits:** `create_footprint` makes round drills only (no slots); `edit_footprint_pad`
  can't delete a pad or change its type, and edits all pads sharing a number (`match_all`) or the first.
  To change one of several same-numbered pads, recreate the footprint.
- **The IN-12 footprint's silkscreen reaches ~1.3 mm past its courtyard** on the right. Parts beside a tube
  need to clear the silk outline, not just the courtyard, or DRC reports silk over their pads.

- **DRC with `--refill-zones` hides stale copper.** Gerbers are plotted from the fill saved in the file. A
  `pcbnew` script saved v4.1 with a fill that ignored new HV net-class patterns (0.25 mm instead of 0.8 mm),
  and the refilled DRC still passed. Run DRC on the saved file too, and save the fill with
  `kicad-cli pcb drc --refill-zones --save-board`.
- **CPL rotations:** Konnect corrects only a few footprints. Compare each polarised part with its EasyEDA
  drawing (`easyeda2kicad --lcsc_id`), by pin function and not pin number: diode and LED pins 1 and 2 are
  sometimes swapped. SOT-23 needs +180°.

## JLCPCB assembly rules used in this project

- **Economic PCBA** (minimum 2 assembled boards) assembles **one side only**. Keep every JLCPCB-placed
  part on the top. Hand-soldered parts may go on the back (v3 does this to save area).
- **Basic and preferred parts** have no setup fee. **Extended parts cost $3 per unique part per order.**
  Prefer basic values; hand-solder anything expensive or extended (buy from LCSC with the same C-number).
- Every part in the v2 schematic has `LCSC`, `MPN` and `Source` fields. `Source` starting with "JLCPCB"
  means JLCPCB assembles it; everything else is hand-soldered.

## Schematic style the owner wants

- Real wires; labels only when the wires would be very long. Two sheets (power, signal) are easier to read than many small ones.
- No sentences or explanations on the schematic, only short block titles. Explanations go in the README.
- Blocks close together. No separate blocks for pull-ups or the receiver; draw them at the MCU pins.
- Don't mark fitted parts DNP. Keep custom fields hidden on the PCB so the silkscreen shows only references.
