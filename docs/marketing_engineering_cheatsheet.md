# ICIO500 Rev 3 — Engineering & Marketing Cheat Sheet

> **Verification Legend (For Copywriting Accuracy)**
> - **[SPICE / CAD Verified]:** Measured directly from KiCad 10's built-in `ngspice` simulator running on the real exported Rev 3 schematic netlist ([icio500_carrier.kicad_sch](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_carrier.kicad_sch)), live distributor inventory, raw manufacturer PDFs, and **0-error / 0-unconnected / 0-warning KiCad DRC** across all 3 PCBs.
> - **[Bench TBD — Rev 3 Hardware]:** Physical Audio Precision THD+N%, real-world rack chassis CMRR, and in-rack noise floor will be measured on assembled Rev 3 carrier hardware before publishing final spec sheets.

---

## Elevator Pitch
**Studio-grade VPR-500 transformerless balanced DSP carrier with customizable wood & dead-front acrylic faceplates.**  
Designed around the **Daisy Seed DSP** platform and TI's **SoundPlus™** op-amp architecture (`OPA1656` + socketed `OPA2134PA`), **ICIO500 Rev 3** pairs passive low-noise power filtering, `+48 V` phantom-hardened instrumentation inputs, discrete cross-coupled "floating-style" balanced outputs, a **Bourns `PEL12T` RGB illuminated clear-shaft encoder mezzanine**, and a swappable `0.8 mm` 10-LED VU satellite faceplate system.

---

## 1. Whisper-Quiet Power & Purpose-Driven Bypass Architecture (`POWER` — Locked & SPICE-Verified)
Most 500-series DSP cards leak switching regulator hash onto the analog rails or place bulk capacitance far from transient loads. **ICIO500 Rev 3** isolates digital DSP power completely, places bulk tanks right at each point of load, and keeps the `±16 V` audio rails purely passive:

- **Zero LDO Audio-Rail Noise [CAD/SPICE Verified]:** Audio `±16 V` rails use **passive shielded power inductors (`10 µH`, `ANR4018T100M`) + `600 Ω @ 100 MHz` ferrite bead Pi-filters + `220 µF / 35 V` + `10 µF / 35 V` banks** — zero active LDO self-noise or dropout thermal drift.
- **Massively Damped & Filtered Rails [SPICE Verified]:** `0.00 dB` LC resonance peaking (`10 Hz – 10 MHz`), rejecting rack power noise by **`-106.9 dB @ 100 kHz`** and **`-178.3 dB @ 500 kHz`**.
- **Isolated `500 kHz` Digital Buck Feeder + Load-Adjacent Bulk Caps [CAD/SPICE Verified]:** The Daisy Seed `+5 V` buck (`Traco TSR 1-2450`) is isolated behind an upstream `22 µH` shielded choke (`SWPA4020S220MT`) + `230 µF` input/output tank and downstream `10 µH + 600 Ω` Pi-filter, keeping simulated `500 kHz` (`150 mAp-p`) buck ripple on analog `+16 V` down to **`0.86 µVp-p` (`47.7 dB` total attenuation)**. **`C3` (`220 µF` `+5V`)** sits right at Daisy `VIN` (`J_DAISY_R1.19`), **`C49/C42/C43`** sit right behind `U6.20` (`3V3_D_FP` `-58.92 dB @ 10 MHz` isolation), and **`C5/C36/C35/C38`** sit right on `U7`/`U2` supply pins.
- **Rack Surge & Reversed-Slot Armor [CAD/Datasheet Verified]:** Series `SS14` Schottkys protect against reversed power pins, backed by dual **`600 W` `SMBJ18CA` bidirectional TVS clamps** (`V_WM = 18 V`, clamping `<= 29.2 V @ 20.5 A` — safely below every `35 V` capacitor and `36 V` op-amp rating).

---

## 2. Studio-Grade, `+48 V` Phantom-Proof Input (`BALANCED INPUT` — Locked & SPICE-Verified)
Built to handle brutal studio patching accidents (`+48 V` phantom hot-plugs, shorted TRS cables, `+24 dBu` console overs) without compromising fidelity or locking you out of repairability:

- **True 3-Op-Amp Instrumentation Topology (`OPA2134PA` + `OPA1656`) [CAD Verified]:** High `200 kΩ` balanced input impedance prevents source-impedance CMRR loss regardless of what console, synth, or mic pre feeds the module (`124.4 dB` ideal CMRR @ `1 kHz`; **`~60–66 dB` worst-case CMRR** guaranteed with `0.1%` thin-film resistors).
- **Zero Class-II MLCCs in the Audio Path [CAD/Datasheet Verified]:** Audio coupling uses **`100 V` Metallized Polyester Film (`1 µF` `MEB105J100V` / `KEMET R82`)** and RF filtering uses **`100 V` `C0G/NP0` ceramic (`220 pF` / `100 pF`)** — zero ferroelectric distortion or microphonics, `>= 2.1×` voltage margin over `+48 V` phantom power, and **`-23.9 dB @ 1 MHz` / `-47.0 dB @ 10 MHz`** RF rejection.
- **Whisper-Quiet Noise Floor [SPICE + Datasheet Verified]:** **`118.5 dB` front-end dynamic range** relative to `+18.7 dBu` (`0 dBFS`), with **`1.18 µVrms` total `20 Hz – 20 kHz` noise** at the codec (`7.96 µVrms` / `-99.8 dBu` input-referred).
- **`+48 V` Hot-Plug & `-48 V` Cap-Discharge Slam Armor [SPICE Verified]:** `100 Ω 1206` (`200 V / 250 mW / 0.1%`) surge resistors + `250 V` Vishay `BAV21W` rail clamps + `1.0 kΩ 0.1%` ESD stoppers hold worst-case op-amp pin current to **`2.76 mA`** (`3.6×` below `10 mA` limit) even during a worst-case direct **`+48 V` (`10 Ω`) -> `0 V` cap-discharge slam**.
- **Soft Symmetric Overdrive Protection (`+24 dBu` Safe) [SPICE Verified]:** Four series antiparallel `1N4148W` diodes per polarity protect the `0 V`-centered AC-coupled Daisy Seed codec cleanly — transparent through `+20 dBu`, clamping `+24 dBu` faults symmetrically at **`[-2.43 V, +2.42 V]`**.
- **Socketed Input & Output Silicon (`U2, U7` Machined DIP-8 Sockets) [CAD/BOM Verified]:** Exposed dual op-amps sit in **Mill-Max machined round-pin DIP-8 sockets** populated with **`TI OPA2134PA`** — field-serviceable in seconds without a soldering iron.

---

## 3. Floating Transformer-Like Output (`LINE DRIVER / CCOS` — Locked & SPICE-Verified)
- **Discrete Cross-Coupled Output Stage (`DRV135` Topology, Zero EOL Silicon) [CAD/SPICE Verified]:** Built from `OPA2134PA`/`OPA1656` + matched `10 kΩ` `0.1%` thin-film resistors rather than single-source specialty driver chips.
- **Automatic Unbalanced Load Compensation [SPICE Verified]:** Keeps true `0 dB` (`-0.085 dB` full-chain @ `+18.7 dBu`, `0.36°` phase) through `+20 dBu`, and automatically shifts signal onto the hot leg with only **`-0.032 dB`** differential level change when `OUT_N` is shorted straight to `GND` (TS/unbalanced patchbay safe).
- **Studio Line-Drive Brawn & Output Phantom Survival [SPICE Verified]:** Drives **`600 Ω` studio loads cleanly at `+20 dBu`** (`7.110 Vrms`, `16.8 mA` peak), handles **`10 nF` long-cable capacitance** with zero ringing, and survives IEC `+48 V` (`6.81 kΩ`) + stiff `1 kΩ` back-feed surges (`BAV21W` + `49.9 Ω 200 V 250 mW 1206`).

---

## 4. Rev 3.0 Modular Mechanical, RGB Encoder & Faceplate System
- **Hidden `0.8 mm` Matte-Black VU Satellite + Bourns `PEL12T` RGB Clear-Shaft Encoder:** Clean `1.500" × 5.250"` VPR-500 module depth where `10` reverse-mount VU bar-graph LEDs shine cleanly through interchangeable **Stained Wood** (horizontal stadium diffuser slots) or **Dead-Front Smoked Acrylic** front panels, paired with an illuminated **RGB clear-shaft `PEL12T` encoder** driven by **`4× 2N7002`** MOSFETs over a backward-compatible **`2×5`** mezzanine header (`ENC_LED_R/G/B` on Daisy `D25/D24/D28`).
- **Modular Silkscreen Subcircuit Architecture:** Every stage (`POWER`, `BALANCED INPUT`, `LINE DRIVER`, `DIGITAL / DAISY`) sits inside clearly labeled silkscreen zones with functional block captions (`+5V DAISY BULK`, `FP 3V3 PI+BULK`, `ENC +5V RGB FILT`, `+/-2.4V CLIP`, etc.) for intuitive bench probing and servicing.

---

## 5. Copy-Paste Spec Sheet Table (with Verification Status)

| Parameter | Spec Value | Verification Status |
| :--- | :--- | :--- |
| **Format & Rails** | API VPR-500 (`1.500" × 5.250"`), `±16 V` rack rails | Physical CAD / VPR spec verified |
| **Input / Output Silicon** | `OPA1656` + **Mill-Max DIP-8 socketed `OPA2134PA`** (`U2, U7`) | Verified in [icio500_carrier.kicad_sch](file:///c:/Users/Chris%20Williams/Documents/GitHub/ICIO500/kicad/icio500_carrier.kicad_sch) |
| **Balanced Input Impedance** | `200 kΩ` differential (`R3/R4 = 100 kΩ 0.1%`) | CAD / datasheet verified |
| **Operating Headroom / Unity** | `+18.7 dBu` (`0 dBFS`), `+20 dBu` linear, `[-2.43 V, +2.42 V]` clamp @ `+24 dBu` | **SPICE-verified** (Rev 3 full-chain `.tran`) |
| **Frequency Response (`20 Hz – 20 kHz`)** | `-0.110 dB` (`20 Hz`), `-0.083 dB` (`1 kHz`), `-0.123 dB` (`19.95 kHz`) | **SPICE-verified** (Rev 3 full-chain `.ac`) |
| **Input / Output Noise & DR** | `7.96 µVrms` input-ref (`118.5 dB` DR); `9.00 µVrms` out (`117.4 dB` DR) | **SPICE resistors + OPA1656 `2.9 nV/√Hz`** |
| **Analog & Digital Rail Isolation** | `±16V`: `-106.9 dB @ 100 kHz`; `3V3_D_FP->3V3_D`: `-37.57 dB @ 1 MHz`, `-58.92 dB @ 10 MHz` | **SPICE-verified** (Subcircuits #1 & #4 `.ac`) |
| **`+48 V` Input / Output Surge Survival** | Input `2.76 mA` (`10 Ω` slam); Output `18.3 mW << 250 mW` (`1 kΩ` back-feed) | **SPICE-verified** (Subcircuits #2 & #3 `.tran`) |
| **Encoder & I2C Integrity** | `±2 kV` HBM ESD -> `+4.267 V` (`D17` `0.81 mV` rail delta); I2C `t_rise = 210.4 ns` | **SPICE-verified** (Subcircuit #4 `.tran`) |
| **Output Stage (`CCOS` Unbal Drop)** | `-0.032 dB` (`OUT_N -> GND`); `+20 dBu` (`7.110 Vrms`) into `600 Ω`; `10 nF` stable | **SPICE-verified** (Rev 3 full-chain `.tran`) |
| **PCB DRC & ERC (All 3 Boards)** | `0` ERC errors, `0` DRC design errors, `0` unconnected, `0` design warnings | **KiCad 10 CLI verified** (all 3 Rev 3 PCBs) |
| **System THD+N% & Rack CMRR** | Targeted `< 0.001%` / `>= 60 dB` (`0.1%` resistors) | **[Bench TBD — Rev 3 Hardware]** |
