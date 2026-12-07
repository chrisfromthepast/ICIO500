#!/usr/bin/env python3
"""Create netlist-free mechanical starter kicad/icio500_encoder.kicad_pcb for F8 Forward-Annotation (Rev 3.0).

Strictly adheres to AGENTS.md Rule #2 (Schematic-First Workflow Only):
- Contains ZERO electrical signal/power nets (`(net 0 "")` only) and ZERO copper tracks/zones.
- Locks ENC1 (custom:RotaryEncoder_Bourns_PEL12T_RGB_Switch at (8.50, 10.00) rot=-90 on F.Cu) coaxially
  to the front panel Ø9.50 mm M9 cutout, and locks P1 (PinSocket_2x05_P2.54mm_Vertical on B.Cu at
  (4.84, 2.50) Flip(lr=True) rot=0) so Pins 1..10 mate 1:1 with Carrier J_ENC1 (74.54, 138.025 rot=180)
  while preserving 100% backward compatibility on Even bottom row (pins 2,4,6,8,10 at X=2.30, Z=1.27).
"""

import os
import re
import pcbnew

SCH_PATH = os.path.join("kicad", "icio500_encoder.kicad_sch")
OUT_PCB = os.path.join("kicad", "icio500_encoder.kicad_pcb")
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
    ds.SetBoardThickness(mm(1.6))
    ds.m_CopperEdgeClearance = mm(0.25)
    ds.m_HoleClearance = mm(0.20)
    ds.m_TrackClearance = mm(0.20)
    ds.m_SolderMaskExpansion = mm(0.05)

    # Edge.Cuts: [-0.60 .. 25.00] x [-9.10 .. 18.80]
    # Note: Y_min=-9.10 keeps >= 1.5 mm clear of Carrier U6; Y_max=18.80 clears MH2;
    # X=-0.60..25.00 gives 0.6mm edge clearance left of ENC1 A/C/B pads and room right of 1..5 for Q1..Q4, R1..R7, C1.
    pts = [(-0.60, -9.10), (25.00, -9.10), (25.00, 18.80), (-0.60, 18.80)]
    for i in range(4):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(pts[i][0]), mm(pts[i][1])))
        s.SetEnd(pcbnew.VECTOR2I(mm(pts[(i + 1) % 4][0]), mm(pts[(i + 1) % 4][1])))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.10))
        board.Add(s)

    # ENC1: Bourns PEL12T-4226G-S1024 on F.Cu at (8.50, 10.00) rot=-90
    enc = pcbnew.FootprintLoad(CUSTOM_FP_DIR, "RotaryEncoder_Bourns_PEL12T_RGB_Switch")
    enc.SetFPID(pcbnew.LIB_ID("custom", "RotaryEncoder_Bourns_PEL12T_RGB_Switch"))
    enc.SetReference("ENC1")
    enc.SetValue("PEL12T-4226G-S1024")
    enc.SetPosition(pcbnew.VECTOR2I(mm(8.50), mm(10.00)))
    enc.SetOrientationDegrees(-90.0)
    enc.SetLocked(True)
    board.Add(enc)

    # P1: 2x5 Vertical Female Socket on B.Cu at (4.84, 2.50) Flip(lr=True) rot=0
    p1 = pcbnew.FootprintLoad(os.path.join(KICAD_FP_DIR, "Connector_PinSocket_2.54mm.pretty"), "PinSocket_2x05_P2.54mm_Vertical")
    p1.SetFPID(pcbnew.LIB_ID("Connector_PinSocket_2.54mm", "PinSocket_2x05_P2.54mm_Vertical"))
    p1.SetReference("P1")
    p1.SetValue("PPPC052LFBN-RC")
    p1.SetPosition(pcbnew.VECTOR2I(mm(4.84), mm(2.50)))
    board.Add(p1)
    p1.Flip(pcbnew.VECTOR2I(mm(4.84), mm(2.50)), True)
    p1.SetLocked(True)

    pcbnew.SaveBoard(OUT_PCB, board)

    txt = open(OUT_PCB, encoding="utf-8").read()
    txt = re.sub(r'\s*\(net\s+\d+\s+"[^"]*"\)', "", txt)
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
                fp_blk = fp_blk.replace('\t\t(attr ', f'\t\t(path "{sch_p}")\n\t\t(sheetname "Root")\n\t\t(sheetfile "icio500_encoder.kicad_sch")\n\t\t(attr ', 1)
            else:
                fp_blk = fp_blk.replace('\n\t\t(fp_', f'\n\t\t(path "{sch_p}")\n\t\t(sheetname "Root")\n\t\t(sheetfile "icio500_encoder.kicad_sch")\n\t\t(fp_', 1)
        out_parts.append(fp_blk)
        pos = end
    final_txt = "".join(out_parts)
    open(OUT_PCB, "w", encoding="utf-8").write(final_txt)
    print(f"Wrote netlist-free starter {OUT_PCB} ({len(final_txt)} bytes, {len(board.GetFootprints())} locked mechanical footprints)")


if __name__ == "__main__":
    main()
