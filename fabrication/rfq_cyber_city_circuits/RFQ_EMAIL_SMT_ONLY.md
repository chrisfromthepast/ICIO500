# ICIO500 Rev 3 — Cyber City Circuits RFQ (SMT-Only, 3-Board Set)

**Recipient:** `Sales@CyberCityCircuits.com`  
**Attachment:** `ICIO500_Rev3_CyberCityCircuits_RFQ_3Boards_SMT_Only.zip`  
**Scope:** **Single-sided SMT assembly only** on all 3 boards (no through-hole soldering — all THT connectors, sockets, film caps, DC/DC converter, and encoder will be hand-soldered by us after delivery).

---

## Ready-to-Send Email Draft

**Subject:** `RFQ: 3-Board SMT-Only PCB Assembly (Qty 10 & Qty 100) — ICIO500 Rev 3 Audio Module`

> Hi Cyber City Circuits team,
>
> We are looking to source **SMT-only** PCB assembly in the US for our **Rev 3** 3-board 500-series pro-audio module (**ICIO500**) and would appreciate a quote for **Qty 10** and **Qty 100** sets across all three boards below under both:
> 1. **Option A — Full Turnkey SMT** (bare PCBs + SMT components + single-sided SMT assembly)
> 2. **Option B — Consigned Bare PCBs** (we supply panelized bare PCBs per your >= 5 mm rail spec + 10% PCB overage; you source SMT components & assemble)
>
> All through-hole parts are **excluded (DNP)** — we will hand-solder all THT connectors, sockets, film caps, and the rotary encoder ourselves. Every board is **single-sided SMT only**.
>
> Attached is `ICIO500_Rev3_CyberCityCircuits_RFQ_3Boards_SMT_Only.zip` containing Gerbers, SMT-only BOMs, SMT-only CPLs, and top/bottom renders for all 3 boards:
>
> 1. **`01_icio500_carrier`** — Main Audio Carrier (`148.83 × 114.30 mm`, 4-layer FR4, `1.6 mm`, **ENIG**)
>    - **123 SMT placements** (Top side only) across **26 BOM lines** (`0` THT).
>    - Key IC: `2× TI OPA1656IDR` (SOIC-8, `U3, U4` — do not substitute).
> 2. **`02_icio500_satellite`** — Active VU Bargraph Satellite (`35.10 × 113.35 mm`, 2-layer FR4, **`0.8 mm`**, Matte Black soldermask preferred, HASL/ENIG)
>    - **29 SMT placements** (Bottom side only) across **13 BOM lines** (`0` THT).
>    - Includes `10×` reverse-mount 1206 LEDs (`D1–D10`) over standard NPTH oval slots (`1.92 × 1.68 mm`), `1× PCA9555PW` (TSSOP-24, `U1`), and `1× Samtec SSM-110-L-DV` (`J1` 2×10 SMD female header — please confirm footprint compatibility during DFM review).
> 3. **`03_icio500_encoder`** — Illuminated RGB Rotary Encoder Sub-Board (`25.60 × 27.90 mm`, 2-layer FR4, `1.6 mm`, Black or Green, HASL/ENIG)
>    - **12 SMT placements** (Top side only) across **6 BOM lines** (`4× 2N7002` SOT-23 + `8× 0603` passives; `0` THT).
>
> **Timeline & QC:** Please quote standard **5-day / 10-day** turnaround, framed stencils where required, and standard AOI / visual solder inspection (no firmware programming or functional test fixture required). Also let us know if you need the bare boards panelized in a specific rail/fiducial layout for Qty 10 or Qty 100.
>
> Thanks!  
> Chris Williams
