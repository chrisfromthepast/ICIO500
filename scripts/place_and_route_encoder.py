#!/usr/bin/env python3
"""Net-immutable 2-layer placement & FreeRouting pipeline for kicad/icio500_encoder.kicad_pcb (Rev 3.0).

Strictly obeys AGENTS.md Rule #2:
- NEVER modifies pad net assignments (`SetNet` is never called on any footprint pad).
- NEVER unlocks or moves the 2 locked mechanical footprints:
    ENC1 (custom:RotaryEncoder_Bourns_PEL12T_RGB_Switch @ (8.500, 10.000, rot=-90, F.Cu))
    P1   (PinSocket_2x05_P2.54mm_Vertical @ (4.840, 2.500, rot=0, B.Cu))
- Places all 12 unlocked SMD components (Q1..Q4, R1..R7, C1) cleanly on F.Cu right of ENC1/P1,
  exports Specctra DSN into a space-free temp dir, runs FreeRouting 2.2.4 headless, imports SES,
  adds F.Cu + B.Cu GND pours + stitching vias, fills zones, and asserts 100% net & lock parity.
"""

import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pcbnew

BOARD_PATH = Path("kicad/icio500_encoder.kicad_pcb")
FREEROUTING_JAR = Path(
    r"C:\Users\Chris Williams\Documents\kicad\10.0\3rdparty\plugins\app_freerouting_kicad-plugin\jar\freerouting-2.2.4.jar"
)

X_MIN, Y_MIN, X_MAX, Y_MAX = -0.600, -9.100, 25.000, 18.800
LOCKED_REFS = {"ENC1", "P1"}
POWER_NETS = ("+5V_ENC", "GND")


def mm(v):
    return int(round(v * 1_000_000))


def frm(iu):
    return iu / 1_000_000.0


def snapshot_board(board):
    locked = {}
    nets = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref in LOCKED_REFS:
            locked[ref] = (
                fp.GetPosition().x,
                fp.GetPosition().y,
                round(fp.GetOrientationDegrees(), 3),
                fp.GetLayer(),
                fp.IsLocked(),
            )
        for p in fp.Pads():
            pnum = p.GetNumber()
            if pnum:
                nets.setdefault((ref, pnum), set()).add(p.GetNetname())
    return locked, {k: sorted(v) for k, v in nets.items()}


def bbox_tuple(fp):
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() == 0:
        bb = fp.GetBoundingBox(False, False)
    return (frm(bb.GetLeft()), frm(bb.GetTop()), frm(bb.GetRight()), frm(bb.GetBottom()))


def orient_2pin_fcu(fp, x, y, vert, target_pad1_xy):
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    if fp.GetLayer() != pcbnew.F_Cu:
        fp.Flip(fp.GetPosition(), False)
    best_ang = 0.0
    best_d = 1e9
    angles = (90.0, 270.0) if vert else (0.0, 180.0)
    for ang in angles:
        fp.SetOrientationDegrees(ang)
        p1 = fp.FindPadByNumber("1")
        d = math.hypot(frm(p1.GetPosition().x) - target_pad1_xy[0], frm(p1.GetPosition().y) - target_pad1_xy[1])
        if d < best_d:
            best_d = d
            best_ang = ang
    fp.SetOrientationDegrees(best_ang)


def orient_sot23_fcu(fp, x, y, gate_target_xy, drain_target_xy):
    """Pick cardinal rotation (0/90/180/270) minimizing Gate(1) + Drain(3) distance."""
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    if fp.GetLayer() != pcbnew.F_Cu:
        fp.Flip(fp.GetPosition(), False)
    best_ang = 0.0
    best_score = 1e9
    for ang in (0.0, 90.0, 180.0, 270.0):
        fp.SetOrientationDegrees(ang)
        g = fp.FindPadByNumber("1")
        d = fp.FindPadByNumber("3")
        sc = (
            math.hypot(frm(g.GetPosition().x) - gate_target_xy[0], frm(g.GetPosition().y) - gate_target_xy[1])
            + math.hypot(frm(d.GetPosition().x) - drain_target_xy[0], frm(d.GetPosition().y) - drain_target_xy[1])
        )
        if sc < best_score:
            best_score = sc
            best_ang = ang
    fp.SetOrientationDegrees(best_ang)


def place_unlocked_components(board):
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    assert len(fps) == 14, f"Expected 14 footprints, got {len(fps)}"
    for r in LOCKED_REFS:
        assert fps[r].IsLocked(), f"Locked footprint {r} was unlocked!"

    # P1 pins: 1(4.84, 2.50)=+5V_ENC, 3(4.84, -0.04)=ENC_LED_R, 5(4.84, -2.58)=ENC_LED_G, 7(4.84, -5.12)=ENC_LED_B
    # ENC1 pins 1..5 at X=15.50, Y=6, 8, 10, 12, 14 (1=R-, 2=G-, 3=SW_NO, 4=B-, 5=+5V_ENC)
    # 0603 resistors & cap (vertical height ~3.2 mm, width ~1.6 mm -> courtyard ~1.9x3.6; horizontal ~3.6x1.9)
    specs_2pin = [
        # Top-shelf switch inverter R7 + +5V_ENC decoupling C1 (above ENC1 SH @ (8.50, 3.40), right of P1 @ X<=6.1)
        ("R7", 15.80, -4.50, True,  (15.50, 10.00)),   # 10k Net-(ENC1-SW_NO) pull-down
        ("C1", 11.50, -0.50, False, (4.84, 2.50)),     # 100nF +5V_ENC decouple near P1.1/ENC1.5
        # Right column 1 (X=18.55 -> left edge 17.025 >= ENC1 right 16.895 + 0.13): RGB limiters & gate pull-downs
        ("R1", 18.55, -0.40, False, (22.50, 3.20)),    # 100k Q1 gate PD
        ("R4", 18.55,  5.20, False, (15.50, 6.00)),    # 390R ENC1.1(R-) -> Q1.D
        ("R5", 18.55,  8.60, False, (15.50, 8.00)),    # 220R ENC1.2(G-) -> Q2.D
        ("R6", 18.55, 12.00, False, (15.50, 12.00)),   # 220R ENC1.4(B-) -> Q3.D
        ("R2", 18.55, 15.00, False, (22.50, 9.50)),    # 100k Q2 gate PD
        ("R3", 18.55, 17.60, False, (22.50, 15.60)),   # 100k Q3 gate PD
    ]
    for ref, x, y, vert, tgt in specs_2pin:
        orient_2pin_fcu(fps[ref], x, y, vert, tgt)

    # 4x SOT-23 2N7002 MOSFETs (courtyard ~3.95 x 3.49 mm)
    orient_sot23_fcu(fps["Q4"], 11.50, -4.80, gate_target_xy=(15.80, -4.50), drain_target_xy=(2.30, -5.12))
    orient_sot23_fcu(fps["Q1"], 22.50,  3.20, gate_target_xy=(18.55, -0.40), drain_target_xy=(18.55, 5.20))
    orient_sot23_fcu(fps["Q2"], 22.50,  9.50, gate_target_xy=(18.55, 15.00), drain_target_xy=(18.55, 8.60))
    orient_sot23_fcu(fps["Q3"], 22.50, 15.60, gate_target_xy=(18.55, 17.60), drain_target_xy=(18.55, 12.00))

    # Sync ENC1 F.CrtYd from library footprint at ENC1 pose (keeps 0 lib mismatch & exact rotated courtyard)
    enc1 = fps["ENC1"]
    for g in list(enc1.GraphicalItems()):
        if g.GetLayer() == pcbnew.F_CrtYd:
            enc1.Delete(g)
    lib_fp = pcbnew.FootprintLoad("kicad/custom.pretty", "RotaryEncoder_Bourns_PEL12T_RGB_Switch")
    lib_fp.SetPosition(enc1.GetPosition())
    lib_fp.SetOrientationDegrees(enc1.GetOrientationDegrees())
    for g in lib_fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_CrtYd:
            enc1.Add(pcbnew.Cast_to_BOARD_ITEM(g.Clone()))
    enc1.InvalidateGeometryCaches()
    ert = enc1.Reference()
    ert.SetVisible(True)
    ert.SetLayer(pcbnew.F_SilkS)
    ert.SetTextSize(pcbnew.VECTOR2I(mm(0.80), mm(0.80)))
    ert.SetTextThickness(mm(0.15))
    ert.SetKeepUpright(True)
    ert.SetPosition(pcbnew.VECTOR2I(mm(4.20), mm(15.20)))
    ert.SetTextAngleDegrees(0.0)
    enc1.Value().SetVisible(False)

    # Format Ref silkscreens cleanly on F.SilkS (min 0.80mm height / 0.15mm thick), hide Values
    ref_offsets = {
        "Q4": (-3.8,  0.0), "R7": (+2.8,  0.0), "C1": (-3.7,  0.0),
        "R1": (0.0,  -1.5), "R4": (0.0,  -1.6), "R5": (0.0,  -1.6),
        "R6": (0.0,  -1.6), "R2": (0.0,  -1.45), "R3": (0.0, -1.35),
        "Q1": (0.0,  -2.4), "Q2": (0.0,  -2.4), "Q3": (0.0,  -2.4),
    }
    for ref, (dx, dy) in ref_offsets.items():
        fp = fps[ref]
        rt = fp.Reference()
        rt.SetVisible(True)
        rt.SetLayer(pcbnew.F_SilkS)
        rt.SetTextSize(pcbnew.VECTOR2I(mm(0.80), mm(0.80)))
        rt.SetTextThickness(mm(0.15))
        rt.SetKeepUpright(True)
        rt.SetPosition(pcbnew.VECTOR2I(mm(frm(fp.GetPosition().x) + dx), mm(frm(fp.GetPosition().y) + dy)))
        rt.SetTextAngleDegrees(0.0)
        fp.Value().SetVisible(False)

    # Verify zero courtyard collisions & strict board boundary fit
    boxes = {r: bbox_tuple(fp) for r, fp in fps.items()}
    refs_list = sorted(boxes)
    for ref, (l, t, r, b) in boxes.items():
        if ref in LOCKED_REFS:
            continue
        assert l >= X_MIN + 0.35 and r <= X_MAX - 0.35 and t >= Y_MIN + 0.35 and b <= Y_MAX - 0.35, (
            f"{ref} bbox {(l,t,r,b)} too close to board edge!"
        )
    for i in range(len(refs_list)):
        r1 = refs_list[i]
        l1, t1, rt1, b1 = boxes[r1]
        for j in range(i + 1, len(refs_list)):
            r2 = refs_list[j]
            if r1 in LOCKED_REFS and r2 in LOCKED_REFS:
                continue
            l2, t2, rt2, b2 = boxes[r2]
            ox = min(rt1, rt2) - max(l1, l2)
            oy = min(b1, b2) - max(t1, t2)
            assert not (ox > -0.20 and oy > -0.20), (
                f"Courtyard collision {r1} {boxes[r1]} vs {r2} {boxes[r2]} overlap=({ox:+.2f},{oy:+.2f})"
            )


def add_rules(board):
    ds = board.GetDesignSettings()
    ds.m_TrackClearance = mm(0.20)
    ds.m_CopperEdgeClearance = mm(0.25)
    ds.m_HoleClearance = mm(0.20)
    ds.m_HoleToHoleMin = mm(0.25)
    ds.m_MinClearance = mm(0.20)
    ds.m_ViasMinSize = mm(0.60)
    ds.m_ViasMinDrill = mm(0.30)

    ns = ds.m_NetSettings
    nc_def = ns.GetDefaultNetclass()
    nc_def.SetTrackWidth(mm(0.25))
    nc_def.SetClearance(mm(0.20))
    nc_def.SetViaDiameter(mm(0.60))
    nc_def.SetViaDrill(mm(0.30))

    nc_pwr = pcbnew.NETCLASS("Power")
    nc_pwr.SetTrackWidth(mm(0.40))
    nc_pwr.SetClearance(mm(0.20))
    nc_pwr.SetViaDiameter(mm(0.60))
    nc_pwr.SetViaDrill(mm(0.30))
    ns.SetNetclass("Power", nc_pwr)
    for nname in POWER_NETS:
        ns.SetNetclassPatternAssignment(nname, "Power")

    # Board-edge track/via keepout rim (prevents FreeRouting copper_edge_clearance < 0.25 mm)
    for x0, y0, x1, y1 in [
        (X_MAX - 0.35, Y_MIN, X_MAX + 0.50, Y_MAX),
        (X_MIN - 0.50, Y_MIN, X_MIN + 0.35, Y_MAX),
        (X_MIN, Y_MIN - 0.50, X_MAX, Y_MIN + 0.35),
        (X_MIN, Y_MAX - 0.35, X_MAX, Y_MAX + 0.50),
    ]:
        for lyr in (pcbnew.F_Cu, pcbnew.B_Cu):
            ko = pcbnew.ZONE(board)
            ko.SetLayer(lyr)
            ko.SetIsRuleArea(True)
            ko.SetDoNotAllowTracks(True)
            ko.SetDoNotAllowVias(True)
            ko.SetDoNotAllowZoneFills(True)
            ch = pcbnew.SHAPE_LINE_CHAIN()
            ch.Append(mm(x0), mm(y0)); ch.Append(mm(x1), mm(y0)); ch.Append(mm(x1), mm(y1)); ch.Append(mm(x0), mm(y1)); ch.SetClosed(True)
            ko.AddPolygon(ch)
            board.Add(ko)


def run_freerouting(board, work_dir):
    assert FREEROUTING_JAR.is_file(), f"Missing FreeRouting JAR: {FREEROUTING_JAR}"
    raw_dsn = work_dir / "enc_raw.dsn"
    clean_dsn = work_dir / "enc_fr.dsn"
    out_ses = work_dir / "enc_fr.ses"

    board.BuildConnectivity()
    ok = pcbnew.ExportSpecctraDSN(board, str(raw_dsn))
    assert ok and raw_dsn.is_file(), "ExportSpecctraDSN failed!"

    txt = raw_dsn.read_text(encoding="utf-8", errors="replace")
    txt = re.sub(r"^[^\n]*\n", "(pcb enc_fr.dsn\n", txt, count=1)
    txt = re.sub(r"[ΩµΦ]", "", txt)
    txt = re.sub(r"\(type\s+route\)", "(type fix)", txt)
    clean_dsn.write_text(txt, encoding="utf-8")

    cmd = [
        "java", "-jar", str(FREEROUTING_JAR),
        "-de", str(clean_dsn),
        "-do", str(out_ses),
        "-mp", "30", "-da", "--gui.enabled=false",
    ]
    env = os.environ.copy()
    env["FREEROUTING__ROUTER__OPTIMIZER__MAX_PASSES"] = "2"
    print("Running FreeRouting headless on Encoder Board...")
    res = subprocess.run(cmd, env=env, timeout=180)
    assert res.returncode == 0 and out_ses.is_file() and out_ses.stat().st_size > 0, f"FreeRouting failed rc={res.returncode}"
    assert pcbnew.ImportSpecctraSES(board, str(out_ses)), "ImportSpecctraSES failed!"


def add_gnd_zones_and_vias(board):
    gnd = board.FindNet("GND")
    assert gnd is not None, "GND net not found!"

    obstacles = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            obstacles.append((frm(p.GetPosition().x), frm(p.GetPosition().y), frm(bb.GetWidth()) * 0.5, frm(bb.GetHeight()) * 0.5, p.GetNetname()))
    track_segs = [
        (frm(t.GetStart().x), frm(t.GetStart().y), frm(t.GetEnd().x), frm(t.GetEnd().y), frm(t.GetWidth()) * 0.5, t.GetNetname())
        for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)
    ]

    def clear_via(vx, vy):
        for px, py, hw, hh, _ in obstacles:
            if math.hypot(max(0.0, abs(vx - px) - hw), max(0.0, abs(vy - py) - hh)) < 0.70:
                return False
        for x0, y0, x1, y1, hw, netn in track_segs:
            if netn == "GND":
                continue
            dx, dy = x1 - x0, y1 - y0
            l2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((vx - x0) * dx + (vy - y0) * dy) / l2)) if l2 > 1e-6 else 0.0
            if math.hypot(vx - (x0 + t * dx), vy - (y0 + t * dy)) < (0.30 + hw + 0.30):
                return False
        return True

    # (ENC1.C tie-in is already added before & restored after FreeRouting via preroute_enc_c_gnd)
    added = 0
    for vx, vy in [
        (1.00, 1.00), (1.00, 16.50), (12.00, -7.80), (12.50, 16.50),
        (20.50, -6.50), (20.50, 6.80), (20.50, 12.80), (14.50, 16.80),
    ]:
        if clear_via(vx, vy):
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(mm(vx), mm(vy)))
            v.SetDrill(mm(0.30))
            v.SetWidth(mm(0.60))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetNet(gnd)
            board.Add(v)
            added += 1
    print(f"Added {added} obstacle-checked GND stitching vias on Encoder Board.")

    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        lset = pcbnew.LSET()
        lset.AddLayer(layer)
        z.SetLayerSet(lset)
        z.SetLayer(layer)
        z.SetNet(gnd)
        out = z.Outline()
        out.NewOutline()
        out.Append(mm(X_MIN + 0.35), mm(Y_MIN + 0.35))
        out.Append(mm(X_MAX - 0.35), mm(Y_MIN + 0.35))
        out.Append(mm(X_MAX - 0.35), mm(Y_MAX - 0.35))
        out.Append(mm(X_MIN + 0.35), mm(Y_MAX - 0.35))
        z.SetLocalClearance(mm(0.22))
        z.SetMinThickness(mm(0.20))
        z.SetThermalReliefGap(mm(0.25))
        z.SetThermalReliefSpokeWidth(mm(0.25))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        board.Add(z)


def add_silk_notes(board):
    for d in list(board.GetDrawings()):
        if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            board.Delete(d)

    def add_txt(label, x, y, layer, mirror=False, sz=0.80):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(label)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
        t.SetTextThickness(mm(0.15))
        t.SetLayer(layer)
        t.SetMirrored(mirror)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        board.Add(t)

    add_txt("PEL12T RGB+SW R3",   15.80, -7.80, pcbnew.F_SilkS, mirror=False, sz=0.80)
    add_txt("P1 EVEN=5P LEGACY",  15.80, -6.00, pcbnew.B_SilkS, mirror=True,  sz=0.80)
    add_txt("P1 ODD=+5V/RGB",     15.80, -4.00, pcbnew.B_SilkS, mirror=True,  sz=0.80)
    add_txt("Q4:5V SW->3V3",      15.80,  0.50, pcbnew.B_SilkS, mirror=True,  sz=0.80)
    add_txt("Q1-3:3V3->5V RGB",   17.80, 16.50, pcbnew.B_SilkS, mirror=True,  sz=0.80)


def preroute_enc_c_gnd(board):
    """Tie ENC1.C (1.00, 10.00) via short stub to (2.75, 10.00) BEFORE FreeRouting so signals avoid it."""
    gnd = board.FindNet("GND")
    for lyr in (pcbnew.F_Cu, pcbnew.B_Cu):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(mm(1.00), mm(10.00)))
        t.SetEnd(pcbnew.VECTOR2I(mm(2.75), mm(10.00)))
        t.SetWidth(mm(0.35))
        t.SetLayer(lyr)
        t.SetNet(gnd)
        board.Add(t)
    v_c = pcbnew.PCB_VIA(board)
    v_c.SetPosition(pcbnew.VECTOR2I(mm(2.75), mm(10.00)))
    v_c.SetDrill(mm(0.30))
    v_c.SetWidth(mm(0.60))
    v_c.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v_c.SetNet(gnd)
    board.Add(v_c)


def main():
    work_dir = Path(tempfile.mkdtemp(prefix="icio500_enc_"))
    try:
        work_pcb = work_dir / "icio500_encoder.kicad_pcb"
        work_pro = work_dir / "icio500_encoder.kicad_pro"
        shutil.copy2(BOARD_PATH, work_pcb)
        pro_src = BOARD_PATH.with_suffix(".kicad_pro")
        if not pro_src.is_file():
            pro_src = Path("kicad/icio500_rev3.kicad_pro")
        shutil.copy2(pro_src, work_pro)

        board = pcbnew.LoadBoard(str(work_pcb))
        pre_locked, pre_nets = snapshot_board(board)

        for tr in list(board.GetTracks()):
            board.Delete(tr)
        for zn in list(board.Zones()):
            board.Delete(zn)

        place_unlocked_components(board)
        add_rules(board)
        preroute_enc_c_gnd(board)

        assert pcbnew.SaveBoard(str(work_pcb), board), "Pre-DSN SaveBoard failed!"
        board = pcbnew.LoadBoard(str(work_pcb))

        run_freerouting(board, work_dir)
        preroute_enc_c_gnd(board)
        add_gnd_zones_and_vias(board)
        add_silk_notes(board)

        filler = pcbnew.ZONE_FILLER(board)
        filler.Fill(board.Zones())

        post_locked, post_nets = snapshot_board(board)
        assert pre_locked == post_locked, f"CRITICAL: Locked footprints changed!\n{pre_locked}\nvs\n{post_locked}"
        assert pre_nets == post_nets, "CRITICAL: Pad net assignments changed during encoder routing!"

        assert pcbnew.SaveBoard(str(work_pcb), board), "Final SaveBoard failed!"
        verify_b = pcbnew.LoadBoard(str(work_pcb))
        assert verify_b is not None
        shutil.copy2(work_pcb, BOARD_PATH)

        tracks = [t for t in verify_b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
        vias = [t for t in verify_b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
        print(f"SUCCESS: Saved {BOARD_PATH} ({len(tracks)} track segments, {len(vias)} vias, 2 GND zones, 100% net/lock parity).")
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
