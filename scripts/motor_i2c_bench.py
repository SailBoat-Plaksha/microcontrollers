#!/usr/bin/env python3
"""Pi-side I2C bench test for the motor Pico (0x08) using production MAVLink.

Talks the same protocol as the boat router: one zero-padded 64-byte MAVLink 2
frame per raw I2C write, one 64-byte frame per raw I2C read. Stop the
boat_brain service first; it is also an I2C master polling this mailbox.

Copy this file and protocol/gen/arsem.py into the same directory on the Pi:
    python3 motor_i2c_bench.py scan
    python3 motor_i2c_bench.py ping
    python3 motor_i2c_bench.py watch
    python3 motor_i2c_bench.py move sail --step 30      # sail "forward" LED ~1.2 s
    python3 motor_i2c_bench.py move rudder --abs 45     # rudder "backward" LED ~1.8 s
    python3 motor_i2c_bench.py stop sail
    python3 motor_i2c_bench.py demo                     # both actuators, both directions
"""
import argparse
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "protocol" / "gen")]
import arsem  # noqa: E402  generated, pure-Python MAVLink dialect

ADDRESS = 0x08
FRAME = 64
PI_SYS, PI_COMP = 1, 1
MOTOR_SYS, MOTOR_COMP = 1, 154
ACTUATORS = {"sail": 1, "rudder": 2}
OPCODE_ABSOLUTE, OPCODE_STEP, OPCODE_STOP = 1, 2, 3
SOURCE_REMOTE_OPERATOR = 3
STATES = {0: "UNKNOWN", 1: "RECEIVED", 2: "ACCEPTED", 3: "RUNNING",
          4: "COMPLETED", 5: "STOPPED", 6: "REJECTED"}
RESULTS = {0: "-", 1: "COMPLETED", 2: "DENIED", 3: "INVALID", 4: "STALE", 5: "SUPERSEDED"}
TERMINAL = {4, 5, 6}
LED_ACTIONS = {"off": 0, "on": 1, "blink": 2}
LED_RESULTS = {0: "ACCEPTED", 1: "INVALID", 2: "NO_ROUTE", 3: "COMPLETED"}


class Mailbox:
    def __init__(self, bus_number, address):
        from smbus2 import SMBus, i2c_msg
        self.bus, self.msg, self.address = SMBus(bus_number), i2c_msg, address
        self.mav = arsem.MAVLink(None, srcSystem=PI_SYS, srcComponent=PI_COMP)

    def send(self, message):
        frame = message.pack(self.mav)
        if frame[0] != 0xFD or len(frame) > FRAME:
            raise ValueError("not a single unsigned MAVLink 2 frame <= 64 bytes")
        self.bus.i2c_rdwr(self.msg.write(self.address, frame + bytes(FRAME - len(frame))))
        return frame

    def read(self):
        """Return one decoded message, or None for an empty (all-zero) mailbox."""
        transfer = self.msg.read(self.address, FRAME)
        self.bus.i2c_rdwr(transfer)
        raw = bytes(transfer)
        if not any(raw):
            return None
        if raw[0] != 0xFD:
            raise ValueError(f"bad frame start: {raw[:16].hex()}")
        length = 12 + raw[1] + (13 if raw[2] & 1 else 0)
        if length > FRAME or any(raw[length:]):
            raise ValueError(f"bad length/padding: {raw.hex()}")
        message = arsem.MAVLink(None).decode(bytearray(raw[:length]))
        if (message.get_srcSystem(), message.get_srcComponent()) != (MOTOR_SYS, MOTOR_COMP):
            raise ValueError(f"unexpected sender {message.get_srcSystem()}/{message.get_srcComponent()}")
        return message


def describe(m):
    t = m.get_type()
    if t == "ACTUATOR_STATUS":
        name = {1: "sail", 2: "rudder"}.get(m.actuator, m.actuator)
        return (f"STATUS {name:6} pos={m.measured_position_cdeg / 100:7.2f}° "
                f"target={m.requested_position_cdeg / 100:7.2f}° vel={m.velocity_cdeg_s / 100:6.2f}°/s "
                f"driving={m.enabled} faults=0x{m.fault_flags:x} cmd={m.command_id}")
    if t == "REQUEST_RESULT":
        return (f"RESULT req={m.request_id} state={STATES.get(m.state, m.state)} "
                f"result={RESULTS.get(m.result, m.result)} cmd={m.local_command_id}")
    if t == "NODE_HEALTH":
        return (f"HEALTH boot=0x{m.boot_id:08x} up={m.time_boot_ms / 1000:.1f}s "
                f"faults=0x{m.fault_flags:x} drops={m.queue_drops} feedback_valid={m.feedback_valid}")
    if t == "PING":
        return f"PING reply seq={m.seq}"
    if t == "LED_STATUS":
        return (f"LED_STATUS req={m.request_id} result={LED_RESULTS.get(m.result, m.result)} "
                f"action={('off', 'on', 'blink')[m.action] if m.action < 3 else m.action} "
                f"{m.on_ms}/{m.off_ms} ms remaining={m.count_remaining}")
    return t


def drain(box, seconds, until=None, quiet=False):
    """Read frames for `seconds`; stop early when until(message) is true."""
    deadline = time.monotonic() + seconds
    last = {}  # idle mailbox cycles persistent snapshots; print only changes
    while time.monotonic() < deadline:
        m = box.read()
        if m is not None:
            key = (m.get_type(), getattr(m, "actuator", None), getattr(m, "request_id", None))
            text = describe(m)
            if not quiet and last.get(key) != text.split(" up=")[0]:
                last[key] = text.split(" up=")[0]
                print(f"  {text}", flush=True)
            if until and until(m):
                return m
        time.sleep(0.02)
    return None


class Session:
    def __init__(self, box):
        self.box = box
        self.ground_session = random.randint(1, 0xFFFFFFFF)
        self.request_id = 0

    def request(self, actuator, opcode, cdeg=0, rate=0, timeout_ms=10000):
        self.request_id += 1
        rid = self.request_id
        msg = self.box.mav.actuator_request_encode(
            rid, self.ground_session, cdeg, timeout_ms, rate,
            MOTOR_SYS, MOTOR_COMP, actuator, opcode, SOURCE_REMOTE_OPERATOR)
        frame = self.box.send(msg)
        print(f"TX ACTUATOR_REQUEST req={rid} actuator={actuator} opcode={opcode} "
              f"cdeg={cdeg} ({len(frame)} B)", flush=True)
        done = drain(self.box, timeout_ms / 1000 + 2,
                     until=lambda m: m.get_type() == "REQUEST_RESULT"
                     and m.request_id == rid and m.state in TERMINAL)
        if done is None:
            print("  !! no terminal result before timeout")
            return False
        ok = done.state == 4 or (opcode == OPCODE_STOP and done.state == 5)
        print(f"  => {'PASS' if ok else 'FAIL'}: {STATES.get(done.state)} / {RESULTS.get(done.result)}")
        return ok


def cmd_scan(args):
    from smbus2 import SMBus, i2c_msg
    with SMBus(args.bus) as bus:
        found = []
        for addr in range(0x08, 0x78):
            try:
                bus.i2c_rdwr(i2c_msg.read(addr, 1))  # bcm2835 rejects 0-byte writes
                found.append(addr)
            except OSError:
                pass
    print("devices:", " ".join(f"0x{a:02x}" for a in found) or "none")
    print("motor Pico 0x08:", "FOUND" if ADDRESS in found else "MISSING")
    return ADDRESS in found


def cmd_ping(box, args):
    seq = random.randint(0, 0xFFFFFFFF)
    box.send(box.mav.ping_encode(int(time.time() * 1e6), seq, 0, 0))
    print(f"TX PING seq={seq}")
    reply = drain(box, 2, until=lambda m: m.get_type() == "PING" and m.seq == seq)
    print("PASS: ping answered" if reply else "FAIL: no ping reply")
    return reply is not None


def cmd_move(box, args):
    s = Session(box)
    if args.abs is not None:
        return s.request(ACTUATORS[args.actuator], OPCODE_ABSOLUTE, round(args.abs * 100), args.rate)
    return s.request(ACTUATORS[args.actuator], OPCODE_STEP, round(args.step * 100), args.rate)


def cmd_stop(box, args):
    return Session(box).request(ACTUATORS[args.actuator], OPCODE_STOP)


def cmd_led(box, args):
    """LED_REQUEST straight to the Pico mailbox, sent as the Pi router would (source 1/1)."""
    s = Session(box)
    s.request_id += 1
    rid = s.request_id
    box.send(box.mav.led_request_encode(s.ground_session, rid, args.on_ms, args.off_ms, args.count,
                                        MOTOR_SYS, MOTOR_COMP, 0, LED_ACTIONS[args.action]))
    print(f"TX LED_REQUEST req={rid} {args.action}", flush=True)
    finite = args.action == "blink" and args.count
    wait = (args.count * ((args.on_ms or 250) + (args.off_ms or 250)) / 1000 + 2) if finite else 2
    want = 3 if finite else 0
    reply = drain(box, wait, until=lambda m: m.get_type() == "LED_STATUS" and m.request_id == rid
                  and m.result in (want, 1, 2))
    ok = reply is not None and reply.result == want
    print(f"  => {'PASS' if ok else 'FAIL'}")
    return ok


def cmd_demo(box, args):
    ok = cmd_ping(box, args)
    s = Session(box)
    for name in ("sail", "rudder"):
        a = ACTUATORS[name]
        print(f"\n--- {name}: IN1 LED for ~1.2 s, then IN2 LED for ~1.2 s ---")
        ok &= s.request(a, OPCODE_ABSOLUTE, 9000)          # park at 90°
        ok &= s.request(a, OPCODE_STEP, 3000)               # +30°: forward pin
        time.sleep(0.5)
        ok &= s.request(a, OPCODE_STEP, -3000)              # -30°: backward pin
        time.sleep(0.5)
    print(f"\n--- STOP while moving (sail) ---")
    s.request_id += 1
    rid = s.request_id
    box.send(box.mav.actuator_request_encode(rid, s.ground_session, 16000, 10000, 0,
             MOTOR_SYS, MOTOR_COMP, 1, OPCODE_ABSOLUTE, SOURCE_REMOTE_OPERATOR))
    drain(box, 1.0)
    ok &= s.request(1, OPCODE_STOP)
    print(f"\nDEMO {'PASS' if ok else 'FAIL'}")
    return ok


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bus", type=int, default=1)
    p.add_argument("--address", type=lambda v: int(v, 0), default=ADDRESS)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan")
    sub.add_parser("ping")
    w = sub.add_parser("watch")
    w.add_argument("--seconds", type=float, default=5)
    for name in ("move", "stop"):
        sp = sub.add_parser(name)
        sp.add_argument("actuator", choices=ACTUATORS)
        if name == "move":
            g = sp.add_mutually_exclusive_group(required=True)
            g.add_argument("--abs", type=float, help="absolute angle, degrees (0..180)")
            g.add_argument("--step", type=float, help="relative step, degrees")
            sp.add_argument("--rate", type=int, default=0, help="max rate, cdeg/s (0 = default)")
    sub.add_parser("demo")
    led = sub.add_parser("led")
    led.add_argument("action", choices=LED_ACTIONS)
    led.add_argument("--count", type=int, default=5)
    led.add_argument("--on-ms", type=int, default=200)
    led.add_argument("--off-ms", type=int, default=200)
    args = p.parse_args()
    if args.cmd == "scan":
        sys.exit(0 if cmd_scan(args) else 1)
    box = Mailbox(args.bus, args.address)
    if args.cmd == "watch":
        drain(box, args.seconds)
        return
    handler = {"ping": cmd_ping, "move": cmd_move, "stop": cmd_stop, "demo": cmd_demo,
               "led": cmd_led}[args.cmd]
    sys.exit(0 if handler(box, args) else 1)


if __name__ == "__main__":
    main()
