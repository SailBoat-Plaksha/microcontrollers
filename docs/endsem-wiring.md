# End-sem wiring and bring-up

The shore station is the laptop, a USB-connected Pico, and a REYAX RYLR998. The laptop serves the dashboard at http://127.0.0.1:8080. The boat station is the Pi Zero W at `arsem0.local`, its own UART-connected RYLR998, a sensor Pico, and a motor Pico. This build provides monitoring, logging, and operator commands. The demonstrations below exercise those functions.

```text
Laptop browser → laptop groundstation → USB → ground Pico → UART0 → ground RYLR998
                                                                       ⇅ LoRa
Boat Pi Zero W ↔ UART1 (/dev/ttyS0) ↔ boat RYLR998
       │
       └─ I²C1, 100 kHz ─┬─ motor Pico  0x08 → H-bridge → sail and rudder
                          ├─ sensor Pico 0x0A ← GPS UART, → microSD SPI
                          └─ LSM9DS1 on sensor board, 0x6B + 0x1E
```

The radios carry complete MAVLink 2 frames encoded in Base64 for the modem AT interface. Each daughter-board mailbox carries one raw frame padded to 64 bytes. GPS-to-Pico uses NMEA, the IMU uses register reads, and the card uses SPI. The Pi is the only controller on the shared I²C wires. GPS and IMU frames on the card use the same dialect as the dashboard.

## Bench wiring

Power down before moving wires. The tables give GPIO names **and physical header pin numbers** for the standard 40-pin Pico and Pi Zero headers. They describe the firmware build. Verify continuity from each named signal to the matching driver or peripheral pin on an assembled PCB. The project schematics label a TB6612FNG, a GPS breakout and an LSM9DS1, but do not establish the connector order on the hardware in hand. [Project electronics](https://github.com/SailBoat-Plaksha/electronics/tree/1aaf1be) · [Pico pinout](https://datasheets.raspberrypi.com/pico/Pico-R3-A4-Pinout.pdf)

### Identify the boards from the bench photo

| In the photo | Board and firmware |
|---|---|
| Large perfboard on the left with the red **TB6612FNG** breakout | Motor daughter board. Use `dist/endsem/motor-pico.uf2`. With USB pointing up as pictured, Pico pin 1 (GP0) is at the top of the left row. |
| Large perfboard on the right with the black **LSM9DS1 9-DOF** breakout | Sensor daughter board. Use `dist/endsem/sensor-pico-i2c-gp4-gp5-gps-gp17.uf2` for the I²C and GPS bench wiring below. |
| Small perfboard in the middle with the ceramic antenna marked **PA1616D** | Adafruit Ultimate GPS Breakout v3 on a separate carrier. Trace the carrier header to the labeled GPS pads for TX, VIN and GND. |
| Loose blue board below the GPS, marked **HW-125** | Regulated SPI microSD adapter. Follow the labels beside the six-pin header, checking the back of the module if needed. |
| Board with its power light on at the bottom | Boat Pi Zero W, `arsem0.local`. |

Both daughter boards pictured carry original Raspberry Pi Pico boards (RP2040). Leave the sensor board’s two blank connectors unused. Use the labeled pads and a meter to check connections with power disconnected. The sensor bench uses Pico GP4 and GP5, with the LSM9DS1 on the same bus once connected. [Pico mechanical pinout](https://datasheets.raspberrypi.com/pico/Pico-R3-A4-Pinout.pdf)

### Shore radio

| Ground Pico | Ground RYLR998 |
|---|---|
| GP0 TX, pin 1 | RXD |
| GP1 RX, pin 2 | TXD |
| 3V3 OUT, pin 36 | VDD |
| GND, pin 3 | GND |

Use a data-capable USB cable from laptop to Pico and fit the modem antenna before transmitting. Use 3.3 V logic and a supply with enough current for radio transmit peaks. [Radio specifications](https://reyax.com/products/rylr998)

### Boat Pi, radio and shared sensor bus

| Pi Zero W header | Connect to |
|---|---|
| GPIO14 TXD1, pin 8 | Boat RYLR998 RXD |
| GPIO15 RXD1, pin 10 | Boat RYLR998 TXD |
| 3V3, pin 1 or 17 | Boat radio VDD, subject to available 3.3 V rail current |
| GND, e.g. pin 6 | Boat radio GND and common boat logic ground |
| GPIO2 SDA1, pin 3 | Motor Pico GP0 pin 1 (default), sensor Pico GP4 pin 6 (bench), and IMU SDA |
| GPIO3 SCL1, pin 5 | Motor Pico GP1 pin 2 (default), sensor Pico GP5 pin 7 (bench), and IMU SCL |
| Common boat ground | GND on both Picos, IMU, GPS, SD breakout, motor driver and encoders |

Use 3.3 V pull-ups on SDA/SCL. Account for pull-ups already on the Pi and breakouts before adding resistors. For the bench, each boat Pico can have its own USB power and the Pi its normal 5 V power input. Join their grounds. Keep independently powered regulator outputs separate. Use exactly one supply path per breakout. The shore and boat sides communicate wirelessly and need no ground wire between them.

### Sensor daughter board

| Sensor-board connection | Peripheral pin / purpose |
|---|---|
| GP17 UART0 RX, pin 22 | GPS TX, 9600 baud, 8N1 |
| UART0 TX disabled in the bench image | GPS RX may be left disconnected |
| 3V3 OUT pin 36 and GND | GPS VIN and GND on the Adafruit UART breakout |
| GP12 SPI1 RX, pin 16 | microSD DO / MISO |
| GP13, pin 17 | microSD CS / SS |
| GP14 SPI1 SCK, pin 19 | microSD SCK / CLK |
| GP15 SPI1 TX, pin 20 | microSD DI / MOSI |
| HW-125 VCC and GND | For the HW-125 version with an AMS1117-3.3 regulator and 74LVC125A buffer, use regulated **5 V on VCC** and common GND. When the sensor Pico is USB-powered, Pico **VBUS pin 40** can supply the adapter. Check the regulator and buffer markings or the adapter's documentation before wiring. Keep the SPI signals at **3.3 V logic**. |
| IMU SDA and SCL | Shared Pi bus in the previous table |
| IMU supply and GND | Use the breakout's specified input and 3.3 V I²C levels. Configure both devices for I²C mode and check the address straps. |

The UART0 bench image disables SD logging. The microSD rows apply to the SD-enabled build.

The config expects LSM9DS1 accelerometer/gyro at `0x6B` and magnetometer at `0x1E`. Alternate straps use `0x6A` and/or `0x1C`. Match `endsem.toml` to the actual straps. The sensor Pico reads GPS directly, publishes position or no-fix, and requests an IMU acquisition from the Pi every ten seconds. This lets the SD logger run without an open browser. [IMU wiring and addressing](sensor-board.md) · [GPS breakout pinout](https://learn.adafruit.com/adafruit-ultimate-gps/pinouts) · [HW-125 power and SPI reference](https://www.circuitstate.com/tutorials/interfacing-catalex-micro-sd-card-module-with-arduino/)

If continuity shows a different I²C or GPS UART pin assignment, configure `SENSOR_I2C`, `SENSOR_I2C_SDA_PIN`, `SENSOR_I2C_SCL_PIN`, `SENSOR_GPS_UART`, `SENSOR_GPS_UART_TX_PIN` and `SENSOR_GPS_UART_RX_PIN` to match the board.

### Motor daughter board

The firmware drives **two brushed DC gearmotors with quadrature feedback** using a TB6612FNG-style dual H-bridge. A three-wire hobby servo would require different drive firmware and wiring.

| Motor Pico | Destination |
|---|---|
| GP9 pin 12 | STBY, high enables driver |
| GP10 pin 14 / GP12 pin 16 / GP11 pin 15 | Sail channel PWMA / AIN1 / AIN2 |
| GP15 pin 20 / GP13 pin 17 / GP14 pin 19 | Rudder channel PWMB / BIN1 / BIN2 |
| GP2 pin 4 / GP3 pin 5 | Sail quadrature encoder A / B |
| GP4 pin 6 / GP5 pin 7 | Rudder quadrature encoder A / B |
| GP18 pin 24 / GP19 pin 25 / GP21 pin 27 | Optional RC receiver rudder / sail / mode signals |
| 3V3 / GND | Driver logic VCC / GND for the TB6612FNG |
| Driver AO1/AO2 and BO1/BO2 | Sail motor and rudder motor leads, respectively |
| Driver VM and power GND | Separate motor supply matched to the motors, driver and stall current |

Encoder and receiver signal highs must suit 3.3 V Pico GPIO. Verify encoder supply and output type from its model before connecting it. A 5 V push-pull encoder needs level conversion. Confirm each quadrature pair and polarity with motor power disconnected. Leave VM disconnected for the communications demonstration. The motor UF2s ship with both position-reference flags off. Motor status and pings work in this state. To enable MAVLink angle moves, measure both encoders, establish mechanical zero at boot, verify travel and direction, and rebuild with that actuator's measured settings. Incremental encoder counts restart on reboot. [Calibration options and build example](../boat/mcu/motor-mcu/README.md)

## Flash and start

1. **Flash each daughter Pico.** Read the model marking. Hold BOOTSEL while connecting USB and copy the matching UF2 from `dist/endsem/` onto the mounted boot drive. For the RP2040 bench wiring above, use `sensor-pico-i2c-gp4-gp5-gps-gp17.uf2` and `motor-pico.uf2`. For other boards or pin assignments, match the build options to the wired GPIOs. Fit a FAT32 microSD card for an SD-enabled build.
2. **Prepare the shore LoRa Pico.** Install the [MicroPython firmware for the exact Pico model](https://micropython.org/download/) if needed. From the repository root, with the shore LoRa Pico attached by USB, run the commands below. Replace `/dev/ttyACM0` with the enumerated port. Install the dependencies with `python3 -m venv .venv` and `.venv/bin/pip install -e '.[groundstation]' mpremote` on a fresh laptop.

   ```bash
   .venv/bin/mpremote connect /dev/ttyACM0 fs cp ground/ground-gateway/bridge.py ground/ground-gateway/config.py ground/ground-gateway/main.py :
   ```

   Power-cycle the shore LoRa Pico, then verify its modem from the laptop.

   ```bash
   .venv/bin/python -m groundstation.modem_check --port /dev/ttyACM0
   ```

3. **Start the Pi.** The matching release is staged on the boat station. Run this in a terminal after connecting the hardware. The process runs in the foreground. This release uses the existing Pi virtual environment.

   ```bash
   ssh -t arsem@arsem0.local 'cd ~/endsem-releases/build-f7BAI4zR/arsem-pi; and ~/arsem-pi/.venv/bin/python -m onboard.boat_brain --config endsem.toml --port /dev/ttyS0 --baud 115200'
   ```

   For an independent Pi/IMU check, stop the boat process and run `~/arsem-pi/.venv/bin/python -m onboard.imu_check --config endsem.toml` in that release directory. Restart the boat process afterward. The Pi's UART and I²C pin mux and user permissions were checked over SSH with hardware disconnected.

4. **Open the laptop dashboard.** From the repo root run `.venv/bin/boat-groundstation` if the server is stopped. Browse to http://127.0.0.1:8080. Select **LoRa · Pico USB UART0 (AT bridge)** and the actual ground Pico serial port. Use ground modem address **2**, boat address **1**, network **18**, UART **115200** and RF parameters **9,7,1,12** at both ends. Blank frequency retains each modem's stored frequency. Verify the bands match, or set the same approved operating frequency in the GUI and with `--band-hz` on the Pi.

## Bring-up order and pass criteria

| Order | Check | Evidence |
|---|---|---|
| 1 | Ground Pico USB + modem | Local AT check returns modem settings. This exercises the ground UART. |
| 2 | Boat modem + Pi | A dashboard ping gets a reply from Pi `1/1`. This exercises both directions over RF. |
| 3 | Sensor and motor Picos | Dashboard receives independent node health from sensor `1/159` and motor `1/154`. |
| 4 | IMU | **Read IMU** succeeds directly, then **Read via Sensor Pico** returns valid fields. Tilt the board and check that acceleration changes. |
| 5 | GPS | A GGA sentence without a fix shows **no fix**. A fix outdoors shows coordinates and satellite count. Check the receive age continues resetting. |
| 6 | SD | Sensor health shows **SD mounted** with no loss flag. After powering down, read `SENSOR.BIN` from the card using `python3 scripts/read_sensor_log.py /path/to/SENSOR.BIN`. Look for `GPS_RAW_INT` and an `IMU_SAMPLE` with status 1 and valid fields. Every written record is synced. Bit 0 of sensor health faults means storage offline and bit 1 records log loss since boot, bit 2 means no valid GPS sentence for 3 s. |
| 7 | Actuator | With motor power off, confirm feedback while turning the encoder by hand. After reference calibration and mechanical checks, exercise one actuator at a time and confirm measured position, result, and STOP. |

## Rebuild

With Pico SDK 2.2.0, CMake, Ninja, the Arm toolchain and picotool installed, set `PICO_SDK_PATH`, then run from the repository root. Select `board=pico2` to build RP2350 images. The sensor build fetches pinned revisions of minmea and the SD/FatFs driver. Fresh builds require Git access to those repositories.

```bash
board=pico
cmake -S boat/mcu/sensor-mcu -B build/sensor-$board -G Ninja -DPICO_BOARD=$board
cmake --build build/sensor-$board
cmake -S boat/mcu/Servo-Chip -B build/motor-$board -G Ninja -DPICO_BOARD=$board -DBOAT_MIDSEM_DEMO=ON
cmake --build build/motor-$board
python3 scripts/build_pi_bundle.py
```

The images appear as `sensor_mcu.uf2` and `Servo-Chip.uf2` in their build directories. The Pi archive contains both the direct-IMU config and the two-board `endsem.toml`. For a replacement Pi, extract it in a new directory, create a Python environment, install `requirements.txt`, and start the boat brain with `--config endsem.toml`.

The sensor command above builds the default GP0/GP1 variant. For the GP4/GP5 sensor bench wiring in this guide, use the [sensor README's alternate build](../boat/mcu/sensor-mcu/README.md#pico-sdk-build).
