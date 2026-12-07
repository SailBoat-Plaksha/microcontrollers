# ARSEM Autonomous Sailboat — Midsem Slide Deck Outline

**Outline Structure:**
1. **Title**
2. **Work Done So Far: I2C + MAVLink**
3. **Schematics Photos** *(3 Schematics)*
4. **Photo of Entire Bench**
5. **Details of Work** *(I2C Mailboxes, Actuator & RC Safety, Verification)*
6. **Next Work: Power & I2C Stress Testing**

---

### Slide 1: Title
- **Headline:** Autonomous Robotic Sailboat (ARSEM) — Midsem Link & System Progress
- **Subtitle:** Multi-Drop I2C Bus Architecture, MAVLink Telemetry, & Ground Control
- **Presenter Team:** ARSEM Robotics Team

---

### Slide 2: Work Done So Far — I2C + MAVLink Architecture
- **Headline:** Unified Communication & Boat Control
- **Key Bullet Points:**
  - **Shared I2C Bus for Inter-Chip Links:** Single multi-drop 100 kHz I2C bus connects all onboard chips; Raspberry Pi acts as sole bus controller, eliminating clock stretching and bus contention.
  - **MAVLink Packet Transport:** End-to-end binary MAVLink 2 frames replacing fragmented JSON; unified messages for node health (`NODE_HEALTH`), presence (`HEARTBEAT`), addressed RTT ping (`PING`), and sensor readings (`SCALED_IMU`).
  - **Comprehensive Ground Station GUI:** Laptop NiceGUI interface collects live telemetry, visualizes motor status and IMU data, tracks link RTT latency, and records packet traces.
- **Speaker Script:**
  > *"For our midsem milestone, we unified the boat's internal and external communications. We moved away from ad-hoc text and JSON strings to a deterministic multi-drop I2C bus where the Raspberry Pi coordinates all peripherals. We implemented a unified MAVLink 2 protocol that handles node health, discovery, ping, and movement with strict CRC validation, and brought all telemetry into a live NiceGUI ground station dashboard."*

---

### Slide 3: Hardware Schematics
- **Headline:** System Schematics & Circuit Topology
- **Layout:** 3-Photo Grid / Side-by-Side Callouts
  - `[PHOTO: Schematic 1 — Ground Station & LoRa Gateway]` *(Laptop USB CDC → Pico UART0 → RYLR998 modem)*
  - `[PHOTO: Schematic 2 — Boat Brain & Shared I2C Bus]` *(Pi UART1 to LoRa; Pi I2C master to Motor Pico 0x08, Sensor Pico 0x0A, and LSM9DS1 IMU)*
  - `[PHOTO: Schematic 3 — Motor Actuator Drivers & RC Override]` *(Pico PWM/DIR to dual H-Bridges, quadrature encoders, and RC mode multiplexer)*
- **Speaker Script:**
  > *"Here are our three core circuit schematics. First is the ground station bridge connecting the laptop to LoRa. Second is the boat brain topology showing the Pi as the sole master managing the I2C bus to our sensor and motor microcontrollers. Third is the actuator node showing motor driver H-bridges, encoder feedback lines, and our dedicated hardware RC override input."*

---

### Slide 4: Physical Testbench Setup
- **Headline:** Physical Testbench Implementation
- **Visual Slot:** `[PHOTO: Entire Testbench Setup]` *(Laptop, ground Pico bridge, LoRa transceivers, Raspberry Pi, Motor Pico, Sensor Pico, motor drivers, bench power supply)*
- **Key Bullet Points:**
  - End-to-end hardware-in-the-loop testbench.
  - Live RF LoRa link bridging the ground station and the boat brain.
  - Dual RP2040 microcontrollers operating on the physical 100 kHz I2C bus alongside the LSM9DS1 IMU.
- **Speaker Script:**
  > *"This is our complete physical testbench. It mirrors the exact boat hardware: the laptop communicates over 915 MHz LoRa to the onboard Raspberry Pi, which routes packets over the shared I2C bus to our motor and sensor Picos on the bench."*

---

### Slide 5: Details of Work — Implementation & Safety
- **Headline:** Technical Deep-Dive: Mailboxes, Actuation & Safety
- **Key Bullet Points:**
  - **Deterministic 64-Byte Mailboxes:** Fixed transaction size prevents RP2040 FIFO underflow; ISR routines only copy memory buffers while parsing happens in main loops.
  - **Fail-Safe Actuation (Sail & Rudder):** Supports `ABSOLUTE` angles, incremental `STEP` jogs, and immediate `STOP`; commands require verified encoder zero-references and matching session IDs.
  - **Hardware RC Override:** Autonomous control yields instantly and completely to the pilot whenever the RC receiver mode pulse exceeds 1500 µs.
  - **Rigorous Verification:** 106 unit tests and 11 end-to-end scenario suites (33 checks) passing, plus native GCC compilation to RP2040 and RP2350 (Pico 2) `.uf2` binaries.
- **Speaker Script:**
  > *"Looking closer at the implementation: our 64-byte I2C mailbox protocol guarantees that the RP2040 never stalls the bus. Movement commands are correlated with session tokens so network drops never replay stale motions. Most importantly, safety is hardware-enforced: if the manual RC mode pin goes high, autonomous motor commands are immediately preempted."*

---

### Slide 6: Next Work — Power Architecture & I2C Stress Testing
- **Headline:** Next Steps: Power Delivery & Bus Robustness
- **Key Bullet Points:**
  - **Power System Integration:**
    - Dual isolated power rails: separate motor surge supply from clean logic power for the Pi and microcontrollers.
    - Power board watchdog integration for brownout detection and automatic rail recovery.
  - **I2C Bus Electrical & Stress Testing:**
    - Oscilloscope characterization of SCL/SDA rise times and pull-up impedance across operating temperatures.
    - High-throughput multi-node bus saturation tests under simultaneous motor PWM electrical noise.
  - **Actuator Zero Calibration & Water Trials:** Calibrating physical winch travel limits before vessel hull deployment.
- **Speaker Script:**
  > *"Our immediate next focus is power reliability and bus stress testing. We are isolating motor power rails from our logic supplies to prevent brownouts, integrating our power board watchdog, and putting the I2C bus under heavy packet stress while running motors under load to verify noise immunity before water trials."*
