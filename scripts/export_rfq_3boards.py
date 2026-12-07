#!/usr/bin/env python3
"""Export complete ICIO500 Rev 3 3-Board Cyber City Circuits RFQ package.

Outputs inside fabrication/rfq_cyber_city_circuits/:
  - 01_icio500_carrier/   (Gerbers ZIP, US BOM CSV, CPL CSV, top/bottom PNG)
  - 02_icio500_satellite/ (Gerbers ZIP, US BOM CSV, CPL CSV, top/bottom PNG)
  - 03_icio500_encoder/   (Gerbers ZIP, US BOM CSV, CPL CSV, top/bottom PNG)
  - ICIO500_Rev3_CyberCityCircuits_RFQ_3Boards.zip

NEVER touches fabrication/in_production/.
"""

import csv
import os
import shutil
import subprocess
import tempfile
import zipfile

import pcbnew

KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
RFQ_ROOT = os.path.join("fabrication", "rfq_cyber_city_circuits")

BOARDS = {
    "carrier": {
        "pcb": "kicad/icio500_carrier.kicad_pcb",
        "dir": os.path.join(RFQ_ROOT, "01_icio500_carrier"),
        "prefix": "icio500_carrier",
        "layers": "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "exclude_cpl": {"J1", "MH1", "MH2"},
    },
    "satellite": {
        "pcb": "kicad/icio500_satellite.kicad_pcb",
        "dir": os.path.join(RFQ_ROOT, "02_icio500_satellite"),
        "prefix": "icio500_satellite",
        "layers": "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "exclude_cpl": {"MH1", "MH2"},
    },
    "encoder": {
        "pcb": "kicad/icio500_encoder.kicad_pcb",
        "dir": os.path.join(RFQ_ROOT, "03_icio500_encoder"),
        "prefix": "icio500_encoder",
        "layers": "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "exclude_cpl": set(),
    },
}

CARRIER_BOM_US = [
    (1,  "C1, C2, C3, C4, C5, C36", "220uF 35V", "CP_Elec_8x10.5", "SMT", "Panasonic", "EEE-FK1V221P", "Alt: Nichicon UWZ1V221MCL1GS / RVT1V221M0810 (Low-ESR 8x10.2mm; Polarized)"),
    (2,  "C10, C11, C39, C40", "220pF 100V C0G", "C_0805_2012Metric", "SMT", "Yageo", "CC0805JRNPO0BN221", "C0G/NP0 5% 100V"),
    (3,  "C12, C13", "1uF 100V Film", "C_Rect_L7.2mm_W4.5mm_P5.00mm", "THT", "KEMET", "R82EC4100Z370K", "5.0mm pitch film (Alt: KNSCHA MEB105J100V82CL0035)"),
    (4,  "C14", "100pF 100V C0G", "C_0603_1608Metric", "SMT", "Yageo", "CC0603JRNPO0BN101", "C0G/NP0 5% 100V"),
    (5,  "C15, C16", "220pF 50V C0G", "C_0603_1608Metric", "SMT", "Samsung", "CL10C221JB8NNNC", "C0G/NP0 5% 50V"),
    (6,  "C6, C7, C8, C17, C18, C19, C20, C21, C22, C23, C24, C25, C33, C43, C44, C45, C46, C48", "100nF 50V X7R", "C_0603_1608Metric", "SMT", "Yageo", "CC0603KRX7R9BB104", "X7R 10% 50V"),
    (7,  "C26, C27, C28, C29", "47pF 50V C0G", "C_0603_1608Metric", "SMT", "Samsung", "CL10C470JB8NNNC", "C0G/NP0 5% 50V"),
    (8,  "C30, C31, C32, C34, C35, C37, C38, C41, C42, C47", "10uF 35V X7R", "C_1206_3216Metric", "SMT", "TDK", "C3216X7R1V106KT000E", "X7R 10% 35V"),
    (9,  "C49", "22uF 25V X5R", "C_1206_3216Metric", "SMT", "Samsung", "CL31A226KAHNNNE", "25V X5R 1206 (U6 3V3_D_FP local bulk reservoir; >=7.6x on 3.3V)"),
    (10, "D1, D2", "SS14 40V 1A", "D_SMA", "SMT", "Diodes Inc.", "B140-13-F", "Alt: MCC SS14-TP (40V 1A SMA Schottky; Polarized)"),
    (11, "D3, D4, D5, D6, D7, D8, D9, D10", "BAV21W 250V", "D_SOD-123", "SMT", "Diodes Inc.", "BAV21W-7-F", "250V 200mA SOD-123 Switching Diode (Polarized)"),
    (12, "D11, D12, D13, D14, D15, D16, D17, D18, D21, D22, D23, D24, D25, D26", "1N4148W 100V", "D_SOD-123", "SMT", "Diodes Inc.", "1N4148W-7-F", "100V SOD-123 Fast Switching Diode (Polarized)"),
    (13, "D19, D20", "SMBJ18CA", "D_SMB", "SMT", "Littelfuse", "SMBJ18CA", "18V Bidirectional TVS DO-214AA (SMB)"),
    (14, "FB1, FB2, FB3, FB4, FB5", "600R@100MHz 2A", "L_0805_2012Metric", "SMT", "TDK", "MPZ2012S601AT000", "600 Ohm @ 100MHz, 2.0A (Alt: GZ2012D601TF)"),
    (15, "J_DAISY_L1, J_DAISY_R1", "1x20 Female 2.54mm", "PinSocket_1x20_P2.54mm_Vertical", "THT", "Sullins", "PPPC201LFBN-RC", "8.5mm height vertical receptacle, mates 0.64mm sq pins"),
    (16, "J_ENC1", "2x5 R/A Male 2.54mm", "PinHeader_2x05_P2.54mm_Horizontal", "THT", "Sullins", "PRPC005DBAN-M71RC", "Alt: PREC005DBAN-M71RC / Wurth 61301021021 (Right-Angle 2x5 unshrouded male; DO NOT sub vertical)"),
    (17, "U6", "2x10 R/A Male 2.54mm", "PinHeader_2x10_P2.54mm_Horizontal", "THT", "Sullins", "PREC010DBAN-M71RC", "Alt: Wurth 61302021021 (2x10 R/A 2.54mm male, 5.84mm mating pin)"),
    (18, "L1", "22uH 1.2A", "L_Sunlord_SWPA4020S", "SMT", "Bourns", "SRP4020TA-220M", "22uH 1.2A rms / 1.4A sat shielded inductor (Alt: SWPA4020S220MT)"),
    (19, "L2, L3, L4", "10uH 1.3A", "L_APV_ANR4018", "SMT", "Bourns", "SRN4018-100M", "10uH 1.3A rms / 1.4A sat shielded inductor (Alt: ANR4018T100M)"),
    (20, "R1, R2", "100R 200V 0.1%", "R_1206_3216Metric", "SMT", "Yageo", "RT1206BRE07100RL", "100R 200V 250mW 0.1% Thin Film 1206 (Input phantom surge)"),
    (21, "R3, R4", "100k 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD07100KL", "0.1% 25ppm Thin Film 0603"),
    (22, "R6, R8", "1.5k 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD071K5L", "0.1% 25ppm Thin Film 0603"),
    (23, "R10, R28, R29, R38, R39, R40", "1k 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD071KL", "0.1% 25ppm Thin Film 0603"),
    (24, "R5, R7, R11, R13, R14, R15, R16, R17, R18, R20, R21, R22, R23, R24, R26, R33, R34, R35, R36, R37", "10k 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD0710KL", "0.1% 25ppm Thin Film 0603"),
    (25, "R12", "4.22k 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRB074K22L", "0.1% 25ppm Thin Film 0603"),
    (26, "R19, R25", "49.9R 200V 0.1%", "R_1206_3216Metric", "SMT", "Yageo", "RT1206BRE0749R9L", "49.9R 200V 250mW 0.1% Thin Film 1206 (Output backfeed surge)"),
    (27, "R27", "10R 1%", "R_0603_1608Metric", "SMT", "Yageo", "RC0603FR-0710RL", "1% Thick Film 0603"),
    (28, "R30", "47k 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD0747KL", "0.1% 25ppm Thin Film 0603"),
    (29, "R9, R31, R32", "100R 1%", "R_0603_1608Metric", "SMT", "Yageo", "RC0603FR-07100RL", "1% Thick Film 0603"),
    (30, "U1", "5V 1A Buck SIP-3", "Converter_DCDC_TRACO_TSR-1_THT", "THT", "Traco Power", "TSR 1-2450", "Non-isolated 5V 1A DC-DC converter"),
    (31, "U2, U7", "DIP-8 Machined Socket", "DIP-8_W7.62mm_Socket", "THT", "Mill-Max", "110-43-308-41-001000", "Machined round-pin DIP-8 socket (soldered to board); holds TI OPA2134PA"),
    (32, "U3, U4", "OPA1656IDR", "SOIC-8_3.9x4.9mm_P1.27mm", "SMT", "Texas Instruments", "OPA1656IDR", "SOIC-8 FET-input Audio Op-Amp"),
    (33, "U2, U7", "OPA2134PA", "DIP-8_W7.62mm_Socket", "Socketed", "Texas Instruments", "OPA2134PA", "Active DIP-8 FET-input dual audio op-amp; insert into U2/U7 sockets after soldering; DO NOT substitute NE5532"),
]

SATELLITE_BOM_US = [
    (1,  "BR1, BR2", "M3 R/A SMT Bracket", "Mounting_Wuerth_WP-SMRA-M3_L7mm_7466303_Horizontal", "SMT", "Wurth Elektronik", "7466303", "Bottom side; M3 right-angle threaded PCB terminal"),
    (2,  "C1", "100nF 16V X7R", "C_0402_1005Metric", "SMT", "Samsung", "CL05B104KO5NNNC", "Bottom side; X7R 10% 16V 0402"),
    (3,  "C2", "10uF 10V X5R", "C_0402_1005Metric", "SMT", "Samsung", "CL05A106MP8NUB8", "Bottom side; 10V X5R 0402 (>=3.0x margin on 3.3V)"),
    (4,  "FB1", "600R@100MHz 500mA", "L_0402_1005Metric", "SMT", "Murata", "BLM15AX601SN1D", "Bottom side; 0402 Ferrite Bead"),
    (5,  "J1", "2x10 Vertical SMD Socket", "Samtec_SSM-110-L-DV_2x10_P2.54mm_SMD", "SMT", "Samtec", "SSM-110-L-DV", "Bottom side; vertical SMD female socket mating Carrier U6 0.64mm sq pins"),
    (6,  "R1", "68R 1%", "R_0402_1005Metric", "SMT", "Yageo", "RC0402FR-0768RL", "Bottom side; 0402 1% (Red LED D1 current limiter)"),
    (7,  "R2, R3", "82R 1%", "R_0402_1005Metric", "SMT", "Yageo", "RC0402FR-0782RL", "Bottom side; 0402 1% (Yellow LEDs D2..D3 current limiters)"),
    (8,  "R4, R5, R6, R7, R8, R9, R10", "100R 1%", "R_0402_1005Metric", "SMT", "Yageo", "RC0402FR-07100RL", "Bottom side; 0402 1% (Green LEDs D4..D10 current limiters)"),
    (9,  "R11, R12", "4.7k 1%", "R_0402_1005Metric", "SMT", "Yageo", "RC0402FR-074K7L", "Bottom side; 0402 1% I2C pull-ups"),
    (10, "U1", "PCA9555PW", "TSSOP-24_4.4x7.8mm_P0.65mm", "SMT", "NXP", "PCA9555PW,118", "Bottom side; 16-bit I2C I/O Expander TSSOP-24 (VU D1..D10 sink)"),
    (11, "D1", "Reverse LED Red 1206", "LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm", "SMT", "Lite-On", "LTST-C230KRKT", "Bottom side over 1.92x1.68mm NPTH slot (0.40mm pad overlap/side); Alt: XL-3216SURC-FB"),
    (12, "D2, D3", "Reverse LED Yellow 1206", "LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm", "SMT", "Lite-On", "LTST-C230KSKT", "Bottom side over 1.92x1.68mm NPTH slot (0.40mm pad overlap/side); Alt: XL-3216UYC-FB"),
    (13, "D4, D5, D6, D7, D8, D9, D10", "Reverse LED Green 1206", "LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm", "SMT", "Lite-On", "LTST-C230TGKT", "Bottom side over 1.92x1.68mm NPTH slot (0.40mm pad overlap/side); Alt: XL-3216UGC-FB"),
]

ENCODER_BOM_US = [
    (1, "C1", "100nF 50V X7R", "C_0603_1608Metric", "SMT", "Yageo", "CC0603KRX7R9BB104", "Top side; +5V_ENC local bypass"),
    (2, "ENC1", "PEL12T-4226G-S1024", "RotaryEncoder_Bourns_PEL12T_RGB_Switch", "THT", "Bourns", "PEL12T-4226G-S1024", "Top side; 12mm RGB illuminated clear-shaft encoder w/ switch & M9 bushing"),
    (3, "P1", "2x5 Female 2.54mm", "PinSocket_2x05_P2.54mm_Vertical", "THT", "Sullins", "PPPC052LFBN-RC", "Bottom side; 8.5mm height 2x5 vertical female socket (mates Carrier J_ENC1)"),
    (4, "Q1, Q2, Q3, Q4", "2N7002", "SOT-23", "SMT", "onsemi / Diodes Inc.", "2N7002", "Top side; N-ch MOSFET low-side RGB sink drivers (Q1-Q3) & switch inverter (Q4)"),
    (5, "R1, R2, R3", "100k 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD07100KL", "Top side; Q1..Q3 gate pull-downs"),
    (6, "R4", "390R 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD07390RL", "Top side; Red LED anode->cathode current limiter on +5V_ENC"),
    (7, "R5, R6", "220R 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD07220RL", "Top side; Green & Blue LED current limiters on +5V_ENC"),
    (8, "R7", "10k 0.1%", "R_0603_1608Metric", "SMT", "Yageo", "RT0603BRD0710KL", "Top side; ENC1 push-switch N.O. pull-down to GND"),
]


def write_bom(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Designators", "Qty", "Value", "Footprint", "Mount", "Manufacturer", "MPN", "Alt_MPN_or_Notes"])
        for item, desigs, val, fp, mount, mfg, mpn, notes in rows:
            qty = len([d for d in desigs.split(",") if d.strip()])
            w.writerow([item, desigs, qty, val, fp, mount, mfg, mpn, notes])


def export_board(key, cfg, bom_rows):
    out_dir = cfg["dir"]
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    stage = os.path.join(out_dir, "_gerbers_tmp")
    os.makedirs(stage, exist_ok=True)

    pcb = cfg["pcb"]
    prefix = cfg["prefix"]

    # 1. Gerbers
    subprocess.run([
        KICAD_CLI, "pcb", "export", "gerbers",
        "--layers", cfg["layers"],
        "--use-drill-file-origin",
        "--no-protel-ext",
        "--no-x2",
        "-o", stage + "/",
        pcb,
    ], check=True)

    # 2. Excellon Drills
    subprocess.run([
        KICAD_CLI, "pcb", "export", "drill",
        "--format", "excellon",
        "--excellon-units", "mm",
        "--excellon-zeros-format", "decimal",
        "--excellon-oval-format", "route",
        "--drill-origin", "plot",
        "--generate-map",
        "--map-format", "gerberx2",
        "-o", stage + "/",
        pcb,
    ], check=True)

    # 3. Zip Gerbers + Drills
    gerb_zip = os.path.join(out_dir, f"{prefix}_gerbers.zip")
    with zipfile.ZipFile(gerb_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(stage)):
            fp = os.path.join(stage, fn)
            if os.path.isfile(fp):
                zf.write(fp, arcname=fn)
    shutil.rmtree(stage)

    # 4. CPL CSV
    raw_cpl = os.path.join(out_dir, "_raw_pos.csv")
    cpl_out = os.path.join(out_dir, f"{prefix}_cpl.csv")
    subprocess.run([
        KICAD_CLI, "pcb", "export", "pos",
        "--side", "both",
        "--format", "csv",
        "--units", "mm",
        "--use-drill-file-origin",
        "-o", raw_cpl,
        pcb,
    ], check=True)
    kept = 0
    with open(raw_cpl, "r", encoding="utf-8") as fi, open(cpl_out, "w", newline="", encoding="utf-8") as fo:
        reader = csv.DictReader(fi)
        w = csv.writer(fo)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for r in reader:
            ref = r["Ref"].strip()
            if not ref or ref in cfg["exclude_cpl"]:
                continue
            rot = r["Rot"]
            if key == "satellite" and ref == "U1":
                rot = "270.000000"  # Verified JLCPCB bottom TSSOP-24 orientation
            w.writerow([ref, r["Val"], r["Package"], r["PosX"], r["PosY"], rot, r["Side"]])
            kept += 1
    os.remove(raw_cpl)

    # 5. US BOM CSV
    bom_out = os.path.join(out_dir, f"{prefix}_bom_us.csv")
    write_bom(bom_out, bom_rows)

    # 6. Top/Bottom PNG renders
    for side in ("top", "bottom"):
        png_out = os.path.join(out_dir, f"{prefix}_{side}.png")
        subprocess.run([
            KICAD_CLI, "pcb", "render",
            "--side", side,
            "--width", "1600",
            "--height", "1200",
            "--quality", "basic",
            "--zoom", "1.0",
            "-o", png_out,
            pcb,
        ], check=True)

    print(f"Exported {key}: {gerb_zip} ({os.path.getsize(gerb_zip)} B), {kept} CPL rows, {len(bom_rows)} BOM lines")


def main():
    export_board("carrier", BOARDS["carrier"], CARRIER_BOM_US)
    export_board("satellite", BOARDS["satellite"], SATELLITE_BOM_US)
    export_board("encoder", BOARDS["encoder"], ENCODER_BOM_US)

    bundle_zip = os.path.join(RFQ_ROOT, "ICIO500_Rev3_CyberCityCircuits_RFQ_3Boards.zip")
    with zipfile.ZipFile(bundle_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        spec = os.path.join(RFQ_ROOT, "RFQ_EMAIL_AND_BUILD_SPEC.md")
        if os.path.isfile(spec):
            zf.write(spec, arcname="RFQ_EMAIL_AND_BUILD_SPEC.md")
        for sub in ("01_icio500_carrier", "02_icio500_satellite", "03_icio500_encoder"):
            subdir = os.path.join(RFQ_ROOT, sub)
            for fn in sorted(os.listdir(subdir)):
                fp = os.path.join(subdir, fn)
                if os.path.isfile(fp):
                    zf.write(fp, arcname=f"{sub}/{fn}")
    print(f"Built bundle: {bundle_zip} ({os.path.getsize(bundle_zip)} B)")


if __name__ == "__main__":
    main()
