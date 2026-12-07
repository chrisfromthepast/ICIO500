# ICIO500 (Rev 3)

Transformerless line-in and line-out prototyping platform for the **API VPR-500** 500-series modular rack (`1.500" × 5.250"`), powered by a Daisy Seed DSP carrier card, an illuminated RGB rotary-encoder mezzanine (**Bourns `PEL12T-4226G-S1024`**), and a modular **0.8 mm VU Satellite PCB + Swappable Front Panel** faceplate stackup.

---

## Quick Start: Open the Unified KiCad Project & View 3D Assembly
All Rev 3 boards and 3D assemblies share one KiCad project ([`kicad/icio500_rev3.kicad_pro`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_rev3.kicad_pro)):
1. Double-click **`kicad/icio500_rev3.kicad_pro`** in KiCad 10 and open **`icio500_rev3.kicad_pcb`**, then press **`Alt + 3`** for an instant full-module 3D render (`Carrier + RGB Encoder + 0.8 mm VU Satellite + Diffuser Film + Walnut Panel + Capstan Knob`).
2. Also included in [`kicad/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/):
   - **Smoked Acrylic 3D Assembly:** [`kicad/icio500_rev3_acrylic_3d.kicad_pcb`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_rev3_acrylic_3d.kicad_pcb)
   - **Fab-ready individual boards:** `icio500_carrier`, `icio500_satellite`, `icio500_encoder` (`.kicad_sch` + `.kicad_pcb`)
3. Browse pre-rendered views directly in [`renders/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/renders/).

---

## Repository Structure

| Folder | Contents |
| :--- | :--- |
| [`kicad/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/) | Unified project [`icio500_rev3.kicad_pro`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_rev3.kicad_pro), 3 board schematics/PCBs (`icio500_carrier`, `icio500_satellite`, `icio500_encoder`), both 3D assemblies, `Cards.pretty/`, `custom.pretty/`, `spice_models/`, and `3d_models/`. |
| [`fabrication/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/) | Manufacturing packages separated into [`in_production/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/in_production/) (**LOCKED V1 — untouched**), [`rfq_cyber_city_circuits/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/rfq_cyber_city_circuits/) (Rev 3 3-board RFQ bundle), and [`satellite_faceplate/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/satellite_faceplate/). |
| [`firmware/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/firmware/) | Daisy Seed C++ DSP projects (`roomove/`, `cloudseed/`, `daisyverb/`, `covol/`, `funbox_reverbs/`) and shared Rev 3 pinout header [`common/icio500_hw.h`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/firmware/common/icio500_hw.h). |
| [`scripts/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/scripts/) | Python CAD, KiCad schematic/PCB builders, FreeRouting automation, in-KiCad `ngspice` verification, BOM/RFQ export, DRC, and render scripts. |
| [`renders/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/renders/) | High-resolution KiCad 3D raytraced renders of the Rev 3 modular assemblies and rear Carrier/Encoder/Satellite placement. |
| [`docs/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/docs/) | API VPR-500 spec (`api_vpr_500_spec.pdf`), raw datasheets (`datasheets/`), exported schematic PDFs, carrier draft BOM, and `ngspice` verification plots. |
| [`archive/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/archive/) | Archived Rev-1 carrier (`archive/rev1_bad_carrier/`) and superseded V1/V2 scripts/files (`archive/legacy_v1_v2/`). |

---

## ICIO500 Rev 3 Board & Fabrication Status

| Subsystem | Design Files | Manufacturing Package | DRC / ERC Status |
| :--- | :--- | :--- | :--- |
| **VPR-500 Carrier PCB (`icio500_carrier`)** | [`icio500_carrier.kicad_sch`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_carrier.kicad_sch), [`icio500_carrier.kicad_pcb`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_carrier.kicad_pcb) | [`01_icio500_carrier/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/rfq_cyber_city_circuits/01_icio500_carrier/) | **0 ERC, 0 DRC Errors, 0 Unconnected, 0 Design Warnings** (In-KiCad `ngspice` 5/5 Pass) |
| **0.8 mm VU Satellite PCB (`icio500_satellite`)** | [`icio500_satellite.kicad_sch`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_satellite.kicad_sch), [`icio500_satellite.kicad_pcb`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_satellite.kicad_pcb) | [`jlcpcb_satellite_pcb/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/satellite_faceplate/jlcpcb_satellite_pcb/) & [`02_icio500_satellite/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/rfq_cyber_city_circuits/02_icio500_satellite/) | **0 ERC, 0 DRC Errors, 0 Unconnected, 0 Design Warnings** (`10` VU LEDs `D1..D10` + `R1..R10`) |
| **RGB Encoder Mezzanine (`icio500_encoder`)** | [`icio500_encoder.kicad_sch`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_encoder.kicad_sch), [`icio500_encoder.kicad_pcb`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_encoder.kicad_pcb) | [`03_icio500_encoder/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/rfq_cyber_city_circuits/03_icio500_encoder/) | **0 ERC, 0 DRC Errors, 0 Unconnected, 0 Design Warnings** (`PEL12T` RGB + `4× 2N7002` + `2×5` `P1`) |
| **Swappable Front Panels (Rev 3)** | [`generate_sendcutsend_faceplates.py`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/scripts/generate_sendcutsend_faceplates.py) | [`sendcutsend_panels/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/satellite_faceplate/sendcutsend_panels/) | **Active (`10` VU slots, `0` ring holes, `Ø 9.50 / 9.80 mm` `M9` collar)** |
| **Locked Production Artifacts (V1)** | — | [`fabrication/in_production/`](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/fabrication/in_production/) | **LOCKED (Untouched V1 Archive)** |

---

## Rev 3 Architecture Highlights
- **Purpose-Driven Component & Bulk Capacitor Placement:**
  - `C3` (`220 µF` `+5V` bulk) sits directly beside `J_DAISY_R1` Pin 19 (`VIN`) (`+5V DAISY BULK`).
  - `C49` (`22 µF`) + `C42/C43` + `FB4` form a local `3V3_D_FP` reservoir directly behind `U6` Pin 20 (`FP 3V3 PI+BULK`).
  - `C5/C36` (`220 µF` `±16V`) and `C35/C38` (`10 µF` `±16V`) sit adjacent to socketed analog stages `U7` (`CCOS OUT`) and `U2` (`INPUT INA`), with clean `F.SilkS` functional subcircuit legends.
- **Bourns `PEL12T` Clear-Shaft RGB Encoder + Backward-Compatible `2×5` Header:**
  - Carrier `J_ENC1` uses an unshrouded `2×5` right-angle header (`PRPC005DBAN-M71RC`): bottom even row (`2..10`) keeps exact `1×5` pinout compatibility, while top odd row (`1..9`) adds filtered `+5V_ENC` (`FB5` + `C47` + `C48`) and Daisy GPIOs `D25` (Red), `D24` (Green), and `D28` (Blue).
  - Encoder daughtercard hosts `4× 2N7002` MOSFETs (`Q1..Q3` low-side RGB sink + `Q4` active-HIGH push-switch inverter back to active-LOW `D17`), gate pull-downs (`R1..R3`), anode/cathode limiters (`R4..R6`), switch pull-down (`R7`), and `+5V_ENC` bypass (`C1`).
- **10-LED VU-Only Active Satellite (`0.8 mm` Matte Black FR4):**
  - Encoder-skirt LEDs (`D11..D16`) and their resistors were removed; all `10` reverse-mount VU LEDs (`D1..D10`) and `0402` resistors (`R1..R10`) remain on `B.Cu` driven active-low by `U1` (`PCA9555PW`).
- **Front Panel Diffuser Options:**
  - *Horizontal-Slot Wood (`0.125"` / `3.175 mm`):* `10×` `7.20 × 2.40 mm` stadium slots (`8.00 mm` pitch) + `Ø 9.50 mm` `M9×0.75` bushing hole (`Ø 9.80 mm` on diffuser gasket and Satellite PCB), backed by translucent `3M 3635-70` / Roscolux Tough Frost diffuser film.
  - *Dead-Front Smoked Acrylic (`0.118"` / `3.000 mm`):* Zero LED cutouts — all `10` VU LEDs shine cleanly through the translucent smoked panel.
