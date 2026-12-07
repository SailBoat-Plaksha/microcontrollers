import unittest

from onboard.bus import SimulatedBus
from onboard.config import ServiceConfig
from onboard.imu_check import check_imu
from onboard.lsm9ds1 import SensorIdentityError


class IMUCheckTests(unittest.TestCase):
    def bus(self, *, ready=True):
        return SimulatedBus(present=(), register_map={
            0x6B: {0x0F: 0x68, 0x17: 3 if ready else 0,
                   0x28: b"\x00\x00\x00\x00\x09\x40", 0x18: bytes(6)},
            0x1E: {0x0F: 0x3D, 0x27: 8 if ready else 0, 0x28: bytes(6)},
        })

    def test_real_driver_validates_identity_config_and_all_field_groups(self):
        output = []
        self.assertTrue(check_imu(self.bus(), ServiceConfig(), output=output.append))
        self.assertIn("PASS", output[-1])

    def test_wrong_identity_is_not_accepted_as_a_working_sensor(self):
        bus = self.bus()
        bus.register_map[0x6B][0x0F] = 0
        with self.assertRaises(SensorIdentityError):
            check_imu(bus, ServiceConfig(), output=lambda _: None)

    def test_no_ready_data_is_bounded_and_fails(self):
        now = [0.0]
        def advance(seconds):
            now[0] += seconds
        output = []
        self.assertFalse(check_imu(self.bus(ready=False), ServiceConfig(),
            clock=lambda: now[0], sleep=advance, timeout_s=0.1, output=output.append))
        self.assertIn("FAIL", output[-1])
        self.assertLessEqual(now[0], 0.12)
