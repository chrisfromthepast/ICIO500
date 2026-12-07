#!/usr/bin/env python3
"""Net-immutable 2-layer placement & FreeRouting pipeline for kicad/icio500_satellite.kicad_pcb (Rev 3.0).

Strictly obeys AGENTS.md Rule #2:
- NEVER modifies pad net assignments (`SetNet` is never called on any footprint pad).
- NEVER unlocks or moves the 15 locked footprints (J1, BR1, BR2, MH1, MH2, D1..D10).
- Places all 16 unlocked B.Cu footprints (U1, FB1, C1, C2, R1..R12), exports Specctra DSN
  into a space-free temp dir, runs FreeRouting 2.2.4 headless, imports routed SES, adds F.Cu + B.Cu
  GND pours with optical LED cutouts & M9/M2.5 keepouts, adds stitching vias, fills zones,
  and asserts 100% pad-net and locked-footprint immutability.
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

BOARD_PATH = Path("kicad/icio500_satellite.kicad_pcb")
FREEROUTING_JAR = Path(
    r"C:\Users\Chris Williams\Documents\kicad\10.0\3rdparty\plugins\app_freerouting_kicad-plugin\jar\freerouting-2.2.4.jar"
)

X_MIN, Y_MIN, X_MAX, Y_MAX = 1.500, 10.000, 36.600, 123.350
LOCKED_REFS = {"J1", "BR1", "BR2", "MH1", "MH2"} | {f"D{i}" for i in range(1, 11)}
POWER_NETS = ("+3V3", "+3V3_IN", "GND")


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


def ensure_back_layer_and_hide_silk(fp):
    if fp.GetLayer() != pcbnew.B_Cu:
        fp.Flip(fp.GetPosition(), False)
    for g in fp.GraphicalItems():
        if g.GetLayerName() in ("F.Silkscreen", "F.SilkS"):
            g.SetLayer(pcbnew.Dwgs_User)
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)


def place_and_orient_two_pin_bcu(fp, x, y, vert, check_fn):
    """Place 2-pin SMD on B.Cu at (x, y) and choose 0/180 (vert=False) or 90/270 (vert=True) via check_fn."""
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    ensure_back_layer_and_hide_silk(fp)
    angles = (90.0, 270.0) if vert else (0.0, 180.0)
    for ang in angles:
        fp.SetOrientationDegrees(ang)
        pads = {str(p.GetNumber()): (frm(p.GetPosition().x), frm(p.GetPosition().y)) for p in fp.Pads() if p.GetNumber()}
        if check_fn(pads):
            return pads
    raise RuntimeError(f"Could not satisfy pad orientation check for {fp.GetReference()} at ({x},{y})")


def place_unlocked_components(board):
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    assert len(fps) == 31, f"Expected 31 footprints, got {len(fps)}"

    # Keep F.Cu/F.SilkS completely clear on locked parts as well
    for r in LOCKED_REFS:
        assert fps[r].IsLocked(), f"Locked footprint {r} was unlocked!"

    # R1..R10 (0402) on B.Cu at (23.800, 20.000 + 8.0*i): Pad 1 ('Net-(D[i]-K)') West facing D[i].1
    for i in range(1, 11):
        wy = 20.000 + 8.000 * (i - 1)
        r = fps[f"R{i}"]
        place_and_orient_two_pin_bcu(
            r, 23.800, wy, vert=False,
            check_fn=lambda pads, x0=23.800: pads["1"][0] < x0 and pads["2"][0] > x0,
        )

    # U1 (PCA9555PW) on B.Cu at (31.800, 52.000): South row Pin 11..1, North row Pin 13..24 (Pin 1 South-East)
    u1 = fps["U1"]
    u1.SetPosition(pcbnew.VECTOR2I(mm(31.800), mm(52.000)))
    ensure_back_layer_and_hide_silk(u1)
    chosen_u1 = None
    for ang in (90.0, 270.0):
        u1.SetOrientationDegrees(ang)
        up = {str(p.GetNumber()): (frm(p.GetPosition().x), frm(p.GetPosition().y)) for p in u1.Pads() if p.GetNumber()}
        if up["1"][0] > 34.0 and up["1"][1] > 53.0 and up["24"][1] < 50.0:
            chosen_u1 = up
            break
    assert chosen_u1 is not None, "Failed to orient U1 PCA9555PW so Pin 1 is SE and Pin 24 is NE!"

    # FB1, C1, C2 North-East of U1, well clear of MH2 (33.05, 24.0)
    # FB1: Pad 1 (+3V3) East, Pad 2 (+3V3_IN) West
    place_and_orient_two_pin_bcu(
        fps["FB1"], 34.865, 30.800, vert=False,
        check_fn=lambda pads: pads["1"][0] > 34.865 and pads["2"][0] < 34.865,
    )
    # C1 (100nF), C2 (10uF): Pad 1 (+3V3) East, Pad 2 (GND) West
    place_and_orient_two_pin_bcu(
        fps["C1"], 34.865, 32.400, vert=False,
        check_fn=lambda pads: pads["1"][0] > 34.865 and pads["2"][0] < 34.865,
    )
    place_and_orient_two_pin_bcu(
        fps["C2"], 34.865, 34.000, vert=False,
        check_fn=lambda pads: pads["1"][0] > 34.865 and pads["2"][0] < 34.865,
    )
    # R12 (SCL pullup) & R11 (SDA pullup): vertical, Pad 1 (+3V3) North, Pad 2 (SCL/SDA) South
    place_and_orient_two_pin_bcu(
        fps["R12"], 34.075, 36.600, vert=True,
        check_fn=lambda pads: pads["1"][1] < 36.600 and pads["2"][1] > 36.600,
    )
    place_and_orient_two_pin_bcu(
        fps["R11"], 32.500, 36.600, vert=True,
        check_fn=lambda pads: pads["1"][1] < 36.600 and pads["2"][1] > 36.600,
    )
    return chosen_u1


def add_keepouts_and_rules(board):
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
    nc_def.SetTrackWidth(mm(0.20))
    nc_def.SetClearance(mm(0.20))
    nc_def.SetViaDiameter(mm(0.60))
    nc_def.SetViaDrill(mm(0.30))

    nc_pwr = pcbnew.NETCLASS("Power")
    nc_pwr.SetTrackWidth(mm(0.35))
    nc_pwr.SetClearance(mm(0.20))
    nc_pwr.SetViaDiameter(mm(0.60))
    nc_pwr.SetViaDrill(mm(0.30))
    ns.SetNetclass("Power", nc_pwr)
    for nname in POWER_NETS:
        ns.SetNetclassPatternAssignment(nname, "Power")

    def add_poly_keepout(layers, pts, no_tracks=True, no_vias=True, no_fills=True):
        for lyr in layers:
            ko = pcbnew.ZONE(board)
            ko.SetLayer(lyr)
            ko.SetIsRuleArea(True)
            ko.SetDoNotAllowTracks(no_tracks)
            ko.SetDoNotAllowVias(no_vias)
            ko.SetDoNotAllowZoneFills(no_fills)
            ko.SetDoNotAllowPads(False)
            ko.SetDoNotAllowFootprints(False)
            ch = pcbnew.SHAPE_LINE_CHAIN()
            for x, y in pts:
                ch.Append(mm(x), mm(y))
            ch.SetClosed(True)
            ko.AddPolygon(ch)
            board.Add(ko)

    def circle_pts(cx, cy, r, n=24):
        return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]

    # M9x0.75 bushing cutout keepout (Ø9.50 hole -> R=5.15 mm keepout)
    add_poly_keepout([pcbnew.F_Cu, pcbnew.B_Cu], circle_pts(19.050, 109.350, 5.15), True, True, True)
    # MH1 & MH2 M2.5 mounting hole keepouts (clear for screw head/nut on copper)
    for mx, my in ((5.050, 24.000), (33.050, 24.000)):
        add_poly_keepout([pcbnew.F_Cu, pcbnew.B_Cu], circle_pts(mx, my, 2.50), True, True, True)
    # VU reverse-mount LED optical slot keepouts (inner 1.9x2.5mm slot clear on both copper layers)
    for i in range(10):
        wy = 20.000 + 8.000 * i
        add_poly_keepout(
            [pcbnew.F_Cu, pcbnew.B_Cu],
            [(18.00, wy - 1.15), (20.10, wy - 1.15), (20.10, wy + 1.15), (18.00, wy + 1.15)],
            no_tracks=True, no_vias=True, no_fills=True,
        )


def run_freerouting(board, work_dir):
    assert FREEROUTING_JAR.is_file(), f"Missing FreeRouting JAR: {FREEROUTING_JAR}"
    raw_dsn = work_dir / "sat_raw.dsn"
    clean_dsn = work_dir / "sat_fr.dsn"
    out_ses = work_dir / "sat_fr.ses"

    board.BuildConnectivity()
    ok = pcbnew.ExportSpecctraDSN(board, str(raw_dsn))
    assert ok and raw_dsn.is_file(), "ExportSpecctraDSN failed!"

    txt = raw_dsn.read_text(encoding="utf-8", errors="replace")
    txt = re.sub(r"^[^\n]*\n", "(pcb sat_fr.dsn\n", txt, count=1)
    txt = re.sub(r"[ΩµΦ]", "", txt)
    clean_dsn.write_text(txt, encoding="utf-8")

    cmd = [
        "java", "-jar", str(FREEROUTING_JAR),
        "-de", str(clean_dsn),
        "-do", str(out_ses),
        "-mp", "30", "-da", "--gui.enabled=false",
    ]
    env = os.environ.copy()
    env["FREEROUTING__ROUTER__OPTIMIZER__MAX_PASSES"] = "2"
    print("Running FreeRouting headless on Satellite...")
    res = subprocess.run(cmd, env=env, timeout=180)
    assert res.returncode == 0 and out_ses.is_file() and out_ses.stat().st_size > 0, f"FreeRouting failed rc={res.returncode}"
    assert pcbnew.ImportSpecctraSES(board, str(out_ses)), "ImportSpecctraSES failed!"


def add_gnd_zones_and_vias(board):
    gnd = board.FindNet("GND")
    assert gnd is not None, "GND net not found!"

    def via(x, y):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        v.SetDrill(mm(0.30))
        v.SetWidth(mm(0.60))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(gnd)
        board.Add(v)

    def add_seg(x0, y0, x1, y1, w=0.25):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0)))
        t.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        t.SetWidth(mm(w))
        t.SetLayer(pcbnew.B_Cu)
        t.SetNet(gnd)
        board.Add(t)

    # Bracket thermal/mechanical GND tie-ins and safe stitching vias clear of routing/keepouts
    for ref, vx, vy in [("BR1", 14.500, 12.500), ("BR2", 14.500, 121.000)]:
        br = board.FindFootprintByReference(ref)
        pads = [(frm(p.GetPosition().x), frm(p.GetPosition().y)) for p in br.Pads() if p.GetNetname() == "GND"]
        if pads:
            e_pad = max(pads, key=lambda pt: pt[0])
            add_seg(e_pad[0], e_pad[1], vx, vy, 0.30)
            via(vx, vy)

    # Check clear of tracks/pads/keepouts before placing stitching vias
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
        if math.hypot(vx - 19.050, vy - 109.350) < 5.6:
            return False
        for mx, my in ((5.050, 24.000), (33.050, 24.000)):
            if math.hypot(vx - mx, vy - my) < 3.0:
                return False
        for px, py, hw, hh, netn in obstacles:
            if math.hypot(max(0.0, abs(vx - px) - hw), max(0.0, abs(vy - py) - hh)) < 0.65:
                return False
        for x0, y0, x1, y1, hw, netn in track_segs:
            if netn == "GND":
                continue
            dx, dy = x1 - x0, y1 - y0
            l2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((vx - x0) * dx + (vy - y0) * dy) / l2)) if l2 > 1e-6 else 0.0
            dist = math.hypot(vx - (x0 + t * dx), vy - (y0 + t * dy))
            if dist < (0.30 + hw + 0.30):
                return False
        return True

    # Stitch J1 GND pads down to continuous F.Cu GND plane cleanly without isolated islands
    j1 = board.FindFootprintByReference("J1")
    j1_gnd_pads = sorted(
        [(frm(p.GetPosition().x), frm(p.GetPosition().y), str(p.GetNumber())) for p in j1.Pads() if p.GetNetname() == "GND"],
        key=lambda t: (int(t[2]), t[0])
    )
    for px, py, pnum in j1_gnd_pads:
        if pnum in ("1", "4"):
            vx = px - 1.8 if int(pnum) % 2 == 1 else px + 1.8
            if clear_via(vx, py):
                add_seg(px, py, vx, py, 0.25)
                via(vx, py)

    added_vias = 0
    for vx, vy in [
        (14.50, 100.00), (28.00, 92.00), (29.00, 118.00), (33.50, 118.00),
        (33.50, 62.00), (33.50, 82.00), (26.50, 25.00),
    ]:
        if clear_via(vx, vy):
            via(vx, vy)
            added_vias += 1
    print(f"Added {added_vias} obstacle-checked GND stitching vias on Satellite.")

    def add_circle_hole(outline, cx, cy, r_mm, n=24):
        outline.NewHole()
        for k in range(n):
            a = 2.0 * math.pi * k / n
            outline.Append(mm(cx + r_mm * math.cos(a)), mm(cy + r_mm * math.sin(a)))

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
        for i in range(10):
            wy = 20.000 + 8.000 * i
            out.NewHole()
            out.Append(mm(16.30), mm(wy - 1.70))
            out.Append(mm(22.10), mm(wy - 1.70))
            out.Append(mm(22.10), mm(wy + 1.70))
            out.Append(mm(16.30), mm(wy + 1.70))
        add_circle_hole(out, 19.050, 109.350, 5.25)
        for mx, my in ((5.050, 24.000), (33.050, 24.000)):
            add_circle_hole(out, mx, my, 2.85)
        z.SetLocalClearance(mm(0.22))
        z.SetMinThickness(mm(0.20))
        z.SetThermalReliefGap(mm(0.25))
        z.SetThermalReliefSpokeWidth(mm(0.25))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        board.Add(z)


def add_bsilk_notes(board):
    # Clean old non-footprint drawings/text on B.SilkS so runs are idempotent
    for d in list(board.GetDrawings()):
        if d.GetLayer() in (pcbnew.B_SilkS, pcbnew.F_SilkS):
            board.Delete(d)

    def add_dot(cx, cy, r=0.28):
        dot = pcbnew.PCB_SHAPE(board)
        dot.SetShape(pcbnew.SHAPE_T_CIRCLE)
        dot.SetFilled(True)
        dot.SetCenter(pcbnew.VECTOR2I(mm(cx), mm(cy)))
        dot.SetRadius(mm(r))
        dot.SetLayer(pcbnew.B_SilkS)
        dot.SetWidth(mm(0.10))
        board.Add(dot)

    def add_txt(label, tx, ty, size=0.80):
        txt = pcbnew.PCB_TEXT(board)
        txt.SetText(label)
        txt.SetPosition(pcbnew.VECTOR2I(mm(tx), mm(ty)))
        txt.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        txt.SetTextThickness(mm(0.15))
        txt.SetLayer(pcbnew.B_SilkS)
        txt.SetMirrored(True)
        txt.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        txt.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        board.Add(txt)

    add_dot(35.80, 56.80, 0.28)
    add_txt("1", 34.40, 57.10, 0.80)
    add_dot(11.28, 63.57, 0.30)
    add_txt("1", 11.28, 62.00, 0.80)
    add_txt("ICIO500 SAT REV 3.0", 20.50, 13.00, 0.85)
    add_txt("J1->CARRIER U6", 7.20, 88.50, 0.80)
    add_txt("U1 PCA9555 0x20", 30.20, 58.90, 0.80)
    add_txt("VU D1-D10", 29.80, 96.50, 0.80)


def main():
    work_dir = Path(tempfile.mkdtemp(prefix="icio500_sat_"))
    try:
        work_pcb = work_dir / "icio500_satellite.kicad_pcb"
        work_pro = work_dir / "icio500_satellite.kicad_pro"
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
        add_keepouts_and_rules(board)

        assert pcbnew.SaveBoard(str(work_pcb), board), "Pre-DSN SaveBoard failed!"
        board = pcbnew.LoadBoard(str(work_pcb))

        run_freerouting(board, work_dir)
        add_gnd_zones_and_vias(board)
        add_bsilk_notes(board)

        filler = pcbnew.ZONE_FILLER(board)
        filler.Fill(board.Zones())

        post_locked, post_nets = snapshot_board(board)
        assert pre_locked == post_locked, f"CRITICAL: Locked footprints changed!\n{pre_locked}\nvs\n{post_locked}"
        assert pre_nets == post_nets, "CRITICAL: Pad net assignments changed during satellite routing!"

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
