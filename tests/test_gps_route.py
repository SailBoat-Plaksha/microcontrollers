import unittest
from boat.client import RawFrameEvent
from groundstation.state import GroundStationState
from onboard import BoatRouter, ServiceConfig, SimulatedBus
from protocol import codec


class GpsRoute(unittest.TestCase):
    def test_sensor_to_ground(self):
        fields = {name: 0 for _, name in codec.MESSAGES[24]["fields"]}
        fields.update(fix_type=2, lat=-332233445, lon=772233445, satellites_visible=8)
        frame = codec.encode("GPS_RAW_INT", fields, system=1, component=159)
        bus = SimulatedBus(present=(10,))
        output = []
        router = BoatRouter(bus, ServiceConfig(sensor_enabled=True, motor_enabled=False,
                                              comms_enabled=False), on_frame=output.append)
        bus.inject_frame(10, frame)
        router.step()
        self.assertIn(frame, output)
        _, length, encoded = codec.radio_command(frame, 2).strip().split(b",")
        received, _, _ = codec.radio_receive(b"+RCV=1," + length + b"," + encoded + b",-66,9")
        state = GroundStationState()
        state.enqueue(RawFrameEvent(received, "test radio", "in"))
        state.drain()
        self.assertEqual(state.gps[1], fields)
