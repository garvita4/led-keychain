# A 10×10 LED Matrix Keychain, Built from Scratch

## Overview

This is a big custom LED keychain that I designed around an ESP32-WROOM-32E. It is a 100 × 100 mm board with a 10×10 grid of 0805 LEDs on the front, a few buttons to change patterns and brightness, and a LiPo battery with USB-C charging, so it works on its own. The keyring hole is in the top-right corner.

[![Fully Assembled Keychain](images/keychain-final.png)](images/keychain-final.png)

## Why did I make this

I wanted to make something that I would actually carry around and show people, and a pixel display that lives on your keys seemed like a fun way to learn how to drive a LED matrix properly.

## Key Features

### 10×10 LED Matrix

100 single-colour 0805 LEDs (`D1` to `D100`) on an even 7 mm grid, centred on the front of the board. Because the pitch is the same in both directions, the animations stay properly proportional.

[![LED Matrix](images/led-matrix.png)](images/led-matrix.png)

### Patterns and Glitch Mode

The firmware has six built-in patterns: a beating heart, rain, ripples, Conway's Game of Life, a bouncing ball and a sine wave. A glitch mode can be switched on over any of them, and it slides, flips and drops random rows.

### Brightness Control

Eight brightness levels, set with the UP and DN buttons. A small bar flashes on the bottom row to show the level.

### Five Buttons

Five tactile switches sit along the bottom edge.

| Button | Name | What it does |
| --- | --- | --- |
| `SW2` | `DEF` | Back to the default pattern, glitch off, default brightness |
| `SW3` | `NEXT` | Next pattern |
| `SW4` | `GLITCH` | Turn glitch mode on or off |
| `SW5` | `UP` | Brighter (hold to repeat) |
| `SW6` | `DN` | Dimmer (hold to repeat) |

### Rechargeable Power

USB-C (`J1`, power only) charges a 3.7 V LiPo plugged into a 2-pin JST-PH connector (`J2`) through an MCP73831 charger (`U6`), and an AP2112K-3.3 regulator (`U5`) makes the 3.3 V rail. A status LED (`D102`) shows when it is charging. A slide switch (`SW7`) on the left edge turns the battery on and off.

## Specifications

| Parameter | Details |
| :--- | :--- |
| **Dimensions** | 100 × 100 mm, 4 mm rounded corners |
| **Layers** | 2-layer (`F.Cu` / `B.Cu`) |
| **Keyring hole** | 4.5 mm non-plated hole (`H1`), top-right |
| **Display** | 100 × 0805 SMD LEDs (`D1`–`D100`), 7.0 mm pitch |
| **Microcontroller** | ESP32-WROOM-32E (`U1`) |
| **Matrix drivers** | 3 × 74HC595 shift registers (`U2`–`U4`) |
| **Power input** | USB-C 5 V (`J1`) + 3.7 V LiPo on JST-PH (`J2`) |
| **Charging / regulation** | MCP73831 (`U6`) + AP2112K-3.3 (`U5`) |

## Schematic Design

### Microcontroller and Flashing

`U1` is the ESP32-WROOM-32E. There is a `BOOT` button (`SW1`) and a 4-pin UART header (`J3`: `+3V3`, `GND`, `TXD0`, `RXD0`) for flashing and for the serial console.

[![ESP32 Schematic](images/esp32.png)](images/esp32.png)

### LED Matrix

The LEDs are wired as a 10 × 10 grid. The anodes of each row go to a `ROW` net and the cathodes of each column go to a `COL` net, so one LED lights up when its row is high and its column is low. The firmware scans one row at a time, 100 times a second.

[![Matrix Schematic](images/led-matrix.png)](images/led-matrix.png)

### Shift Registers

Three 74HC595s (`U2`–`U4`) are daisy-chained, so the ESP32 only needs four pins to drive all 20 matrix lines: data, clock, latch and output enable. `U2` drives rows 0 to 7, `U3` drives rows 8 and 9 plus columns 0 to 5, and `U4` drives columns 6 to 9. The rows have a 220 Ω resistor each (`R6`–`R15`). The output enable pin is driven with PWM, which is how brightness is set.

[![Shift Register Schematic](images/shift-registers.png)](images/shift-registers.png)

### Power Management

The USB-C connector has 5.1 kΩ pull-downs on both CC pins (`R1`, `R2`), so it works with any USB-C charger. The MCP73831 charges the LiPo and the AP2112K-3.3 turns the battery or USB voltage into 3.3 V.

[![Power Schematic](images/power.png)](images/power.png)

### ESP32 Pin Map

| Signal | GPIO | Connected to |
| --- | --- | --- |
| `SR_DATA` | 23 | 74HC595 serial in |
| `SR_CLK` | 18 | 74HC595 shift clock |
| `SR_LATCH` | 5 | 74HC595 latch |
| `SR_OE` | 19 | 74HC595 output enable (active low, PWM for brightness) |
| `BTN_DEF` | 25 | `SW2` |
| `BTN_NEXT` | 26 | `SW3` |
| `BTN_GLITCH` | 27 | `SW4` |
| `BTN_UP` | 32 | `SW5` |
| `BTN_DN` | 33 | `SW6` |

## PCB Design

The schematic and PCB were designed in KiCad 10. The ESP32 sits on the back at the top-left with its antenna keepout flush against the board edge, and the LEDs, buttons and power switch are on the front.

- **Matrix routing:** `ROW0`–`ROW9` run horizontally on `F.Cu` and `COL0`–`COL9` run vertically on `B.Cu`, with one via per LED.
- **Power:** `+5V`, `VBAT` and `+3V3` use 0.50 mm traces. There is a solid `GND` pour on `B.Cu`, with a keepout under the ESP32 antenna.
- **DRC:** 0 errors, 0 unconnected items.

[![PCB Layout](images/keychain-final.png)](images/keychain-final.png)

## Firmware

the firmware is vibecoded for now.

## Bill of Materials (BOM)

| Part | What It's For | Qty | Unit Price (USD) | Total (USD) | Vendor | Link |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| Custom 2-Layer PCB (100×100 mm) | Main PCB for the 10×10 LED matrix keychain | 1 | $27.00 | $27.00 | Zbotic | https://zbotic.in/pcb-manufacturing/ |
| ESP32-WROOM-32E (8MB) (`U1`) | Main Wi-Fi/BLE microcontroller running the LED matrix patterns | 1 | $3.89 | $3.89 | Robu.in | https://robu.in/product/espressif-esp32-wroom-32e-8m-64mbit-flash-wifi-bluetooth-module/ |
| 74HC595D (SOIC-16) (`U2`–`U4`) | 8-bit shift registers driving the 10×10 LED matrix rows and columns | 3 | $0.21 | $0.63 | Robu.in | https://robu.in/product/74hc595d118-nexperia-shift-register-74hc595-serial-to-parallel-serial-to-serial-1-element-8-bit-soic-16-pins/ |
| AP2112K-3.3TRG1 (SOT-23-5) (`U5`) | 3.3V LDO voltage regulator for the ESP32 and shift registers | 1 | $0.25 | $0.25 | Robu.in | https://robu.in/product/ap2112k-3-3trg1-diodes-inc-ldo-fixed-3-3v-0-6a-40-to-85deg-c/ |
| MCP73831T-2ACI/OT (SOT-23-5) (`U6`) | Single-cell 4.2V LiPo battery charger IC | 1 | $1.59 | $1.59 | Robu.in | https://robu.in/product/mcp73831t-2aci-ot-4-2v-500ma-single-cell-li-ion-li-polymer-battery-charge-management-controller-5-pin-sot-23-microchip-technology/ |
| 0805 SMD Single-Color LEDs (`D1`–`D100`, `D102`) | 10×10 LED display matrix (100) + charge status indicator (1) | 101 | $0.01 | $1.01 | Robu.in | https://robu.in/product/0805-surface-mount-led-green-50-pcs/ |
| 0805 SMD Resistors & Capacitors (`R1`–`R15`, `C1`–`C10`) | 220Ω×10, 5.1kΩ×2, 10kΩ×1, 4.7kΩ×1, 1kΩ×1 resistors; 10µF×4, 4.7µF×1, 100nF×5 caps | 1 | $0.30 | $0.30 | Robu.in | https://robu.in/product/100nf-0805-surface-mount-multilayer-ceramic-capacitor-pack-of-40/ |
| USB-C 6-Pin Power-Only Receptacle (`J1`) | 5V USB-C power input for charging | 1 | $0.04 | $0.04 | Robu.in | https://robu.in/product/usb-3-1-type-c-6-pin-for-power-charging-reversible-connector-pack-of-5/ |
| JST B2B-PH-K-S (2-Pin, 2.0mm) (`J2`) | Vertical 2-pin JST-PH connector for 3.7V LiPo battery | 1 | $0.09 | $0.09 | Robu.in | https://robu.in/product/b2b-ph-k-slfsn-jst-1x2p-2p-ph-tin-2-25%25e2%2584%258385%25e2%2584%2583-2a-1-2mm-brass-straight-pluginp2mm-wire-to-board-connector-rohs/ |
| 2.54mm 40-Pin Male Header Kit (`J3`) | Breakable 2.54mm male header (snapped to 1×4 for UART flashing) | 1 | $2.37 | $2.37 | Robu.in | https://robu.in/product/pcb-male-header-40-pin-kit-6-colours-5pcs-each/ |
| 3×6×2.5 mm SMD Tactile Switch (`SW1`–`SW6`) | BOOT button (`SW1`) + 5 pattern/brightness control buttons (`SW2`–`SW6`) | 6 | $0.03 | $0.18 | Robu.in | https://robu.in/product/362-5mm-tactile-push-button-switch-20pcs/ |
| MSK-12C02 SMD SPDT Slide Switch (`SW7`) | Main power ON/OFF slide switch | 1 | $0.08 | $0.08 | Evelta | https://evelta.com/2-positions-7pin-1p2t-spdt-slide-switch/ |
| **Total** | | | | **$37.43** | | |

## Tools & Technologies

- **PCB Design:** KiCad 10
- **Firmware:** MicroPython
- **Microcontroller:** ESP32-WROOM-32E