"""Thread-safe process-wide client and event state shared by all browser tabs."""
from __future__ import annotations

import dataclasses
import json
import queue
import threading
import time
from collections import deque
from dataclasses import dataclass

from boat.client import (BoatClient, Heartbeat, ImuReading, ImuSample, LedOutcome, MotorReport,
                         NodeHealthReport, PongReply, RawFrameEvent, RequestOutcome, TransportEvent)
from protocol import codec
from boat.ids import SYSTEM_BOAT, COMPONENT_PI


@dataclass
class CommandRecord:
    request_id: int
    actuator: int
    kind: str
    degrees: float
    sent_at: float
    updated_at: float
    state: str
    result: str
    reason: str
    done: bool
    success: bool | None


@dataclass
class LedCommandRecord:
    request_id: int
    node: str                # "motor" | "sensor"
    action: str              # "on" | "off" | "blink"
    detail: str              # e.g. "3× 200/200 ms"
    sent_at: float
    updated_at: float
    state: str               # "SENT","ACCEPTED","COMPLETED","INVALID","NO_ROUTE","TIMEOUT","SEND_FAILED"
    reason: str
    done: bool
    success: bool | None


LED_RESULT_NAMES = {0: "ACCEPTED", 1: "INVALID", 2: "NO_ROUTE", 3: "COMPLETED"}
LED_RESULT_REASONS = {1: "node rejected the request (bad LED, timing or source)",
                      2: "Pi router: target node disabled or unknown"}
LED_TIMEOUT_S = 5.0


class GroundStationState:
    def __init__(self):
        self.lock = threading.RLock()
        self.events: queue.Queue[tuple[float, object, object | None]] = queue.Queue(maxsize=1000)
        self.terminal_events: deque[tuple[float, RequestOutcome, object | None]] = deque(maxlen=256)
        self.client: BoatClient | None = None
        self.unsubscribe = None
        self.connected = False
        self.mode = "DISCONNECTED"
        self.detail = "Choose a transport and connect."
        self.uncertain = False
        self.busy = False
        self.feedback_valid = False
        self.motor_report: MotorReport | None = None
        self.motor_reports: dict[int, MotorReport] = {}
        self.motor_report_at: dict[int, float] = {}
        self.motor_health: NodeHealthReport | None = None
        self.nodes: dict[tuple[int, int], dict] = {}
        self.pings: dict[tuple[int, int], PongReply] = {}
        self.imu: deque[tuple[float, ImuSample | ImuReading]] = deque(maxlen=100)
        self.imu_reading: tuple[float, ImuReading] | None = None
        self.gps: tuple[float, dict[str, int]] | None = None
        self.gps_history: deque[tuple[float, dict[str, int]]] = deque(maxlen=180)
        self.trace: deque[dict] = deque(maxlen=1000)
        self.transport = None
        self.trace_drops = 0
        self.outcomes = deque(maxlen=256)
        self._commands = deque(maxlen=50)
        self._led_commands = deque(maxlen=50)
        self.led_outcomes = deque(maxlen=128)

    def record_led(self, ticket, node: str, action: str, detail: str) -> LedCommandRecord:
        now = time.monotonic()
        record = LedCommandRecord(ticket.request_id, node, action, detail, now, now,
                                  "SENT", "", False, None)
        with self.lock:
            self._led_commands.append((ticket.ground_session, record))
            for outcome in self.led_outcomes:  # reply may beat the UI thread
                if (outcome.ground_session, outcome.request_id) == (ticket.ground_session, ticket.request_id):
                    self._update_led(record, outcome, now)
        return dataclasses.replace(record)

    def record_led_failure(self, node: str, action: str, detail: str, error: str) -> LedCommandRecord:
        now = time.monotonic()
        record = LedCommandRecord(0, node, action, detail, now, now, "SEND_FAILED", str(error), True, False)
        with self.lock:
            self._led_commands.append((None, record))
        return dataclasses.replace(record)

    def led_history(self, limit: int = 10) -> list[LedCommandRecord]:
        self.drain()
        with self.lock:
            now = time.monotonic()
            for _, record in self._led_commands:
                if record.state == "SENT" and now - record.sent_at >= LED_TIMEOUT_S:
                    record.state, record.reason = "TIMEOUT", f"no LED_STATUS within {LED_TIMEOUT_S:g} s"
                    record.done, record.success, record.updated_at = True, False, now
            records = list(self._led_commands)[-limit:][::-1] if limit > 0 else []
            return [dataclasses.replace(record) for _, record in records]

    @staticmethod
    def _update_led(record, outcome, at):
        if record.state in ("COMPLETED", "INVALID", "NO_ROUTE", "TIMEOUT"):
            return
        record.state = LED_RESULT_NAMES.get(outcome.result, "UNKNOWN")
        record.updated_at = at
        if outcome.result in (0, 3):
            record.success = True
            # A finite blink stays open until COMPLETED; everything else is done when accepted.
            record.done = outcome.result == 3 or not (record.action == "blink" and outcome.count_remaining)
        else:
            record.success, record.done = False, True
            record.reason = LED_RESULT_REASONS.get(outcome.result, "unknown LED result")

    def record_command(self, ticket, actuator: int, kind: str, degrees: float) -> CommandRecord:
        now = time.monotonic()
        record = CommandRecord(ticket.request_id, actuator, kind, degrees, now, now,
                               "SENT", "-", "", False, None)
        with self.lock:
            self._commands.append((ticket.ground_session, record))
            for outcome in self.outcomes:
                if outcome.ground_session == ticket.ground_session and outcome.request_id == ticket.request_id:
                    self._update_command(record, outcome, now)
        return dataclasses.replace(record)

    def record_send_failure(self, actuator: int, kind: str, degrees: float, error: str) -> CommandRecord:
        now = time.monotonic()
        record = CommandRecord(0, actuator, kind, degrees, now, now,
                               "SEND_FAILED", "", str(error), True, False)
        with self.lock:
            self._commands.append((None, record))
        return dataclasses.replace(record)

    def command_history(self, limit: int = 20) -> list[CommandRecord]:
        self.drain()
        with self.lock:
            now = time.monotonic()
            for _, record in self._commands:
                if not record.done and now - record.sent_at >= 15:
                    record.state, record.reason = "TIMEOUT", "no terminal result within 15 s"
                    record.done, record.success, record.updated_at = True, False, now
            return [dataclasses.replace(record) for _, record in list(self._commands)[-max(0, limit):][::-1]] if limit > 0 else []

    def enqueue(self, event, owner=None):
        terminal = isinstance(event, RequestOutcome) and event.state in (0, 4, 5, 6)
        if terminal:
            with self.lock:
                self.terminal_events.append((time.monotonic(), event, owner))
            return
        try:
            self.events.put_nowait((time.monotonic(), event, owner))
        except queue.Full:
            with self.lock:
                self.trace_drops += 1

    def drain(self):
        changed = False
        while True:
            with self.lock:
                try:
                    at, event, owner = self.terminal_events.popleft()
                except IndexError:
                    break
            if owner is not None and owner is not self.client:
                continue
            changed = True
            with self.lock:
                self._apply(at, event)
        while True:
            try:
                at, event, owner = self.events.get_nowait()
            except queue.Empty:
                break
            if owner is not None and owner is not self.client:
                continue
            changed = True
            with self.lock:
                self._apply(at, event)
        return changed

    def _apply(self, at, event):
        name = type(event).__name__
        record = {"time_monotonic": at, "event": name}
        if dataclasses.is_dataclass(event):
            values = dataclasses.asdict(event)
            for key, value in tuple(values.items()):
                if isinstance(value, bytes):
                    values[key] = value.hex()
            record.update(values)
        elif isinstance(event, Exception):
            record.update(error=f"{type(event).__name__}: {event}")
        self.trace.append(record)
        if isinstance(event, TransportEvent):
            if event.state == "connected":
                self.connected = True
            elif event.state == "disconnected":
                self.connected = False
            self.mode = self.transport.name if self.connected and self.transport else event.state.upper()
            self.detail = event.detail
            if event.state == "disconnected":
                self.busy = False
                self.feedback_valid = False
                self.motor_report = None
                self.motor_reports.clear()
                self.motor_report_at.clear()
                self.motor_health = None
                self.gps = None
                self.gps_history.clear()
                self.imu_reading = None
                self.imu.clear()
                self.uncertain = True
        elif isinstance(event, TransportLog):
            self.detail = f"{event.transport} log: {event.message}"
        elif isinstance(event, Heartbeat):
            node = self.nodes.setdefault((event.system, event.component), {})
            node["seen"] = at
        elif isinstance(event, PongReply):
            self.pings[(event.system, event.component)] = event
            node = self.nodes.setdefault((event.system, event.component), {})
            node["seen"] = at
            node["rtt"] = event.rtt_ms
        elif isinstance(event, NodeHealthReport):
            node = self.nodes.setdefault(event.source, {})
            previous = node.get("health")
            if (event.source == (1, 154) and previous is not None and
                    previous.boot_id != event.boot_id):
                self.motor_report = None
                self.motor_reports.clear()
                self.motor_report_at.clear()
                self.busy = False
                self.uncertain = True
            node.update(seen=at, health=event)
            if event.source == (1, 154):
                self.motor_health = event
                self.feedback_valid = bool(event.feedback_valid)
                node["health_seen"] = at
                if self.motor_report is None:
                    self.uncertain = True
        elif isinstance(event, MotorReport):
            self.motor_reports[event.actuator] = event
            self.motor_report_at[event.actuator] = at
            if event.actuator == 1:
                self.motor_report = event
            node = self.nodes.setdefault(event.source, {})
            node.update(seen=at, feedback_seen=at, motor=event)
            self.uncertain = False
            self.busy = any(item.result == 1 or bool(item.enabled)
                            for item in self.motor_reports.values())
        elif isinstance(event, LedOutcome):
            self.led_outcomes.append(event)
            for session, record in reversed(self._led_commands):
                if (session, record.request_id) == (event.ground_session, event.request_id):
                    self._update_led(record, event, at)
                    break
        elif isinstance(event, RequestOutcome):
            self.outcomes.append(event)
            for session, command in reversed(self._commands):
                if session == event.ground_session and command.request_id == event.request_id:
                    self._update_command(command, event, at)
                    break
            self.uncertain = event.state in (0, 1)
            if event.state in (1, 2, 3):
                self.busy = event.state in (1, 2, 3)
            elif event.state in (4, 5, 6):
                self.busy = False
        elif isinstance(event, ImuSample):
            self.imu.append((at, event))
            node = self.nodes.setdefault(event.source, {})
            node["seen"] = at
        elif isinstance(event, ImuReading):
            self.imu_reading = (at, event)
            self.imu.append((at, event))
            node = self.nodes.setdefault(event.source, {})
            node["seen"] = at
        elif isinstance(event, RawFrameEvent):
            try:
                message = codec.decode(event.bytes)
                fields = message["fields"]
                record.update(message=message["name"], source=[message["system"], message["component"]],
                              request_id=fields.get("request_id"),
                              ground_session=fields.get("ground_session"),
                              result=fields.get("result"), state=fields.get("state"),
                              target=([fields["target_system"], fields["target_component"]]
                                      if "target_system" in fields else None))
                if (message["name"] == "GPS_RAW_INT" and event.direction == "in"
                        and (message["system"], message["component"]) == (1, 159)):
                    self.gps = (at, fields)
                    self.gps_history.append(self.gps)
                if message["name"] == "LINK_STATUS" and event.direction == "in":
                    node = self.nodes.setdefault((message["system"], message["component"]), {})
                    node["link"] = fields
            except ValueError:
                record["decode_error"] = "invalid frame"
            record["frame_hex"] = event.bytes.hex()

    @staticmethod
    def _update_command(command, event, at):
        if command.done:
            return
        command.state = {0: "UNKNOWN", 1: "RECEIVED", 2: "ACCEPTED", 3: "RUNNING", 4: "COMPLETED", 5: "STOPPED", 6: "REJECTED"}.get(event.state, "UNKNOWN")
        command.result = {0: "-", 1: "COMPLETED", 2: "DENIED", 3: "INVALID", 4: "STALE", 5: "SUPERSEDED"}.get(event.result, "")
        command.updated_at = at
        command.done = event.state in (0, 4, 5, 6)
        if command.done:
            command.success = event.state == 4 or (event.state == 5 and command.kind == "stop")
            if not command.success:
                reason = getattr(event, "reason", "") or {2: "denied: actuator busy, RC owns motor, or no fresh status", 3: "invalid request", 4: "stale request", 5: "superseded"}.get(event.result, "outcome unknown")
                command.reason = ("Router: " if event.source == (SYSTEM_BOAT, COMPONENT_PI) else "") + reason

    def imu_plot_data(self):
        """Return elapsed receive times and nine axes, with invalid groups as gaps.

        Keep historical observations after they age; reject samples that were
        already stale when received. Errors/timeouts add gaps, never zero data.
        """
        with self.lock:
            recent = list(self.imu)[-60:]
        times, axes = [], [[] for _ in range(9)]
        for at, sample in recent:
            times.append(f"{at - recent[0][0]:.1f}")
            valid = sample.valid_fields
            if isinstance(sample, ImuReading):
                if sample.status != 1 or sample.sample_age_ms > 5000:
                    valid = 0
                mag = sample.mag_mgauss
            else:
                valid &= 3  # Legacy SCALED_IMU does not establish mag validity.
                mag = (0, 0, 0)
            for group, values in enumerate((sample.accel_mg, sample.gyro_mrad_s, mag)):
                for axis, value in enumerate(values):
                    axes[group * 3 + axis].append(value if valid & (1 << group) else None)
        return times, axes

    def can_move(self):
        return self.can_move_actuator(1)

    def can_move_actuator(self, actuator):
        if actuator not in (1, 2):
            return False
        with self.lock:
            transport_up = bool(getattr(self.transport, "is_connected", self.connected))
            if (not self.connected or not transport_up or self.busy or self.uncertain or
                    not self.feedback_valid):
                return False
            report = self.motor_reports.get(actuator)
            node = self.nodes.get((1, 154), {})
            now = time.monotonic()
            return (report is not None and report.result != 1 and not report.enabled and
                    now - self.motor_report_at.get(actuator, 0) <= 5.0 and
                    now - node.get("health_seen", 0) <= 5.0)

    def jsonl(self):
        with self.lock:
            return "".join(json.dumps(item, separators=(",", ":"), default=str) + "\n"
                           for item in self.trace)


STATE = GroundStationState()


@dataclass(frozen=True)
class TransportLog:
    transport: str
    message: str
