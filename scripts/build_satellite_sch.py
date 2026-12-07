#!/usr/bin/env python3
"""Build kicad/icio500_satellite.kicad_sch cleanly from KiCad 10 official symbols (Rev 3.0).

Rev 3.0 changes:
- Deletes the 6 encoder-ring RGB LEDs (D11..D16) and resistors (R16..R21) since the
  illuminated clear-shaft Bourns PEL12T-4226G-S1024 on icio500_encoder replaces them.
- Uses PDF-verified Samtec SSM-110-L-DV custom SMD footprint (`Samtec_SSM-110-L-DV_2x10_P2.54mm_SMD`)
  for J1, mating 1:1 with Carrier U6 (100% pin-compatible).
- Keeps U1 (PCA9555PW) VU bar D1..D10 + R1..R10 identical; unused P1_2..P1_7 have explicit NC flags.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_carrier_sch import SchBuilder, G, U, snap

ROOT_UUID = "b2c3d4e5-0002-4000-8000-000000000002"
OUT_SCH = os.path.join("kicad", "icio500_satellite.kicad_sch")


def build():
    b = SchBuilder()
    # Override project/root UUID cleanly inside placed instances via post-replace helper
    b.add_lib("Connector_Generic.kicad_sym", "Connector_Generic", "Conn_02x10_Odd_Even")
    b.add_lib("Interface_Expansion.kicad_sym", "Interface_Expansion", "PCA9555PW")
    b.add_lib("Device.kicad_sym", "Device", "FerriteBead")
    b.add_lib("Device.kicad_sym", "Device", "C")
    b.add_lib("Device.kicad_sym", "Device", "R")
    b.add_lib("Device.kicad_sym", "Device", "LED")
    b.add_lib("Mechanical.kicad_sym", "Mechanical", "MountingHole")
    b.add_lib("Mechanical.kicad_sym", "Mechanical", "MountingHole_Pad")
    b.add_lib("power.kicad_sym", "power", "+3V3")
    b.add_lib("power.kicad_sym", "power", "GND")
    b.add_lib("power.kicad_sym", "power", "PWR_FLAG")

    FP_J1 = "custom:Samtec_SSM-110-L-DV_2x10_P2.54mm_SMD"
    FP_U1 = "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm"
    FP_LED = "LED_SMD:LED_1206_3216Metric_ReverseMount_Hole1.8x2.4mm"
    FP_R0402 = "Resistor_SMD:R_0402_1005Metric"
    FP_C0402 = "Capacitor_SMD:C_0402_1005Metric"
    FP_FB0402 = "Inductor_SMD:L_0402_1005Metric"
    FP_BR = "Mounting_Wuerth:Mounting_Wuerth_WP-SMRA-M3_L7mm_7466303_Horizontal"
    FP_M25 = "MountingHole:MountingHole_2.7mm_M2.5"

    b.box(16, 16, 260, 190)
    b.text("ICIO500 FACEPLATE SATELLITE REV 3.0 (SAMTEC SSM-110-L-DV + PCA9555PW + VU BAR D1..D10)", 18.5, 21)

    # J1: 2x10 Samtec SSM-110-L-DV mating 1:1 with Carrier U6
    j1 = b.place(
        "Connector_Generic:Conn_02x10_Odd_Even", "J1", "SSM-110-L-DV", G(30), G(48),
        footprint=FP_J1, mpn="SSM-110-L-DV", exclude_from_sim="yes",
        notes="Samtec 2x10 2.54mm SMD socket mating with Carrier U6",
        ref_off=(-6, -15), val_off=(6, -15),
    )
    for i in range(1, 21):
        p = j1[str(i)]
        dx = -G(6) if (i % 2 == 1) else G(6)
        st = (p[0] + dx, p[1])
        b.wire(p, st)
        if i == 2:
            b.glabel("+3V3_IN", st, ang=0, shape="bidirectional")
        elif i == 3:
            b.glabel("SDA", st, ang=180, shape="bidirectional")
        elif i == 5:
            b.glabel("SCL", st, ang=180, shape="bidirectional")
        else:
            gx = st[0] + (G(2) if dx > 0 else -G(2))
            b.wire(st, b.pwr("GND", gx, st[1], ang=0, pwr_flag=(i == 1)))

    # Power Filter (+3V3_IN -> FB1 600R -> +3V3 + C2 10uF + C1 100nF) & I2C Pull-Ups (R11, R12 4.7k)
    b.glabel("+3V3_IN", (G(58), G(34)), ang=180, shape="bidirectional")
    fb1 = b.place("Device:FerriteBead", "FB1", "600R", G(64), G(34), ang=270, footprint=FP_FB0402, mpn="BLM15AX601SN1D", ref_off=(0, -3), val_off=(0, 3))
    b.wire((G(58), G(34)), fb1["2"])
    b.wire(fb1["1"], (G(84), G(34)))
    b.junction((G(72), G(34))); b.junction((G(78), G(34)))
    b.wire((G(84), G(34)), b.pwr("+3V3", G(84), G(30), ang=0, pwr_flag=True))

    c2 = b.place("Device:C", "C2", "10uF", G(72), G(41), ang=0, footprint=FP_C0402, mpn="CL05A106MP8NUB8", ref_off=(-4, -1), val_off=(-4, 1.5))
    c1 = b.place("Device:C", "C1", "100nF", G(78), G(41), ang=0, footprint=FP_C0402, mpn="CC0402KRX7R7BB104", ref_off=(-4, -1), val_off=(-4, 1.5))
    b.wire((G(72), G(34)), c2["1"]); b.wire((G(78), G(34)), c1["1"])
    b.wire(c2["2"], b.pwr("GND", G(72), G(46), ang=0))
    b.wire(c1["2"], b.pwr("GND", G(78), G(46), ang=0))

    # R11 (4.7k) SDA & R12 (4.7k) SCL pull-ups on +3V3
    for idx_r, (rref, net_n, gx) in enumerate([("R11", "SDA", 64), ("R12", "SCL", 76)]):
        rp = b.place("Device:R", rref, "4.7k", G(gx), G(60), ang=0, footprint=FP_R0402, mpn="RC0402FR-074K7L", ref_off=(-4, -1), val_off=(-4, 1.5))
        b.wire(b.pwr("+3V3", G(gx), G(54), ang=0), rp["1"])
        b.wire(rp["2"], (G(gx), G(66)))
        b.glabel(net_n, (G(gx), G(66)), ang=270, shape="bidirectional")

    # U1: PCA9555PW TSSOP-24 I2C Expander (VU bar D1..D10; unused P1_2..P1_7 explicit NC)
    u1 = b.place(
        "Interface_Expansion:PCA9555PW", "U1", "PCA9555PW", G(122), G(54),
        footprint=FP_U1, mpn="PCA9555PW,118",
        notes="I2C Addr 0x20 (A0=A1=A2=GND); P0_0..7=LED_8..1, P1_0..1=LED_9..10; P1_2..7 unused NC",
        ref_off=(-6, -24), val_off=(6, -24),
    )
    b.wire(b.pwr("+3V3", u1["24"][0], u1["24"][1] - G(2), ang=0), u1["24"])
    b.wire(u1["12"], b.pwr("GND", u1["12"][0], u1["12"][1] + G(2), ang=0))
    for apin in ("21", "2", "3"):
        p = u1[apin]
        b.wire(p, (p[0] - G(4), p[1]))
        b.wire((p[0] - G(4), p[1]), b.pwr("GND", p[0] - G(6), p[1], ang=0))
    b.wire(u1["22"], (u1["22"][0] - G(5), u1["22"][1]))
    b.glabel("SCL", (u1["22"][0] - G(5), u1["22"][1]), ang=180, shape="input")
    b.wire(u1["23"], (u1["23"][0] - G(5), u1["23"][1]))
    b.glabel("SDA", (u1["23"][0] - G(5), u1["23"][1]), ang=180, shape="bidirectional")
    b.nc(u1["1"])  # ~INT unused

    u1_led_pins = {
        "11": "LED_1", "10": "LED_2", "9": "LED_3", "8": "LED_4",
        "7": "LED_5", "6": "LED_6", "5": "LED_7", "4": "LED_8",
        "13": "LED_9", "14": "LED_10",
    }
    for pin_s, net_n in u1_led_pins.items():
        p = u1[pin_s]
        st = (p[0] + G(5), p[1])
        b.wire(p, st)
        b.glabel(net_n, st, ang=0, shape="output")
    for nc_pin in ("15", "16", "17", "18", "19", "20"):
        b.nc(u1[nc_pin])

    # D1..D10 VU Bar LEDs + R1..R10 current-limiting resistors (+3V3 -> D[i].A(2), D[i].K(1) -> R[i] -> LED_[i])
    vu_bom = [
        ("D1", "R1", "68R", "LTST-C230KRKT", "RC0402FR-0768RL"),
        ("D2", "R2", "82R", "LTST-C230KSKT", "RC0402FR-0782RL"),
        ("D3", "R3", "82R", "LTST-C230KSKT", "RC0402FR-0782RL"),
    ] + [
        (f"D{i}", f"R{i}", "100R", "LTST-C230TGKT", "RC0402FR-07100RL")
        for i in range(4, 11)
    ]
    for i, (dref, rref, rval, dmpn, rmpn) in enumerate(vu_bom):
        yc = G(96 + i * 5)
        led = b.place("Device:LED", dref, dmpn, G(136), yc, ang=0, footprint=FP_LED, mpn=dmpn, ref_off=(0, -2.5), val_off=(12, -2.5))
        res = b.place("Device:R", rref, rval, G(118), yc, ang=270, footprint=FP_R0402, mpn=rmpn, ref_off=(0, -2.5), val_off=(0, 2.5))
        b.wire(b.pwr("+3V3", G(145), yc, ang=0), led["2"])
        b.wire(led["1"], res["1"])
        b.wire(res["2"], (G(110), yc))
        b.glabel(f"LED_{i+1}", (G(110), yc), ang=180, shape="input")

    # Mechanical hardware (BR1/BR2 Wuerth M3 brackets grounded, MH1/MH2 NPTH)
    for bref, bx in [("BR1", G(30)), ("BR2", G(42))]:
        br = b.place("Mechanical:MountingHole_Pad", bref, "WP-SMRA-M3", bx, G(118), footprint=FP_BR, mpn="7466303", exclude_from_sim="yes", ref_off=(-3, -4), val_off=(4, 4))
        b.wire(br["1"], b.pwr("GND", bx, G(123), ang=0))
    b.place("Mechanical:MountingHole", "MH1", "MountingHole_2.7mm_M2.5", G(56), G(118), footprint=FP_M25, in_bom="no", exclude_from_sim="yes", ref_off=(-3, -4), val_off=(4, 4))
    b.place("Mechanical:MountingHole", "MH2", "MountingHole_2.7mm_M2.5", G(68), G(118), footprint=FP_M25, in_bom="no", exclude_from_sim="yes", ref_off=(-3, -4), val_off=(4, 4))

    sch_text = (
        f'(kicad_sch\n'
        f'  (version 20250114)\n'
        f'  (generator "build_satellite_sch")\n'
        f'  (generator_version "1.0")\n'
        f'  (uuid "{ROOT_UUID}")\n'
        f'  (paper "A3")\n'
        f'  (title_block\n'
        f'    (title "ICIO500 Faceplate Satellite (Rev 3)")\n'
        f'    (date "2026-12-01")\n'
        f'    (rev "3.0")\n'
        f'    (company "ICIO")\n'
        f'    (comment 1 "Samtec SSM-110-L-DV + PCA9555PW + 10-LED VU Bar D1..D10 (RGB ring removed -> lit shaft)")\n'
        f'  )\n'
        f'  (lib_symbols\n'
        + "\n".join("    " + s for s in b.lib_symbols)
        + "\n  )\n"
        + "\n".join(b.elements)
        + f'\n  (sheet_instances\n    (path "/" (page "1"))\n  )\n'
        + ')\n'
    )
    # Normalize root UUID for icio500_satellite under shared project icio500_rev3
    sch_text = re.sub(r'\(path "/a1b2c3d4-0001-4000-8000-000000000001"', f'(path "/{ROOT_UUID}"', sch_text)
    open(OUT_SCH, "w", encoding="utf-8").write(sch_text)
    print(f"Wrote {OUT_SCH} ({len(sch_text)} bytes)")


if __name__ == "__main__":
    build()
