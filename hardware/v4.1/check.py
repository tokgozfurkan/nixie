"""Run KiCad 10 checks and verify the v4.1 wiring and assembly exports."""

import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
CLI = shutil.which("kicad-cli") or (
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/KiCad/10.0/bin/kicad-cli.exe"
)


def export(path, *args):
    suffix = "sch" if args[0] == "sch" else "pcb"
    subprocess.run(
        [CLI, *args, "-o", path, HERE / f"nixie-v4.1.kicad_{suffix}"], check=True
    )


def check_wiring(netlist):
    nets = {}
    for net in netlist.findall("nets/net"):
        for node in net:
            nets[f"{node.get('ref')}.{node.get('pin')}"] = net.get("name")

    def connected(*pins):
        if len({nets[p] for p in pins}) != 1:
            raise ValueError(f"Expected a common net for {pins}")

    # Both plug orientations must reach the same CH340C data pins.
    connected("J1.A6", "J1.B6", "U1.5")
    connected("J1.A7", "J1.B7", "U1.6")
    connected("J1.A5", "R1.1")
    connected("J1.B5", "R2.1")
    connected("J1.A4", "J1.B4", "J1.A9", "J1.B9", "F1.1")
    connected("F1.2", "D1.2", "U1.16", "U3.4")
    connected("J1.A1", "J1.B1", "J1.A12", "J1.B12", "J1.SH",
              "R1.2", "R2.2", "D1.1", "U1.1", "U3.21")
    usb_nets = ("J1.A6", "J1.A7", "J1.A5", "J1.B5", "F1.1", "F1.2", "J1.SH")
    if len({nets[p] for p in usb_nets}) != len(usb_nets):
        raise ValueError("USB data, CC, VBUS, fused supply and ground must be distinct")
    connected("U1.2", "U3.30")
    connected("U1.3", "U3.31")
    connected("U3.2", "R4.1")
    connected("U3.19", "R48.2", "R49.1", "C27.1")
    connected("TP1.1", "R41.1", "R51.2", "D2.1", "R47.1", "C9.1", "C10.1")
    for digit, (upper, lower) in enumerate((("R43", "R52"), ("R44", "R53"), ("R45", "R54"), ("R46", "R55")), 1):
        connected(f"N{digit}.A", f"{upper}.1")
        connected(f"{upper}.2", f"{lower}.1")
        connected(f"{lower}.2", "U2.11")
    connected("C15.1", "U3.4", "C23.1", "U5.5")
    connected("R41.2", "R7.1")
    connected("R7.2", "R8.1")
    connected("R8.2", "R9.1", "U2.2")
    connected("R9.2", "U2.11")
    connected("R47.2", "R48.1")
    connected("R10.1", "R14.1", "Q1.3", "R11.2")  # two 100 mOhm shunts in parallel
    connected("R11.1", "U2.6", "C8.1")
    connected("R10.2", "R14.2", "C8.2", "U2.11")
    connected("R51.1", "Q6.2", "Q7.2", "Q8.2", "Q9.2")
    if nets["R51.1"] == nets["R51.2"]:
        raise ValueError("R51 bypassed")
    connected("C29.1", "Y2.2", "U4.1")  # PCF8563 needs an external OSCI capacitor
    connected("C29.2", "U4.4")
    connected("J3.1", "R18.2", "C22.1")
    connected("J3.2", "R20.2", "U3.21")
    connected("J3.3", "R19.2")
    connected("U3.26", "R19.1")  # PC3 reads /OUT
    connected("U3.25", "J3.4", "R20.1")  # PC2 drives PDN
    connected("U3.11", "R13.1")
    for index, pin in enumerate((1, 9, 10, 32)):
        connected(f"U3.{pin}", f"Q{index + 2}.1")
    for bit, pin in enumerate((7, 6, 4, 3)):
        connected(f"U3.{bit + 12}", f"U5.{pin}")
    for digit, pin in enumerate((9, 16, 1, 10, 15, 11, 14, 13, 8, 2)):
        connected(f"U5.{pin}", *(f"N{n}.{digit}" for n in range(1, 5)))


def check_exports(tmp):
    export(tmp / "net.xml", "sch", "export", "netlist", "--format", "kicadxml")
    netlist = ET.parse(tmp / "net.xml")
    parts = netlist.findall("components/comp")
    if len(parts) != 117:
        raise ValueError(f"Expected 117 schematic components, got {len(parts)}")
    check_wiring(netlist)
    values = {p.get("ref"): p.findtext("value") for p in parts}
    for ref, value in {"R41": "510k", "R7": "510k", "R8": "220k", "R9": "10k",
                        "R10": "100m", "R14": "100m", "R6": "130k", "C8": "4.7nF"}.items():
        if values.get(ref) != value:
            raise ValueError(f"Recheck the flyback calculations for {ref}")
    for part in parts:
        if part.get("ref") in {"R43", "R44", "R45", "R46", "R52", "R53", "R54", "R55"}:
            if part.findtext("value") != "470k" or not part.findtext("footprint").endswith("R_0805_2012Metric"):
                raise ValueError("Each anode pull-down is two 150 V 470k 0805 resistors in series")
        if part.get("ref") in {"C9", "C10", "Q1", "R51", "U3"}:
            if not part.findtext("footprint").endswith("_NoPaste"):
                raise ValueError(f"{part.get('ref')} is hand-fitted and needs a NoPaste footprint")
    expected = {
        p.get("ref"): p.findtext("footprint").split(":")[-1]
        for p in parts
        if p.findtext("fields/field[@name='Source']", "").startswith("JLCPCB")
    }
    export(tmp / "pos.csv", "pcb", "export", "pos", "--format", "csv",
           "--units", "mm", "--side", "both")
    with (tmp / "pos.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if (len(rows) != 93 or len(rows) != len(expected) or any(r["Side"] != "top" for r in rows)
            or {r["Ref"]: r["Package"] for r in rows} != expected):
        raise ValueError("Placement list differs from the top-side JLCPCB parts")
    export(tmp / "bom.csv", "sch", "export", "bom",
           "--fields", "Source,QUANTITY,Value,Reference,Footprint,LCSC,MPN",
           "--labels", "Source,Qty,Value,References,Footprint,LCSC,MPN",
           "--group-by", "Source,Value,Footprint,LCSC,MPN", "--sort-field", "Source",
           "--exclude-dnp")
    if (tmp / "bom.csv").read_text(encoding="utf8") != (HERE / "bom-v4.1.csv").read_text(encoding="utf8"):
        raise ValueError("bom-v4.1.csv needs updating")
    print(f"Checked {len(parts)} schematic components and {len(rows)} top-side placements.")


def main():
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        opts = ("--format", "json", "--severity-all")
        export(tmp / "erc.json", "sch", "erc", *opts)
        # Gerbers use the copper saved in the file, so check that as well as a fresh fill.
        export(tmp / "saved.json", "pcb", "drc", "--schematic-parity", *opts)
        export(tmp / "refilled.json", "pcb", "drc", "--refill-zones", "--schematic-parity", *opts)
        erc = json.loads((tmp / "erc.json").read_text(encoding="utf8"))
        issues = [v for sheet in erc["sheets"] for v in sheet["violations"]]
        for name in ("saved.json", "refilled.json"):
            drc = json.loads((tmp / name).read_text(encoding="utf8"))
            for key in ("violations", "unconnected_items", "schematic_parity"):
                issues.extend(drc[key])
        if issues:
            raise SystemExit(json.dumps(issues, indent=2))
        check_exports(tmp)


if __name__ == "__main__":
    main()
