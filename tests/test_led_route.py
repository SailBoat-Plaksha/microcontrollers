"""LED_REQUEST routing: ground -> Pi router -> motor/sensor mailbox, LED_STATUS back."""
import unittest

from boat.ids import (COMPONENT_GROUND, COMPONENT_MOTOR, COMPONENT_PI, COMPONENT_SENSOR,
                      SYSTEM_BOAT, SYSTEM_GROUND)
from onboard import BoatRouter, ServiceConfig, SimulatedBus
from protocol import codec

MOTOR_ADDR, SENSOR_ADDR = 0x08, 0x0A


def led_request(component, request_id=1, session=77, action=2, count=3):
    return codec.encode("LED_REQUEST", {
        "ground_session": session, "request_id": request_id, "on_ms": 100, "off_ms": 100,
        "count": count, "target_system": SYSTEM_BOAT, "target_component": component,
        "led": 0, "action": action}, system=SYSTEM_GROUND, component=COMPONENT_GROUND)


def led_status(component, request_id=1, result=0):
    return codec.encode("LED_STATUS", {
        "ground_session": 77, "request_id": request_id, "boot_id": 9, "on_ms": 100,
        "off_ms": 100, "count_remaining": 3, "led": 0, "action": 2, "result": result,
        "target_system": SYSTEM_GROUND, "target_component": COMPONENT_GROUND},
        system=SYSTEM_BOAT, component=component)


class LedRouteTests(unittest.TestCase):
    def router(self, *, motor=True, sensor=True):
        self.bus = SimulatedBus(present=(MOTOR_ADDR, SENSOR_ADDR))
        self.output = []
        return BoatRouter(self.bus, ServiceConfig(motor_enabled=motor, sensor_enabled=sensor,
                                                  comms_enabled=False),
                          on_frame=self.output.append)

    def written(self, address):
        for op in self.bus.operations:
            if op.kind == "write" and op.address == address:
                return codec.decode(self.router_under_test._decode_mailbox(op.data))
        return None

    def run_steps(self, router, n=6):
        for _ in range(n):
            router.step()

    def test_motor_and_sensor_requests_reach_their_mailboxes_from_pi(self):
        router = self.router_under_test = self.router()
        for component, address in ((COMPONENT_MOTOR, MOTOR_ADDR), (COMPONENT_SENSOR, SENSOR_ADDR)):
            original = led_request(component)
            self.assertTrue(router.submit_frame(original))
            self.run_steps(router)
            message = self.written(address)
            self.assertIsNotNone(message, f"no mailbox write to 0x{address:02x}")
            self.assertEqual(message["name"], "LED_REQUEST")
            self.assertEqual((message["system"], message["component"]), (SYSTEM_BOAT, COMPONENT_PI))
            self.assertEqual(message["fields"], codec.decode(original)["fields"])

    def test_disabled_or_unknown_target_answers_no_route(self):
        router = self.router(sensor=False)
        for component in (COMPONENT_SENSOR, 200):
            self.output.clear()
            self.assertFalse(router.submit_frame(led_request(component)))
            reply = codec.decode(self.output[-1])
            self.assertEqual(reply["name"], "LED_STATUS")
            self.assertEqual((reply["system"], reply["component"]), (SYSTEM_BOAT, COMPONENT_PI))
            self.assertEqual((reply["fields"]["result"], reply["fields"]["request_id"]), (2, 1))

    def test_zero_session_is_invalid(self):
        router = self.router()
        self.assertFalse(router.submit_frame(led_request(COMPONENT_MOTOR, session=0)))
        self.assertEqual(codec.decode(self.output[-1])["fields"]["result"], 1)

    def test_led_status_from_both_nodes_is_forwarded_to_ground(self):
        router = self.router()
        for component, address in ((COMPONENT_MOTOR, MOTOR_ADDR), (COMPONENT_SENSOR, SENSOR_ADDR)):
            frame = led_status(component)
            self.bus.inject_frame(address, frame)
            self.run_steps(router, 8)
            self.assertIn(frame, self.output, f"LED_STATUS from {component} not forwarded")


if __name__ == "__main__":
    unittest.main()
