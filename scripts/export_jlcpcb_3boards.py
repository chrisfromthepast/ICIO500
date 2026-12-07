"""
Export ready-to-upload JLCPCB Gerber, Drill, SMT BOM, and SMT CPL packs for all 3
ICIO500 Rev 3 boards into:
  fabrication/jlcpcb_rev3/
    01_icio500_carrier/
    02_icio500_satellite/
    03_icio500_encoder/
    JLCPCB_UPLOAD_GUIDE.md

Each board's BOM & CPL contains SMT-only placements (single-sided per board) with
exact JLCPCB column headers so they upload cleanly for an instant JLCPCB quote.
Through-hole (THT) parts are documented in JLCPCB_UPLOAD_GUIDE.md for hand-soldering
or optional JLCPCB THT assembly.

Does NOT touch fabrication/in_production/ or archive/.
"""

import csv
import os
import shutil
import subprocess
import zipfile

KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
OUT_ROOT = "fabrication/jlcpcb_rev3"

# ---------------------------------------------------------------------------
# 1. CARRIER (4-Layer, 1.6 mm, Top-side SMT only: 123 SMT placements)
#    THT parts excluded from SMT BOM/CPL (hand-solder or optional JLC THT):
#      C12, C13 (1uF 100V film), J_DAISY_L1, J_DAISY_R1 (1x20 female),
#      J_ENC1 (2x5 RA male), U1 (TSR 1-2450), U2, U7 (DIP-8 sockets for OPA2134PA),
#      U6 (2x10 RA male).
#    Card edge J1 has no BOM part.
# ---------------------------------------------------------------------------
CARRIER_SMT_GROUPS = [
    ("220uF 35V",       "C1,C2,C3,C4,C5,C36",                                                                  "CP_Elec_8x10.5",          "C970697"),
    ("220pF 100V C0G",  "C10,C11,C39,C40",                                                                     "C_0805_2012Metric",       "C113819"),
    ("100pF 100V C0G",  "C14",                                                                                 "C_0603_1608Metric",       "C107033"),
    ("220pF 50V C0G",   "C15,C16",                                                                             "C_0603_1608Metric",       "C27675"),
    ("100nF 50V X7R",   "C6,C7,C8,C17,C18,C19,C20,C21,C22,C23,C24,C25,C33,C43,C44,C45,C46,C48",               "C_0603_1608Metric",       "C14663"),
    ("47pF 50V C0G",    "C26,C27,C28,C29",                                                                     "C_0603_1608Metric",       "C1671"),
    ("10uF 35V X7R",    "C30,C31,C32,C34,C35,C37,C38,C41,C42,C47",                                             "C_1206_3216Metric",       "C76666"),
    ("22uF 25V X5R",    "C49",                                                                                 "C_1206_3216Metric",       "C12891"),
    ("SS14",            "D1,D2",                                                                               "D_SMA",                   "C2480"),
    ("BAV21W",          "D3,D4,D5,D6,D7,D8,D9,D10",                                                            "D_SOD-123",               "C113947"),
    ("1N4148W",         "D11,D12,D13,D14,D15,D16,D17,D18,D21,D22,D23,D24,D25,D26",                             "D_SOD-123",               "C81598"),
    ("SMBJ18CA",        "D19,D20",                                                                             "D_SMB",                   "C78413"),
    ("600R@100MHz",     "FB1,FB2,FB3,FB4,FB5",                                                                 "L_0805_2012Metric",       "C1017"),
    ("22uH",            "L1",                                                                                  "L_Sunlord_SWPA4020S",     "C82401"),
    ("10uH",            "L2,L3,L4",                                                                            "L_APV_ANR4018",           "C6808084"),
    ("100R 0.1% 1206",  "R1,R2",                                                                               "R_1206_3216Metric",       "C319961"),
    ("100k 0.1% 0603",  "R3,R4",                                                                               "R_0603_1608Metric",       "C122538"),
    ("1.5k 0.1% 0603",  "R6,R8",                                                                               "R_0603_1608Metric",       "C705741"),
    ("1k 0.1% 0603",    "R10,R28,R29,R38,R39,R40",                                                             "R_0603_1608Metric",       "C110776"),
    ("10k 0.1% 0603",   "R5,R7,R11,R13,R14,R15,R16,R17,R18,R20,R21,R22,R23,R24,R26,R33,R34,R35,R36,R37",       "R_0603_1608Metric",       "C95204"),
    ("4.22k 0.1% 0603", "R12",                                                                                 "R_0603_1608Metric",       "C860418"),
    ("49.9R 0.1% 1206", "R19,R25",                                                                             "R_1206_3216Metric",       "C728678"),
    ("10R 5% 0603",     "R27",                                                                                 "R_0603_1608Metric",       "C22859"),
    ("47k 0.1% 0603",   "R30",                                                                                 "R_0603_1608Metric",       "C326725"),
    ("100R 1% 0603",    "R9,R31,R32",                                                                          "R_0603_1608Metric",       "C22775"),
    ("OPA1656IDR",      "U3,U4",                                                                               "SOIC-8_3.9x4.9mm_P1.27mm","C1849431"),
]

# ---------------------------------------------------------------------------
# 2. SATELLITE (2-Layer, 0.8 mm, Bottom-side SMT only: 29 SMT placements)
# ---------------------------------------------------------------------------
SATELLITE_SMT_GROUPS = [
    ("WP-SMRA-M3",      "BR1,BR2",                   "Mounting_Wuerth_WP-SMRA-M3_L7mm_7466303_Horizontal", "C5523891"),
    ("100nF",           "C1",                        "C_0402_1005Metric",                                  "C1525"),
    ("10uF",            "C2",                        "C_0402_1005Metric",                                  "C15525"),
    ("BLM15AX601SN1D",  "FB1",                       "L_0402_1005Metric",                                  "C76886"),
    ("SSM-110-L-DV",    "J1",                        "Samtec_SSM-110-L-DV_2x10_P2.54mm_SMD",               "C41427539"),
    ("68R",             "R1",                        "R_0402_1005Metric",                                  "C25131"),
    ("82R",             "R2,R3",                     "R_0402_1005Metric",                                  "C25136"),
    ("100R",            "R4,R5,R6,R7,R8,R9,R10",     "R_0402_1005Metric",                                  "C25076"),
    ("4.7k",            "R11,R12",                   "R_0402_1005Metric",                                  "C25900"),
    ("PCA9555PW",       "U1",                        "TSSOP-24_4.4x7.8mm_P0.65mm",                         "C128392"),
    ("XL-3216SURC-FB",  "D1",                        "LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm",     "C3646938"),
    ("XL-3216UYC-FB",   "D2,D3",                     "LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm",     "C3646939"),
    ("XL-3216UGC-FB",   "D4,D5,D6,D7,D8,D9,D10",     "LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm",     "C3646937"),
]

# Verified KiCad->JLCPCB bottom TSSOP-24 orientation matching commit 8614cab
SATELLITE_POS_OVERRIDE = {
    "U1": ("31.800000", "-52.000000", "270.000000"),
}

# ---------------------------------------------------------------------------
# 3. ENCODER (2-Layer, 1.6 mm, Top-side SMT only: 12 SMT placements)
#    100% JLCPCB Basic parts ($0 extended feeder fees)!
#    THT parts excluded from SMT BOM/CPL (hand-solder):
#      ENC1 (Bourns PEL12T-4226G-S1024, Top), P1 (Sullins PPPC052LFBN-RC 2x5 female, Bottom).
# ---------------------------------------------------------------------------
ENCODER_SMT_GROUPS = [
    ("100nF 50V X7R",   "C1",          "C_0603_1608Metric", "C14663"),
    ("2N7002",          "Q1,Q2,Q3,Q4", "SOT-23",            "C8545"),
    ("100k 1% 0603",    "R1,R2,R3",    "R_0603_1608Metric", "C25803"),
    ("390R 1% 0603",    "R4",          "R_0603_1608Metric", "C23151"),
    ("220R 1% 0603",    "R5,R6",       "R_0603_1608Metric", "C22962"),
    ("10k 1% 0603",     "R7",          "R_0603_1608Metric", "C25804"),
]


def export_board(name, subdir, pcb_path, layers, smt_groups, pos_override=None):
    pos_override = pos_override or {}
    out_dir = os.path.join(OUT_ROOT, subdir)
    stage_dir = os.path.join(out_dir, "temp_gerbers")
    os.makedirs(stage_dir, exist_ok=True)

    # 1. Export Gerbers (RS-274X, no X2)
    subprocess.run([
        KICAD_CLI, "pcb", "export", "gerbers",
        "--layers", layers,
        "--use-drill-file-origin",
        "--no-protel-ext",
        "--no-x2",
        "-o", stage_dir + "/",
        pcb_path,
    ], check=True)

    # 2. Export Excellon Drills
    subprocess.run([
        KICAD_CLI, "pcb", "export", "drill",
        "--format", "excellon",
        "--excellon-units", "mm",
        "--excellon-zeros-format", "decimal",
        "--excellon-oval-format", "route",
        "--drill-origin", "plot",
        "--generate-map",
        "--map-format", "gerberx2",
        "-o", stage_dir + "/",
        pcb_path,
    ], check=True)

    # 3. Export raw pos and filter strictly to SMT BOM designators
    raw_pos = os.path.join(out_dir, f"{name}_pos_raw.csv")
    subprocess.run([
        KICAD_CLI, "pcb", "export", "pos",
        "--side", "both",
        "--format", "csv",
        "--units", "mm",
        "--use-drill-file-origin",
        "-o", raw_pos,
        pcb_path,
    ], check=True)

    meta = {}
    for comment, refs_str, fp, lcsc in smt_groups:
        for r in refs_str.split(","):
            meta[r.strip()] = (comment, fp, lcsc)

    cpl_rows = []
    seen = set()
    with open(raw_pos, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ref = (r.get("Ref") or r.get("Designator", "")).strip()
            if ref not in meta:
                continue
            seen.add(ref)
            val, pkg, _ = meta[ref]
            px = r.get("PosX") or r.get("Mid X", "")
            py = r.get("PosY") or r.get("Mid Y", "")
            rot = r.get("Rot") or r.get("Rotation", "")
            if ref in pos_override:
                px, py, rot = pos_override[ref]
            side = (r.get("Side") or r.get("Layer", "")).lower()
            cpl_rows.append((ref, val, pkg, px, py, rot, side))

    os.remove(raw_pos)

    missing = set(meta.keys()) - seen
    if missing:
        raise RuntimeError(f"{name}: SMT BOM refs missing from KiCad pos export: {sorted(missing)}")

    # 4. Write JLCPCB CPL
    cpl_path = os.path.join(out_dir, f"{name}_cpl_jlcpcb.csv")
    with open(cpl_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for row in cpl_rows:
            w.writerow(row)

    # 5. Write JLCPCB BOM
    bom_path = os.path.join(out_dir, f"{name}_bom_jlcpcb.csv")
    with open(bom_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for row in smt_groups:
            w.writerow(row)

    # 6. Zip Gerbers + Drills
    zip_path = os.path.join(out_dir, f"{name}_gerbers.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(stage_dir)):
            full = os.path.join(stage_dir, fn)
            if os.path.isfile(full):
                zf.write(full, arcname=fn)
    shutil.rmtree(stage_dir)

    print(f"[OK] {name}:")
    print(f"     Gerbers: {zip_path} ({os.path.getsize(zip_path):,} B)")
    print(f"     BOM:     {bom_path} ({len(smt_groups)} unique rows)")
    print(f"     CPL:     {cpl_path} ({len(cpl_rows)} SMT placements)")
    return len(smt_groups), len(cpl_rows)


def write_upload_guide():
    guide = """# ICIO500 Rev 3 — JLCPCB 3-Board Upload & Comparison Guide

All three boards are exported with **single-sided SMT BOM & CPL files** in exact JLCPCB format (`Comment,Designator,Footprint,LCSC Part #` and `Designator,Val,Package,Mid X,Mid Y,Rotation,Layer`) so you can upload them straight to JLCPCB for a fast apples-to-apples quote against Cyber City Circuits.

---

## 1. Per-Board JLCPCB Order Settings

| Folder | Board | Size | Layers | Thickness | Surface Finish | Soldermask | PCBA Side | SMT Placements |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `01_icio500_carrier/` | **Carrier** | `148.83 × 114.30 mm` | **4-Layer** | `1.6 mm` | **ENIG** (required for 500-series gold edge fingers) | Matte Black or Green | **Top Side** | **123** (26 BOM lines) |
| `02_icio500_satellite/` | **Satellite** | `35.10 × 113.35 mm` | **2-Layer** | **`0.8 mm`** | HASL (Lead-Free) or ENIG | Matte Black | **Bottom Side** | **29** (13 BOM lines) |
| `03_icio500_encoder/` | **Encoder** | `25.60 × 27.90 mm` | **2-Layer** | `1.6 mm` | HASL (Lead-Free) or ENIG | Matte Black or Green | **Top Side** | **12** (6 BOM lines, **100% Basic parts — $0 extended fees**) |

> **Carrier Edge Connector Note:** Enable **Gold Fingers (30° or 45° bevel)** on `01_icio500_carrier` if you want chamfered 500-series card-edge fingers (optional for prototypes, recommended for production).

---

## 2. Through-Hole (THT) Parts Excluded from SMT BOM (Hand-Solder After Delivery)

Keeping these THT parts out of the JLCPCB SMT BOM avoids expensive JLC manual-soldering surcharges and missing-stock blocks:

### Carrier (`01_icio500_carrier`) — 9 THT Parts + 2 Socketed Op-Amps
- `C12, C13`: `1uF 100V` Metallized Polyester Film Cap, P=5mm (`MEB105J100V82CL0035`, LCSC `C2840662`)
- `J_DAISY_L1, J_DAISY_R1`: `1×20` 2.54 mm Female Brass Square Socket (`B-2200S20P-A120`, LCSC `C124410`)
- `J_ENC1`: `2×5` 2.54 mm Right-Angle Male Pin Header (`PRPC005DBAN-M71RC`, DigiKey)
- `U1`: Traco Power `TSR 1-2450` 5V 1A Buck SIP-3 (DigiKey/Mouser)
- `U2, U7`: Machined Round-Pin DIP-8 Sockets (`IC254V-12-08-0743`, LCSC `C2874007`) + **2× `OPA2134PA`** (user-supplied / DigiKey)
- `U6`: `2×10` 2.54 mm Right-Angle Male Shrouded Header (`2541WR-2x10P`, LCSC `C5383093`)

### Encoder (`03_icio500_encoder`) — 2 THT Parts
- `ENC1`: Bourns `PEL12T-4226G-S1024` Illuminated RGB Rotary Encoder (Top side, DigiKey/Mouser)
- `P1`: Sullins `PPPC052LFBN-RC` `2×5` 2.54 mm Vertical Female Header (Bottom side, DigiKey/Mouser)

### Satellite (`02_icio500_satellite`) — 0 THT Parts
- **100% SMT** (all 29 components including `J1` Samtec `SSM-110-L-DV` and `BR1/BR2` M3 SMD brackets are bottom-side SMT).

---

## 3. Mandatory CPL 3D-Preview Rotation Check (Before Checkout!)

Always inspect JLCPCB's **interactive 3D placement preview** before paying, and rotate any offset part in their UI:
- **Carrier (`01_icio500_carrier`):** Check `U3, U4` (`OPA1656IDR` SOIC-8 Pin 1 dot), `C1..C5, C36` (`220uF` electrolytic chamfered `+` vs negative-rail `GND` polarity), `D1, D2` (`SS14` SMA cathode band), `D3..D18, D21..D26` (`BAV21W` / `1N4148W` SOD-123 cathode band).
- **Satellite (`02_icio500_satellite`):** `U1` (`PCA9555PW` TSSOP-24) already includes the verified `270°` bottom-side override; double-check `D1..D10` reverse-mount LEDs and `J1` (`SSM-110-L-DV`) in 3D preview.
- **Encoder (`03_icio500_encoder`):** Check `Q1..Q4` (`2N7002` SOT-23) 3-pin alignment in 3D preview.
"""
    guide_path = os.path.join(OUT_ROOT, "JLCPCB_UPLOAD_GUIDE.md")
    with open(guide_path, "w", encoding="utf-8") as f:
        f.write(guide.strip() + "\n")
    print(f"[OK] Guide:   {guide_path}")


def main():
    if os.path.exists(OUT_ROOT):
        shutil.rmtree(OUT_ROOT)
    os.makedirs(OUT_ROOT, exist_ok=True)

    export_board(
        name="icio500_carrier",
        subdir="01_icio500_carrier",
        pcb_path="kicad/icio500_carrier.kicad_pcb",
        layers="F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        smt_groups=CARRIER_SMT_GROUPS,
    )
    export_board(
        name="icio500_satellite",
        subdir="02_icio500_satellite",
        pcb_path="kicad/icio500_satellite.kicad_pcb",
        layers="F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        smt_groups=SATELLITE_SMT_GROUPS,
        pos_override=SATELLITE_POS_OVERRIDE,
    )
    export_board(
        name="icio500_encoder",
        subdir="03_icio500_encoder",
        pcb_path="kicad/icio500_encoder.kicad_pcb",
        layers="F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        smt_groups=ENCODER_SMT_GROUPS,
    )
    write_upload_guide()


if __name__ == "__main__":
    main()
