#!/usr/bin/env python3
"""Build kicad/icio500_encoder.kicad_sch cleanly from KiCad 10 official symbols + PDF-verified PEL12T symbol (Rev 3.0).

Pinout & LED values verified strictly against docs/datasheets/pel12t.pdf (Bourns PEL12T-4226G-S1024):
- Quadrature: Pin A = Phase A, Pin C = GND, Pin B = Phase B
- Triple Common-Anode RGB LED + Switch:
    Pin 1 = Red Cathode (-)    [Vf = 2.0V typ -> R4 = 390R @ 5V => ~7.7 mA]
    Pin 2 = Green Cathode (-)  [Vf = 3.3V typ -> R5 = 220R @ 5V => ~7.7 mA]
    Pin 3 = Switch Out         [Closes internally to Pin 5 (+5V_ENC) when pressed!]
    Pin 4 = Blue Cathode (-)   [Vf = 3.3V typ -> R6 = 220R @ 5V => ~7.7 mA]
    Pin 5 = Common Anode (+)   [+5V_ENC]
    SH    = Mounting Tabs (2x) [GND]
- CRITICAL Level-Shift Safety: Because Pin 3 closes to Pin 5 (+5V_ENC), Q4 (2N7002)
  with R7 (10k to GND) inverts/isolates the push-switch to active-LOW open-drain
  on ENC_SW_RAW, protecting the 3.3V-only Daisy Seed Pin 24 (D17/PB1) and preserving
  100% active-LOW firmware polarity with Rev-1 PEC11R!
- P1 (2x5 Female Socket) mates 1:1 with Carrier J_ENC1:
    Bottom row Even pins (2=ENC_SW, 4=GND, 6=ENC_B, 8=GND, 10=ENC_A)
    Top row Odd pins (1=+5V_ENC, 3=ENC_LED_R, 5=ENC_LED_G, 7=ENC_LED_B, 9=GND)
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_carrier_sch import SchBuilder, G, U, snap, parse_sym_pins

ROOT_UUID = "c3d4e5f6-0003-4000-8000-000000000003"
OUT_SCH = os.path.join("kicad", "icio500_encoder.kicad_sch")

PEL12T_SYM = """(symbol "custom:PEL12T-4226G-S1024"
    (pin_names (offset 1.016))
    (exclude_from_sim no)
    (in_bom yes)
    (on_board yes)
    (property "Reference" "ENC" (at 0 11.43 0) (effects (font (size 1.27 1.27))))
    (property "Value" "PEL12T-4226G-S1024" (at 0 -12.7 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "custom:RotaryEncoder_Bourns_PEL12T_RGB_Switch" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "docs/datasheets/pel12t.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (symbol "PEL12T-4226G-S1024_0_1"
      (rectangle (start -7.62 -10.16) (end 7.62 10.16) (stroke (width 0.254) (type default)) (fill (type background)))
    )
    (symbol "PEL12T-4226G-S1024_1_1"
      (pin passive line (at -10.16 7.62 0) (length 2.54) (name "A" (effects (font (size 1.27 1.27)))) (number "A" (effects (font (size 1.27 1.27)))))
      (pin passive line (at -10.16 5.08 0) (length 2.54) (name "C" (effects (font (size 1.27 1.27)))) (number "C" (effects (font (size 1.27 1.27)))))
      (pin passive line (at -10.16 2.54 0) (length 2.54) (name "B" (effects (font (size 1.27 1.27)))) (number "B" (effects (font (size 1.27 1.27)))))
      (pin passive line (at -10.16 -7.62 0) (length 2.54) (name "SH" (effects (font (size 1.27 1.27)))) (number "SH" (effects (font (size 1.27 1.27)))))
      (pin passive line (at 10.16 7.62 180) (length 2.54) (name "LED_CA(+)" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
      (pin passive line (at 10.16 5.08 180) (length 2.54) (name "SW_NO" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
      (pin passive line (at 10.16 0.0 180) (length 2.54) (name "LED_R(-)" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
      (pin passive line (at 10.16 -2.54 180) (length 2.54) (name "LED_G(-)" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      (pin passive line (at 10.16 -5.08 180) (length 2.54) (name "LED_B(-)" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
    )
    (embedded_fonts no)
  )"""


def build():
    b = SchBuilder()
    b.add_lib("Connector_Generic.kicad_sym", "Connector_Generic", "Conn_02x05_Odd_Even")
    b.add_lib("Transistor_FET.kicad_sym", "Transistor_FET", "Q_NMOS_GSD")
    b.add_lib("Device.kicad_sym", "Device", "R")
    b.add_lib("Device.kicad_sym", "Device", "C")
    b.add_lib("power.kicad_sym", "power", "GND")
    b.add_lib("power.kicad_sym", "power", "PWR_FLAG")

    # Register verified custom PEL12T symbol
    b.lib_symbols.append(PEL12T_SYM)
    b.pin_maps["custom:PEL12T-4226G-S1024"] = parse_sym_pins(PEL12T_SYM)

    FP_P1 = "Connector_PinSocket_2.54mm:PinSocket_2x05_P2.54mm_Vertical"
    FP_ENC = "custom:RotaryEncoder_Bourns_PEL12T_RGB_Switch"
    FP_FET = "Package_TO_SOT_SMD:SOT-23"
    FP_R0603 = "Resistor_SMD:R_0603_1608Metric"
    FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"

    b.box(16, 16, 230, 145)
    b.text("ICIO500 ENCODER BOARD REV 3.0 (BOURNS PEL12T-4226G-S1024 RGB + 2x5 HEADER + 2N7002 DRIVERS)", 18.5, 21)

    # P1: 2x5 Vertical Female Socket mating 1:1 with Carrier J_ENC1
    p1 = b.place(
        "Connector_Generic:Conn_02x05_Odd_Even", "P1", "PPPC052LFBN-RC", G(36), G(48),
        footprint=FP_P1, mpn="PPPC052LFBN-RC",
        notes="2x5 2.54mm Vertical Female Socket mating 1:1 with Carrier J_ENC1",
        ref_off=(-6, -11), val_off=(6, -11),
    )
    p1_odd = {"1": ("+5V_ENC", None), "3": ("ENC_LED_R", "output"), "5": ("ENC_LED_G", "output"), "7": ("ENC_LED_B", "output"), "9": ("GND", None)}
    p1_even = {"2": ("ENC_SW", "input"), "4": ("GND", None), "6": ("ENC_B", "input"), "8": ("GND", None), "10": ("ENC_A", "input")}
    for pin_s, (nn, sh) in p1_odd.items():
        pt = p1[pin_s]
        st = (pt[0] - G(6), pt[1])
        b.wire(pt, st)
        if nn == "GND":
            b.wire(st, b.pwr("GND", st[0] - G(2), st[1], ang=0, pwr_flag=False))
        elif nn == "+5V_ENC":
            b.wire(st, b.pwr("+5V_ENC", st[0] - G(2), st[1], ang=0, pwr_flag=True))
        else:
            b.glabel(nn, st, ang=180, shape=sh)
    for pin_s, (nn, sh) in p1_even.items():
        pt = p1[pin_s]
        st = (pt[0] + G(6), pt[1])
        b.wire(pt, st)
        if nn == "GND":
            b.wire(st, b.pwr("GND", st[0] + G(2), st[1], ang=0, pwr_flag=(pin_s == "8")))
        else:
            b.glabel(nn, st, ang=0, shape=sh)

    # ENC1: Bourns PEL12T-4226G-S1024 (26mm Flatted D-shaft, M9x0.75 Bushing, Push Switch, Common-Anode RGB)
    enc = b.place(
        "custom:PEL12T-4226G-S1024", "ENC1", "PEL12T-4226G-S1024", G(78), G(48),
        footprint=FP_ENC, mpn="PEL12T-4226G-S1024",
        notes="24 Detents, 24 PPR, 26mm D-Shaft w/ M9x0.75 Bushing, Common-Anode RGB + Push Switch",
        ref_off=(0, -13), val_off=(0, 14),
    )
    b.wire((enc["A"][0] - G(5), enc["A"][1]), enc["A"]); b.glabel("ENC_A", (enc["A"][0] - G(5), enc["A"][1]), ang=180, shape="output")
    b.wire((enc["B"][0] - G(5), enc["B"][1]), enc["B"]); b.glabel("ENC_B", (enc["B"][0] - G(5), enc["B"][1]), ang=180, shape="output")
    b.wire(b.pwr("GND", enc["C"][0] - G(5), enc["C"][1], ang=0), enc["C"])
    b.wire(b.pwr("GND", enc["SH"][0] - G(5), enc["SH"][1], ang=0), enc["SH"])

    # Pin 5 (+5V_ENC) + Local C1 (100nF) decoupling right at Common Anode (placed above Pin 5 clear of Pins 1/2/3/4!)
    b.wire(enc["5"], (enc["5"][0] + G(10), enc["5"][1]))
    b.junction((enc["5"][0] + G(6), enc["5"][1]))
    b.wire((enc["5"][0] + G(10), enc["5"][1]), b.pwr("+5V_ENC", enc["5"][0] + G(10), enc["5"][1] - G(3), ang=0))
    c1 = b.place("Device:C", "C1", "100nF", enc["5"][0] + G(6), enc["5"][1] - G(6), ang=0, footprint=FP_C0603, mpn="CC0603KRX7R9BB104", ref_off=(-4.5, -1), val_off=(-4.5, 1.5))
    b.wire((enc["5"][0] + G(6), enc["5"][1]), c1["2"])
    b.wire(c1["1"], b.pwr("GND", enc["5"][0] + G(6), enc["5"][1] - G(12), ang=180))

    # Pin 3 (SW_NO -> closes to Pin 5 +5V_ENC): R7 (10k pulldown) + Q4 (2N7002 open-drain inverter -> ENC_SW active-LOW)
    b.wire(enc["3"], (enc["3"][0] + G(18), enc["3"][1]))
    b.junction((enc["3"][0] + G(14), enc["3"][1]))
    r7 = b.place("Device:R", "R7", "10k", enc["3"][0] + G(14), enc["3"][1] + G(5), ang=0, footprint=FP_R0603, mpn="RT0603BRD0710KL", ref_off=(-4, -1), val_off=(-4, 1.5))
    b.wire((enc["3"][0] + G(14), enc["3"][1]), r7["1"])
    b.wire(r7["2"], b.pwr("GND", enc["3"][0] + G(14), enc["3"][1] + G(10), ang=0))
    q4 = b.place("Transistor_FET:Q_NMOS_GSD", "Q4", "2N7002", G(116), G(44), ang=0, footprint=FP_FET, mpn="2N7002", notes="Active-LOW switch inverter protecting 3.3V-only Daisy Pin 24", ref_off=(5, -2), val_off=(5, 2))
    b.ortho_wire((enc["3"][0] + G(18), enc["3"][1]), q4["1"], horiz_first=False)
    b.wire(q4["2"], b.pwr("GND", q4["2"][0], q4["2"][1] + G(3), ang=0))
    b.wire(q4["3"], (q4["3"][0], q4["3"][1] - G(3)))
    b.glabel("ENC_SW", (q4["3"][0], q4["3"][1] - G(3)), ang=90, shape="output")

    # Low-Side 2N7002 RGB MOSFET Drivers (Q1=Red 390R, Q2=Green 220R, Q3=Blue 220R) + 100k gate pulldowns R1..R3
    rgb_specs = [
        ("1", "Q1", "R1", "R4", "390R", "ENC_LED_R", 40, 88),
        ("2", "Q2", "R2", "R5", "220R", "ENC_LED_G", 90, 88),
        ("4", "Q3", "R3", "R6", "220R", "ENC_LED_B", 140, 88),
    ]
    for enc_pin, qref, rpu_ref, rled_ref, rled_val, gate_net, gx, gy in rgb_specs:
        qx, qy = G(gx), G(gy)
        q = b.place("Transistor_FET:Q_NMOS_GSD", qref, "2N7002", qx, qy, ang=0, footprint=FP_FET, mpn="2N7002", ref_off=(5, -2), val_off=(5, 2))
        # Gate + 100k pulldown
        b.wire(q["1"], (q["1"][0] - G(6), q["1"][1]))
        b.junction((q["1"][0] - G(3), q["1"][1]))
        b.glabel(gate_net, (q["1"][0] - G(6), q["1"][1]), ang=180, shape="input")
        rpu = b.place("Device:R", rpu_ref, "100k", q["1"][0] - G(3), q["1"][1] + G(5), ang=0, footprint=FP_R0603, mpn="RT0603BRD07100KL", ref_off=(-4.5, -1), val_off=(-4.5, 1.5))
        b.wire((q["1"][0] - G(3), q["1"][1]), rpu["1"])
        b.wire(rpu["2"], b.pwr("GND", q["1"][0] - G(3), q["1"][1] + G(10), ang=0))
        # Source -> GND
        b.wire(q["2"], b.pwr("GND", q["2"][0], q["2"][1] + G(4), ang=0))
        # Drain -> R_LED -> global label back to ENC1 cathode pin
        rled = b.place("Device:R", rled_ref, rled_val, q["3"][0], q["3"][1] - G(6), ang=0, footprint=FP_R0603, mpn=f"RT0603BRD07{rled_val}L", ref_off=(4.5, -1), val_off=(4.5, 1.5))
        b.wire(q["3"], rled["2"])
        b.wire(rled["1"], (rled["1"][0], rled["1"][1] - G(3)))
        b.glabel(f"CATH_{qref}", (rled["1"][0], rled["1"][1] - G(3)), ang=90, shape="output")
        # Connect ENC1 cathode pin directly via matching global label (clean, zero crossing wires)
        b.wire(enc[enc_pin], (enc[enc_pin][0] + G(5), enc[enc_pin][1]))
        b.glabel(f"CATH_{qref}", (enc[enc_pin][0] + G(5), enc[enc_pin][1]), ang=0, shape="input")

    sch_text = (
        f'(kicad_sch\n'
        f'  (version 20250114)\n'
        f'  (generator "build_encoder_sch")\n'
        f'  (generator_version "1.0")\n'
        f'  (uuid "{ROOT_UUID}")\n'
        f'  (paper "A4")\n'
        f'  (title_block\n'
        f'    (title "ICIO500 Illuminated Encoder Board (Rev 3)")\n'
        f'    (date "2026-12-01")\n'
        f'    (rev "3.0")\n'
        f'    (company "ICIO")\n'
        f'    (comment 1 "Bourns PEL12T-4226G-S1024 RGB + 2N7002 RGB/Switch Level Shifters + 2x5 Header")\n'
        f'  )\n'
        f'  (lib_symbols\n'
        + "\n".join("    " + s for s in b.lib_symbols)
        + "\n  )\n"
        + "\n".join(b.elements)
        + f'\n  (sheet_instances\n    (path "/" (page "1"))\n  )\n'
        + ')\n'
    )
    sch_text = re.sub(r'\(path "/a1b2c3d4-0001-4000-8000-000000000001"', f'(path "/{ROOT_UUID}"', sch_text)
    open(OUT_SCH, "w", encoding="utf-8").write(sch_text)
    print(f"Wrote {OUT_SCH} ({len(sch_text)} bytes)")


if __name__ == "__main__":
    build()
