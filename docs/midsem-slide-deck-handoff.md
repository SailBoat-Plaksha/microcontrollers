# ARSEM Autonomous Sailboat — Midsem Presentation & Technical Handoff Deck

**Target Audience:** Midsem Evaluation Committee, Project Advisors & Engineering Team  
**System Base:** Branch `i2c+mavlink+midsem`  
**Image Assets Required:**
- `Photo 1: Entire Testbench Setup` (Laptop, ground Pico, LoRa transceivers, Pi, Motor Pico, Sensor Pico, motors, power rails)
- `Schematic 1: Ground Station & Gateway Topology` (Laptop USB -> Pico USB CDC -> RYLR998 LoRa)
- `Schematic 2: Boat Brain & Shared I2C Mailbox Bus` (Pi Zero 2W UART1 -> LoRa, Pi 100 kHz I2C master -> Motor Pico 0x08, Sensor Pico 0x0A, LSM9DS1 0x6A/0x1C)
- `Schematic 3: Actuator Node, Motor Drivers & RC Override` (RP2040 PWM/Direction -> H-Bridges, quadrature encoder feedback, RC PPM/PWM mode switch)

---

## Slide 1: Title & Executive Summary
- **Slide Title:** Autonomous Robotic Sailboat (ARSEM) — Midsem Systems & Link Progress
- **Subtitle:** Unified MAVLink 2 Protocol, Deterministic Multi-Drop I2C Bus, & Fail-Safe Actuation
- **Visuals:** Project Logo / Hero render of the autonomous sailboat
- **Key Talking Points:**
  - **The Problem Solved:** Replaced fragmented, ad-hoc JSON/text interfaces with a unified, high-integrity, CRC-validated packet transport.
  - **Architecture Scope:** Ground station control, long-range LoRa RF link, Raspberry Pi sole-controller bus router, and distributed RP2040 microcontroller peripherals.
  - **Midsem Status:** Full end-to-end software integration verified across 106 unit tests, 11 rigorous deterministic host scenarios, and native hardware compilation for RP2040 and RP2350 (Pico 2).

---

## Slide 2: Hardware Architecture & Physical Testbench
- **Slide Title:** Hardware Topology & Bench Implementation
- **Visual Slot:** `[PHOTO: Entire Testbench Setup]`
- **Key Talking Points:**
  - **Shore/Ground Domain:** Host laptop running NiceGUI ground station + transparent USB-CDC AT text adapter on Raspberry Pi Pico.
  - **RF Boundary:** Dual REYAX RYLR998 915 MHz LoRa transceivers operating in direct AT command mode with 240-byte Base64 envelopes.
  - **Boat Domain:**
    - **Brain (Pi Zero 2W):** Dedicated mini UART1 directly to LoRa (`/dev/ttyS0`), sole I2C controller at 100 kHz.
    - **Actuator MCU (Pico 2 / RP2350):** 64-byte slave mailbox at address `0x08`, dual motor drivers, quadrature encoder capture.
    - **Sensor MCU (Pico / RP2040):** 64-byte slave mailbox at address `0x0A`, telemetry broker.
    - **Inertial Measurement:** LSM9DS1 9-DOF IMU directly acquired by Pi over shared I2C bus.

---

## Slide 3: Unified Communication Architecture (MAVLink 2 Dialect)
- **Slide Title:** One Protocol Across Every Link: The MAVLink 2 Contract
- **Visual:** Flow diagram of packet path: `Laptop (Ground) -> LoRa -> Pi Router -> I2C Mailbox -> MCUs`
- **Key Talking Points:**
  - **Schema:** Strict dialect definition (`protocol/arsem.xml`) frozen for midsem parallel delivery.
  - **Frame Integrity:** Fixed 64-byte binary mailbox frame envelope with zero-padding.
  - **End-to-End Correlation:** `ACTUATOR_REQUEST` (200008) correlated with `REQUEST_RESULT` (200010) through ground sessions and monotonic ticket IDs.
  - **Fail-Fast CRC:** Dual CRC-16 with message-specific seed (`CRC_EXTRA`). Damaged frames, truncated bytes, or corrupted headers are immediately rejected at the parser boundary.

---

## Slide 4: Schematic 1 — Ground Station & LoRa Gateway
- **Slide Title:** Ground Station & Base Station Radio Link
- **Visual Slot:** `[SCHEMATIC 1: Ground Station & Gateway Topology]`
- **Key Talking Points:**
  - **Architecture:** Laptop USB CDC -> Pico GP0/GP1 (UART0) -> RYLR998 RXD/TXD.
  - **Transparent AT Bridge:** The ground Pico acts as a zero-overhead line adapter; the host laptop runs the protocol stack and Base64 packaging.
  - **Ground Station Interface:** Responsive NiceGUI dashboard with live status, real-time RTT latency, packet trace streaming, and safety interlocks.
  - **Standalone Modem Health Checker:** Non-intrusive probe validates modem network ID, address, and RF parameters without energizing actuators or generating radio traffic.

---

## Slide 5: Schematic 2 — Boat Brain & Shared I2C Mailbox Bus
- **Slide Title:** Sole-Controller I2C Bus & Data Broker
- **Visual Slot:** `[SCHEMATIC 2: Boat Brain & Shared I2C Mailbox Bus]`
- **Key Talking Points:**
  - **Sole Master Topology:** Raspberry Pi owns SCL generation; eliminates multi-master bus arbitration lockups.
  - **Deterministic 64-Byte Mailbox:**
    - Fixed transaction size prevents RP2040 I2C FIFO underflow and bus stall.
    - ISR discipline: hardware callbacks only copy memory buffers; message processing occurs strictly in main loops.
  - **Sensor Broker:** Pi acquires raw IMU registers from LSM9DS1 and serves on-demand calibrated samples to ground and peripherals.

---

## Slide 6: Schematic 3 — Actuator MCU & Fail-Safe RC Override
- **Slide Title:** Actuator Node, Motor Control & RC Override Safety
- **Visual Slot:** `[SCHEMATIC 3: Actuator Node, Motor Drivers & RC Override]`
- **Key Talking Points:**
  - **Dual Actuators:** Sail Winch (ID 1) and Rudder Servo (ID 2).
  - **Motion Primitives:** Supports `ABSOLUTE` angles, incremental `STEP` angular jogs, and immediate `STOP`.
  - **Feedback & Calibration:** Dual-phase edge interrupt quadrature counting; movement rejected unless zero-reference calibration is valid.
  - **Safety Interlock (RC Override):** Dedicated PPM/PWM mode monitor pin. If RC pulse width exceeds 1500 µs, autonomous motion yields instantly and completely to the pilot.

---

## Slide 7: Clean Codebase Architecture
- **Slide Title:** Logical Folder Consolidation & Clean Separation
- **Visual:** Clean directory tree diagram showing `ground/`, `boat/pi/`, `boat/mcu/`, `protocol/`
- **Key Talking Points:**
  - **`ground/`:** Dedicated laptop dashboard, CLI, and base station gateway code.
  - **`boat/pi/`:** High-level autonomy brain, router, sensor broker, and legacy Pi scripts.
  - **`boat/mcu/`:** Real-time firmware for Motor, Sensor, Comms, Watchdog, and RC subsystems.
  - **Developer Velocity:** Clear component boundaries prevent circular dependencies and allow isolated sub-team development.

---

## Slide 8: Verification, Test Coverage & Safety Evidence
- **Slide Title:** Rigorous Software Evidence & Hardware Readiness
- **Visual:** Metric cards / summary table of test results
- **Key Talking Points:**
  - **Unit Tests:** 106/106 tests passing across protocol, groundstation, and radio transports.
  - **End-to-End Scenarios:** 11/11 automated scenario tests pass with 33 comprehensive safety checks:
    - Transport failure & reconnect invalidation (prevents ghost movements).
    - CRC corruption rejection (100/100 damaged frames dropped).
    - STOP command priority queue preemption.
    - RC takeover preemption of active autonomous commands.
  - **Toolchain Verification:** RP2040 and RP2350 target firmware compiled to clean `.uf2` binaries with GCC 14/16.

---

## Slide 9: Next Milestones & Road to Final Integration
- **Slide Title:** Next Steps Towards Water Trials
- **Visual:** Roadmap / timeline Gantt chart
- **Key Talking Points:**
  - **Hardware Commissioning:** Physical I2C oscilloscope validation for rise times and bus pull-ups.
  - **Calibration:** Precise zero-point and counts-per-revolution measurement on physical sail winches.
  - **Flashing & Bench Motion:** Deploying verified UF2 firmware to physical Pico boards on the boat.
  - **RF Range Testing:** Open-air RF line-of-sight range and RSSI packet loss characterization on water.
