"""Bounded real-driver IMU diagnostic; run before starting the radio service."""

from __future__ import annotations

import argparse
import math
import sys
import time

from .__main__ import _lock_bus
from .bus import SMBus2Adapter
from .config import ServiceConfig
from .lsm9ds1 import LSM9DS1, LSM9DS1Error, SensorNotReady


def check_imu(bus, config, *, timeout_s=2.0, clock=time.monotonic,
              sleep=time.sleep, output=print):
    """Verify identity/configuration and observe all three ready field groups."""
    sensor = LSM9DS1(bus, ag_address=config.lsm9ds1_ag_address,
                     mag_address=config.lsm9ds1_mag_address, clock=clock)
    sensor.initialize()
    output(f"LSM9DS1 identities and configuration OK: AG=0x{sensor.ag_address:02X} "
           f"(WHO_AM_I=0x68), mag=0x{sensor.mag_address:02X} (WHO_AM_I=0x3D)")
    deadline = clock() + timeout_s
    observed = 0
    while clock() < deadline:
        try:
            sample = sensor.read_sample()
        except SensorNotReady:
            sleep(0.02)
            continue
        observed |= sample.valid_fields
        output(f"valid=0x{sample.valid_fields:02X}; accel mg={sample.accel_mg}; "
               f"gyro mrad/s={sample.gyro_mrad_s}; mag mgauss={sample.mag_mgauss}")
        if observed == 7:
            output("PASS: accelerometer, gyroscope and magnetometer produced data. "
                   "This does not test the radio link.")
            return True
        sleep(0.02)
    output(f"FAIL: ready field mask across reads was 0x{observed:02X}; expected 0x07. "
           "Zero tuples in unavailable groups are invalid, not measurements.")
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", help="same TOML configuration as the radio service")
    parser.add_argument("--timeout", type=float, default=2.0,
                        help="maximum data-ready wait in seconds (default: 2)")
    args = parser.parse_args(argv)
    if not math.isfinite(args.timeout) or not 0 < args.timeout <= 30:
        parser.error("--timeout must be positive and at most 30 seconds")
    try:
        config = ServiceConfig.from_toml(args.config) if args.config else ServiceConfig()
        # Use the same ownership lock as the router so diagnostics cannot race it.
        with _lock_bus():
            bus = SMBus2Adapter(config.bus_number)
            try:
                return 0 if check_imu(bus, config, timeout_s=args.timeout) else 1
            finally:
                bus.close()
    except (OSError, RuntimeError, ValueError, LSM9DS1Error) as exc:
        print(f"IMU check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
