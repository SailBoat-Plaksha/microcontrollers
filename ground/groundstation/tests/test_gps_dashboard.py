import unittest

from boat.client import RawFrameEvent, TransportEvent
from groundstation.gps_dashboard import format_gps_value, gps_position, gps_value
from groundstation.state import GroundStationState
from protocol import codec


class GpsDashboardTests(unittest.TestCase):
    def test_position_requires_valid_fix_and_coordinates(self):
        fields = {'lat': 0, 'lon': 0, 'fix_type': 1, 'alt': 0}
        self.assertIsNone(gps_position(fields))
        self.assertIsNone(gps_value(fields, 'alt'))
        fields['fix_type'] = 2
        self.assertEqual(gps_position(fields), (0, 0))
        self.assertEqual(gps_value(fields, 'alt'), 0)
        fields.update(lat=900_000_001, lon=0)
        self.assertIsNone(gps_position(fields))
        fields.update(lat=0, lon=-1_800_000_001)
        self.assertIsNone(gps_position(fields))

    def test_unknowns_leave_chart_gaps_and_real_zero_remains_visible(self):
        fields = {'satellites_visible': 0, 'eph': 65535, 'vel': 0, 'yaw': 36000, 'h_acc': 1200}
        self.assertEqual(format_gps_value(fields, 'satellites_visible'), '0')
        self.assertIsNone(gps_value(fields, 'eph'))
        self.assertEqual(format_gps_value(fields, 'vel'), '0.00 m/s')
        self.assertEqual(gps_value(fields, 'yaw'), 0)
        self.assertEqual(format_gps_value(fields, 'h_acc'), '1.20 m')

    def test_history_accepts_only_inbound_sensor_frames_and_clears_on_disconnect(self):
        state = GroundStationState()
        fields = {name: 0 for _, name in codec.MESSAGES[24]['fields']}
        for source, direction in ((159, 'in'), (1, 'in'), (159, 'out'), (159, 'in')):
            frame = codec.encode('GPS_RAW_INT', fields, system=1, component=source)
            state.enqueue(RawFrameEvent(frame, 'radio', direction))
        state.drain()
        self.assertEqual(len(state.gps_history), 2)
        self.assertEqual(state.gps_history[-1], state.gps)
        state.enqueue(TransportEvent('disconnected', 'test'))
        state.drain()
        self.assertIsNone(state.gps)
        self.assertFalse(state.gps_history)
