#!/usr/bin/env python3
"""In-KiCad ngspice verification suite for Subcircuit #4 (DIGITAL / DAISY) ONLY.

Loads KiCad's built-in ngspice.dll directly against the untouched SPICE netlist
exported from kicad/icio500_carrier.kicad_sch via `kicad-cli`.
"""

import ctypes
import math
import os
import re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sim_carrier import (
    export_kicad_netlist,
    NgSpiceSession,
    parse_caps_from_cir,
    CAP_RATINGS_V,
)

DIGITAL_CAPS = {"C6", "C7", "C8", "C41", "C42", "C43", "C44", "C45", "C46", "C47", "C48", "C49"}
PLOT_OUT = os.path.join("docs", "subcircuit4_digital_spice.png")
_NG = None


def open_deck(cir_txt, bench_stimulus):
    global _NG
    body_lines = [
        l for l in cir_txt.splitlines()
        if l.strip().lower() != ".end" and not l.strip().lower().startswith(".title")
    ]

    def to_short_path(m):
        p = m.group(1)
        b = ctypes.create_unicode_buffer(260)
        ctypes.windll.kernel32.GetShortPathNameW(p.replace("/", "\\"), b, 260)
        sp = b.value.replace("\\", "/") if b.value else p
        return f'.include "{sp}"'

    fixed_body = re.sub(r'\.include\s+"([^"]+)"', to_short_path, "\n".join(body_lines))
    full_deck = "* Subcircuit #4 DIGITAL / DAISY Verification\n" + fixed_body + "\n" + bench_stimulus

    if _NG is None:
        _NG = NgSpiceSession()
    else:
        _NG.cmd("destroy all")
        _NG.cmd("remcirc")

    orig_cwd = os.getcwd()
    os.chdir(os.path.join(orig_cwd, "kicad", "spice_models"))
    try:
        _NG.load_lines(full_deck)
    finally:
        os.chdir(orig_cwd)
    return _NG


def main():
    os.makedirs("docs", exist_ok=True)
    scratch_cir = r"C:\Users\Chris Williams\.gemini\antigravity\brain\27d96d43-0ba0-4cfa-ba0b-2ac48d075611\scratch\icio500_digital_raw.cir"
    cir_txt = export_kicad_netlist(scratch_cir)

    # Verify netlist connectivity invariant: 3V3_A touches ONLY C8 (zero resistors/diodes/headers)
    lines_3v3a = [
        l.strip() for l in cir_txt.splitlines()
        if re.search(r'(?:^|\s)/?3V3_A(?:\s|$)', l, re.I)
        and not l.strip().startswith("*")
        and not l.strip().startswith(".")
    ]
    print("=" * 78)
    print("SUBCIRCUIT #4 (DIGITAL / DAISY) - TEST 1: LOADED .OP, 3V3_A ISOLATION & CAP AUDIT")
    print("=" * 78)
    print(f"  3V3_A SPICE elements ({len(lines_3v3a)}): {lines_3v3a}")
    assert len(lines_3v3a) == 1 and lines_3v3a[0].upper().startswith("C8 "), (
        f"3V3_A must only connect to C8 in netlist! Found: {lines_3v3a}"
    )

    # -------------------------------------------------------------------------
    # SESSION 1: Loaded .op, .ac (3V3_D_FP <-> 3V3_D Noise Isolation), I2C 400kHz
    # -------------------------------------------------------------------------
    bench_op_ac_i2c = """
V_PLUS16  +16V_RAW 0 DC 16.0
V_MINUS16 -16V_RAW 0 DC -16.0
V_CHASSIS CHASSIS_GND 0 DC 0
V_INP IN_P 0 DC 0
V_INN IN_N 0 DC 0
R_DAISY_ZIN DAISY_AUDIO_IN 0 13.6k
V_DAISY_OUT DAISY_AUDIO_OUT 0 DC 0
R_LOAD OUT_P OUT_N 10k

* Daisy onboard LDOs (0.1 Ohm source Z for realistic decoupling & isolation check)
V_DY_3V3D src_3v3d 0 DC 3.3
R_DY_3V3D src_3v3d 3V3_D 0.1
V_DAISY_3V3A 3V3_A 0 DC 3.3

* Nominal loads: +5V 150mA (Daisy Seed) & 3V3_D_FP 100mA (16x faceplate LEDs + PCA9555PW)
I_LOAD_5V   +5V 0 DC 0.150
I_LOAD_3V3F 3V3_D_FP 0 DC 0.100

* Faceplate Satellite Context on U6 (icio500_satellite.kicad_pcb: FB1 + 10uF + 4.7k I2C pullups + 30pF bus)
L_FP_FB1 3V3_D_FP fp_3v3 1.2u
R_FP_FB1 3V3_D_FP fp_3v3 600
C_FP_C2  fp_3v3 0 10u
C_FP_C1  fp_3v3 0 100n
R_FP_SCL 3V3_D_FP I2C1_SCL_FP 4.7k
R_FP_SDA 3V3_D_FP I2C1_SDA_FP 4.7k
C_BUS_SCL I2C1_SCL_FP 0 30p
C_BUS_SDA I2C1_SDA_FP 0 30p

* AC noise injection on faceplate 3V3_D_FP (0 for DC/TRAN, AC=1 for isolation sweep)
I_FP_NOISE 0 3V3_D_FP DC 0 AC 1
E_PROBE_3D  probe_3d  0 3V3_D    0 1.0
E_PROBE_3DF probe_3df 0 3V3_D_FP 0 1.0

* Open-drain 400 kHz I2C driver at Daisy I2C1_SCL (inactive during .op / .ac)
.model SW_OD SW(Vt=1.5 Vh=0.1 Ron=10 Roff=1e8)
S_I2C_SCL I2C1_SCL 0 i2c_ctrl 0 SW_OD
V_I2C_DRV i2c_ctrl 0 DC 0 PULSE(0 3.3 500n 20n 20n 1.25u 2.5u)
.options reltol=0.003 method=gear itl4=100
.end
"""
    ng = open_deck(cir_txt, bench_op_ac_i2c)
    ng.cmd("op")

    def scalar(n):
        return float(ng.vec_real(n.lower())[0])

    v_5v = scalar("+5V")
    v_3d = scalar("3V3_D")
    v_3df = scalar("3V3_D_FP")
    v_3a = scalar("3V3_A")
    v_scl = scalar("I2C1_SCL_FP")
    v_enc_a = scalar("GPIO_ENC_A_D15")
    v_enc_sw = scalar("GPIO_ENC_SW_D17")
    print(f"  +5V (150 mA) = {v_5v:+.4f} V | 3V3_D = {v_3d:+.4f} V | 3V3_D_FP (100 mA) = {v_3df:+.4f} V | 3V3_A = {v_3a:+.4f} V")
    print(f"  Idle Pull-Up Levels: I2C1_SCL_FP = {v_scl:+.4f} V | GPIO_ENC_A_D15 = {v_enc_a:+.4f} V | GPIO_ENC_SW_D17 = {v_enc_sw:+.4f} V")
    assert v_5v >= 4.85 and v_3df >= 3.20, f"Rail droop under load: +5V={v_5v:.3f}V, 3V3_D_FP={v_3df:.3f}V"

    print("\n  Zone 3 Cap | Node 1                 | Node 2                 | DC V    | Rating | Margin | Status")
    print("  " + "-" * 96)
    for cname, n1, n2 in parse_caps_from_cir(cir_txt):
        if cname not in DIGITAL_CAPS:
            continue
        v1 = 0.0 if n1.upper() == "GND" else scalar(n1)
        v2 = 0.0 if n2.upper() == "GND" else scalar(n2)
        dv = v1 - v2
        rating = CAP_RATINGS_V.get(cname, 50.0)
        margin = rating / max(abs(dv), 0.1)
        ok = margin >= 2.0
        print(f"  {cname:10s} | {n1:22s} | {n2:22s} | {dv:+7.3f} | {rating:4.0f} V | {margin:5.1f}x | {'PASS' if ok else 'FAIL'}")
        assert ok, f"Zone 3 cap {cname} failed >= 2x derating ({margin:.2f}x)!"

    print("\n" + "=" * 78)
    print("SUBCIRCUIT #4 - TEST 2A: .AC 3V3_D_FP -> 3V3_D NOISE ISOLATION (10 Hz - 100 MHz)")
    print("=" * 78)
    ng.cmd("ac dec 50 10 100meg")
    ng.cmd("let f_hz = real(frequency)")
    ng.cmd("let tr_iso = mag(v(probe_3d)) / mag(v(probe_3df))")
    freqs = ng.vec_real("f_hz")
    iso_db = 20.0 * np.log10(np.maximum(ng.vec_real("tr_iso"), 1e-12))
    peak_iso = float(np.max(iso_db))
    print(f"  Max Peaking (3V3_D / 3V3_D_FP) = {peak_iso:+.2f} dB (Limit < +3.0 dB)")
    for ft in [1e3, 100e3, 1e6, 10e6, 100e6]:
        idx = int(np.argmin(np.abs(freqs - ft)))
        print(f"  f = {freqs[idx]:11.1f} Hz | 3V3_D_FP -> 3V3_D Transfer = {iso_db[idx]:+7.2f} dB")
    assert peak_iso < 3.0, f"Undamped FB4 resonance on 3V3_D_FP ({peak_iso:+.2f} dB)!"

    print("\n" + "=" * 78)
    print("SUBCIRCUIT #4 - TEST 2B: .TRAN 400 kHz FAST-MODE I2C SIGNAL INTEGRITY")
    print("=" * 78)
    ng.cmd("alter @i_fp_noise[ac] = 0")
    ng.cmd("tran 5n 8u 0")
    t_i2c = ng.vec_real("time")
    v_scl_fp = ng.vec_real("i2c1_scl_fp")
    v_scl_dy = ng.vec_real("i2c1_scl")
    # Inspect second cycle (t in [3.0us, 5.5us]) for Vol and 10%-90% rise time
    mask_c2 = (t_i2c >= 3.0e-6) & (t_i2c <= 5.5e-6)
    t_c2 = t_i2c[mask_c2]
    v_c2 = v_scl_fp[mask_c2]
    v_ol = float(np.min(v_c2))
    v_oh = float(np.max(v_c2))
    v_10 = v_ol + 0.1 * (v_oh - v_ol)
    v_90 = v_ol + 0.9 * (v_oh - v_ol)
    rise_mask = t_c2 >= t_c2[int(np.argmin(v_c2))]
    t_r_arr, v_r_arr = t_c2[rise_mask], v_c2[rise_mask]
    t_10 = float(t_r_arr[np.argmax(v_r_arr >= v_10)])
    t_90 = float(t_r_arr[np.argmax(v_r_arr >= v_90)])
    tr_ns = (t_90 - t_10) * 1e9
    overshoot = float(np.max(v_scl_fp)) - v_3df
    print(f"  400 kHz SCL_FP: V_OL = {v_ol:.3f} V (< 0.25 V) | V_OH = {v_oh:.3f} V | t_rise(10-90%) = {tr_ns:.1f} ns (< 250 ns) | Overshoot = {overshoot:+.3f} V")
    assert v_ol < 0.25 and tr_ns < 250.0 and overshoot < 0.20

    # -------------------------------------------------------------------------
    # SESSION 2: ENCODER BOUNCE REJECTION (.tran 10 ms)
    # -------------------------------------------------------------------------
    print("\n" + "=" * 78)
    print("SUBCIRCUIT #4 - TEST 3: ROTARY ENCODER CONTACT BOUNCE REJECTION (PEC11R)")
    print("=" * 78)
    bench_enc = """
V_PLUS16  +16V_RAW 0 DC 16.0
V_MINUS16 -16V_RAW 0 DC -16.0
V_CHASSIS CHASSIS_GND 0 DC 0
V_INP IN_P 0 DC 0
V_INN IN_N 0 DC 0
R_DAISY_ZIN DAISY_AUDIO_IN 0 13.6k
V_DAISY_OUT DAISY_AUDIO_OUT 0 DC 0
R_LOAD OUT_P OUT_N 10k
V_DY_3V3D src_3v3d 0 DC 3.3
R_DY_3V3D src_3v3d 3V3_D 0.1
V_DAISY_3V3A 3V3_A 0 DC 3.3

.model SW_ENC SW(Vt=1.5 Vh=0.1 Ron=1.0 Roff=1e9)
S_ENC ENC_A_RAW 0 enc_ctrl 0 SW_ENC
* 5 rapid 150us mechanical contact bounces (0.5..2.0ms), steady press (2.0..5.0ms), release (5.0..10.0ms)
V_ENC enc_ctrl 0 DC 0 PWL(0 0 490u 0 500u 3.3 640u 3.3 650u 0 790u 0 800u 3.3 940u 3.3 950u 0 1090u 0 1100u 3.3 1240u 3.3 1250u 0 1390u 0 1400u 3.3 1540u 3.3 1550u 0 1690u 0 1700u 3.3 5000u 3.3 5010u 0)
.options reltol=0.003 method=gear itl4=100
.end
"""
    ng_e = open_deck(cir_txt, bench_enc)
    ng_e.cmd("tran 5u 10m 0")
    t_e = ng_e.vec_real("time")
    v_raw = ng_e.vec_real("enc_a_raw")
    v_gpio = ng_e.vec_real("gpio_enc_a_d15")
    # Peak current through 1kOhm R38 when raw bounces low
    i_r38_ma = np.max(np.abs((v_gpio - v_raw) / 1000.0)) * 1e3
    # Verify monotonic immunity once GPIO settles below STM32 V_IL (~1.0V) until switch release (5.0ms)
    crossed = np.where((t_e >= 0.5e-3) & (v_gpio <= 1.0))[0]
    assert len(crossed) > 0, "GPIO_ENC_A_D15 never crossed logic-low!"
    t_low_idx = int(crossed[0])
    hold_mask = (np.arange(len(t_e)) >= t_low_idx) & (t_e <= 5.0e-3)
    max_rebound_v = float(np.max(v_gpio[hold_mask]))
    end_high_v = float(v_gpio[-1])
    print(f"  Bounce Window Max GPIO Rebound = {max_rebound_v:.3f} V (< 2.0 V V_IH) | Peak I_enc = {i_r38_ma:.2f} mA (< 5 mA) | Released V = {end_high_v:.3f} V")
    assert max_rebound_v < 2.0 and i_r38_ma < 5.0 and end_high_v > 3.0

    # -------------------------------------------------------------------------
    # SESSION 3: ESD (+2kV / -2kV HBM) & +5V MISWIRE ON 3.3V-ONLY PIN 24 (D17)
    # -------------------------------------------------------------------------
    print("\n" + "=" * 78)
    print("SUBCIRCUIT #4 - TEST 4: +/-2 kV HBM ESD & +5V SHORT ON 3.3V-ONLY PIN 24 (D17)")
    print("=" * 78)

    def run_hbm_esd(v_esd_charge, label):
        bench_esd = f"""
V_PLUS16  +16V_RAW 0 DC 16.0
V_MINUS16 -16V_RAW 0 DC -16.0
V_CHASSIS CHASSIS_GND 0 DC 0
V_INP IN_P 0 DC 0
V_INN IN_N 0 DC 0
R_DAISY_ZIN DAISY_AUDIO_IN 0 13.6k
V_DAISY_OUT DAISY_AUDIO_OUT 0 DC 0
R_LOAD OUT_P OUT_N 10k
V_DY_3V3D src_3v3d 0 DC 3.3
R_DY_3V3D src_3v3d 3V3_D 0.1
V_DAISY_3V3A 3V3_A 0 DC 3.3

* 100 pF HBM capacitor pre-charged via S_CHG (closed t=0..2us), then discharged via 1.5k S_ESD at t=5us
V_ESD_SRC esd_src 0 DC {v_esd_charge}
.model SW_CHG SW(Vt=1.5 Vh=0.1 Ron=10 Roff=1e12)
.model SW_ESD SW(Vt=1.5 Vh=0.1 Ron=1500 Roff=1e12)
S_CHG esd_src esd_cap chg_ctrl 0 SW_CHG
C_HBM esd_cap 0 100p
S_ESD esd_cap ENC_SW_RAW dis_ctrl 0 SW_ESD
V_CHG chg_ctrl 0 DC 3.3 PWL(0 3.3 2.0u 3.3 2.1u 0)
V_DIS dis_ctrl 0 DC 0   PWL(0 0   4.9u 0   5.0u 3.3)
.options reltol=0.005 trtol=7 method=gear maxord=1 itl4=200
.end
"""
        ng_x = open_deck(cir_txt, bench_esd)
        ng_x.cmd("tran 20n 50u 0")
        tx = ng_x.vec_real("time")
        assert float(tx[-1]) >= 49.5e-6, f"{label} aborted at {tx[-1]*1e6:.2f} us!"
        v_raw_sw = ng_x.vec_real("enc_sw_raw")
        v_d17 = ng_x.vec_real("gpio_enc_sw_d17")
        v_3d_tr = ng_x.vec_real("3v3_d")
        rail_dev = float(np.max(np.abs(v_3d_tr - 3.3)))
        print(f"  {label}:")
        print(f"    ENC_SW_RAW = [{np.min(v_raw_sw):+7.2f}, {np.max(v_raw_sw):+7.2f} V] | GPIO_ENC_SW_D17 (Pin 24 3.3V Max) = [{np.min(v_d17):+6.3f}, {np.max(v_d17):+6.3f} V] | 3V3_D Delta = {rail_dev*1e3:.2f} mV")
        assert rail_dev < 0.100, f"3V3_D perturbed by {rail_dev:.3f} V!"
        return tx, v_d17, v_raw_sw

    tx_p, vd17_p, vraw_p = run_hbm_esd(+2000.0, "Case 4A (+2 kV HBM ESD on ENC_SW_RAW)")
    assert np.max(vd17_p) < 4.5, f"+2 kV ESD clamped Pin 24 to {np.max(vd17_p):.2f} V >= 4.5 V!"
    tx_n, vd17_n, vraw_n = run_hbm_esd(-2000.0, "Case 4B (-2 kV HBM ESD on ENC_SW_RAW)")
    assert np.min(vd17_n) > -1.5, f"-2 kV ESD drove Pin 24 to {np.min(vd17_n):.2f} V <= -1.5 V!"

    # Case 4C: +5.0V / 10 Ohm Accidental Bench Short onto ENC_SW_RAW
    bench_5v = """
V_PLUS16  +16V_RAW 0 DC 16.0
V_MINUS16 -16V_RAW 0 DC -16.0
V_CHASSIS CHASSIS_GND 0 DC 0
V_INP IN_P 0 DC 0
V_INN IN_N 0 DC 0
R_DAISY_ZIN DAISY_AUDIO_IN 0 13.6k
V_DAISY_OUT DAISY_AUDIO_OUT 0 DC 0
R_LOAD OUT_P OUT_N 10k
V_DY_3V3D src_3v3d 0 DC 3.3
R_DY_3V3D src_3v3d 3V3_D 0.1
V_DAISY_3V3A 3V3_A 0 DC 3.3

V_5V_FLT src_5v 0 DC 5.0
.model SW_5V SW(Vt=1.5 Vh=0.1 Ron=10 Roff=1e9)
S_5V src_5v ENC_SW_RAW ctrl_5v 0 SW_5V
V_C5V ctrl_5v 0 DC 0 PWL(0 0 490u 0 500u 3.3 2490u 3.3 2500u 0)
.options reltol=0.003 method=gear itl4=100
.end
"""
    ng_5 = open_deck(cir_txt, bench_5v)
    ng_5.cmd("tran 2u 3.5m 0")
    t5 = ng_5.vec_real("time")
    assert float(t5[-1]) >= 3.45e-3, f"Case 4C aborted at {t5[-1]*1e3:.2f} ms!"
    v_raw_5 = ng_5.vec_real("enc_sw_raw")
    v_d17_5 = ng_5.vec_real("gpio_enc_sw_d17")
    v_3d_5 = ng_5.vec_real("3v3_d")
    i_r40_ma = np.max(np.abs((v_raw_5 - v_d17_5) / 1000.0)) * 1e3
    p_r40_mw = np.max(((v_raw_5 - v_d17_5) ** 2) / 1000.0) * 1e3
    rail_dev_5 = float(np.max(np.abs(v_3d_5 - 3.3)))
    print("  Case 4C (+5.0 V / 10R Accidental Miswire onto ENC_SW_RAW):")
    print(f"    GPIO_ENC_SW_D17 Max = {np.max(v_d17_5):+.3f} V (<= 4.0 V) | Max |I(R40)| = {i_r40_ma:.2f} mA (< 2 mA) | Max P(R40) = {p_r40_mw:.2f} mW (< 5 mW) | 3V3_D Delta = {rail_dev_5*1e3:.2f} mV")
    assert np.max(v_d17_5) <= 4.0 and i_r40_ma < 2.0 and p_r40_mw < 5.0 and rail_dev_5 < 0.100

    # Plot 4-panel Subcircuit #4 verification chart
    W, H = 2400, 1500
    img = Image.new("RGB", (W, H), (15, 23, 42))
    draw = ImageDraw.Draw(img)
    try:
        f_title = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 26)
        f_sub = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 21)
        f_mono = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 17)
    except Exception:
        f_title = f_sub = f_mono = ImageFont.load_default()

    draw.text((40, 22), "SUBCIRCUIT #4 (DIGITAL / DAISY) - IN-KICAD NGSPICE VERIFICATION (FB4 ISOLATION, I2C, ENC RC+ESD)", fill=(248, 250, 252), font=f_title)

    def draw_panel(px, py, pw, ph, title, xvals, yseries, ylim=None, xlog=False, hlines=None, xlabel="Time"):
        draw.rectangle([px, py, px + pw, py + ph], fill=(30, 41, 59), outline=(71, 85, 105), width=2)
        draw.text((px + 18, py + 12), title, fill=(248, 250, 252), font=f_sub)
        gx, gy, gw, gh = px + 95, py + 55, pw - 125, ph - 115
        draw.rectangle([gx, gy, gx + gw, gy + gh], fill=(15, 23, 42), outline=(51, 65, 85), width=1)
        xmin, xmax = float(np.min(xvals)), float(np.max(xvals))
        if ylim is None:
            all_y = np.concatenate([s[1] for s in yseries])
            ymin_a, ymax_a = float(np.min(all_y)), float(np.max(all_y))
            span = max(ymax_a - ymin_a, 1e-4)
            ymin, ymax = ymin_a - 0.12 * span, ymax_a + 0.12 * span
        else:
            ymin, ymax = ylim

        def to_px(xv, yv):
            if xlog:
                tx = (math.log10(max(xv, 1e-6)) - math.log10(xmin)) / (math.log10(xmax) - math.log10(xmin))
            else:
                tx = (xv - xmin) / max(xmax - xmin, 1e-12)
            ty = 1.0 - (yv - ymin) / max(ymax - ymin, 1e-12)
            return int(gx + tx * gw), int(gy + max(0.0, min(1.0, ty)) * gh)

        for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
            yy = int(gy + frac * gh)
            yv = ymax - frac * (ymax - ymin)
            draw.line([(gx, yy), (gx + gw, yy)], fill=(38, 50, 72), width=1)
            draw.text((px + 10, yy - 9), f"{yv:+6.1f}", fill=(148, 163, 184), font=f_mono)

        if hlines:
            for hv, col in hlines:
                _, hy = to_px(xmin, hv)
                draw.line([(gx, hy), (gx + gw, hy)], fill=col, width=2)

        for _, yarr, col, wid in yseries:
            pts = [to_px(float(xv), float(yv)) for xv, yv in zip(xvals, yarr)]
            if len(pts) >= 2:
                draw.line(pts, fill=col, width=wid)

        lx, ly = gx + 14, gy + gh + 14
        for label_s, _, col, _ in yseries:
            draw.rectangle([lx, ly + 4, lx + 20, ly + 14], fill=col)
            draw.text((lx + 26, ly), label_s, fill=(226, 232, 240), font=f_mono)
            lx += max(270, len(label_s) * 11 + 45)
        draw.text((gx + gw // 2 - 80, gy + gh + 36), xlabel, fill=(148, 163, 184), font=f_mono)

    import math
    # Panel 1: 3V3_D_FP -> 3V3_D .ac Noise Isolation
    f_10m = float(iso_db[int(np.argmin(np.abs(freqs - 10e6)))])
    draw_panel(
        40, 75, 1140, 680,
        f"Test 2A: 3V3_D_FP -> 3V3_D Isolation (Max Peaking {peak_iso:+.2f} dB, {f_10m:+.1f} dB @ 10 MHz)",
        freqs,
        [("3V3_D / 3V3_D_FP (dB)", iso_db, (56, 189, 248), 4)],
        ylim=(-70.0, 10.0),
        xlog=True,
        hlines=[(0.0, (148, 163, 184)), (3.0, (248, 113, 113))],
        xlabel="Frequency (Hz, Log 10 Hz - 100 MHz)",
    )

    # Panel 2: 400 kHz I2C Signal Integrity
    draw_panel(
        1220, 75, 1140, 680,
        f"Test 2B: 400 kHz I2C Integrity (V_OL={v_ol:.3f}V, t_rise={tr_ns:.0f}ns < 250ns)",
        t_i2c * 1e6,
        [
            ("I2C1_SCL (Daisy Pin 12)", v_scl_dy, (148, 163, 184), 2),
            ("I2C1_SCL_FP (U6.15)", v_scl_fp, (74, 222, 128), 4),
        ],
        ylim=(-0.3, 3.8),
        hlines=[(0.25, (248, 113, 113)), (3.3, (251, 191, 36))],
        xlabel="Time (us)",
    )

    # Panel 3: Encoder Bounce Rejection
    draw_panel(
        40, 790, 1140, 680,
        f"Test 3: Encoder Bounce Rejection (Bounce Max {max_rebound_v:.2f}V < 2.0V, I_pk={i_r38_ma:.2f}mA)",
        t_e * 1e3,
        [
            ("ENC_A_RAW (J_ENC1 Contact)", v_raw, (248, 113, 113), 2),
            ("GPIO_ENC_A_D15 (Daisy Pin 22)", v_gpio, (56, 189, 248), 4),
        ],
        ylim=(-0.3, 3.8),
        hlines=[(2.0, (251, 191, 36)), (1.0, (74, 222, 128))],
        xlabel="Time (ms)",
    )

    # Panel 4: +/-2 kV HBM ESD on 3.3V-Only Pin 24 (D17)
    draw_panel(
        1220, 790, 1140, 680,
        f"Test 4A/4B: +/-2 kV HBM ESD Clamp on Pin 24 D17 ([{np.min(vd17_n):+.2f}V, {np.max(vd17_p):+.2f}V])",
        tx_p * 1e6,
        [
            ("+2 kV ESD: GPIO_ENC_SW_D17", vd17_p, (251, 191, 36), 4),
            ("-2 kV ESD: GPIO_ENC_SW_D17", np.interp(tx_p, tx_n, vd17_n), (56, 189, 248), 4),
        ],
        ylim=(-2.0, 5.0),
        hlines=[(4.5, (248, 113, 113)), (-1.5, (248, 113, 113))],
        xlabel="Time (us, HBM Pulse @ 5.0 us)",
    )

    img.save(PLOT_OUT)
    print(f"\nSaved Subcircuit #4 plot: {PLOT_OUT}")


if __name__ == "__main__":
    main()
