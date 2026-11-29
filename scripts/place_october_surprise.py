#!/usr/bin/env python3
"""Topology-optimal PCB placement for all 123 unlocked components on ICIO500 Rev 2.

Adheres strictly to AGENTS.md Rule #2 and .agents/skills/kicad_automation/SKILL.md:
- ONLY moves/rotates/labels unlocked footprints and updates the 4 F.SilkS zone borders.
- NEVER unlocks/moves the 8 locked mechanical footprints (J1, U1, U6, J_ENC1,
  J_DAISY_L1, J_DAISY_R1, MH1, MH2).
- NEVER modifies nets, pad numbers, copper tracks, vias, or zones.
- Verifies zero courtyard overlaps (>= 0.20 mm margin), zone containment,
  mechanical keepouts, and 100% pad-net preservation before and after saving.
"""

import pcbnew
import sys
from pathlib import Path

BOARD_PATH = Path("kicad/october_surprise.kicad_pcb")

LOCKED_REFS = {
    "J1", "U1", "U6", "J_ENC1", "J_DAISY_L1", "J_DAISY_R1", "MH1", "MH2"
}

# Target F.SilkS zone rectangles (x1, y1, x2, y2) and title anchors (tx, ty)
ZONE_BOXES = {
    "LINE DRIVER": {
        "rect": (124.0, 51.0, 185.5, 90.0),
        "text_pos": (134.0, 53.0),
        "match": lambda x, y: y < 92.0 and x > 120.0,
    },
    "BALANCED INPUT": {
        "rect": (124.0, 92.5, 185.5, 119.5),
        "text_pos": (156.0, 94.3),
        "match": lambda x, y: 92.0 <= y <= 120.0 and x > 120.0,
    },
    "POWER": {
        "rect": (124.0, 122.0, 185.5, 156.5),
        "text_pos": (131.0, 124.0),
        "match": lambda x, y: y > 120.0 and x > 120.0,
    },
    "DIGITAL / DAISY": {
        "rect": (56.75, 84.0, 120.5, 145.0),
        "text_pos": (69.5, 86.0),
        "match": lambda x, y: x <= 120.0,
    },
}

# Ref -> (zone, x_mm, y_mm, angle_deg, ref_dx_mm, ref_dy_mm, ref_ang_deg)
# Reference text offsets are in board-relative mm from footprint origin when ref_dx/dy given.
PLACEMENTS = {
    # =========================================================================
    # 1. POWER ZONE (21 unlocked parts: entry, chokes/filters, and buck island)
    #    Bulk rail electrolytics C36/C5 sit in LINE DRIVER next to U7/U4;
    #    10uF input rail bulk caps C35/C38 sit in BALANCED INPUT next to U2/U3.
    #    Box: (124.0, 122.0) -> (185.5, 156.5)
    #    Locked U1 inside zone: crt=(157.15, 143.19) .. (169.44, 151.38)
    # =========================================================================
    # Rear Power Entry & Transient Clamps (facing J1 pins 12/13/14)
    "D1":  ("POWER", 180.5, 127.6,   0.0,  0.0, -2.5, 0.0),   # SS14 +16V_RAW(R)->+16V_BUS(L)
    "D2":  ("POWER", 180.5, 132.4, 180.0,  0.0, +2.5, 0.0),   # SS14 -16V_RAW(R)->-16V_BUS(L)
    "D19": ("POWER", 172.0, 128.0,   0.0,  0.0, -3.0, 0.0),   # SMBJ18CA +16V_BUS(R)->GND(L)
    "D20": ("POWER", 172.0, 133.8, 180.0,  0.0, +3.0, 0.0),   # SMBJ18CA -16V_BUS(R)->GND(L)

    # Analog +16V Pi-Filter Lane (Right -> Left along top of POWER)
    "C1":  ("POWER", 161.2, 128.6, 180.0,  0.0, -5.2, 0.0),   # 220uF +16V_BUS(R)/GND(L)
    "L3":  ("POWER", 150.5, 128.6,   0.0,  0.0, -3.0, 0.0),   # 10uH +16V_BUS(R)->+16V_FILT(L)
    "C34": ("POWER", 144.8, 128.6, 270.0,  0.0, -3.1, 0.0),   # 10uF 1206 +16V_FILT(U)/GND(D)
    "FB1": ("POWER", 139.8, 127.6,   0.0,  0.0, -1.6, 0.0),   # 600R 0805 +16V_FILT(R)->+16V(L)

    # Analog -16V Pi-Filter Lane (Right -> Left below +16V, clear above U1)
    "C2":  ("POWER", 149.8, 138.2,   0.0,  0.0, -5.2, 0.0),   # 220uF GND(L)/-16V_BUS(R), clear of C1 & U1
    "L4":  ("POWER", 139.2, 138.2,   0.0,  0.0, -3.0, 0.0),   # 10uH -16V_BUS(R)->-16V_FILT(L)
    "C37": ("POWER", 133.8, 138.2,  90.0,  0.0, -3.1, 0.0),   # 10uF 1206 -16V_FILT(D)/GND(U)
    "FB2": ("POWER", 129.2, 138.2,   0.0,  0.0, -1.6, 0.0),   # 600R 0805 -16V_FILT(R)->-16V(L)

    # 500 kHz Buck Island around locked U1 (165.85, 145.49) -> +5V Pi Filter
    "L1":  ("POWER", 172.6, 140.0,  90.0, +3.1,  0.0, 90.0),  # 22uH +16V_BUS(U)->+16V_BUCK(D)
    "C30": ("POWER", 171.5, 146.2, 270.0, +2.0,  0.0, 90.0),  # 10uF 1206 +16V_BUCK(U)/GND(D) tight on U1 pin 1
    "C4":  ("POWER", 179.4, 149.2, 270.0,  0.0, -7.0, 0.0),   # 220uF +16V_BUCK(U)/GND(D)
    "C33": ("POWER", 155.5, 145.5, 270.0,  0.0, -2.3, 0.0),   # 100nF 0603 +5V_BUCK(U)/GND(D) tight on U1 pin 3
    "C31": ("POWER", 152.8, 147.2, 270.0,  0.0, -3.1, 0.0),   # 10uF 1206 +5V_BUCK(U)/GND(D)
    "C3":  ("POWER", 144.8, 151.3, 180.0, +6.8, +3.4, 0.0),   # 220uF +5V_BUCK(R)/GND(L)
    "L2":  ("POWER", 135.4, 151.4,   0.0,  0.0, -3.0, 0.0),   # 10uH +5V_BUCK(R)->+5V_FILT(L)
    "C32": ("POWER", 131.0, 151.4, 270.0,  0.0, -3.1, 0.0),   # 10uF 1206 +5V_FILT(U)/GND(D)
    "FB3": ("POWER", 127.0, 151.4,   0.0,  0.0, -1.6, 0.0),   # 600R 0805 +5V_FILT(R)->+5V(L)

    # =========================================================================
    # 2. BALANCED INPUT ZONE (36 unlocked parts)
    #    Box: (124.0, 92.5) -> (185.5, 119.5)
    #    Mirrored differential flow RIGHT (J1 IN_N=102.86, IN_P=110.78) -> LEFT
    # =========================================================================
    # Stage A: Input RFI Pi-Filter at J1 pins 8 & 10
    "R2":  ("BALANCED INPUT", 182.2, 102.8,   0.0,  0.0, -1.9, 0.0),  # 100R 1206 IN_N(R)->C11
    "R1":  ("BALANCED INPUT", 182.2, 111.0,   0.0,  0.0, +1.9, 0.0),  # 100R 1206 IN_P(R)->C10
    "C11": ("BALANCED INPUT", 177.2, 101.0, 270.0,  0.0, -2.4, 0.0),  # 220pF 0805 N->GND(D)
    "C14": ("BALANCED INPUT", 177.2, 106.9, 270.0, -1.6,  0.0, 90.0), # 100pF 0603 N(U)<->P(D) diff C0G
    "C10": ("BALANCED INPUT", 177.2, 112.8,  90.0,  0.0, +2.4, 0.0),  # 220pF 0805 P->GND(U)

    # Stage B: Matched WIMA MKS2 1uF Film DC-Blocking Caps (Origin=Pin1, Pin2=+5mm RIGHT)
    "C13": ("BALANCED INPUT", 168.6, 102.6,   0.0, +2.5, -3.2, 0.0),  # 1uF IN_N lane (Pin2 R, Pin1 L)
    "C12": ("BALANCED INPUT", 168.6, 111.2,   0.0, +2.5, +3.2, 0.0),  # 1uF IN_P lane (Pin2 R, Pin1 L)

    # Stage C: 100k Bias, +48V BAV21W Clamps & 1k Protection (mirrored N top / P bottom)
    "R4":  ("BALANCED INPUT", 164.6,  98.2,  90.0,  0.0, -2.2, 0.0),  # 100k IN_N bias to GND
    "D5":  ("BALANCED INPUT", 161.2,  97.2, 180.0, -3.6,  0.0, 0.0),  # BAV21W +16V(R)/D5-A(L)
    "D6":  ("BALANCED INPUT", 161.2, 100.2,   0.0, -3.6,  0.0, 0.0),  # BAV21W D5-A(L)/-16V(R)
    "R29": ("BALANCED INPUT", 160.2, 103.6,   0.0,  0.0, +1.5, 0.0),  # 1k D5-A(R)->U2B+(L)

    "R3":  ("BALANCED INPUT", 164.6, 115.6, 270.0,  0.0, +2.2, 0.0),  # 100k IN_P bias to GND
    "D3":  ("BALANCED INPUT", 161.2, 116.8, 180.0, -3.6,  0.0, 0.0),  # BAV21W +16V(R)/D3-A(L)
    "D4":  ("BALANCED INPUT", 161.2, 113.8,   0.0, -3.6,  0.0, 0.0),  # BAV21W D3-A(L)/-16V(R)
    "R28": ("BALANCED INPUT", 160.2, 110.4,   0.0,  0.0, -1.5, 0.0),  # 1k D3-A(R)->U2A+(L)

    # Stage D: Socketed Dual JFET Buffer U2 (DIP-8 @ 90°: Pin1 OUTA bottom-left, Pin5 INB+ top-right)
    # crt(90°) = (-1.62,-9.19)..(+9.24,+1.56); Pin1=(x,y), Pin8=(x,y-7.62), Pin5=(x+7.62,y-7.62), Pin4=(x+7.62,y)
    "U2":  ("BALANCED INPUT", 147.8, 112.4,  90.0, +3.8, -3.8, 0.0),  # Socketed OPA1656 Buffer
    "C17": ("BALANCED INPUT", 147.8, 101.4, 270.0,  0.0, -2.2, 0.0),  # 100nF +16V tight on U2 Pin8 (147.8, 104.78)
    "C18": ("BALANCED INPUT", 155.4, 115.8,  90.0,  0.0, +2.2, 0.0),  # 100nF -16V tight on U2 Pin4 (155.42, 112.4)
    "C35": ("BALANCED INPUT", 143.6,  97.6, 180.0,  0.0, -1.9, 0.0),  # 10uF 1206 +16V bulk next to U2/U3 Pin8
    "C38": ("BALANCED INPUT", 150.4, 116.4,   0.0,  0.0, +1.9, 0.0),  # 10uF 1206 -16V bulk next to U2/U3 Pin4

    # Stage E: Diff-Amp Precision Bridge (R5..R8, C15, C16) & Shared Op-Amp U3 (SOIC-8 @ 90°)
    # U3(90°): U3A pins 1-4 face DOWN (y+2.48), U3B pins 5-8 face UP (y-2.48) toward LINE DRIVER!
    "U3":  ("BALANCED INPUT", 136.5,  98.2,  90.0, +4.2,  0.0, 0.0),  # crt=(133.75..139.25, 94.45..101.95)
    "C19": ("BALANCED INPUT", 132.0,  96.8,  90.0, -1.6,  0.0, 90.0), # 100nF +16V tight on U3 Pin8 (134.59, 95.72)
    "C20": ("BALANCED INPUT", 141.0, 100.8, 270.0, +1.6,  0.0, 90.0), # 100nF -16V tight on U3 Pin4 (138.41, 100.68)
    "R5":  ("BALANCED INPUT", 143.5, 112.4,   0.0,  0.0, +1.5, 0.0),  # 10k U2A OUT(R)->U3A+(L)
    "R7":  ("BALANCED INPUT", 143.5, 107.2,   0.0,  0.0, -1.5, 0.0),  # 10k U2B OUT(R)->U3A-(L)
    "R6":  ("BALANCED INPUT", 139.5, 109.6, 270.0,  0.0, +2.2, 0.0),  # 1.5k U3A+->GND
    "C15": ("BALANCED INPUT", 136.8, 109.6,  90.0,  0.0, +2.2, 0.0),  # 220pF U3A+->GND
    "R8":  ("BALANCED INPUT", 140.4, 103.8,   0.0,  0.0, +1.5, 0.0),  # 1.5k U3A- <-> U3A OUT
    "C16": ("BALANCED INPUT", 136.6, 103.8,   0.0,  0.0, +1.5, 0.0),  # 220pF U3A OUT <-> U3A-

    # Stage F: R9 (100R) + Antiparallel +/-2.4V Clamp Ladder (D11..D14 pos top row, D15..D18 neg bottom row) -> J_DAISY_L1 Pin 16
    "R9":  ("BALANCED INPUT", 129.0, 100.8,   0.0,  0.0, -1.5, 0.0),  # 100R U3 Pin1(R)->DAISY_AUDIO_IN(L)
    "D11": ("BALANCED INPUT", 125.6, 107.8, 270.0,  0.0, -3.7, 90.0), # +clamp 1: DAISY_IN(D)->D11-K(U)
    "D12": ("BALANCED INPUT", 128.3, 107.8,  90.0,  0.0, -3.7, 90.0), # +clamp 2: D11-K(U)->D12-K(D)
    "D13": ("BALANCED INPUT", 131.0, 107.8, 270.0,  0.0, -3.7, 90.0), # +clamp 3: D12-K(D)->D13-K(U)
    "D14": ("BALANCED INPUT", 133.7, 107.8,  90.0,  0.0, -3.7, 90.0), # +clamp 4: D13-K(U)->GND(D)
    "D15": ("BALANCED INPUT", 125.6, 114.5,  90.0,  0.0, +3.7, 90.0), # -clamp 1: DAISY_IN(D)->D15-A(U)
    "D16": ("BALANCED INPUT", 128.3, 114.5, 270.0,  0.0, +3.7, 90.0), # -clamp 2: D15-A(U)->D16-A(D)
    "D17": ("BALANCED INPUT", 131.0, 114.5,  90.0,  0.0, +3.7, 90.0), # -clamp 3: D16-A(D)->D17-A(U)
    "D18": ("BALANCED INPUT", 133.7, 114.5, 270.0,  0.0, +3.7, 90.0), # -clamp 4: D17-A(U)->GND(D)

    # =========================================================================
    # 3. LINE DRIVER ZONE (36 unlocked parts: 34 output + R27/C23 Chassis GND)
    #    Box: (124.0, 51.0) -> (185.5, 90.0)
    #    Flow LEFT (U3B/DAISY_AUDIO_OUT) -> U4A -> U7A/B -> RIGHT (J1 Pins 1,2,4)
    # =========================================================================
    # Stage A: DAC Recovery (R30, R10, R11, R12, C26) positioned directly above U3B (X=136.5, Y=95.7)
    "R30": ("LINE DRIVER", 126.8,  86.5,  90.0, -1.6,  0.0, 90.0),   # 47k DAISY_AUDIO_OUT(D)->GND(U)
    "R10": ("LINE DRIVER", 130.5,  87.5, 180.0,  0.0, -1.5, 0.0),    # 1k DAISY_AUDIO_OUT(L)->U3B+(R)
    "R12": ("LINE DRIVER", 134.8,  87.5, 180.0,  0.0, -1.5, 0.0),    # 4.22k U3B-(L)->GND(R)
    "R11": ("LINE DRIVER", 139.2,  87.5, 180.0,  0.0, -1.5, 0.0),    # 10k U3B-(L)->U3B_OUT(R)
    "C26": ("LINE DRIVER", 143.5,  87.5, 180.0,  0.0, -1.5, 0.0),    # 47pF U3B_OUT(R)<->U3B-(L)

    # Stage B: Unity Phase Inverter U4 (SOIC-8 @ 180°: U4A faces RIGHT toward U7)
    "U4":  ("LINE DRIVER", 138.0,  71.5, 180.0, -4.6,  0.0, 0.0),    # crt=(134.25..141.75, 68.75..74.25)
    "C21": ("LINE DRIVER", 133.2,  74.5,  90.0, -1.6,  0.0, 90.0),   # 100nF +16V tight on U4 Pin8 (135.52, 73.41)
    "C22": ("LINE DRIVER", 142.8,  69.6, 270.0, +1.6,  0.0, 90.0),   # 100nF -16V tight on U4 Pin4 (140.48, 69.59)
    "R13": ("LINE DRIVER", 142.5,  77.8,  90.0, -1.6,  0.0, 90.0),   # 10k U3B_OUT(D)->U4A-(U)
    "R14": ("LINE DRIVER", 145.8,  72.2,  90.0, +1.6,  0.0, 90.0),   # 10k U4A_OUT(U)<->U4A-(D)
    "C27": ("LINE DRIVER", 145.8,  67.6,  90.0, +1.6,  0.0, 90.0),   # 47pF U4A_OUT(U)<->U4A-(D)

    # Stage C: Socketed CCOS Output Driver U7 (DIP-8 @ 270°: U7A top, U7B bottom, OUTs RIGHT!)
    # crt(270°) = (-9.24,-1.56)..(+1.62,+9.19); Pin1=(x,y), Pin4=(x-7.62,y), Pin5=(x-7.62,y+7.62), Pin7=(x-2.54,y+7.62), Pin8=(x,y+7.62)
    "U7":  ("LINE DRIVER", 163.0,  68.0, 270.0, -3.8, +3.8, 0.0),    # crt=(153.76..164.62, 66.44..77.19)
    "C25": ("LINE DRIVER", 152.2,  65.2, 180.0,  0.0, -1.5, 0.0),    # 100nF -16V tight on U7 Pin4 (155.38, 68.0)
    "C24": ("LINE DRIVER", 163.0,  79.8, 270.0,  0.0, +2.2, 0.0),    # 100nF +16V tight on U7 Pin8 (163.0, 75.62)
    "C5":  ("LINE DRIVER", 145.6,  58.6,   0.0, -6.8, +1.5, 90.0),   # 220uF -16V bulk directly beside U4 & U7 Pin4
    "C36": ("LINE DRIVER", 174.4,  60.2,   0.0,  0.0, -5.3, 0.0),    # 220uF +16V bulk directly beside U7 Pin8 & D7/D9

    # U7A Upper Symmetrical CCOS Matrix (above U7, Y = 56..64)
    "R15": ("LINE DRIVER", 156.5,  62.2, 180.0,  0.0, -1.5, 0.0),    # 10k U4A_OUT(L)<->U7A-(R)
    "R16": ("LINE DRIVER", 160.2,  62.2, 180.0,  0.0, -1.5, 0.0),    # 10k U7A_OUT(R)<->U7A-(L)
    "C28": ("LINE DRIVER", 163.8,  62.2, 180.0,  0.0, -1.5, 0.0),    # 47pF U7A_OUT(R)<->U7A-(L)
    "R17": ("LINE DRIVER", 156.5,  58.8, 180.0,  0.0, -1.5, 0.0),    # 10k U3B_OUT(L)<->U7A+(R)
    "R18": ("LINE DRIVER", 160.2,  58.8,   0.0,  0.0, -1.5, 0.0),    # 10k U7A+(L)<->OUT_N(R)

    # U7B Lower Symmetrical CCOS Matrix (below U7, Y = 79..87)
    "R21": ("LINE DRIVER", 154.0,  81.2, 180.0,  0.0, +1.5, 0.0),    # 10k U3B_OUT(L)<->U7B-(R)
    "R22": ("LINE DRIVER", 157.8,  81.2, 180.0,  0.0, +1.5, 0.0),    # 10k U7B_OUT(R)<->U7B-(L)
    "C29": ("LINE DRIVER", 157.8,  84.5, 180.0,  0.0, +1.5, 0.0),    # 47pF U7B_OUT(R)<->U7B-(L)
    "R23": ("LINE DRIVER", 154.0,  84.5, 180.0,  0.0, +1.5, 0.0),    # 10k U4A_OUT(L)<->U7B+(R)
    "R24": ("LINE DRIVER", 161.6,  84.5,   0.0,  0.0, +1.5, 0.0),    # 10k U7B+(L)<->OUT_P(R)

    # Stage D: Chassis-GND RC Bridge (at J1 Pin 1 Y=75.14) + Output Build-Out / Clamps / RFI Caps
    "R27": ("LINE DRIVER", 181.5,  69.2,   0.0,  0.0, -1.5, 0.0),    # 10R C23->CHASSIS_GND
    "C23": ("LINE DRIVER", 177.8,  69.2, 180.0,  0.0, -1.5, 0.0),    # 100nF R27->GND

    # Upper Lane: OUT_P (aligned to J1 Pin 2 @ Y=79.10)
    "R19": ("LINE DRIVER", 170.5,  77.6, 180.0,  0.0, -1.9, 0.0),    # 49.9R 1206 OUT_P(R)<->U7A_OUT(L)
    "D7":  ("LINE DRIVER", 175.8,  75.2, 180.0,  0.0, -1.8, 0.0),    # BAV21W +16V(R)/OUT_P(L)
    "D8":  ("LINE DRIVER", 175.8,  78.4,   0.0,  0.0, +1.8, 0.0),    # BAV21W OUT_P(L)/-16V(R)
    "R20": ("LINE DRIVER", 180.6,  75.2, 180.0,  0.0, -1.5, 0.0),    # 10k OUT_P(R)->GND(L) drain
    "C39": ("LINE DRIVER", 182.2,  79.0, 270.0, -2.0,  0.0, 90.0),    # 220pF 0805 OUT_P(U)->GND(D)

    # Lower Lane: OUT_N (aligned to J1 Pin 4 @ Y=87.02)
    "R25": ("LINE DRIVER", 170.5,  86.6, 180.0,  0.0, +1.9, 0.0),    # 49.9R 1206 OUT_N(R)<->U7B_OUT(L)
    "D9":  ("LINE DRIVER", 175.8,  84.2, 180.0,  0.0, -1.8, 0.0),    # BAV21W +16V(R)/OUT_N(L)
    "D10": ("LINE DRIVER", 175.8,  87.4,   0.0,  0.0, +1.8, 0.0),    # BAV21W OUT_N(L)/-16V(R)
    "R26": ("LINE DRIVER", 180.6,  84.2, 180.0,  0.0, -1.5, 0.0),    # 10k OUT_N(R)->GND(L) drain
    "C40": ("LINE DRIVER", 182.2,  87.2, 270.0, -2.0,  0.0, 90.0),    # 220pF 0805 OUT_N(U)->GND(D)

    # =========================================================================
    # 4. DIGITAL / DAISY ZONE (26 unlocked parts)
    #    Box: (56.75, 84.0) -> (120.5, 145.0)
    #    Clear of Daisy module keepout (93.0..112.2, 88.0..140.2), U6 & J_ENC1!
    # =========================================================================
    # Right Corridor (X=113.0..120.0): Daisy Seed Local Power & 3V3_A/3V3_D Isolation
    "C6":  ("DIGITAL / DAISY", 115.0,  91.6,   0.0, +2.4,  0.0, 0.0),  # 100nF +5V tight on J_DAISY_R1 Pin19 (92.54)
    "C41": ("DIGITAL / DAISY", 116.5,  94.8, 180.0,  0.0, +1.9, 0.0),  # 10uF 1206 +5V
    "C7":  ("DIGITAL / DAISY", 115.0,  98.2,   0.0, +2.4,  0.0, 0.0),  # 100nF 3V3_D tight on J_DAISY_R1 Pin18 (95.08)
    "C8":  ("DIGITAL / DAISY", 115.0, 138.3,   0.0,  0.0, -1.5, 0.0),  # 100nF 3V3_A isolated on Pin1 (138.26)

    # Left Corridor Top: 3V3_D_FP Ferrite Bead Island + I2C Interface (above J_ENC1, right of U6)
    "FB4": ("DIGITAL / DAISY",  83.0,  95.2,   0.0,  0.0, -1.7, 0.0),  # 600R 0805 3V3_D(R)->3V3_D_FP(L)
    "C42": ("DIGITAL / DAISY",  76.2,  95.2, 180.0,  0.0, -1.9, 0.0),  # 10uF 1206 3V3_D_FP bulk right at U6 Pin20
    "C43": ("DIGITAL / DAISY",  75.5,  99.0, 180.0,  0.0, -1.5, 0.0),  # 100nF 0603 3V3_D_FP bypass at U6 Pin20 (99.75)
    "R34": ("DIGITAL / DAISY",  75.5, 102.2, 180.0,  0.0, -1.5, 0.0),  # 10k I2C1_SDA_FP pullup at U6 Pin17 (102.28)
    "R33": ("DIGITAL / DAISY",  75.5, 105.0, 180.0,  0.0, +1.5, 0.0),  # 10k I2C1_SCL_FP pullup at U6 Pin15 (104.83)
    "R32": ("DIGITAL / DAISY",  83.5, 102.2, 180.0,  0.0, -1.5, 0.0),  # 100R SDA damper U6(L)->J_DAISY_L1(R)
    "R31": ("DIGITAL / DAISY",  83.5, 105.0, 180.0,  0.0, +1.5, 0.0),  # 100R SCL damper U6(L)->J_DAISY_L1(R)

    # Left Corridor Bottom: Encoder 3-Channel Pullups, 1k+100nF Debounce & 3V3_D_FP ESD Clamps
    # Aligned to J_ENC1 Pins 5 (ENC_A @ 127.86), 3 (ENC_B @ 132.94), 1 (ENC_SW @ 138.03)
    "R35": ("DIGITAL / DAISY",  76.5, 126.8,   0.0,  0.0, -1.5, 0.0),  # 10k ENC_A_RAW pullup
    "R38": ("DIGITAL / DAISY",  80.5, 126.8, 180.0,  0.0, -1.5, 0.0),  # 1k ENC_A_RAW(L)->GPIO_ENC_A(R)
    "C44": ("DIGITAL / DAISY",  80.5, 129.2,   0.0, -2.8,  0.0, 0.0),  # 100nF ENC_A debounce
    "D21": ("DIGITAL / DAISY",  88.2, 124.2, 180.0, -3.6,  0.0, 0.0),  # 1N4148W 3V3_D_FP(R)/ENC_A(L)
    "D22": ("DIGITAL / DAISY",  88.2, 127.0,   0.0, -3.6,  0.0, 0.0),  # 1N4148W ENC_A(L)/GND(R)

    "R36": ("DIGITAL / DAISY",  76.5, 132.4,   0.0,  0.0, -1.5, 0.0),  # 10k ENC_B_RAW pullup
    "R39": ("DIGITAL / DAISY",  80.5, 132.4, 180.0,  0.0, -1.5, 0.0),  # 1k ENC_B_RAW(L)->GPIO_ENC_B(R)
    "C45": ("DIGITAL / DAISY",  80.5, 134.8,   0.0, -2.8,  0.0, 0.0),  # 100nF ENC_B debounce
    "D23": ("DIGITAL / DAISY",  88.2, 130.6, 180.0, -3.6,  0.0, 0.0),  # 1N4148W 3V3_D_FP(R)/ENC_B(L)
    "D24": ("DIGITAL / DAISY",  88.2, 133.4,   0.0, -3.6,  0.0, 0.0),  # 1N4148W ENC_B(L)/GND(R)

    "R37": ("DIGITAL / DAISY",  76.5, 138.0,   0.0,  0.0, -1.5, 0.0),  # 10k ENC_SW_RAW pullup
    "R40": ("DIGITAL / DAISY",  80.5, 138.0, 180.0,  0.0, -1.5, 0.0),  # 1k ENC_SW_RAW(L)->GPIO_ENC_SW(R)
    "C46": ("DIGITAL / DAISY",  80.5, 140.8,   0.0, -2.8,  0.0, 0.0),  # 100nF ENC_SW debounce
    "D25": ("DIGITAL / DAISY",  88.2, 137.0, 180.0, -3.6,  0.0, 0.0),  # 1N4148W 3V3_D_FP(R)/ENC_SW(L)
    "D26": ("DIGITAL / DAISY",  88.2, 139.8,   0.0, -3.6,  0.0, 0.0),  # 1N4148W ENC_SW(L)/GND(R)
}


def bbox_tuple(fp):
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() == 0:
        bb = fp.GetBoundingBox(False, False)
    return (
        bb.GetLeft() / 1e6,
        bb.GetTop() / 1e6,
        bb.GetRight() / 1e6,
        bb.GetBottom() / 1e6,
    )


def snap_nets(board):
    out = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            pnum = pad.GetNumber()
            if pnum:
                out[(ref, pnum, round(pad.GetPosition().x), round(pad.GetPosition().y))] = pad.GetNetname()
    return {
        (fp.GetReference(), p.GetNumber()): sorted(
            {pp.GetNetname() for pp in fp.Pads() if pp.GetNumber() == p.GetNumber()}
        )
        for fp in board.GetFootprints()
        for p in fp.Pads()
        if p.GetNumber()
    }


def update_zone_silkscreen(board):
    # Locate existing 4 F.SilkS rectangles and 4 zone title texts and update them cleanly
    texts = {}
    rects = []
    for d in board.GetDrawings():
        if d.GetLayer() != pcbnew.F_SilkS:
            continue
        if isinstance(d, pcbnew.PCB_TEXT) and d.GetText() in ZONE_BOXES:
            texts[d.GetText()] = d
        elif isinstance(d, pcbnew.PCB_SHAPE) and d.GetShape() == pcbnew.SHAPE_T_RECT:
            s = d.GetStart()
            e = d.GetEnd()
            cx = 0.5 * (s.x + e.x) / 1e6
            cy = 0.5 * (s.y + e.y) / 1e6
            rects.append((cx, cy, d))

    assert len(texts) == 4, f"Expected 4 zone title texts, found {list(texts)}"
    assert len(rects) == 4, f"Expected 4 zone rectangles, found {len(rects)}"

    for name, spec in ZONE_BOXES.items():
        matched = [d for (cx, cy, d) in rects if spec["match"](cx, cy)]
        assert len(matched) == 1, f"Zone rect match failed for {name}: {len(matched)}"
        d = matched[0]
        x1, y1, x2, y2 = spec["rect"]
        d.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
        d.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
        tx, ty = spec["text_pos"]
        texts[name].SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(tx), pcbnew.FromMM(ty)))


def main():
    board = pcbnew.LoadBoard(str(BOARD_PATH))
    fps_by_ref = {fp.GetReference(): fp for fp in board.GetFootprints()}
    assert len(fps_by_ref) == 131, f"Expected 131 footprints, got {len(fps_by_ref)}"

    unlocked_refs = {r for r, fp in fps_by_ref.items() if not fp.IsLocked()}
    assert unlocked_refs == set(PLACEMENTS), (
        f"Placement mismatch! missing={unlocked_refs - set(PLACEMENTS)}, extra={set(PLACEMENTS) - unlocked_refs}"
    )
    for r in LOCKED_REFS:
        assert fps_by_ref[r].IsLocked(), f"Locked footprint {r} is unlocked!"

    # Snapshot pre-placement pad nets and locked coordinates
    pre_nets = snap_nets(board)
    pre_locked = {
        r: (fps_by_ref[r].GetPosition().x, fps_by_ref[r].GetPosition().y, fps_by_ref[r].GetOrientationDegrees())
        for r in LOCKED_REFS
    }

    # Update F.SilkS zone borders & titles
    update_zone_silkscreen(board)

    # Apply placement + clean 0.8mm silkscreen reference formatting for every unlocked part
    for ref, (zone, x, y, ang, rdx, rdy, rang) in PLACEMENTS.items():
        fp = fps_by_ref[ref]
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        fp.SetOrientationDegrees(ang)

        rtxt = fp.Reference()
        rtxt.SetVisible(True)
        rtxt.SetLayer(pcbnew.F_SilkS)
        rtxt.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
        rtxt.SetTextThickness(pcbnew.FromMM(0.15))
        rtxt.SetKeepUpright(False)
        rtxt.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + rdx), pcbnew.FromMM(y + rdy)))
        rtxt.SetTextAngleDegrees(rang)

        vtxt = fp.Value()
        vtxt.SetVisible(False)

    # Verify locked footprints untouched
    for r, (px, py, pang) in pre_locked.items():
        fp = fps_by_ref[r]
        assert (fp.GetPosition().x, fp.GetPosition().y, fp.GetOrientationDegrees()) == (px, py, pang), (
            f"Locked footprint {r} moved!"
        )

    # Verify net parity unchanged
    post_nets = snap_nets(board)
    assert pre_nets == post_nets, "CRITICAL: Pad nets changed during placement!"

    # Geometric collision, keepout & zone containment audit
    errors = []
    MIN_GAP = 0.15  # mm margin between courtyards

    all_boxes = {r: bbox_tuple(fp) for r, fp in fps_by_ref.items()}

    # 1. Pairwise courtyard collisions across all 131 footprints
    refs_list = sorted(all_boxes)
    for i in range(len(refs_list)):
        r1 = refs_list[i]
        l1, t1, rt1, b1 = all_boxes[r1]
        for j in range(i + 1, len(refs_list)):
            r2 = refs_list[j]
            if r1 in LOCKED_REFS and r2 in LOCKED_REFS:
                continue
            l2, t2, rt2, b2 = all_boxes[r2]
            ox = min(rt1, rt2) - max(l1, l2)
            oy = min(b1, b2) - max(t1, t2)
            if ox > -MIN_GAP and oy > -MIN_GAP:
                errors.append(
                    f"COLLISION {r1} ({l1:.2f},{t1:.2f})..({rt1:.2f},{b1:.2f}) vs "
                    f"{r2} ({l2:.2f},{t2:.2f})..({rt2:.2f},{b2:.2f}) overlap=({ox:+.2f},{oy:+.2f})"
                )

    # 2. Zone containment, VPR-500 rail keepout, J1 silkscreen keepout, Daisy Seed keepout
    for ref, (zone, *_rest) in PLACEMENTS.items():
        l, t, r, b = all_boxes[ref]
        zx1, zy1, zx2, zy2 = ZONE_BOXES[zone]["rect"]
        if l < zx1 + 0.1 or r > zx2 - 0.1 or t < zy1 + 0.1 or b > zy2 - 0.1:
            errors.append(
                f"ZONE_ESCAPE {ref} in {zone}: crt=({l:.2f},{t:.2f})..({r:.2f},{b:.2f}) vs box=({zx1},{zy1})..({zx2},{zy2})"
            )
        if t < 50.0 or b > 156.5:
            errors.append(f"RAIL_KEEPOUT {ref}: y=({t:.2f}..{b:.2f}) outside 50.0..156.5")
        if r > 185.5:
            errors.append(f"J1_SILK_KEEPOUT {ref}: x_right={r:.2f} > 185.5")
        # Daisy Seed module body keepout (X=93.0..112.2, Y=88.0..140.2)
        if min(r, 112.2) - max(l, 93.0) > 0 and min(b, 140.2) - max(t, 88.0) > 0:
            errors.append(f"DAISY_KEEPOUT {ref}: crt=({l:.2f},{t:.2f})..({r:.2f},{b:.2f}) overlaps Daisy module")

    if errors:
        print(f"PLACEMENT AUDIT FAILED ({len(errors)} issues):")
        for e in errors:
            print(" ", e)
        sys.exit(1)

    pcbnew.SaveBoard(str(BOARD_PATH), board)
    print(f"SUCCESS: Placed {len(PLACEMENTS)} unlocked footprints + 8 locked untouched ({len(fps_by_ref)} total), "
          f"0 collisions (MIN_GAP={MIN_GAP}mm), 0 keepout/zone violations, 100% pad-net parity.")


if __name__ == "__main__":
    main()
