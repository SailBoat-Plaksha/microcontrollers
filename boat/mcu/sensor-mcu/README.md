# Sensor Pico firmware and host harness

This folder implements the sensor Pico as an I2C **slave**. The Raspberry Pi is the only controller on the shared bus. The Pi also talks directly to the LSM9DS1 AG and magnetometer addresses; the sensor Pico never reads IMU registers and never switches or initiates I2C control.

## Shared bus

| Setting | Default build | Sensor Pico bench wiring |
| --- | --- | --- |
| Bus | I2C0 at 100 kHz | I2C0 at 100 kHz |
| SDA / SCL | GP0 / GP1 | GP4 (pin 6) / GP5 (pin 7) |
| GPS UART and TX / RX at the Pico | UART1, GP4 / GP5 | UART0, TX disabled / GP17 (pin 22) |
| microSD logging | Enabled | Disabled |

The Pi uses its I²C1 controller, GPIO2/GPIO3, with common ground. The sensor Pico responds at `0x0A` (MAVLink component 159) with one unsigned MAVLink 2 frame per 64-byte zero-padded transfer. The Pi addresses the LSM9DS1 directly at `0x6A` or `0x6B` for the accelerometer/gyro and `0x1C` or `0x1E` for the magnetometer.

The schematic shows R1/R2 as 470 kΩ. Treat the pull-ups and bus voltage as unverified: measure SDA/SCL idle voltage and effective pull-up resistance with the actual assembled bus before connecting it. Do not assume those schematic values are working I2C pull-ups.

## Request flow

For an incoming ground `IMU_REQUEST` (source 255/190, path 1, destination Pi 1/1), the Pi forwards a request to this node (source 1/1, destination 1/159). This node queues the same session/request correlation as an `IMU_REQUEST` from 1/159 to Pi 1/1, path 0. It does no sensor acquisition. The Pi returns its `IMU_SAMPLE` to 1/159; this firmware checks source, target, correlation, path, acquisition owner, status, and matching nonzero acquisition/source boot IDs. It zeroes axes whose validity bits are clear, preserves Pi timestamp, sequence, and acquisition boot ID, sets its own source boot ID, adds time spent resident in the Pico, and returns path 1 to ground 255/190.

`max_age_ms == 0` always queues a fresh Pi dependency. A positive maximum age may use only a still-valid cached Pi sample. Duplicate requests with identical payload are served from the cached outcome and do not create a second dependency; changed payload under the same key is rejected. Requests and cached outcomes are bounded and expire. `NODE_HEALTH` reports the drop, reject and timeout counts. When the output queue fills, it can discard telemetry and older periodic IMU traffic to make room for correlated commands and replies. Targeted and broadcast pings are supported.

The public C API also exposes `sensor_node_request_local(node, request_id, timeout_ms, max_age_ms)`. It reserves session 0 for board-local use, queues an equivalent Pi dependency, and routes its result back to Pi 1/1. Ground session 0 is rejected on the mailbox path.

The IRQ callback only stages complete writes and serves bytes from a prepared reply. The main loop parses and advances requests. A STOP finalizes receive and read phases independently so a repeated-start write/read transaction works. Short reads retain the staged reply from byte zero; write-only transactions do not consume it; a complete 64-byte read consumes it; additional bytes are zero, including when the transaction began before a reply was ready. The host callback tests exercise these actual callback sequences.

## Host build and integration harness

Run host tests and build the stdio harness:

```sh
./boat/mcu/sensor-mcu/host/run.sh
```

The executable is written to `${TMPDIR:-/tmp}/sensor-mcu-host/sensor-harness`. Its line protocol is strict: exactly 128 hex digits after `I `, an unsigned decimal absolute time after `T `, or exactly `O`:

```text
I <128 hexadecimal characters>  # inject exactly one 64-byte mailbox write
T <absolute_ms>                  # advance injected clock and run main-loop service
O                                # fetch one queued 64-byte reply as 128 lowercase hex characters
```

`O` reads the prepared mailbox bytes through the actual callback and completes
the transaction with `FINISH`; it does not remove a node queue frame behind
the mailbox transport. `host/run.sh` also runs the stdio regression for
dependency and result frames. The production router/client plus compiled
sensor callback integration scenario is documented in
[`../scenarios/sensor_board.md`](../scenarios/sensor_board.md).

The harness is built from the same public C node API and mailbox callback used by firmware. It can be driven from Python over stdin/stdout and does not require Pico hardware.

## GPS and microSD wiring

| Device | Signal | Pico / supply |
| --- | --- | --- |
| Adafruit Ultimate GPS Breakout v3 | TX → Pico RX | GP17 (pin 22) for the bench image, GP5 for the default build |
| GPS | RX ← Pico TX | Optional. The bench image leaves TX disabled. The default build uses GP4. |
| HW-125 microSD | MISO / CS / SCK / MOSI | GP12 / GP13 / GP14 / GP15, SPI1 |
| HW-125 microSD | VCC / ground | 5 V / common ground |

GPS runs at 9600 baud, 8N1. Builds with GPS TX enabled send configuration for RMC and GGA at 1 Hz. The receive-only bench image uses the breakout's existing output settings. A valid GGA publishes `GPS_RAW_INT`, including a no-fix report when appropriate. Any checksum-valid NMEA sentence refreshes the GPS activity timer. Keep the SD module disconnected for this bench setup.

SD logging runs on core 1 and appends GPS and successful IMU samples to `SENSOR.BIN` on a FAT32 card. The driver initializes SPI at 400 kHz, mode 0, then uses 4 MHz. A missing card leaves storage offline and is retried on core 1. In the sensor Pico's `NODE_HEALTH.fault_flags`, `0x01` means storage offline, `0x02` means a queue overflow or write failure since boot, and `0x04` means no checksum-valid GPS sentence has arrived in three seconds or since startup.

## Pico SDK build

From the repository root, with the official Pico SDK and ARM toolchain installed:

```sh
cmake -S boat/mcu/sensor-mcu -B /tmp/sensor-build -G Ninja -DPICO_BOARD=pico -DPICO_SDK_PATH="$HOME/.pico-sdk/sdk/2.2.0"
cmake --build /tmp/sensor-build
```

For the verified bench wiring, select GP4/GP5 for I²C and UART0 RX on GPIO17, physical pin 22. Enable USB stdio to allow subsequent `picotool` resets over USB.

```sh
cmake -S boat/mcu/sensor-mcu -B /tmp/sensor-gp4-gp5 -G Ninja \
  -DPICO_BOARD=pico -DPICO_SDK_PATH="$HOME/.pico-sdk/sdk/2.2.0" \
  -DSENSOR_I2C=i2c0 -DSENSOR_I2C_SDA_PIN=4 -DSENSOR_I2C_SCL_PIN=5 \
  -DSENSOR_GPS_UART=uart0 -DSENSOR_GPS_UART_TX_PIN=16 -DSENSOR_GPS_UART_RX_PIN=17 \
  -DSENSOR_GPS_UART_TX_ENABLED=OFF -DSENSOR_SD_LOGGING=OFF -DSENSOR_USB_STDIO=ON
cmake --build /tmp/sensor-gp4-gp5
```

Each build writes `sensor_mcu.uf2` in its build directory. With the boat router stopped, copy `scripts/sensor_i2c_bench.py` and `protocol/gen/arsem.py` to the same directory on the Pi and use the Python environment with `smbus2`.

```sh
python3 sensor_i2c_bench.py ping
python3 sensor_i2c_bench.py led blink --count 4
python3 sensor_i2c_bench.py stress --count 200
python3 sensor_i2c_bench.py watch --seconds 12
```

`watch` reports GPS fix versus no fix and the SD mount and log-loss flags. To check persistence, power down, read the card and run `python3 scripts/read_sensor_log.py /path/to/SENSOR.BIN` from the repository root. The optional `imu-loop` bench command replies with a synthetic sample that the Pico can log to the card. Use the normal Pi router with the LSM9DS1 enabled for real IMU data.
