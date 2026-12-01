# ICIO500 — Cyber City Circuits RFQ & Build Specification (3-Board Set)

**Recipient:** `Sales@CyberCityCircuits.com`  
**Project:** ICIO500 500-Series Audio Processor (Carrier + Satellite LED Faceplate + Encoder Mezzanine)  
**Target Quantities:** **Qty 10** (Pilot) and **Qty 100** (Production)  
**Quote Scenarios Requested:** Both **(A) Full Turnkey** and **(B) Consigned / Customer-Supplied Bare PCBs** *(note: per Cyber City Circuits policy, we can supply `10%` bare-PCB / standard-part overage and `20%` `0402`-part overage, and for Qty 100 we can panelize bare boards with `>= 5 mm` breakaway rails)*

---

## 1. Ready-to-Send Email Draft

**Subject:** `RFQ: 3-Board PCB Assembly (Qty 10 & Qty 100) — ICIO500 Audio Module (Turnkey vs. Consigned PCBs)`

> Hi Cyber City Circuits team,
>
> We are looking to source PCB assembly in the US for our 3-board 500-series pro-audio module (**ICIO500**) and would appreciate a quote for **Qty 10** and **Qty 100** sets across all three boards below under both:
> 1. **Option A — Full Turnkey** (bare PCBs + components + assembly)
> 2. **Option B — Consigned Bare PCBs** (we supply panelized bare PCBs per your ≥5 mm rail spec + 10% PCB overage; you source components & assemble — plus please note if you prefer turnkey or consigned parts for either tier)
>
> Attached is a single archive (`ICIO500_CyberCityCircuits_RFQ_3Boards.zip`) containing Gerbers, US-distributor BOMs (MPNs), centroid CPLs, and top/bottom renders for all 3 boards:
>
> 1. **`01_carrier_october_surprise`** — Main Audio Carrier (`148.82 × 114.30 mm`, 4-layer FR4, `1.6 mm`, Lead-Free HASL or ENIG)
>    - `128` board-level placements (`119` SMT on Top side + `9` THT) across `32` BOM lines (`31` soldered + `1` socketed IC line).
>    - **Special note (`U2, U7`):** Board gets `2×` **Mill-Max machined DIP-8 sockets** (`110-43-308-41-001000`) soldered at `U2` and `U7`, populated with **`2× TI OPA2134PA`** (Active PDIP-8 FET-input audio op-amp; please quote with `OPA2134PA` included/installed in sockets, OR sockets-only — **do NOT substitute `NE5532`**, and no EOL/NRND parts). No firmware flashing needed.
> 2. **`02_faceplate_satellite`** — Active LED Bargraph/Ring Satellite (`35.10 × 113.35 mm`, 2-layer FR4, `0.8 mm`, Matte Black soldermask preferred, HASL/OSP)
>    - `41` SMT parts total (all on Bottom side, `0` THT) across `14` BOM lines. No blind-slot milling — standard NPTH oval slots (`1.92 × 1.68 mm`) only.
>    - **Special note #1 (Reverse-mount LEDs):** `D1–D16` (`Lite-On LTST-C230*` or `Xinglight XL-3216*-FB`, `1206`) mount upside-down on the bottom side over the `1.92 × 1.68 mm` oval slots (`2.40 mm` inner pad gap → `0.40 mm` pad overlap per side). *(Note: LED duty-limiting is handled in Daisy firmware to keep `+16 V` VPR rack current within `130 mA`.)*
>    - **Special note #2 (`J1` 2×10 SMD female header):** `Samtec SSM-110-L-DV` is listed on `J1` (pad centers at `±2.52 mm`, pad size `3.00 × 1.00 mm`, outer span `8.04 mm`; mates `0.64 mm` sq pins); please confirm footprint compatibility during DFM review (Alt: `hanxia HX PM2.54-2x10P TP`).
> 3. **`03_encoder_board`** — Rotary Encoder Sub-Board (`18.00 × 27.40 mm`, 2-layer FR4, `1.6 mm`, Black)
>    - `2` THT parts (`1× Bourns PEC11R-4020F-S0024` top + `1× Sullins PPPC051LFBN-RC` 1×5 female socket bottom).
>
> **Timeline & QC:** Please quote standard **5-day / 10-day** turnaround, framed stencil where required, and standard AOI / visual solder inspection (no firmware programming or functional test fixture required). Also let us know if you need the bare boards panelized in a specific rail/fiducial layout for Qty 10 or Qty 100.
>
> Thanks!  
> Chris Williams

---

## 2. Board Summary Table

| # | Board Folder | Size (mm) | Layers / Thick | Soldermask / Finish | BOM Lines | Total Parts | Mount Breakdown | Notes |
|---:|---|---|---:|---|---:|---:|---|---|
| **1** | `01_carrier_october_surprise` | `148.82 × 114.30` | 4L / `1.6 mm` | Green (or Black) / Lead-Free HASL or ENIG | 32 | 128 (`+2` socketed) | **119 SMT** (Top) + **9 THT** + **2 Socketed** | Gold/ENIG fingers on `J1` edge connector if specified; `U2/U7` `Mill-Max` sockets w/ `TI OPA2134PA` |
| **2** | `02_faceplate_satellite` | `35.10 × 113.35` | 2L / `0.8 mm` | Matte Black / Lead-Free HASL or OSP | 14 | 41 | **41 SMT** (Bottom) + **0 THT** | `D1–D16` reverse-mount 1206 over NPTH oval slots (`0.40 mm` pad overlap/side) |
| **3** | `03_encoder_board` | `18.00 × 27.40` | 2L / `1.6 mm` | Black / Lead-Free HASL | 2 | 2 | **0 SMT** + **2 THT** | `ENC1` on Top, `P1` 1×5 female socket on Bottom |

---

## 3. Pre-PO Verification Checklist (Confirm Before Placing Production Order)
1. **`02_faceplate_satellite` (`J1` SMD Pad Span):** Footprint pads are centered at `±2.52 mm` with `3.00 × 1.00 mm` pads (`8.04 mm` outer span). Confirm `Samtec SSM-110-L-DV` lead heel/toe fit cleanly on `±1.02..±4.02 mm` during Cyber City Circuits DFM review (or substitute an `8.5 mm` height `2×10` vertical SMD female receptacle matching that land pattern).
2. **`01_carrier_october_surprise` (`C12, C13` Film Capacitor Width):** `C12` and `C13` are spaced `8.60 mm` center-to-center (`Y = 111.20` and `102.60 mm`), giving `2.60 mm` clear gap between `KEMET R82EC4100Z370K` (`6.0 mm` wide) bodies and `1.40 mm` clear if using `7.2 mm` wide `WIMA MKS2`. Both fit cleanly inside the board spacing; `R82EC4100Z370K` gives extra margin around `4.5 mm` courtyard silkscreen.
3. **Panelization for Qty 100:** If sourcing bare PCBs externally for Consigned PCBA, generate customer panels with `>= 5 mm` breakaway edge rails + fiducials/tooling holes matching Cyber City Circuits' pick-and-place requirements, plus `10%` PCB overage.
