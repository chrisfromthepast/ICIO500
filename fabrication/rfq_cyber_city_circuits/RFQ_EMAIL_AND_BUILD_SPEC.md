# ICIO500 Rev 3 — Cyber City Circuits RFQ & Build Specification (3-Board Set)

**Recipient:** `Sales@CyberCityCircuits.com`  
**Project:** ICIO500 Rev 3 (`ICIO500 500-Series Audio Processor` — Carrier + VU Satellite Faceplate + RGB Encoder Mezzanine)  
**Target Quantities:** **Qty 10** (Pilot) and **Qty 100** (Production)  
**Quote Scenarios Requested:** Both **(A) Full Turnkey** and **(B) Consigned / Customer-Supplied Bare PCBs** *(note: per Cyber City Circuits policy, we can supply `10%` bare-PCB / standard-part overage and `20%` `0402`/`0603` overage, and for Qty 100 we can panelize bare boards with `>= 5 mm` breakaway rails)*

---

## 1. Ready-to-Send Email Draft

**Subject:** `RFQ: 3-Board PCB Assembly (Qty 10 & Qty 100) — ICIO500 Rev 3 Audio Module (Turnkey vs. Consigned PCBs)`

> Hi Cyber City Circuits team,
>
> We are looking to source PCB assembly in the US for our **Rev 3** 3-board 500-series pro-audio module (**ICIO500**) and would appreciate a quote for **Qty 10** and **Qty 100** sets across all three boards below under both:
> 1. **Option A — Full Turnkey** (bare PCBs + components + assembly)
> 2. **Option B — Consigned Bare PCBs** (we supply panelized bare PCBs per your >=5 mm rail spec + 10% PCB overage; you source components & assemble — plus please note if you prefer turnkey or consigned parts for either tier)
>
> Attached is a single archive (`ICIO500_Rev3_CyberCityCircuits_RFQ_3Boards.zip`) containing Gerbers, US-distributor BOMs (MPNs), centroid CPLs, and top/bottom renders for all 3 boards:
>
> 1. **`01_icio500_carrier`** — Main Audio Carrier (`148.83 × 114.30 mm`, 4-layer FR4, `1.6 mm`, Lead-Free HASL or ENIG)
>    - `132` board-level placements (`123` SMT on Top side + `9` THT) across `33` BOM lines (`32` soldered + `1` socketed IC line).
>    - **Special note (`U2, U7`):** Board gets `2×` **Mill-Max machined DIP-8 sockets** (`110-43-308-41-001000`) soldered at `U2` and `U7`, populated with **`2× TI OPA2134PA`** (Active PDIP-8 FET-input audio op-amp; please quote with `OPA2134PA` included/installed in sockets, OR sockets-only — **do NOT substitute `NE5532`**, and no EOL/NRND parts). No firmware flashing needed.
>    - **Encoder Header (`J_ENC1`):** `2×5` Right-Angle `2.54 mm` unshrouded male pin header (`Sullins PRPC005DBAN-M71RC` / Alt `PREC005DBAN-M71RC`). Bottom row keeps 5-pin backward compatibility; top odd row carries `+5V_ENC` + RGB MOSFET gate signals.
> 2. **`02_icio500_satellite`** — Active VU Bargraph Satellite (`35.10 × 113.35 mm`, 2-layer FR4, `0.8 mm`, Matte Black soldermask preferred, HASL/OSP)
>    - `29` SMT parts total (all on Bottom side, `0` THT) across `13` BOM lines. No blind-slot milling — standard NPTH oval slots (`1.92 × 1.68 mm`) only, plus a `Ø 9.80 mm` shaft collar cutout at the bottom (`Y = 109.35 mm`).
>    - **Special note #1 (Reverse-mount LEDs):** `D1–D10` (`Lite-On LTST-C230*` or `Xinglight XL-3216*-FB`, `1206`) mount upside-down on the bottom side over the `1.92 × 1.68 mm` oval slots (`2.40 mm` inner pad gap -> `0.40 mm` pad overlap per side).
>    - **Special note #2 (`J1` 2×10 SMD female header):** `Samtec SSM-110-L-DV` is listed on `J1` (pad centers at `±2.52 mm`, pad size `3.00 × 1.00 mm`, outer span `8.04 mm`; mates `0.64 mm` sq pins); please confirm footprint compatibility during DFM review.
> 3. **`03_icio500_encoder`** — Illuminated RGB Rotary Encoder Sub-Board (`25.60 × 27.90 mm`, 2-layer FR4, `1.6 mm`, Black or Green)
>    - `14` parts total across `8` BOM lines: **`12` SMT** on Top side (`4× 2N7002` SOT-23 + `8× 0603` resistors/cap) + **`2` THT** (`1× Bourns PEL12T-4226G-S1024` RGB clear-shaft rotary encoder on Top + `1× Sullins PPPC052LFBN-RC` `2×5` vertical female receptacle on Bottom).
>
> **Timeline & QC:** Please quote standard **5-day / 10-day** turnaround, framed stencil where required, and standard AOI / visual solder inspection (no firmware programming or functional test fixture required). Also let us know if you need the bare boards panelized in a specific rail/fiducial layout for Qty 10 or Qty 100.
>
> Thanks!  
> Chris Williams

---

## 2. Board Summary Table (ICIO500 Rev 3)

| # | Board Folder | Size (mm) | Layers / Thick | Soldermask / Finish | BOM Lines | Total Parts | Mount Breakdown | Notes |
|---:|---|---|---:|---|---:|---:|---|---|
| **1** | `01_icio500_carrier` | `148.83 × 114.30` | 4L / `1.6 mm` | Green / Lead-Free HASL or ENIG | 33 | 132 (`+2` socketed) | **123 SMT** (Top) + **9 THT** + **2 Socketed** | Gold/ENIG fingers on `J1`; `U2/U7` `Mill-Max` sockets w/ `TI OPA2134PA`; `2×5` `J_ENC1` R/A header |
| **2** | `02_icio500_satellite` | `35.10 × 113.35` | 2L / `0.8 mm` | Matte Black / Lead-Free HASL or OSP | 13 | 29 | **29 SMT** (Bottom) + **0 THT** | `D1–D10` reverse-mount 1206 VU bar over NPTH oval slots; `Ø 9.80 mm` encoder shaft clearance |
| **3** | `03_icio500_encoder` | `25.60 × 27.90` | 2L / `1.6 mm` | Black or Green / Lead-Free HASL | 8 | 14 | **12 SMT** (Top) + **2 THT** (Top/Bottom) | `ENC1` (`PEL12T-4226G-S1024`) + `4× 2N7002` + `0603` limiters/PD on Top, `P1` `2×5` vertical female on Bottom |

---

## 3. Pre-PO Verification Checklist (Confirm Before Placing Production Order)
1. **Visual Pick-and-Place (`CPL`) Preview Gate:** Confirm component rotations in Cyber City Circuits' / JLCPCB's 3D DFM viewer — specifically `U1` (`PCA9555PW` TSSOP-24 on Satellite `B.Cu`, set to `270°` for JLCPCB bottom TSSOP-24 convention), `D1..D10` (`LTST-C230*` reverse-mount cathode orientation), `Q1..Q4` (`2N7002` SOT-23), and all Carrier polarized electrolytics (`C1..C5, C36`) / diodes (`D1..D26`).
2. **`02_icio500_satellite` (`J1` SMD Pad Span):** Footprint pads are centered at `±2.52 mm` with `3.00 × 1.00 mm` pads (`8.04 mm` outer span). Confirm `Samtec SSM-110-L-DV` lead heel/toe fit cleanly on `±1.02..±4.02 mm` during DFM review.
3. **`01_icio500_carrier` (`J_ENC1` Orientation):** Ensure `J_ENC1` (`PRPC005DBAN-M71RC`) is ordered as **Right-Angle (Horizontal) `2×5`**, NOT vertical `PRPC005DAAN-RC`.
4. **Panelization for Qty 100:** If sourcing bare PCBs externally for Consigned PCBA, generate customer panels with `>= 5 mm` breakaway edge rails + fiducials/tooling holes matching Cyber City Circuits' pick-and-place requirements, plus `10%` PCB overage.
