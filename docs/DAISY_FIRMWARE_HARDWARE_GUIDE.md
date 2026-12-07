# ICIO500 Rev 3 — Daisy Seed Hardware & Firmware Integration Guide

This document describes every electrical signal, pin assignment, peripheral, I2C register map, polarity, and audio scaling connected to the **Electro-Smith Daisy Seed** on **ICIO500 Rev 3** (`icio500_carrier` + `icio500_satellite` + `icio500_encoder`).

All pin numbers below are verified directly against the Rev 3 PCB netlists (`kicad/icio500_carrier.kicad_pcb`, `kicad/icio500_satellite.kicad_pcb`, `kicad/icio500_encoder.kicad_pcb`).

---

## 1. Daisy Seed Master Pinout Table

| Daisy Physical Pin | Header Ref & Pin | Daisy / libDaisy Name | STM32 Pin | ICIO500 Net Name | Direction (from Daisy) | Function |
| :---: | :---: | :--- | :---: | :--- | :---: | :--- |
| **12** | `J_DAISY_L1` Pin 12 | `D11` (`I2C1_SCL`) | `PB8` | `I2C1_SCL` | Output (OD) | I2C1 Clock to Satellite VU Meter (`PCA9555PW`) |
| **13** | `J_DAISY_L1` Pin 13 | `D12` (`I2C1_SDA`) | `PB9` | `I2C1_SDA` | Bidir (OD) | I2C1 Data to Satellite VU Meter (`PCA9555PW`) |
| **16** | `J_DAISY_L1` Pin 16 | `Audio In 1` (Left) | Codec | `DAISY_AUDIO_IN` | Analog In | Mono audio input from 500-series balanced receiver |
| **17** | `J_DAISY_L1` Pin 17 | `AGND` | — | `GND` | Ground | Analog ground reference |
| **18** | `J_DAISY_L1` Pin 18 | `Audio Out 1` (Left) | Codec | `DAISY_AUDIO_OUT` | Analog Out | Mono audio output to 500-series balanced driver |
| **20** | `J_DAISY_L1` Pin 20 | `DGND` | — | `GND` | Ground | Digital ground |
| **21** | `J_DAISY_R1` Pin 1 | `3V3_A` | — | `3V3_A` | Power Out | Analog 3.3V rail (isolated; not used by digital loads) |
| **22** | `J_DAISY_R1` Pin 2 | `D15` / `A0` | `PC0` | `GPIO_ENC_A_D15` | Digital In | Rotary Encoder Quadrature **A** (Active-LOW) |
| **23** | `J_DAISY_R1` Pin 3 | `D16` / `A1` | `PA3` | `GPIO_ENC_B_D16` | Digital In | Rotary Encoder Quadrature **B** (Active-LOW) |
| **24** | `J_DAISY_R1` Pin 4 | `D17` / `A2` | `PB1` | `GPIO_ENC_SW_D17` | Digital In | Rotary Encoder **Pushbutton** (Active-LOW) |
| **31** | `J_DAISY_R1` Pin 11 | `D24` / `A9` | `PA1` | `ENC_LED_G` | Digital / PWM Out | Encoder **Green** LED (Active-HIGH via `2N7002`) |
| **32** | `J_DAISY_R1` Pin 12 | `D25` / `A10` | `PA0` | `ENC_LED_R` | Digital / PWM Out | Encoder **Red** LED (Active-HIGH via `2N7002`) |
| **35** | `J_DAISY_R1` Pin 15 | `D28` / `A11` | `PA2` | `ENC_LED_B` | Digital / PWM Out | Encoder **Blue** LED (Active-HIGH via `2N7002`) |
| **38** | `J_DAISY_R1` Pin 18 | `3V3_D` | — | `3V3_D` | Power Out | Digital 3.3V rail powering Satellite `PCA9555PW` & VU LEDs |
| **39** | `J_DAISY_R1` Pin 19 | `VIN` | — | `+5V` | Power In | `+5V` supply from Traco `TSR 1-2450` (1A buck) |
| **40** | `J_DAISY_R1` Pin 20 | `DGND` | — | `GND` | Ground | Digital ground |

> **Unused Pins:** All other Daisy Seed pins (including `Audio In 2` / `Audio Out 2` Right channel) are unconnected on Rev 3.

---

## 2. Audio Path (Mono, 500-Series Balanced I/O)

- **Channel:** **Mono** — uses **Left channel only** (`in[0]` / `out[0]` in `libDaisy` audio callback).
- **Input (`DAISY_AUDIO_IN`, Pin 16):**
  - 500-series balanced differential input -> `U2` (`OPA2134PA`) differential receiver -> `U3` (`OPA1656`) attenuation/buffer -> AC-coupled to Daisy `Audio In 1`.
  - **Polarity:** Non-inverting end-to-end (in-phase with 500-series input).
  - **Headroom:** Scaled for pro-audio `+4 dBu` nominal / `+20 dBu`+ peak into the Daisy codec's `~1.0 Vrms` (`~2.8 Vpp`) full-scale input.
- **Output (`DAISY_AUDIO_OUT`, Pin 18):**
  - Daisy `Audio Out 1` -> AC-coupled -> `U4` (`OPA1656`) gain/buffer -> `U7` (`OPA2134PA`) balanced differential line driver -> 500-series balanced output.
  - **Software note:** Copy mono output to `out[0]` (and `0.0f` or copy to `out[1]`, which is unconnected).

---

## 3. 10-LED VU Bargraph Meter (`icio500_satellite` via I2C1)

The faceplate VU meter is driven by an **NXP `PCA9555PW`** 16-bit I2C GPIO expander (`U1`) on the Satellite PCB, connected via `I2C1` (`D11`/`PB8` = SCL, `D12`/`PB9` = SDA) with `4.7 kΩ` pull-ups to `3V3_D`.

### I2C Configuration
- **Bus:** `I2C1` (`I2CHandle::Config::Peripheral::I2C_1`, `PB8` SCL, `PB9` SDA)
- **Speed:** `100 kHz` or `400 kHz` (Fast Mode supported by `PCA9555PW`)
- **7-bit Address:** **`0x20`** (`A0 = GND`, `A1 = GND`, `A2 = GND`)
- **LED Polarity:** **Active-LOW** (all LED anodes tie to `+3V3`; driving a PCA9555 output pin **`0`** turns the LED **ON**, **`1`** turns it **OFF**).

### PCA9555 Registers
| Register | Address | Initialization Value | Purpose |
| :--- | :---: | :---: | :--- |
| Output Port 0 | `0x02` | `0xFF` (all OFF) | Drives `D1..D8` |
| Output Port 1 | `0x03` | `0xFF` (all OFF) | Drives `D9..D10` |
| Configuration Port 0 | `0x06` | `0x00` (all outputs) | Set all Port 0 pins as outputs |
| Configuration Port 1 | `0x07` | `0xFC` (or `0x00`) | Set `IO1_0`, `IO1_1` as outputs (`IO1_2..7` unused) |

### Exact Bit-to-LED Mapping (Top to Bottom on Faceplate)

| Faceplate Position | Ref | Color | PCA9555 Port & Bit | PCA9555 Pin | Active-LOW Bit Mask |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1 (Top / Clip)** | `D1` | **Red** | `Port 0, Bit 7` (`IO0_7`) | Pin 11 | `port0 &= ~(1 << 7)` |
| **2** | `D2` | **Yellow** | `Port 0, Bit 6` (`IO0_6`) | Pin 10 | `port0 &= ~(1 << 6)` |
| **3** | `D3` | **Yellow** | `Port 0, Bit 5` (`IO0_5`) | Pin 9 | `port0 &= ~(1 << 5)` |
| **4** | `D4` | **Green** | `Port 0, Bit 4` (`IO0_4`) | Pin 8 | `port0 &= ~(1 << 4)` |
| **5** | `D5` | **Green** | `Port 0, Bit 3` (`IO0_3`) | Pin 7 | `port0 &= ~(1 << 3)` |
| **6** | `D6` | **Green** | `Port 0, Bit 2` (`IO0_2`) | Pin 6 | `port0 &= ~(1 << 2)` |
| **7** | `D7` | **Green** | `Port 0, Bit 1` (`IO0_1`) | Pin 5 | `port0 &= ~(1 << 1)` |
| **8** | `D8` | **Green** | `Port 0, Bit 0` (`IO0_0`) | Pin 4 | `port0 &= ~(1 << 0)` |
| **9** | `D9` | **Green** | `Port 1, Bit 0` (`IO1_0`) | Pin 13 | `port1 &= ~(1 << 0)` |
| **10 (Bottom / Signal)** | `D10` | **Green** | `Port 1, Bit 1` (`IO1_1`) | Pin 14 | `port1 &= ~(1 << 1)` |

> **Tip:** You can write both `Output Port 0` and `Output Port 1` in a single 3-byte I2C transaction: `[0x02, port0_byte, port1_byte]` (PCA9555 auto-toggles between registers `0x02` and `0x03`).

---

## 4. Illuminated RGB Rotary Encoder (`icio500_encoder`)

The front-panel encoder is a **Bourns `PEL12T-4226G-S1024`** (24 PPR, 24 detents, momentary pushbutton, common-anode RGB LED).

### Quadrature & Pushbutton Inputs (Active-LOW)
| Signal | Daisy Pin | STM32 Pin | Polarity & Hardware Conditioning |
| :--- | :---: | :---: | :--- |
| **Encoder A** | `D15` (Pin 22) | `PC0` | **Active-LOW** (shorted to `GND` on detent; hardware pull-up & RC filter on Carrier; enable internal pull-up or floating input) |
| **Encoder B** | `D16` (Pin 23) | `PA3` | **Active-LOW** (shorted to `GND` on detent; hardware pull-up & RC filter on Carrier) |
| **Pushbutton** | `D17` (Pin 24) | `PB1` | **Active-LOW** (encoder switch closes to `+5V_ENC`, driving `Q4` `2N7002` open-drain level shifter on Encoder board, which pulls `D17` **LOW** when pressed; safe for 3.3V GPIO!) |

### RGB LED Outputs (Active-HIGH, PWM-Capable)
Each LED cathode is driven by a low-side **`2N7002`** N-channel MOSFET (`Q1..Q3`) from `+5V_ENC` with `100 kΩ` gate pulldowns (`R1..R3`) so LEDs stay **OFF** during reset/boot.

| LED Color | Daisy Pin | STM32 Pin | MOSFET | Polarity | Notes |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Red** | `D25` (Pin 32) | `PA0` | `Q1` | **Active-HIGH** (`1` = ON, `0` = OFF) | `390 Ω` current limiter (`R4`), TIM2/TIM5 PWM capable |
| **Green** | `D24` (Pin 31) | `PA1` | `Q2` | **Active-HIGH** (`1` = ON, `0` = OFF) | `220 Ω` current limiter (`R5`), TIM2/TIM5 PWM capable |
| **Blue** | `D28` (Pin 35) | `PA2` | `Q3` | **Active-HIGH** (`1` = ON, `0` = OFF) | `220 Ω` current limiter (`R6`), TIM2/TIM5 PWM capable |

---

## 5. Quick `libDaisy` Bring-Up Snippet

```cpp
// 1. Encoder (D15=A, D16=B, D17=SW — all Active-LOW)
Encoder enc;
enc.Init(seed.GetPin(15), seed.GetPin(16), seed.GetPin(17));

// 2. Encoder RGB LEDs (D25=R, D24=G, D28=B — Active-HIGH)
GPIO led_r, led_g, led_b;
led_r.Init(seed.GetPin(25), GPIO::Mode::OUTPUT);
led_g.Init(seed.GetPin(24), GPIO::Mode::OUTPUT);
led_b.Init(seed.GetPin(28), GPIO::Mode::OUTPUT);

// 3. Satellite VU Meter I2C1 (D11=SCL, D12=SDA, PCA9555 @ 0x20)
I2CHandle::Config i2c_cfg;
i2c_cfg.periph         = I2CHandle::Config::Peripheral::I2C_1;
i2c_cfg.speed          = I2CHandle::Config::Speed::I2C_400KHZ;
i2c_cfg.mode           = I2CHandle::Config::Mode::I2C_MASTER;
i2c_cfg.pin_config.scl = seed.GetPin(11);
i2c_cfg.pin_config.sda = seed.GetPin(12);
I2CHandle i2c;
i2c.Init(i2c_cfg);

// Configure PCA9555 Port 0 & Port 1 as outputs, all LEDs OFF (active-LOW = 0xFF)
uint8_t init_out[3] = {0x02, 0xFF, 0xFF};
uint8_t init_cfg[3] = {0x06, 0x00, 0xFC};
i2c.TransmitBlocking(0x20, init_out, 3, 10);
i2c.TransmitBlocking(0x20, init_cfg, 3, 10);
```
