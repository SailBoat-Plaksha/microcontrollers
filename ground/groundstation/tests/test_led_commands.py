import threading
import time
import unittest
from unittest import mock

from boat.client import BoatClient, LedOutcome, RequestTicket
from groundstation.cli import parse_led
from groundstation.state import GroundStationState
from groundstation.transports import SimulationTransport

SESSION = 0x55
MOTOR, SENSOR, ROUTER = (1, 154), (1, 159), (1, 1)


def outcome(request_id, result, *, action=1, remaining=0, source=MOTOR):
    return LedOutcome(SESSION, request_id, 9, 0, 0, remaining, 0, action, result, source)


class LedStateTests(unittest.TestCase):
    def setUp(self):
        self.state = GroundStationState()

    def send(self, request_id, node="motor", action="on", detail=""):
        return self.state.record_led(RequestTicket(request_id, SESSION), node, action, detail)

    def apply(self, *events):
        for event in events:
            self.state._apply(time.monotonic(), event)

    def latest(self):
        return self.state.led_history(1)[0]

    def test_on_accepted_is_done(self):
        self.send(1)
        self.apply(outcome(1, 0))
        r = self.latest()
        self.assertEqual((r.state, r.done, r.success), ("ACCEPTED", True, True))

    def test_finite_blink_waits_for_completed(self):
        self.send(2, action="blink", detail="3× 100/100 ms")
        self.apply(outcome(2, 0, action=2, remaining=3))
        self.assertEqual((self.latest().state, self.latest().done), ("ACCEPTED", False))
        self.apply(outcome(2, 3, action=0))
        r = self.latest()
        self.assertEqual((r.state, r.done, r.success), ("COMPLETED", True, True))

    def test_continuous_blink_done_on_accept(self):
        self.send(3, action="blink")
        self.apply(outcome(3, 0, action=2, remaining=0))
        self.assertTrue(self.latest().done)

    def test_router_no_route_and_node_invalid_fail(self):
        self.send(4, node="sensor")
        self.apply(outcome(4, 2, source=ROUTER))
        self.assertEqual((self.latest().state, self.latest().success), ("NO_ROUTE", False))
        self.assertIn("router", self.latest().reason)
        self.send(5)
        self.apply(outcome(5, 1))
        self.assertEqual((self.latest().state, self.latest().success), ("INVALID", False))

    def test_reply_before_record_and_timeout(self):
        self.apply(outcome(6, 0))
        self.send(6)
        self.assertEqual(self.latest().state, "ACCEPTED")
        self.send(7)
        with mock.patch("groundstation.state.time.monotonic", return_value=time.monotonic() + 6):
            r = self.latest()
        self.assertEqual((r.state, r.success), ("TIMEOUT", False))

    def test_send_failure(self):
        self.state.record_led_failure("motor", "on", "", "Connect a transport first.")
        self.assertEqual(self.latest().state, "SEND_FAILED")


class LedClientSimulationTests(unittest.TestCase):
    def test_motor_blink_completes_and_sensor_on_accepted(self):
        transport = SimulationTransport(response_delay=0.001, telemetry_interval=5)
        client = BoatClient(transport)
        got, done = [], threading.Event()

        def on_event(event):
            if isinstance(event, LedOutcome):
                got.append(event)
                if len(got) == 3:
                    done.set()
        client.subscribe(on_event)
        client.connect()
        try:
            blink = client.set_led("motor", "blink", on_ms=10, off_ms=10, count=2)
            on = client.set_led("sensor", "on")
            self.assertTrue(done.wait(3), got)
        finally:
            client.disconnect()
        by_request = {}
        for event in got:
            by_request.setdefault(event.request_id, []).append(event)
        self.assertEqual([e.result for e in by_request[blink.request_id]], [0, 3])
        self.assertEqual(by_request[blink.request_id][0].source, MOTOR)
        self.assertEqual((by_request[on.request_id][0].result, by_request[on.request_id][0].source), (0, SENSOR))

    def test_client_validates_arguments(self):
        client = BoatClient(SimulationTransport(telemetry_interval=5))
        client.connect()
        try:
            for kwargs in ({"node": "comms", "action": "on"}, {"node": "motor", "action": "flash"},
                           {"node": "motor", "action": "blink", "on_ms": 20000}):
                with self.assertRaises(ValueError):
                    client.set_led(**kwargs)
        finally:
            client.disconnect()


class LedCliTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_led("led motor on".split()), ("motor", "on", {}))
        self.assertEqual(parse_led("led sensor blink 3 100".split()),
                         ("sensor", "blink", {"count": 3, "on_ms": 100, "off_ms": 200}))
        for bad in ("led", "led pi on", "led motor on 3", "led motor blink 1 2 3 4"):
            with self.assertRaises(ValueError):
                parse_led(bad.split())


if __name__ == "__main__":
    unittest.main()
