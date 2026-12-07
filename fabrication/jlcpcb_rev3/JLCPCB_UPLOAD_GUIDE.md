# ICIO500 Rev 3 — JLCPCB 3-Board Upload & Comparison Guide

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
