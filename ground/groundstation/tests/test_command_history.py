import time
import unittest
from unittest import mock

from boat.client import MotorReport, NodeHealthReport, RequestOutcome, RequestTicket
from groundstation.state import GroundStationState

SESSION = 0x1234
MOTOR, ROUTER = (1, 154), (1, 1)


def outcome(request_id, state, result=0, source=MOTOR, session=SESSION):
    return RequestOutcome(session, request_id, 7, request_id, result, state, 255, 190, source)


class CommandHistoryTests(unittest.TestCase):
    def setUp(self):
        self.state = GroundStationState()

    def send(self, request_id, kind="forward", actuator=1, degrees=15.0):
        return self.state.record_command(RequestTicket(request_id, SESSION), actuator, kind, degrees)

    def apply(self, *events):
        for event in events:
            self.state._apply(time.monotonic(), event)

    def latest(self):
        return self.state.command_history(1)[0]

    def test_forward_move_completes(self):
        self.send(1)
        self.assertEqual(self.latest().state, "SENT")
        self.apply(outcome(1, 1), outcome(1, 2), outcome(1, 3))
        record = self.latest()
        self.assertEqual((record.state, record.done, record.success), ("RUNNING", False, None))
        self.apply(outcome(1, 4, result=1))
        record = self.latest()
        self.assertEqual((record.state, record.result, record.done, record.success),
                         ("COMPLETED", "COMPLETED", True, True))

    def test_backward_move_on_rudder_completes(self):
        self.send(2, kind="backward", actuator=2)
        self.apply(outcome(2, 1), outcome(2, 4, result=1))
        record = self.latest()
        self.assertEqual((record.kind, record.actuator, record.success), ("backward", 2, True))

    def test_motor_rejection_fails_with_reason(self):
        self.send(3, kind="absolute", degrees=200)
        self.apply(outcome(3, 1), outcome(3, 6, result=3))
        record = self.latest()
        self.assertEqual((record.state, record.result, record.success), ("REJECTED", "INVALID", False))
        self.assertEqual(record.reason, "invalid request")

    def test_router_rejection_is_labelled(self):
        self.send(4)
        self.apply(outcome(4, 6, result=2, source=ROUTER))
        record = self.latest()
        self.assertFalse(record.success)
        self.assertTrue(record.reason.startswith("Router: denied"))

    def test_stop_succeeds_when_stopped(self):
        self.send(5, kind="stop", degrees=0)
        self.apply(outcome(5, 1), outcome(5, 5))
        self.assertTrue(self.latest().success)

    def test_move_that_ends_stopped_is_a_failure(self):
        self.send(6)
        self.apply(outcome(6, 5, result=4))
        self.assertFalse(self.latest().success)

    def test_outcome_before_record_is_replayed(self):
        self.apply(outcome(7, 1), outcome(7, 4, result=1))
        self.send(7)
        self.assertTrue(self.latest().success)

    def test_other_session_is_ignored(self):
        self.send(8)
        self.apply(outcome(8, 4, result=1, session=SESSION + 1))
        self.assertEqual(self.latest().state, "SENT")

    def test_no_terminal_result_times_out(self):
        self.send(9)
        later = time.monotonic() + 16
        with mock.patch("groundstation.state.time.monotonic", return_value=later):
            record = self.latest()
        self.assertEqual((record.state, record.done, record.success), ("TIMEOUT", True, False))

    def test_send_failure_is_recorded(self):
        self.state.record_send_failure(1, "forward", 15.0, "motor is busy")
        record = self.latest()
        self.assertEqual((record.state, record.reason, record.success), ("SEND_FAILED", "motor is busy", False))

    def test_history_is_newest_first_and_bounded(self):
        for request_id in range(1, 61):
            self.send(request_id)
        history = self.state.command_history(100)
        self.assertEqual(len(history), 50)
        self.assertEqual(history[0].request_id, 60)

    def test_actuator_commandable_again_after_rejected_command(self):
        now = time.monotonic()
        self.state.transport = None
        self.state.connected = True
        self.apply(NodeHealthReport(1, 1, 0, 0, 0, 0, 1, MOTOR),
                   MotorReport(1, 1, 0, 0, 0, 0, 2, 3, 3, 0, now, MOTOR))  # last result INVALID
        self.state.feedback_valid = True
        self.assertTrue(self.state.can_move_actuator(2))


if __name__ == "__main__":
    unittest.main()
