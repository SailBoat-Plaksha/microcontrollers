# Pi Zero + LSM9DS1 + groundstation startup

This setup uses the Pi-connected RYLR998 modem and direct LSM9DS1 reads at
`0x6B` (accelerometer/gyro) and `0x1E` (magnetometer). A Sensor Pico and Comms
Pico are not required. Motor control requires the motor Pico mailbox at `0x08`
with working feedback; Pi ping and IMU reads work when that Pico is absent.

## Copy from this laptop

From `/home/rgcodes/Robotics/microcontrollers`:

```sh
python3 scripts/build_pi_bundle.py
scp dist/arsem-pi.tar.gz dist/arsem-pi.tar.gz.sha256 YOUR_PI_USER@YOUR_PI_HOST:~/
```

Replace `YOUR_PI_USER@YOUR_PI_HOST` with your actual SSH destination. Copy only
these two files. The archive contains `boat/`, `onboard/`, the codec and both
required dialect XML files, `requirements.txt`, this README, and `onboard.toml`
with the LSM9DS1 enabled. It does not contain the GUI, firmware, build caches,
or this laptop's virtualenv. Regenerate it after subsequent code changes.

## Install on the Pi

Use Python 3.10 or later (`python3 --version`); Python 3.11+ is preferred.
For older Python, use a Raspberry Pi OS version with a supported Python.
These commands use ordinary Python/venv/pip and do not require uv on a Pi Zero.
Stop any existing onboard service before updating or running diagnostics.

```sh
cd ~
sha256sum -c arsem-pi.tar.gz.sha256
tar -xzf arsem-pi.tar.gz
sudo apt-get update
sudo apt-get install -y python3-venv python3-pip i2c-tools
sudo usermod -aG i2c,dialout "$USER"
```

Log out and SSH back in so the group changes take effect. Then:

```sh
cd ~/arsem-pi
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m onboard.imu_check --config onboard.toml
```

The diagnostic verifies both WHO_AM_I values, writes and reads back the driver
configuration, and waits at most two seconds for all three field groups. It
prints `PASS` only after acceleration, gyro and magnetic data have been read.
It shares the service's I2C lock and must be run with the boat brain stopped.
An address scan alone does not establish identity or usable measurements.

## UART and radio settings

Keep the already-working I2C wiring. Configure bus 1 at 100 kHz using this
line under an applicable section such as `[all]` in
`/boot/firmware/config.txt` (older images: `/boot/config.txt`):

```ini
[all]
dtparam=i2c_arm=on,i2c_arm_baudrate=100000
```

The modem UART must be enabled and its Linux login console disabled. In
`sudo raspi-config`, choose **Interface Options → Serial Port**, answer **No**
to a login shell, and **Yes** to serial hardware. Reboot after OS configuration
changes. See [Raspberry Pi UART documentation](https://www.raspberrypi.com/documentation/computers/configuration.html#configure-uarts).

The launcher defaults to UART1 `/dev/ttyS0`, which must actually be routed to
GPIO14 TX / pin 8 and GPIO15 RX / pin 10. Cross TX to modem RX and RX to modem
TX, with common ground and 3.3 V UART logic. The enabled header UART varies
by Pi model/configuration; check before choosing a device:

```sh
ls -l /dev/serial* /dev/ttyS0 /dev/ttyAMA0
pinctrl get 14 15
```

On older images, use `raspi-gpio get 14 15` if `pinctrl` is unavailable. Use
`--port /dev/serial0` when the primary header UART is the intended modem, or
`--port /dev/ttyUSB0` for a USB UART. The command opens the port supplied; it
does not change pin mappings. For an intentionally selected UART1 configuration,
see `docs/direct-radio.md` in the full repository.

Both radios must share the same band frequency, network and RF parameters.
The software sets these defaults:

| Setting | Pi | Groundstation |
| --- | --- | --- |
| Local modem address | 1 | 2 |
| Peer modem address | 2 | 1 |
| Network ID | 18 | 18 |
| RF parameters | `9,7,1,12` | `9,7,1,12` |
| UART baud | 115200 | 115200 |

Omitting a frequency leaves the radio's stored band unchanged. If their stored
bands differ, set the same verified module/site frequency on both ends: Pi
`--band-hz FREQUENCY_HZ` and the GUI's **Band frequency Hz** field. Do not
assume a frequency solely from the software defaults.

For a Pi copy made before the RF-default correction, add
`--parameter 9,7,1,12` to the boat-brain command and set the GUI RF parameters
to the same value. The former `10,7,1,12` setting exceeds the RYLR998's SF limit
at 125 kHz. Refresh `boat/radio.py` and `boat/pi/onboard/__main__.py` for corrected
defaults, host-side validation, and exact rejected-setup-command errors.

## Run the Pi boat brain

```sh
cd ~/arsem-pi
.venv/bin/python -m onboard.boat_brain \
  --config onboard.toml --port /dev/ttyS0 --baud 115200
```

Substitute the actual UART port established above. Expected startup includes
`onboard service started` and `direct radio connected` after modem setup is
acknowledged. Keep this terminal running. Ctrl+C stops the process. Do not run
`serve`, `bridge`, or the IMU diagnostic beside it. Restart explicitly after
a radio failure; uncertain movement commands are never replayed automatically.

If only the IMU is connected, start with `--imu-only`:

```sh
.venv/bin/python -m onboard.boat_brain --config onboard.toml \
  --port /dev/ttyS0 --baud 115200 --parameter 9,7,1,12 --imu-only
```

This enables the direct LSM9DS1 and disables all motor, comms and Sensor Pico
mailbox reads/writes, so there are no missing-motor `0x08` errors. The Pi logs
accepted IMU requests and acquired samples; actual sensor errors remain visible.
Use **Ping all nodes** and **Read IMU** on the laptop. A returned `OK` sample
from `1/1` verifies the command-and-measurement round trip. Local AT `+OK`
alone is not RF proof. LSM9DS1 reads happen on request, not as a continuous stream.

For the flat Pi layout already deployed at `~/arsem-pi`, stop the service and
copy these source files into its existing `onboard/` directory, preserving the
filenames. No archive or reinstall is needed:

| Laptop source | Pi destination |
| --- | --- |
| `boat/pi/onboard/config.py` | `~/arsem-pi/onboard/config.py` |
| `boat/pi/onboard/router.py` | `~/arsem-pi/onboard/router.py` |
| `boat/pi/onboard/__main__.py` | `~/arsem-pi/onboard/__main__.py` |

The `--imu-only` flag supplies these overrides even when using an older
`onboard.toml`. Omit the flag to restore the configured normal motor service.

## Run the groundstation here

From the full repository on the laptop:

```sh
cd /home/rgcodes/Robotics/microcontrollers
uv sync --extra groundstation
uv run --extra groundstation boat-groundstation
```

Open `http://127.0.0.1:8080`.

1. Choose **LoRa · Pico USB UART0 (AT bridge)** for the existing transparent
   Pico adapter (`/dev/ttyACM0`), or **LoRa · direct USB UART** for a USB UART
   dongle (`/dev/ttyUSB0`). Use the actual enumerated device.
2. Set 115200 baud. Expand **Direct radio settings** and confirm the values in
   the table above, including matching band frequencies on both modems.
3. **Check LoRa modem AT health** checks the attached ground modem. Then
   **Connect** and **Ping all nodes**. A returned Pi `1/1` ping establishes a
   bidirectional packet exchange with the Pi; a local `+OK` alone does not.
4. Click **Read IMU** for the direct Pi sensor. Expect a correlated `OK` reply
   with source `1/1`, Pi acquisition owner, sample age and validity bits.
   `0x07` means all nine axes are valid; partial masks identify unavailable
   groups. **Read via Sensor Pico** requires an enabled/flashed Pico at `0x0A`;
   it is not the button for a sensor connected straight to the Pi.
5. Test movement only after the motor node has fresh valid feedback/status.
   STOP, sent, running and completed remain distinct observations.

For Linux serial permission errors, add your laptop user to the device's
serial-access group (commonly `dialout` or `uucp`) and log in again. Do not run
two programs against the same modem port. Close the GUI connection before
opening the CLI or standalone modem checker.

For the interactive CLI instead of the GUI:

```sh
uv run --extra groundstation boat-groundstation-cli --lora /dev/ttyACM0 --baud 115200
# Use /dev/ttyUSB0 above for a direct USB UART dongle.
# At boat> enter these separately:
ping
imu direct
status
quit
```

The IMU driver uses the identity, scaling and register layout in the
[ST LSM9DS1 datasheet](https://www.st.com/resource/en/datasheet/lsm9ds1.pdf).
Host tests use fake UART/I2C boundaries and do not prove the physical RF link,
live Pi operation, sensor calibration, heading accuracy, or motor travel.
