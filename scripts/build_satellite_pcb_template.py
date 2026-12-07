#!/usr/bin/env python3
"""Create netlist-free mechanical starter kicad/icio500_satellite.kicad_pcb for F8 Forward-Annotation (Rev 3.0).

Strictly adheres to AGENTS.md Rule #2 (Schematic-First Workflow Only):
- Contains ZERO electrical signal/power nets (`(net 0 "")` only) and ZERO copper tracks/zones.
- Preserves 2-layer 0.8 mm FR4 outline [1.50..36.60] x [10.00..123.35] (35.10 x 113.35 mm).
- Updates encoder cutout at (19.050, 109.350) to Ø9.50 mm (R=4.750 mm) for Bourns PEL12T M9x0.75 bushing
  and removes old Ø2.20 mm anti-rotation hole and D11..D16 LED slots.
- Locks mechanical & slot-aligned footprints (MH1/MH2, BR1/BR2, J1 Samtec SSM-110-L-DV, D1..D10)
  with exact schematic `(path "/...")` UUIDs so pressing F8 in KiCad GUI pulls all nets & passives cleanly.
"""

import os
import re
import uuid
import pcbnew

SCH_PATH = os.path.join("kicad", "icio500_satellite.kicad_sch")
OUT_PCB = os.path.join("kicad", "icio500_satellite.kicad_pcb")
KICAD_FP_DIR = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
CUSTOM_FP_DIR = os.path.join("kicad", "custom.pretty")


def mm(val):
    return int(round(val * 1e6))


def parse_sch_uuids(sch_txt):
    out = {}
    pos = 0
    while True:
        idx = sch_txt.find("  (symbol (", pos)
        if idx == -1:
            break
        d = 0
        for i in range(idx, len(sch_txt)):
            if sch_txt[i] == "(":
                d += 1
            elif sch_txt[i] == ")":
                d -= 1
                if d == 0:
                    blk = sch_txt[idx : i + 1]
                    pos = i + 1
                    break
        rm = re.search(r'\(property "Reference" "([^"]+)"', blk)
        um = re.search(r'\(dnp no\) \(uuid "([^"]+)"\)', blk)
        if rm and um and rm.group(1) not in out:
            out[rm.group(1)] = um.group(1)
    return out


def main():
    sch = open(SCH_PATH, encoding="utf-8").read()
    uuids = parse_sch_uuids(sch)

    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(0.8))
    ds.m_CopperEdgeClearance = mm(0.25)
    ds.m_HoleClearance = mm(0.20)
    ds.m_TrackClearance = mm(0.20)
    ds.m_SolderMaskExpansion = mm(0.05)

    # Edge.Cuts outline [1.50..36.60] x [10.00..123.35]
    pts = [(1.50, 10.00), (36.60, 10.00), (36.60, 123.35), (1.50, 123.35)]
    for i in range(4):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(pts[i][0]), mm(pts[i][1])))
        s.SetEnd(pcbnew.VECTOR2I(mm(pts[(i + 1) % 4][0]), mm(pts[(i + 1) % 4][1])))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.10))
        board.Add(s)

    # Single Ø9.50 mm M9x0.75 bushing cutout for Bourns PEL12T-4226G-S1024 at (19.050, 109.350)
    c = pcbnew.PCB_SHAPE(board)
    c.SetShape(pcbnew.SHAPE_T_CIRCLE)
    c.SetFilled(False)
    c.SetCenter(pcbnew.VECTOR2I(mm(19.050), mm(109.350)))
    c.SetRadius(mm(4.750))
    c.SetLayer(pcbnew.Edge_Cuts)
    c.SetWidth(mm(0.10))
    board.Add(c)

    def load_fp(lib_path, lib_nickname, fp_name, ref, val):
        fp = pcbnew.FootprintLoad(lib_path, fp_name)
        fp.SetFPID(pcbnew.LIB_ID(lib_nickname, fp_name))
        fp.SetReference(ref)
        fp.SetValue(val)
        for g in fp.GraphicalItems():
            if g.GetLayerName() in ("F.Silkscreen", "B.Silkscreen", "F.SilkS", "B.SilkS"):
                g.SetLayer(pcbnew.Dwgs_User)
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        fp.SetLocked(True)
        return fp

    # M2.5 mounting holes
    for ref, mx, my in [("MH1", 5.050, 24.000), ("MH2", 33.050, 24.000)]:
        fp = load_fp(os.path.join(KICAD_FP_DIR, "MountingHole.pretty"), "MountingHole", "MountingHole_2.7mm_M2.5", ref, "MountingHole_2.7mm_M2.5")
        fp.SetPosition(pcbnew.VECTOR2I(mm(mx), mm(my)))
        board.Add(fp)

    # J1: Samtec SSM-110-L-DV on B.Cu at (11.280, 75.000) rot=180
    j1 = load_fp(CUSTOM_FP_DIR, "custom", "Samtec_SSM-110-L-DV_2x10_P2.54mm_SMD", "J1", "SSM-110-L-DV")
    j1.SetPosition(pcbnew.VECTOR2I(mm(11.280), mm(75.000)))
    board.Add(j1)
    j1.Flip(j1.GetPosition(), False)

    # BR1, BR2: Wuerth 7466303 on B.Cu
    for bref, by in [("BR1", 14.525), ("BR2", 118.825)]:
        br = load_fp(os.path.join(KICAD_FP_DIR, "Mounting_Wuerth.pretty"), "Mounting_Wuerth", "Mounting_Wuerth_WP-SMRA-M3_L7mm_7466303_Horizontal", bref, "WP-SMRA-M3")
        br.SetPosition(pcbnew.VECTOR2I(mm(10.310), mm(by)))
        board.Add(br)
        br.Flip(br.GetPosition(), False)

    # D1..D10 reverse-mount VU LEDs on B.Cu over 1.92 x 1.68 mm NPTH slots
    for i in range(10):
        ref = f"D{i+1}"
        val = "LTST-C230KRKT" if i == 0 else ("LTST-C230KSKT" if i in (1, 2) else "LTST-C230TGKT")
        d = load_fp(os.path.join(KICAD_FP_DIR, "LED_SMD.pretty"), "LED_SMD", "LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm", ref, val)
        for p in d.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                p.SetSize(pcbnew.VECTOR2I(mm(1.92), mm(1.68)))
                p.SetDrillSize(pcbnew.VECTOR2I(mm(1.92), mm(1.68)))
            elif str(p.GetNumber()) == "1":
                p.SetPos(pcbnew.VECTOR2I(mm(-1.625), 0))
                p.SetSize(pcbnew.VECTOR2I(mm(0.80), mm(1.60)))
            elif str(p.GetNumber()) == "2":
                p.SetPos(pcbnew.VECTOR2I(mm(1.625), 0))
                p.SetSize(pcbnew.VECTOR2I(mm(0.80), mm(1.60)))
        d.SetPosition(pcbnew.VECTOR2I(mm(19.050), mm(20.000 + 8.000 * i)))
        board.Add(d)
        d.Flip(d.GetPosition(), False)

    pcbnew.SaveBoard(OUT_PCB, board)

    # Inject schematic (path "/UUID") on each locked footprint so F8 matches 1:1 in-place
    txt = open(OUT_PCB, encoding="utf-8").read()
    # Replace footprint empty path if present or insert after (tedit ...)
    def add_path(m):
        blk = m.group(0)
        rm = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if rm and rm.group(1) in uuids:
            sch_p = f'/{uuids[rm.group(1)]}'
            if '(path "' in blk:
                blk = re.sub(r'\(path "[^"]*"\)', f'(path "{sch_p}")', blk, count=1)
            else:
                blk = blk.replace('(attr ', f'(path "{sch_p}")\n\t\t(attr ', 1)
        return blk

    # Strip any pads' nets just in case
    txt = re.sub(r'\s*\(net\s+\d+\s+"[^"]*"\)', "", txt)
    # Match each top-level footprint block carefully
    out_parts = []
    pos = 0
    while True:
        idx = txt.find("\t(footprint ", pos)
        if idx == -1:
            out_parts.append(txt[pos:])
            break
        out_parts.append(txt[pos:idx])
        dep = 0
        for i in range(idx, len(txt)):
            if txt[i] == "(":
                dep += 1
            elif txt[i] == ")":
                dep -= 1
                if dep == 0:
                    end = i + 1
                    break
        fp_blk = txt[idx:end]
        rm = re.search(r'\(property "Reference" "([^"]+)"', fp_blk)
        if rm and rm.group(1) in uuids:
            sch_p = f'/{uuids[rm.group(1)]}'
            if '(path "' in fp_blk:
                fp_blk = re.sub(r'\(path "[^"]*"\)', f'(path "{sch_p}")', fp_blk, count=1)
            elif '\t\t(attr ' in fp_blk:
                fp_blk = fp_blk.replace('\t\t(attr ', f'\t\t(path "{sch_p}")\n\t\t(sheetname "Root")\n\t\t(sheetfile "icio500_satellite.kicad_sch")\n\t\t(attr ', 1)
            else:
                fp_blk = fp_blk.replace('\n\t\t(fp_', f'\n\t\t(path "{sch_p}")\n\t\t(sheetname "Root")\n\t\t(sheetfile "icio500_satellite.kicad_sch")\n\t\t(fp_', 1)
        out_parts.append(fp_blk)
        pos = end
    final_txt = "".join(out_parts)
    open(OUT_PCB, "w", encoding="utf-8").write(final_txt)
    print(f"Wrote netlist-free starter {OUT_PCB} ({len(final_txt)} bytes, {len(board.GetFootprints())} locked mechanical footprints)")


if __name__ == "__main__":
    main()
