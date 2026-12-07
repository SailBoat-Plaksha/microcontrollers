# ARSEM packet links

For the two-daughter-board build, see the [end-sem wiring, firmware and bring-up guide](docs/endsem-wiring.md).

For the connected Pi Zero + LSM9DS1 (`0x1E`, `0x6B`), see the
[copy-and-run quickstart](docs/pi-zero-quickstart.md). Generate the Pi-only
archive with `python3 scripts/build_pi_bundle.py`; run its IMU diagnostic before
starting the boat brain and connecting the laptop groundstation.

## Codebase Architecture & Directory Structure

To keep the codebase clean and logically organized, code is partitioned by deployment target:

- **`ground/`** — All laptop-bound and shore-side code:
  - [`groundstation/`](ground/groundstation/): Laptop NiceGUI dashboard, interactive CLI, state store, modem checker, and transports.
  - [`ground-gateway/`](ground/ground-gateway/): MicroPython transparent USB CDC <-> UART0 AT bridge running on the ground Pico.
  - [`Base-Station-LoRA/`](ground/Base-Station-LoRA/): Previous MicroPython base station LoRa gateway.
- **`boat/`** — All boat-bound code:
  - **`boat/pi/`** — The brain (Raspberry Pi):
    - [`onboard/`](boat/pi/onboard/): Sole-controller I2C bus router, direct radio service, LSM9DS1 IMU driver, on-demand sensor broker, and SSH bridge.
    - [`Master/`](boat/pi/Master/): Previous Raspberry Pi 5 router routing frames between LoRa and actuator USB links.
    - [`Remote-Station-LoRA/`](boat/pi/Remote-Station-LoRA/): Previous direct Raspberry Pi LoRa transceiver (`LoRA-transmit-receive.py`).
  - **`boat/mcu/`** — Microcontrollers (MCUs):
    - [`motor-mcu/`](boat/mcu/motor-mcu/): RP2040 motor adapter, 64-byte mailbox driver, and host test harness.
    - [`comms-mcu/`](boat/mcu/comms-mcu/): RP2040 comms relay firmware bridging LoRa modem UART and shared I2C.
    - [`sensor-mcu/`](boat/mcu/sensor-mcu/): RP2040 sensor node firmware for shared I2C telemetry mailbox.
    - [`Servo-Chip/`](boat/mcu/Servo-Chip/): Motor controller firmware, RC pulse capture/override, PWM, encoder loops, and legacy JSON/serial.
    - [`Remote-Station-LoRA/`](boat/mcu/Remote-Station-LoRA/): Previous remote station comms Pico C SDK firmware.
    - [`Power-Board-Watchdog/`](boat/mcu/Power-Board-Watchdog/): Power board watchdog MCU firmware (PlatformIO / AVR).
- **`protocol/`** — Shared communication contract and dialect definitions:
  - `arsem.xml` MAVLink definitions, `codec.py`, `mailbox.h`, minimal C parser, and generated C/Python bindings.
- **`tests/`** and **`scenarios/`** — Host verification suites and end-to-end integration scenarios.

---

## Python setup with uv

The repository root is the shared Python project. Optional dependency groups
keep the laptop UI and Raspberry Pi I2C dependency separate:

```sh
# Laptop ground station (NiceGUI + USB UART)
uv sync --extra groundstation
uv run --extra groundstation python -m groundstation.app

# Raspberry Pi service (SMBus/I2C + USB/UART)
uv sync --extra onboard
uv run --extra onboard python -m onboard.boat_brain --port /dev/ttyS0 --baud 115200

# Host tests (no physical ports or I2C devices are opened)
uv run --extra groundstation --extra onboard python -m unittest discover -s tests -v
uv run --extra groundstation --extra onboard python -m unittest discover -s ground/groundstation/tests -v
python3 -m scenarios.run
```

`uv.lock` pins the resolved runtime dependencies. The motor bench helper under
`tests/i2c_sail_motor_test/` has its own small uv project and lock file because
it also installs `pymavlink` for dialect generation.

The current bench path is laptop USB-UART → LoRa → boat LoRa → Pi UART1
(`/dev/ttyS0`) → Pi router → shared I2C → motor Pico. The laptop and Pi each
talk directly to their RYLR998 modem. `boat/radio.py` wraps MAVLink 2 frames in
Base64 for the modem's `AT+SEND` interface and recovers them from `+RCV`.
The Pi and motor Pico exchange raw MAVLink in 64-byte I2C mailboxes.
`protocol/arsem.xml` defines the boat messages. See [direct radio setup](docs/direct-radio.md)
for Pi UART1 setup and wiring, and [software changes](docs/software-changes.md)
for the full change walkthrough and existing motor-code integration.

For the LSM9DS1 sensor board and on-demand IMU readings, see
[sensor board setup](docs/sensor-board.md). The Pi remains the only I2C
controller and can pass requested data between peripheral mailboxes.

Older LoRa gateway variants remain available: `boat/mcu/Remote-Station-LoRA/main.c` for a Pico,
and `boat/pi/Remote-Station-LoRA/LoRA-transmit-receive.py` for a Pi connected directly
to the modem. `ground/Base-Station-LoRA/main.py` is a MicroPython gateway with raw
MAVLink on UART0 (GP0/GP1) and the LoRa modem on UART1 (GP4/GP5). Use one
gateway variant on a given link.

Run host packet-link tests with `python -m unittest discover -s tests -v`.
They test frame identity, fragmentation, CRC rejection, LoRa encoding,
Python/C compatibility, and actuator command checks without radio hardware.
See `evidence/README.md` for presentation images and the remaining hardware
checks.

For current boat midsem setup, software checks, and separately labeled Pi and
firmware steps, see [`docs/runbook.md`](docs/runbook.md).
