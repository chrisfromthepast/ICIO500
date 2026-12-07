#!/usr/bin/env python3
"""End-to-end 4-layer pro-audio routing pipeline for kicad/icio500_carrier.kicad_pcb (Rev 3.0).

Architecture recovered from project git history (594c225 + agentic_guide.md):
1. Snapshot all footprints & pad nets and verify 100% immutability at end.
2. Add solid unbroken `GND` plane on `In1.Cu` + full-board `In1.Cu` track-keepout
   rule area so FreeRouting keeps `In1.Cu` 100% trace-free.
3. Add edge-finger keepout (`X >= 194.2`) so no vias/traces land on `J1` gold fingers,
   and stitch all active double-sided `J1` pads (`F.Cu` + `B.Cu`) cleanly at `X = 193.0`.
4. Fan out every SMD `GND` pad directly to `In1.Cu` using obstacle-checked
   short stubs + `0.60/0.30 mm` vias.
5. Export Specctra DSN into a space-free temp folder (Windows spaces-in-path
   workaround from KiCad FreeRouting plugin), invoke `freerouting-2.2.4.jar`
   headless (`-mp 30 -da`), and import the routed `.ses` back into KiCad.
6. Add secondary `B.Cu` `GND` pour (with `ISLAND_REMOVAL_MODE_ALWAYS`) +
   domain-aware perimeter/moat `GND` stitching vias, fill all zones, verify
   100% footprint & netlist parity, and save.
"""

import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew

BOARD_PATH = Path("kicad/icio500_carrier.kicad_pcb")
FREEROUTING_JAR = Path(
    r"C:\Users\Chris Williams\Documents\kicad\10.0\3rdparty\plugins\app_freerouting_kicad-plugin\jar\freerouting-2.2.4.jar"
)

# Board pour polygon: safely inset >= 0.50 mm inside main Edge.Cuts body (56.17..195.0, 45.7..160.0)
# and >= 0.90 mm clear of J1 gold edge fingers (which begin at X = 194.50, Y = 71.5..134.0).
POUR_POLY = [
    (56.70, 46.25),
    (194.45, 46.25),
    (194.45, 71.00),
    (193.60, 71.00),
    (193.60, 134.50),
    (194.45, 134.50),
    (194.45, 159.45),
    (56.70, 159.45),
]

POWER_PATTERNS = ("+16V", "-16V", "+5V", "3V3_", "GND", "CHASSIS_GND")


def mm(v):
    return int(round(v * 1_000_000))


def frm(iu):
    return iu / 1_000_000.0


def is_power_net(name):
    return any(name.startswith(p) or name == p for p in POWER_PATTERNS)


def snapshot_board(board):
    fps = {}
    nets = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        fps[ref] = (
            fp.GetPosition().x,
            fp.GetPosition().y,
            fp.GetOrientationDegrees(),
            fp.IsLocked(),
        )
        for p in fp.Pads():
            pnum = p.GetNumber()
            if pnum:
                nets.setdefault((ref, pnum), set()).add(p.GetNetname())
    return fps, {k: sorted(v) for k, v in nets.items()}


def add_seg(board, net, x0, y0, x1, y1, width_mm=0.25, layer=pcbnew.F_Cu):
    if math.hypot(x1 - x0, y1 - y0) < 0.01:
        return
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0)))
    t.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    t.SetWidth(mm(width_mm))
    t.SetLayer(layer)
    if net is not None:
        t.SetNet(net)
    board.Add(t)


def add_via(board, net, x, y, size_mm=0.60, drill_mm=0.30):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetWidth(mm(size_mm))
    v.SetDrill(mm(drill_mm))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    if net is not None:
        v.SetNet(net)
    board.Add(v)


def add_polygon_zone(board, layer, net, pts, clearance_mm=0.25, priority=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(clearance_mm))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.30))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts:
        ch.Append(mm(x), mm(y))
    ch.SetClosed(True)
    z.AddPolygon(ch)
    board.Add(z)
    return z


def add_keepout_rect(
    board,
    layers,
    x0,
    y0,
    x1,
    y1,
    no_tracks=True,
    no_vias=False,
    no_fills=False,
    no_pads=False,
):
    for lyr in layers:
        ko = pcbnew.ZONE(board)
        ko.SetLayer(lyr)
        ko.SetIsRuleArea(True)
        ko.SetDoNotAllowTracks(no_tracks)
        ko.SetDoNotAllowVias(no_vias)
        ko.SetDoNotAllowZoneFills(no_fills)
        ko.SetDoNotAllowPads(no_pads)
        ko.SetDoNotAllowFootprints(False)
        ch = pcbnew.SHAPE_LINE_CHAIN()
        ch.Append(mm(x0), mm(y0))
        ch.Append(mm(x1), mm(y0))
        ch.Append(mm(x1), mm(y1))
        ch.Append(mm(x0), mm(y1))
        ch.SetClosed(True)
        ko.AddPolygon(ch)
        board.Add(ko)


def build_obstacle_index(board):
    """Collect all pads and mounting holes for collision-free via fanout."""
    obstacles = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            pos = pad.GetPosition()
            px, py = frm(pos.x), frm(pos.y)
            bb = pad.GetBoundingBox()
            hw = max(frm(bb.GetWidth()) * 0.5, 0.3)
            hh = max(frm(bb.GetHeight()) * 0.5, 0.3)
            drill = frm(pad.GetDrillSize().x) if pad.HasDrilledHole() else 0.0
            obstacles.append(
                {
                    "ref": ref,
                    "pad_num": pad.GetNumber(),
                    "net": pad.GetNetname(),
                    "x": px,
                    "y": py,
                    "hw": hw,
                    "hh": hh,
                    "drill": drill,
                    "is_pth": pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH),
                }
            )
    return obstacles


def point_clear_for_via(x, y, net_name, via_size, via_drill, obstacles, placed_vias, track_boxes=()):
    """Check copper, drill, board-edge, and finger keepout clearances for a candidate via."""
    # Inside main card body and left of J1 edge fingers
    if not (56.8 <= x <= 193.6 and 46.8 <= y <= 158.9):
        return False
    # Clear of MH1 (57.175, 50.7) and MH2 (57.175, 155.0)
    for hx, hy in ((57.175, 50.70), (57.175, 155.00)):
        if math.hypot(x - hx, y - hy) < 2.2:
            return False

    via_r = via_size * 0.5
    drill_r = via_drill * 0.5

    for ob in obstacles:
        # Drill-to-drill check applies against EVERY drilled pad (including GND PTH)
        if ob["drill"] > 0:
            min_cc = (ob["drill"] * 0.5) + drill_r + 0.32
            if math.hypot(x - ob["x"], y - ob["y"]) < min_cc:
                return False

        # Non-GND pads (or any SMD pad not matching net) require copper + hole clearance
        if ob["net"] != net_name or ob["is_pth"]:
            dx = max(0.0, abs(x - ob["x"]) - ob["hw"])
            dy = max(0.0, abs(y - ob["y"]) - ob["hh"])
            dist_edge = math.hypot(dx, dy)
            req = (via_r + 0.25) if ob["net"] != net_name else (via_r + 0.15)
            if dist_edge < req:
                return False

    for vx, vy, vnet, vsize, vdrill in placed_vias:
        dist = math.hypot(x - vx, y - vy)
        min_drill_cc = drill_r + vdrill * 0.5 + 0.32
        min_cu_cc = via_r + vsize * 0.5 + (0.25 if vnet != net_name else 0.10)
        if dist < max(min_drill_cc, min_cu_cc):
            return False

    return True


def stitch_j1_edge_fingers(board, obstacles, placed_vias):
    """Connect front & back SMD edge-finger pads of J1 via a single row of vias at X=193.0."""
    j1 = board.FindFootprintByReference("J1")
    assert j1 is not None, "Missing J1!"
    by_num = {}
    for p in j1.Pads():
        net = p.GetNetname()
        if not net or net.startswith("unconnected-"):
            continue
        by_num.setdefault(p.GetNumber(), []).append(p)

    count = 0
    for pnum in sorted(by_num, key=lambda s: int(s)):
        pads = by_num[pnum]
        net_obj = pads[0].GetNet()
        net_name = net_obj.GetNetname()
        py = frm(pads[0].GetPosition().y)
        px = frm(pads[0].GetPosition().x)  # 198.50 (left pad edge = 194.50)
        vx = 193.0
        pwr = is_power_net(net_name)
        w = 0.50 if pwr else 0.25
        vsize, vdrill = (0.80, 0.40) if pwr else (0.60, 0.30)

        add_via(board, net_obj, vx, py, size_mm=vsize, drill_mm=vdrill)
        placed_vias.append((vx, py, net_name, vsize, vdrill))
        # Short F.Cu and B.Cu bridges from X=193.0 into left edge of both fingers (X=195.4)
        add_seg(board, net_obj, vx, py, min(px, 195.4), py, width_mm=w, layer=pcbnew.F_Cu)
        add_seg(board, net_obj, vx, py, min(px, 195.4), py, width_mm=w, layer=pcbnew.B_Cu)
        count += 1
    print(f"Stitched {count} active double-sided J1 edge-finger pairs at X=193.0 mm.")


def route_daisy_audio_out(board, placed_vias):
    """Pre-route shielded In2.Cu stripline for DAISY_AUDIO_OUT (J_DAISY_L1-18 -> R30-1 -> R10-2)."""
    net_obj = board.FindNet("DAISY_AUDIO_OUT")
    assert net_obj is not None, "Missing DAISY_AUDIO_OUT net!"
    j_l = board.FindFootprintByReference("J_DAISY_L1").FindPadByNumber("18")
    r30_1 = board.FindFootprintByReference("R30").FindPadByNumber("1")
    r10_2 = board.FindFootprintByReference("R10").FindPadByNumber("2")
    sx, sy = frm(j_l.GetPosition().x), frm(j_l.GetPosition().y)  # (95.00, 133.18)
    rx, ry = frm(r30_1.GetPosition().x), frm(r30_1.GetPosition().y)  # (126.80, 87.33)
    rx2, ry2 = frm(r10_2.GetPosition().x), frm(r10_2.GetPosition().y)  # (129.68, 87.50)

    vx, vy = 125.60, 88.60
    # J_DAISY_L1-18 PTH -> mid-pin gap between J_DAISY_R1 pins 2/3 (Y=134.45) -> X=121.0 In2.Cu -> (vx, vy)
    add_seg(board, net_obj, sx, sy, 97.50, sy, width_mm=0.25, layer=pcbnew.In2_Cu)
    add_seg(board, net_obj, 97.50, sy, 98.77, 134.45, width_mm=0.25, layer=pcbnew.In2_Cu)
    add_seg(board, net_obj, 98.77, 134.45, 121.00, 134.45, width_mm=0.25, layer=pcbnew.In2_Cu)
    add_seg(board, net_obj, 121.00, 134.45, 121.00, vy, width_mm=0.25, layer=pcbnew.In2_Cu)
    add_seg(board, net_obj, 121.00, vy, vx, vy, width_mm=0.25, layer=pcbnew.In2_Cu)
    add_via(board, net_obj, vx, vy, size_mm=0.55, drill_mm=0.30)
    placed_vias.append((vx, vy, "DAISY_AUDIO_OUT", 0.55, 0.30))
    add_seg(board, net_obj, vx, vy, rx, ry, width_mm=0.25, layer=pcbnew.F_Cu)
    add_seg(board, net_obj, rx, ry, rx2, ry2, width_mm=0.25, layer=pcbnew.F_Cu)
    print("Pre-routed shielded In2.Cu stripline for DAISY_AUDIO_OUT.")


def route_u7_matrix_bridges(board):
    """Pre-route colinear ~2mm F.Cu bridges in U7 CCOS matrix (locked via DSN type fix)."""
    pairs = [
        ("R15", "1", "R16", "2"),
        ("R17", "1", "R18", "1"),
        ("R21", "1", "R22", "2"),
    ]
    for r_a, p_a, r_b, p_b in pairs:
        pad_a = board.FindFootprintByReference(r_a).FindPadByNumber(p_a)
        pad_b = board.FindFootprintByReference(r_b).FindPadByNumber(p_b)
        assert pad_a is not None and pad_b is not None, f"Missing pad {r_a}-{p_a} or {r_b}-{p_b}"
        net_a, net_b = pad_a.GetNetname(), pad_b.GetNetname()
        assert net_a and net_a == net_b, f"Net mismatch: {r_a}-{p_a}({net_a}) vs {r_b}-{p_b}({net_b})"
        add_seg(
            board,
            pad_a.GetNet(),
            frm(pad_a.GetPosition().x),
            frm(pad_a.GetPosition().y),
            frm(pad_b.GetPosition().x),
            frm(pad_b.GetPosition().y),
            width_mm=0.20,
            layer=pcbnew.F_Cu,
        )
    print(f"Pre-routed {len(pairs)} colinear U7 F.Cu matrix bridges.")


def route_out_p_bridge(board, placed_vias):
    """Pre-route In2.Cu 2-via bridge for OUT_P across D7/D8 -> R20 + R19.1 (locked via DSN type fix)."""
    net_obj = board.FindNet("OUT_P")
    assert net_obj is not None, "Missing OUT_P net!"
    d7_2 = board.FindFootprintByReference("D7").FindPadByNumber("2")
    d8_1 = board.FindFootprintByReference("D8").FindPadByNumber("1")
    r20_1 = board.FindFootprintByReference("R20").FindPadByNumber("1")
    r19_1 = board.FindFootprintByReference("R19").FindPadByNumber("1")
    assert d7_2 is not None and d8_1 is not None and r20_1 is not None and r19_1 is not None
    x1, y_d7 = frm(d7_2.GetPosition().x), frm(d7_2.GetPosition().y)
    x_d8, y_d8 = frm(d8_1.GetPosition().x), frm(d8_1.GetPosition().y)
    x2, y_r20 = frm(r20_1.GetPosition().x), frm(r20_1.GetPosition().y)
    xr19, yr19 = frm(r19_1.GetPosition().x), frm(r19_1.GetPosition().y)
    ymid = 76.80

    add_seg(board, net_obj, xr19, yr19, x1, yr19, width_mm=0.25, layer=pcbnew.F_Cu)
    add_seg(board, net_obj, x1, yr19, x1, ymid, width_mm=0.25, layer=pcbnew.F_Cu)
    add_seg(board, net_obj, x1, y_d7, x1, ymid, width_mm=0.25, layer=pcbnew.F_Cu)
    add_seg(board, net_obj, x1, ymid, x_d8, y_d8, width_mm=0.25, layer=pcbnew.F_Cu)
    add_via(board, net_obj, x1, ymid, size_mm=0.55, drill_mm=0.30)
    placed_vias.append((x1, ymid, "OUT_P", 0.55, 0.30))

    add_seg(board, net_obj, x1, ymid, x2, ymid, width_mm=0.25, layer=pcbnew.In2_Cu)

    add_via(board, net_obj, x2, ymid, size_mm=0.55, drill_mm=0.30)
    placed_vias.append((x2, ymid, "OUT_P", 0.55, 0.30))
    add_seg(board, net_obj, x2, ymid, x2, y_r20, width_mm=0.25, layer=pcbnew.F_Cu)
    print(f"Pre-routed In2.Cu 2-via bridge for OUT_P ({x1:.2f},{ymid:.2f}) -> ({x2:.2f},{ymid:.2f}).")


def route_out_n_bridge(board, placed_vias):
    """Pre-route B.Cu 2-via bridge for OUT_N across D9/D10 -> R26 -> R25.1 (avoids -16V In2.Cu bridge)."""
    net_obj = board.FindNet("OUT_N")
    assert net_obj is not None, "Missing OUT_N net!"
    d9_2 = board.FindFootprintByReference("D9").FindPadByNumber("2")
    d10_1 = board.FindFootprintByReference("D10").FindPadByNumber("1")
    r26_1 = board.FindFootprintByReference("R26").FindPadByNumber("1")
    r25_1 = board.FindFootprintByReference("R25").FindPadByNumber("1")
    assert d9_2 is not None and d10_1 is not None and r26_1 is not None and r25_1 is not None
    x1, y_d9 = frm(d9_2.GetPosition().x), frm(d9_2.GetPosition().y)
    x_d10, y_d10 = frm(d10_1.GetPosition().x), frm(d10_1.GetPosition().y)
    x2, y_r26 = frm(r26_1.GetPosition().x), frm(r26_1.GetPosition().y)
    xr25, yr25 = frm(r25_1.GetPosition().x), frm(r25_1.GetPosition().y)
    ymid = 85.80

    add_seg(board, net_obj, xr25, yr25, x1, yr25, width_mm=0.25, layer=pcbnew.F_Cu)
    add_seg(board, net_obj, x1, yr25, x1, ymid, width_mm=0.25, layer=pcbnew.F_Cu)
    add_seg(board, net_obj, x1, y_d9, x1, ymid, width_mm=0.25, layer=pcbnew.F_Cu)
    add_seg(board, net_obj, x1, ymid, x_d10, y_d10, width_mm=0.25, layer=pcbnew.F_Cu)
    add_via(board, net_obj, x1, ymid, size_mm=0.55, drill_mm=0.30)
    placed_vias.append((x1, ymid, "OUT_N", 0.55, 0.30))

    add_seg(board, net_obj, x1, ymid, x2, ymid, width_mm=0.25, layer=pcbnew.B_Cu)

    add_via(board, net_obj, x2, ymid, size_mm=0.55, drill_mm=0.30)
    placed_vias.append((x2, ymid, "OUT_N", 0.55, 0.30))
    add_seg(board, net_obj, x2, ymid, x2, y_r26, width_mm=0.25, layer=pcbnew.F_Cu)
    print(f"Pre-routed B.Cu 2-via bridge for OUT_N ({x1:.2f},{ymid:.2f}) -> ({x2:.2f},{ymid:.2f}) + R25.1.")


def route_extra_critical_links(board, obstacles, placed_vias):
    """Pre-route Net-(U4A--) (R13.1->R14.2), OUT_P (R24.2->D7.2), & GPIO_ENC_A_D15 (R38.1->J_DAISY_R1.2)."""
    u4_net = board.FindNet("Net-(U4A--)")
    r13_1 = board.FindFootprintByReference("R13").FindPadByNumber("1")
    r14_2 = board.FindFootprintByReference("R14").FindPadByNumber("2")
    if u4_net and r13_1 and r14_2:
        rx, ry = frm(r13_1.GetPosition().x), frm(r13_1.GetPosition().y)
        r14x, r14y = frm(r14_2.GetPosition().x), frm(r14_2.GetPosition().y)
        # Detour right at X=147.80 to clear R14.1 [Net-(C27-Pad1)] at (145.80, 73.025)
        detour_x = 147.80
        add_seg(board, u4_net, rx, ry, detour_x, ry, 0.25, pcbnew.F_Cu)
        add_seg(board, u4_net, detour_x, ry, detour_x, r14y, 0.25, pcbnew.F_Cu)
        add_seg(board, u4_net, detour_x, r14y, r14x, r14y, 0.25, pcbnew.F_Cu)
        print("Pre-routed F.Cu detour for Net-(U4A--) R13.1->R14.2 clear of R14.1.")

    outn_net = board.FindNet("OUT_N")
    r18_2 = board.FindFootprintByReference("R18").FindPadByNumber("2")
    if outn_net and r18_2:
        px, py = frm(r18_2.GetPosition().x), frm(r18_2.GetPosition().y)
        for vx, vy in ((162.60, 58.80), (px, 57.30), (162.60, 57.30)):
            if point_clear_for_via(vx, vy, "OUT_N", 0.55, 0.30, obstacles, placed_vias):
                add_seg(board, outn_net, px, py, vx, vy, 0.25, pcbnew.F_Cu)
                add_via(board, outn_net, vx, vy, 0.55, 0.30)
                placed_vias.append((vx, vy, "OUT_N", 0.55, 0.30))
                add_seg(board, outn_net, vx, vy, vx, 64.00, 0.25, pcbnew.B_Cu)
                add_seg(board, outn_net, vx, 64.00, 152.50, 64.00, 0.25, pcbnew.B_Cu)
                add_seg(board, outn_net, 152.50, 64.00, 152.50, 85.80, 0.25, pcbnew.B_Cu)
                add_seg(board, outn_net, 152.50, 85.80, 174.15, 85.80, 0.25, pcbnew.B_Cu)
                print(f"Pre-routed B.Cu bridge for OUT_N R18.2->({vx:.2f},{vy:.2f})->(174.15,85.80).")
                break

    outp_net = board.FindNet("OUT_P")
    r24_2 = board.FindFootprintByReference("R24").FindPadByNumber("2")
    d7_2 = board.FindFootprintByReference("D7").FindPadByNumber("2")
    if outp_net and r24_2 and d7_2:
        px, py = frm(r24_2.GetPosition().x), frm(r24_2.GetPosition().y)
        dx, dy = frm(d7_2.GetPosition().x), frm(d7_2.GetPosition().y)
        v1x, v1y = 165.40, 82.60
        if point_clear_for_via(v1x, v1y, "OUT_P", 0.55, 0.30, obstacles, placed_vias):
            add_seg(board, outp_net, px, py, v1x, py, 0.25, pcbnew.F_Cu)
            add_seg(board, outp_net, v1x, py, v1x, v1y, 0.25, pcbnew.F_Cu)
            add_via(board, outp_net, v1x, v1y, 0.55, 0.30)
            placed_vias.append((v1x, v1y, "OUT_P", 0.55, 0.30))
            add_seg(board, outp_net, v1x, v1y, dx, 76.80, 0.25, pcbnew.B_Cu)
            print("Pre-routed B.Cu bridge for OUT_P R24.2->D7.2.")

    enc_a_net = board.FindNet("GPIO_ENC_A_D15")
    r38_1 = board.FindFootprintByReference("R38").FindPadByNumber("1")
    jd_2 = board.FindFootprintByReference("J_DAISY_R1").FindPadByNumber("2")
    if enc_a_net and r38_1 and jd_2:
        assert r38_1.GetNetname() == "GPIO_ENC_A_D15", f"Unexpected R38.1 net {r38_1.GetNetname()}"
        sx, sy = frm(r38_1.GetPosition().x), frm(r38_1.GetPosition().y)
        dx, dy = frm(jd_2.GetPosition().x), frm(jd_2.GetPosition().y)
        vx, vy = 85.40, 121.80
        if point_clear_for_via(vx, vy, "GPIO_ENC_A_D15", 0.55, 0.30, obstacles, placed_vias):
            add_seg(board, enc_a_net, sx, sy, vx, sy, 0.25, pcbnew.F_Cu)
            add_seg(board, enc_a_net, vx, sy, vx, vy, 0.25, pcbnew.F_Cu)
            add_via(board, enc_a_net, vx, vy, 0.55, 0.30)
            placed_vias.append((vx, vy, "GPIO_ENC_A_D15", 0.55, 0.30))
            # Route below J_DAISY_L1 (Y=141.0) on B.Cu so the Y=128 corridor stays clear for DAISY_AUDIO_IN
            add_seg(board, enc_a_net, vx, vy, 89.00, vy, 0.25, pcbnew.B_Cu)
            add_seg(board, enc_a_net, 89.00, vy, 89.00, 141.00, 0.25, pcbnew.B_Cu)
            add_seg(board, enc_a_net, 89.00, 141.00, 107.00, 141.00, 0.25, pcbnew.B_Cu)
            add_seg(board, enc_a_net, 107.00, 141.00, 107.00, dy, 0.25, pcbnew.B_Cu)
            add_seg(board, enc_a_net, 107.00, dy, dx, dy, 0.25, pcbnew.B_Cu)
            print("Pre-routed B.Cu bridge for GPIO_ENC_A_D15 (R38.1->J_DAISY_R1.2).")

    daisy_in_net = board.FindNet("DAISY_AUDIO_IN")
    jdl_16 = board.FindFootprintByReference("J_DAISY_L1").FindPadByNumber("16")
    d15_1 = board.FindFootprintByReference("D15").FindPadByNumber("1")
    if daisy_in_net and jdl_16 and d15_1:
        assert d15_1.GetNetname() == "DAISY_AUDIO_IN", f"Unexpected D15.1 net {d15_1.GetNetname()}"
        sx, sy = frm(jdl_16.GetPosition().x), frm(jdl_16.GetPosition().y)
        px, py = frm(d15_1.GetPosition().x), frm(d15_1.GetPosition().y)
        for vx, vy in ((123.50, py), (123.50, 117.50), (122.50, py)):
            if point_clear_for_via(vx, vy, "DAISY_AUDIO_IN", 0.55, 0.30, obstacles, placed_vias):
                # Cross J_DAISY_R1 cleanly at Y=126.83 (midpoint between Pin 5 @ 128.10 and Pin 6 @ 125.56)
                ymid = 126.83
                add_seg(board, daisy_in_net, sx, sy, 105.00, sy, 0.25, pcbnew.B_Cu)
                add_seg(board, daisy_in_net, 105.00, sy, 106.27, ymid, 0.25, pcbnew.B_Cu)
                add_seg(board, daisy_in_net, 106.27, ymid, 118.50, ymid, 0.25, pcbnew.B_Cu)
                add_seg(board, daisy_in_net, 118.50, ymid, 118.50, vy, 0.25, pcbnew.B_Cu)
                add_seg(board, daisy_in_net, 118.50, vy, vx, vy, 0.25, pcbnew.B_Cu)
                add_via(board, daisy_in_net, vx, vy, 0.55, 0.30)
                placed_vias.append((vx, vy, "DAISY_AUDIO_IN", 0.55, 0.30))
                add_seg(board, daisy_in_net, vx, vy, px, py, 0.25, pcbnew.F_Cu)
                print(f"Pre-routed B.Cu bridge for DAISY_AUDIO_IN J_DAISY_L1.16->({vx:.2f},{vy:.2f})->D15.1.")
                break


def route_rail_bridges(board, obstacles, placed_vias):
    """Route In2.Cu/B.Cu rail bridges for -16V (D6-2<->D8-2<->D10-2) and +16V (U2-8<->D3-1)."""
    existing_vias = {
        (v.GetNetname(), round(frm(v.GetPosition().x), 2), round(frm(v.GetPosition().y), 2))
        for v in board.GetTracks()
        if isinstance(v, pcbnew.PCB_VIA)
    }
    existing_segs = {
        (
            t.GetNetname(),
            t.GetLayer(),
            round(frm(t.GetStart().x), 2),
            round(frm(t.GetStart().y), 2),
            round(frm(t.GetEnd().x), 2),
            round(frm(t.GetEnd().y), 2),
        )
        for t in board.GetTracks()
        if isinstance(t, pcbnew.PCB_TRACK) and not isinstance(t, pcbnew.PCB_VIA)
    }

    def ensure_seg(net_obj, x1, y1, x2, y2, w, layer):
        n = net_obj.GetNetname()
        k1 = (n, layer, round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2))
        k2 = (n, layer, round(x2, 2), round(y2, 2), round(x1, 2), round(y1, 2))
        if k1 not in existing_segs and k2 not in existing_segs:
            add_seg(board, net_obj, x1, y1, x2, y2, width_mm=w, layer=layer)
            existing_segs.add(k1)

    def ensure_via(net_obj, vx, vy, sz=0.60, dr=0.30):
        n = net_obj.GetNetname()
        kv = (n, round(vx, 2), round(vy, 2))
        if kv not in existing_vias:
            add_via(board, net_obj, vx, vy, size_mm=sz, drill_mm=dr)
            existing_vias.add(kv)
            placed_vias.append((vx, vy, n, sz, dr))

    # 1. -16V bridge: D8-2 (177.45, 78.40) -> D10-2 (177.45, 87.40)
    m16_net = board.FindNet("-16V")
    assert m16_net is not None, "Missing -16V net!"
    d8_2 = board.FindFootprintByReference("D8").FindPadByNumber("2")
    d10_2 = board.FindFootprintByReference("D10").FindPadByNumber("2")
    x_d8, y_d8 = frm(d8_2.GetPosition().x), frm(d8_2.GetPosition().y)
    x_d10, y_d10 = frm(d10_2.GetPosition().x), frm(d10_2.GetPosition().y)
    v1_y, v2_y = 79.80, 88.80
    ensure_seg(m16_net, x_d8, y_d8, x_d8, v1_y, 0.40, pcbnew.F_Cu)
    ensure_via(m16_net, x_d8, v1_y, 0.60, 0.30)
    ensure_seg(m16_net, x_d8, v1_y, x_d10, v2_y, 0.40, pcbnew.In2_Cu)
    ensure_via(m16_net, x_d10, v2_y, 0.60, 0.30)
    ensure_seg(m16_net, x_d10, v2_y, x_d10, y_d10, 0.40, pcbnew.F_Cu)

    # Bridge main -16V (D6-2 @ 162.85, 100.20) to D10-2 via (177.45, 88.80) on B.Cu
    d6_2 = board.FindFootprintByReference("D6").FindPadByNumber("2")
    x_d6, y_d6 = frm(d6_2.GetPosition().x), frm(d6_2.GetPosition().y)
    m16_vx_vy = next(
        ((vx, vy) for (n, vx, vy) in existing_vias if n == "-16V" and 162.5 <= vx <= 165.0 and 99.5 <= vy <= 102.5),
        None,
    )
    if m16_vx_vy is None:
        for cx, cy in ((164.35, 100.20), (162.85, 101.80), (164.35, 101.60)):
            if point_clear_for_via(cx, cy, "-16V", 0.60, 0.30, obstacles, placed_vias):
                m16_vx_vy = (cx, cy)
                break
    if m16_vx_vy is not None:
        vx, vy = m16_vx_vy
        ensure_seg(m16_net, x_d6, y_d6, vx, vy, 0.40, pcbnew.F_Cu)
        ensure_via(m16_net, vx, vy, 0.60, 0.30)
        ensure_seg(m16_net, vx, vy, x_d10, vy, 0.40, pcbnew.B_Cu)
        ensure_seg(m16_net, x_d10, vy, x_d10, v2_y, 0.40, pcbnew.B_Cu)

    # 2. +16V bridge: U2-8 PTH (147.80, 104.78) -> D3-1 (162.85, 116.80)
    p16_net = board.FindNet("+16V")
    assert p16_net is not None, "Missing +16V net!"
    u2_8 = board.FindFootprintByReference("U2").FindPadByNumber("8")
    d3_1 = board.FindFootprintByReference("D3").FindPadByNumber("1")
    ux, uy = frm(u2_8.GetPosition().x), frm(u2_8.GetPosition().y)
    dx, dy = frm(d3_1.GetPosition().x), frm(d3_1.GetPosition().y)
    ensure_seg(p16_net, ux, uy, 146.20, 106.38, 0.40, pcbnew.In2_Cu)
    ensure_seg(p16_net, 146.20, 106.38, 146.20, 118.40, 0.40, pcbnew.In2_Cu)
    ensure_seg(p16_net, 146.20, 118.40, dx, 118.40, 0.40, pcbnew.In2_Cu)
    ensure_via(p16_net, dx, 118.40, 0.60, 0.30)
    ensure_seg(p16_net, dx, 118.40, dx, dy, 0.40, pcbnew.F_Cu)
    print("Applied In2.Cu power rail bridges for -16V (D8-2<->D10-2) and +16V (U2-8<->D3-1).")


def fanout_gnd_smd_pads(board, gnd_net, obstacles, placed_vias):
    """Tie every SMD GND pad (other than J1) directly down to In1.Cu via short stub + via."""
    # Gather component centers so fanout prefers outward direction when free
    fp_centers = {}
    for fp in board.GetFootprints():
        pads = [p for p in fp.Pads() if p.GetNumber()]
        if pads:
            cx = sum(frm(p.GetPosition().x) for p in pads) / len(pads)
            cy = sum(frm(p.GetPosition().y) for p in pads) / len(pads)
            fp_centers[fp.GetReference()] = (cx, cy)

    fanned = 0
    skipped = []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if ref == "J1":
            continue
        cx, cy = fp_centers.get(ref, (frm(fp.GetPosition().x), frm(fp.GetPosition().y)))
        for pad in sorted(fp.Pads(), key=lambda p: p.GetNumber()):
            if pad.GetNetname() != "GND":
                continue
            if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                continue  # PTH connects directly on In1.Cu / B.Cu

            px, py = frm(pad.GetPosition().x), frm(pad.GetPosition().y)
            # Preferred outward unit vector from component centroid
            ux, uy = px - cx, py - cy
            ulen = math.hypot(ux, uy)
            if ulen > 0.05:
                ux, uy = ux / ulen, uy / ulen
            else:
                ux, uy = 1.0, 0.0

            # Generate sorted candidate via positions around (px, py)
            candidates = []
            for dist in (1.05, 1.25, 1.45, 1.70, 2.00, 0.85):
                # 16 compass angles + explicit cardinal + outward direction
                dirs = [(ux, uy)]
                for k in range(16):
                    ang = 2.0 * math.pi * k / 16.0
                    dirs.append((math.cos(ang), math.sin(ang)))
                for dx_u, dy_u in dirs:
                    vx = round(px + dx_u * dist, 3)
                    vy = round(py + dy_u * dist, 3)
                    dot = dx_u * ux + dy_u * uy
                    # Prefer outward and shorter stubs
                    score = dist - 0.35 * dot
                    candidates.append((score, vx, vy))
            candidates.sort(key=lambda t: t[0])

            chosen = None
            for _, vx, vy in candidates:
                if point_clear_for_via(vx, vy, "GND", 0.60, 0.30, obstacles, placed_vias):
                    chosen = (vx, vy)
                    break

            if chosen is None:
                skipped.append((ref, pad.GetNumber(), px, py))
                continue

            vx, vy = chosen
            add_via(board, gnd_net, vx, vy, size_mm=0.60, drill_mm=0.30)
            placed_vias.append((vx, vy, "GND", 0.60, 0.30))
            add_seg(board, gnd_net, px, py, vx, vy, width_mm=0.30, layer=pcbnew.F_Cu)
            fanned += 1

    print(f"Fanned out {fanned} SMD GND pads directly to In1.Cu plane (skipped={len(skipped)}).")
    if skipped:
        for item in skipped:
            print("  SKIPPED GND FANOUT:", item)
        raise RuntimeError(f"Failed to fan out {len(skipped)} SMD GND pads!")


def configure_board_netclasses(board):
    """Apply Default (0.25/0.20) & Power (0.50/0.20) netclasses in memory for DSN export."""
    ds = board.GetDesignSettings()
    ns = ds.m_NetSettings

    nc_def = ns.GetDefaultNetclass()
    nc_def.SetTrackWidth(mm(0.25))
    nc_def.SetClearance(mm(0.20))
    nc_def.SetViaDiameter(mm(0.60))
    nc_def.SetViaDrill(mm(0.30))

    if ns.HasNetclass("Power"):
        nc_pwr = ns.GetNetClassByName("Power")
    else:
        nc_pwr = pcbnew.NETCLASS("Power")
        ns.SetNetclass("Power", nc_pwr)
    nc_pwr.SetTrackWidth(mm(0.50))
    nc_pwr.SetClearance(mm(0.20))
    nc_pwr.SetViaDiameter(mm(0.80))
    nc_pwr.SetViaDrill(mm(0.40))

    # Assign pattern rules so ExportSpecctraDSN classifies every power net cleanly
    for pat in ("+16V*", "-16V*", "+5V*", "3V3_*", "GND", "CHASSIS_GND"):
        ns.SetNetclassPatternAssignment(pat, "Power")
    ns.RecomputeEffectiveNetclasses()


def add_perimeter_stitching_vias(board, gnd_net, obstacles, placed_vias):
    """Add GND stitching vias along card perimeter and the X=122.2 analog/digital moat."""
    track_objs = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]

    def clear_of_tracks(x, y, via_r=0.30, clr=0.25):
        for tr in track_objs:
            if tr.GetNetname() == "GND":
                continue
            sx, sy = frm(tr.GetStart().x), frm(tr.GetStart().y)
            ex, ey = frm(tr.GetEnd().x), frm(tr.GetEnd().y)
            tw = frm(tr.GetWidth()) * 0.5
            vx, vy = ex - sx, ey - sy
            l2 = vx * vx + vy * vy
            if l2 < 1e-9:
                d = math.hypot(x - sx, y - sy)
            else:
                t = max(0.0, min(1.0, ((x - sx) * vx + (y - sy) * vy) / l2))
                d = math.hypot(x - (sx + t * vx), y - (sy + t * vy))
            if d < (via_r + tw + clr):
                return False
        return True

    stitch_pts = []
    # Top & bottom rails perimeter
    for x in (68, 82, 98, 114, 130, 146, 162, 178, 190):
        stitch_pts.append((float(x), 48.0))
        stitch_pts.append((float(x), 158.0))
    # Analog/digital moat X = 122.25 (skirting around audio/5V bridge tracks)
    for y in (55, 65, 75, 85, 95, 105, 115, 125, 135, 145):
        stitch_pts.append((122.25, float(y)))
    # Right boundary just left of J1 stitching vias
    for y in (52, 62, 70, 95, 115, 136, 148):
        stitch_pts.append((191.5, float(y)))

    added = 0
    for sx, sy in stitch_pts:
        if not point_clear_for_via(sx, sy, "GND", 0.60, 0.30, obstacles, placed_vias):
            continue
        if not clear_of_tracks(sx, sy, 0.30, 0.30):
            continue
        add_via(board, gnd_net, sx, sy, size_mm=0.60, drill_mm=0.30)
        placed_vias.append((sx, sy, "GND", 0.60, 0.30))
        added += 1
    print(f"Added {added} perimeter & moat GND stitching vias.")


def run_freerouting(board, work_dir):
    raw_dsn = work_dir / "raw.dsn"
    clean_dsn = work_dir / "freerouting.dsn"
    out_ses = work_dir / "freerouting.ses"

    board.BuildConnectivity()
    ok = pcbnew.ExportSpecctraDSN(board, str(raw_dsn))
    assert ok and raw_dsn.is_file(), "ExportSpecctraDSN failed!"

    # Sanitize special symbols, ensure line 1 has no spaces (plugin.py pattern),
    # and lock In1.Cu as a non-routed power/ground plane so 0 tracks ever enter In1.Cu.
    # (KiCad already exports our In1.Cu GND plane, wire_keepout, and J1 via_keepouts.)
    raw_txt = raw_dsn.read_text(encoding="utf-8", errors="replace")
    raw_txt = re.sub(r"^[^\n]*\n", "(pcb freerouting.dsn\n", raw_txt, count=1)
    raw_txt = re.sub(r"[ΩµΦ]", "", raw_txt)
    raw_txt, n_in1 = re.subn(
        r"(\(layer\s+In1\.Cu\s*\r?\n\s*\(type\s+)signal(\))",
        r"\1power\2",
        raw_txt,
    )
    assert n_in1 == 1, f"Expected 1 In1.Cu layer block in DSN, patched {n_in1}"
    # Lock pre-routed tracks/vias (J1 stitches, GND stubs, DAISY_AUDIO_OUT, U7 bridges)
    raw_txt, n_fixed = re.subn(r"\(type\s+route\)", "(type fix)", raw_txt)
    print(f"Locked {n_fixed} pre-routed DSN wiring items as (type fix).")
    clean_dsn.write_text(raw_txt, encoding="utf-8")

    cmd = [
        "java",
        "-jar",
        str(FREEROUTING_JAR),
        "-de",
        str(clean_dsn),
        "-do",
        str(out_ses),
        "-inc",
        "GND_Plane",
        "-mp",
        "45",
        "-da",
        "--gui.enabled=false",
    ]
    env = os.environ.copy()
    env["FREEROUTING__ROUTER__OPTIMIZER__MAX_PASSES"] = "2"
    print("Running FreeRouting headless:", " ".join(cmd))
    res = subprocess.run(cmd, env=env, timeout=240)
    if res.returncode != 0 or not out_ses.is_file() or out_ses.stat().st_size == 0:
        raise RuntimeError(f"FreeRouting failed (rc={res.returncode})")

    # Snapshot all pre-routed tracks & vias before ImportSpecctraSES, because
    # FreeRouting omits (type fix) / -inc GND_Plane wiring from .ses and KiCad's
    # ImportSpecctraSES clears pre-existing tracks/vias not listed in the .ses file.
    saved_tracks = [
        (
            t.GetNetname(),
            t.GetLayer(),
            t.GetStart().x,
            t.GetStart().y,
            t.GetEnd().x,
            t.GetEnd().y,
            t.GetWidth(),
        )
        for t in board.GetTracks()
        if isinstance(t, pcbnew.PCB_TRACK) and not isinstance(t, pcbnew.PCB_VIA)
    ]
    saved_vias = [
        (
            v.GetNetname(),
            v.GetPosition().x,
            v.GetPosition().y,
            v.GetWidth(pcbnew.F_Cu),
            v.GetDrillValue(),
        )
        for v in board.GetTracks()
        if isinstance(v, pcbnew.PCB_VIA)
    ]

    ok_ses = pcbnew.ImportSpecctraSES(board, str(out_ses))
    assert ok_ses, "ImportSpecctraSES failed!"
    print(f"Imported routed Specctra SES ({out_ses.stat().st_size} bytes).")

    existing_tracks = {
        (
            t.GetNetname(),
            t.GetLayer(),
            t.GetStart().x,
            t.GetStart().y,
            t.GetEnd().x,
            t.GetEnd().y,
        )
        for t in board.GetTracks()
        if isinstance(t, pcbnew.PCB_TRACK) and not isinstance(t, pcbnew.PCB_VIA)
    }
    existing_vias = {
        (v.GetNetname(), v.GetPosition().x, v.GetPosition().y)
        for v in board.GetTracks()
        if isinstance(v, pcbnew.PCB_VIA)
    }
    restored_tracks = 0
    for net_name, layer, sx_nm, sy_nm, ex_nm, ey_nm, width_nm in saved_tracks:
        k_fwd = (net_name, layer, sx_nm, sy_nm, ex_nm, ey_nm)
        k_rev = (net_name, layer, ex_nm, ey_nm, sx_nm, sy_nm)
        if k_fwd in existing_tracks or k_rev in existing_tracks:
            continue
        net_obj = board.FindNet(net_name)
        assert net_obj is not None, f"Missing net {net_name} while restoring track"
        tr = pcbnew.PCB_TRACK(board)
        tr.SetNet(net_obj)
        tr.SetLayer(layer)
        tr.SetStart(pcbnew.VECTOR2I(sx_nm, sy_nm))
        tr.SetEnd(pcbnew.VECTOR2I(ex_nm, ey_nm))
        tr.SetWidth(width_nm)
        board.Add(tr)
        existing_tracks.add(k_fwd)
        restored_tracks += 1

    restored_vias = 0
    for net_name, vx_nm, vy_nm, width_nm, drill_nm in saved_vias:
        kv = (net_name, vx_nm, vy_nm)
        if kv in existing_vias:
            continue
        net_obj = board.FindNet(net_name)
        assert net_obj is not None, f"Missing net {net_name} while restoring via"
        via = pcbnew.PCB_VIA(board)
        via.SetNet(net_obj)
        via.SetViaType(pcbnew.VIATYPE_THROUGH)
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetPosition(pcbnew.VECTOR2I(vx_nm, vy_nm))
        via.SetWidth(width_nm)
        via.SetDrill(drill_nm)
        board.Add(via)
        existing_vias.add(kv)
        restored_vias += 1
    print(f"Restored {restored_tracks} locked tracks and {restored_vias} locked vias post-SES.")


def main():
    skip_fr = "--skip-freerouting" in sys.argv
    assert skip_fr or FREEROUTING_JAR.is_file(), f"Missing FreeRouting JAR: {FREEROUTING_JAR}"
    work_dir = Path(tempfile.mkdtemp(prefix="icio500_fr_"))
    try:
        work_pcb = work_dir / "icio500_carrier.kicad_pcb"
        work_pro = work_dir / "icio500_carrier.kicad_pro"
        shutil.copy2(BOARD_PATH, work_pcb)
        pro_src = BOARD_PATH.with_suffix(".kicad_pro")
        if not pro_src.is_file():
            pro_src = Path("kicad/icio500_rev3.kicad_pro")
        shutil.copy2(pro_src, work_pro)

        board = pcbnew.LoadBoard(str(work_pcb))
        assert board is not None, f"Failed to load {BOARD_PATH}"

        pre_fps, pre_nets = snapshot_board(board)
        assert len(pre_fps) == 135, f"Expected 135 footprints, got {len(pre_fps)}"

        gnd_net = board.FindNet("GND")
        assert gnd_net is not None, "GND net not found!"
        obstacles = build_obstacle_index(board)

        if skip_fr:
            placed_vias = [
                (
                    frm(v.GetPosition().x),
                    frm(v.GetPosition().y),
                    v.GetNetname(),
                    v.GetWidth(pcbnew.F_Cu) / 1e6,
                    v.GetDrillValue() / 1e6,
                )
                for v in board.GetTracks()
                if isinstance(v, pcbnew.PCB_VIA)
            ]
            route_rail_bridges(board, placed_vias)
        else:
            # Delete any prior tracks/vias/zones cleanly so runs are idempotent
            for tr in list(board.GetTracks()):
                board.Delete(tr)
            for zn in list(board.Zones()):
                board.Delete(zn)

            # 1. In1.Cu unbroken GND plane + full-board In1.Cu track keepout rule area
            add_polygon_zone(board, pcbnew.In1_Cu, gnd_net, POUR_POLY, clearance_mm=0.25, priority=1)
            add_keepout_rect(
                board,
                [pcbnew.In1_Cu],
                53.0,
                44.5,
                204.5,
                161.5,
                no_tracks=True,
                no_vias=False,
                no_fills=False,
            )
            # Prevent vias/fills on gold card-edge fingers (X >= 194.2, Y = 71..134.5)
            add_keepout_rect(
                board,
                [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu],
                194.1,
                71.0,
                203.5,
                134.5,
                no_tracks=False,
                no_vias=True,
                no_fills=True,
            )

            # 2. Pre-routing double-sided J1 edge finger stitching, shielded DAISY_AUDIO_OUT,
            #    U7 bridges, OUT_P bridge, +/-16V rail bridges & SMD GND fanout
            placed_vias = []
            stitch_j1_edge_fingers(board, obstacles, placed_vias)
            route_daisy_audio_out(board, placed_vias)
            route_u7_matrix_bridges(board)
            route_out_p_bridge(board, placed_vias)
            route_out_n_bridge(board, placed_vias)
            route_extra_critical_links(board, obstacles, placed_vias)
            route_rail_bridges(board, obstacles, placed_vias)
            fanout_gnd_smd_pads(board, gnd_net, obstacles, placed_vias)

            # Save & reload fresh inside work_dir before ExportSpecctraDSN
            assert pcbnew.SaveBoard(str(work_pcb), board), "Pre-DSN SaveBoard failed!"
            board = pcbnew.LoadBoard(str(work_pcb))
            assert board is not None, "Reload before DSN failed!"

            # 3. Export DSN -> FreeRouting -> Import SES (keep In1.Cu solid plane)
            run_freerouting(board, work_dir)
            route_rail_bridges(board, obstacles, placed_vias)

            # 4. Secondary B.Cu GND shield pour + perimeter/moat stitching vias
            gnd_net = board.FindNet("GND")
            add_polygon_zone(board, pcbnew.B_Cu, gnd_net, POUR_POLY, clearance_mm=0.25, priority=0)
            add_perimeter_stitching_vias(board, gnd_net, obstacles, placed_vias)

        # Assert zero traces ended up on In1.Cu
        in1_tracks = [
            t for t in board.GetTracks()
            if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() == pcbnew.In1_Cu
        ]
        assert len(in1_tracks) == 0, f"In1.Cu keepout violated! {len(in1_tracks)} tracks on In1.Cu!"

        # 5. Fill all copper zones
        filler = pcbnew.ZONE_FILLER(board)
        filler.Fill(board.Zones())

        # 6. Verify 100% footprint and netlist immutability
        post_fps, post_nets = snapshot_board(board)
        if pre_fps != post_fps:
            diffs = []
            for r in sorted(pre_fps):
                if pre_fps[r] != post_fps.get(r):
                    diffs.append((r, pre_fps[r], post_fps.get(r)))
            print(f"Footprint diffs ({len(diffs)}):")
            for r, a, b in diffs[:20]:
                print(f"  {r}: pre={a} -> post={b}")
            # Restore lock state only if coordinates/orientation are within 0.01 mm
            for r, (px, py, pang, plocked) in pre_fps.items():
                fp = board.FindFootprintByReference(r)
                qx, qy, qang, qlocked = post_fps[r]
                if abs(px - qx) > 10_000 or abs(py - qy) > 10_000 or abs(pang - qang) > 0.01:
                    raise AssertionError(f"CRITICAL: Footprint {r} moved! {(px,py,pang)} -> {(qx,qy,qang)}")
                if plocked and not qlocked:
                    fp.SetLocked(True)
        assert pre_nets == post_nets, "CRITICAL: Pad net assignments changed during routing!"

        out_tmp = work_dir / "routed_verified.kicad_pcb"
        assert pcbnew.SaveBoard(str(out_tmp), board), "Final SaveBoard failed!"
        assert out_tmp.stat().st_size > 100_000, "Routed PCB unexpectedly small!"
        verify_b = pcbnew.LoadBoard(str(out_tmp))
        assert verify_b is not None, "Saved routed PCB failed LoadBoard verification!"

        shutil.copy2(out_tmp, BOARD_PATH)

        tracks = [t for t in verify_b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
        vias = [t for t in verify_b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
        by_layer = {}
        for t in tracks:
            by_layer[t.GetLayerName()] = by_layer.get(t.GetLayerName(), 0) + 1
        print(f"SUCCESS: Saved {BOARD_PATH} ({len(tracks)} track segments {by_layer}, {len(vias)} vias, 2 GND planes).")
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
