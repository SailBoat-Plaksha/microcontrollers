#!/usr/bin/env python3
"""Sensor Pico raw I2C/MAVLink bench. Stop the boat router before running.

Copy this script and protocol/gen/arsem.py to the Pi, or run from the repo.
Examples: sensor_i2c_bench.py scan | ping | watch --seconds 10
          sensor_i2c_bench.py led blink --count 3 | imu-loop | stress | all

imu-loop sends a synthetic IMU sample that the Pico can write to its SD log.
"""
import argparse
from collections import Counter
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'protocol' / 'gen')]
import arsem

ADDRESS, FRAME = 0x0A, 64
PI_SYS, PI_COMP = 1, 1
SENSOR_SYS, SENSOR_COMP = 1, 159
LED_ACTIONS = {'off': 0, 'on': 1, 'blink': 2}
LED_RESULTS = {0: 'ACCEPTED', 1: 'INVALID', 2: 'NO_ROUTE', 3: 'COMPLETED'}


def decode_frame(raw):
    if len(raw) != FRAME:
        raise ValueError(f'expected 64 bytes, got {len(raw)}')
    if not any(raw):
        return None
    if raw[0] != 0xFD:
        raise ValueError(f'bad frame start: {raw[:16].hex()}')
    if raw[2] != 0:
        raise ValueError('signed or unsupported MAVLink incompatibility flags')
    length = 12 + raw[1]
    if length > FRAME or any(raw[length:]):
        raise ValueError(f'bad length/padding: {raw.hex()}')
    try:
        message = arsem.MAVLink(None).decode(bytearray(raw[:length]))
    except Exception as exc:
        raise ValueError(f'invalid MAVLink frame: {exc}') from exc
    if (message.get_srcSystem(), message.get_srcComponent()) != (SENSOR_SYS, SENSOR_COMP):
        raise ValueError(f'unexpected sender {message.get_srcSystem()}/{message.get_srcComponent()}')
    return message


class Mailbox:
    def __init__(self, bus_number, address):
        from smbus2 import SMBus, i2c_msg
        self.bus, self.msg, self.address = SMBus(bus_number), i2c_msg, address
        self.mav = arsem.MAVLink(None, srcSystem=PI_SYS, srcComponent=PI_COMP)

    def send(self, message):
        frame = message.pack(self.mav)
        if frame[0] != 0xFD or frame[2] != 0 or len(frame) > FRAME:
            raise ValueError('not a single unsigned MAVLink 2 frame <= 64 bytes')
        self.bus.i2c_rdwr(self.msg.write(self.address, frame + bytes(FRAME - len(frame))))
        return frame

    def read(self):
        transfer = self.msg.read(self.address, FRAME)
        self.bus.i2c_rdwr(transfer)
        return decode_frame(bytes(transfer))

    def close(self):
        self.bus.close()


def describe(m):
    t = m.get_type()
    if t == 'PING':
        return f'PING reply seq={m.seq}'
    if t == 'NODE_HEALTH':
        return f'NODE_HEALTH faults=0x{m.fault_flags:x} drops={m.queue_drops} up={m.time_boot_ms / 1000:.1f}s'
    if t == 'GPS_RAW_INT':
        return f'GPS_RAW_INT fix={m.fix_type} sats={m.satellites_visible} lat={m.lat / 1e7:.7f} lon={m.lon / 1e7:.7f}'
    if t == 'LED_STATUS':
        return f'LED_STATUS req={m.request_id} result={LED_RESULTS.get(m.result, m.result)} remaining={m.count_remaining}'
    if t == 'IMU_REQUEST':
        return f'IMU_REQUEST session={m.ground_session} req={m.request_id} target={m.target_system}/{m.target_component}'
    if t == 'IMU_SAMPLE':
        return f'IMU_SAMPLE session={m.ground_session} req={m.request_id} status={m.status} valid=0x{m.valid_fields:x}'
    return t


def drain(box, seconds, until=None, quiet=False, observe=None):
    deadline = time.monotonic() + seconds
    last = {}
    while time.monotonic() < deadline:
        m = box.read()
        if m is not None:
            if observe:
                observe(m)
            key = (m.get_type(), getattr(m, 'request_id', None))
            text = describe(m)
            # Health uptime is expected to change every report.
            stable = text.split(' up=')[0]
            if not quiet and last.get(key) != stable:
                print('  ' + text, flush=True)
                last[key] = stable
            if until and until(m):
                return m
        time.sleep(0.02)
    return None


def cmd_scan(args):
    from smbus2 import SMBus, i2c_msg
    found = []
    with SMBus(args.bus) as bus:
        for addr in range(0x08, 0x78):
            try:
                bus.i2c_rdwr(i2c_msg.read(addr, 1))
                found.append(addr)
            except OSError:
                pass
    print('devices:', ' '.join(f'0x{a:02x}' for a in found) or 'none')
    print(f'sensor Pico 0x{args.address:02x}:', 'FOUND' if args.address in found else 'MISSING')
    return args.address in found


def cmd_ping(box, args):
    seq = random.randint(0, 0xffffffff)
    box.send(box.mav.ping_encode(int(time.time() * 1e6), seq, 0, 0))
    print(f'TX PING seq={seq}')
    reply = drain(box, 2, until=lambda m: m.get_type() == 'PING' and m.seq == seq)
    print('PASS: ping answered' if reply else 'FAIL: no ping reply')
    return reply is not None


def cmd_led(box, args):
    session, rid = random.randint(1, 0xffffffff), random.randint(1, 0xffffffff)
    box.send(box.mav.led_request_encode(session, rid, args.on_ms, args.off_ms, args.count,
                                       SENSOR_SYS, SENSOR_COMP, 0, LED_ACTIONS[args.action]))
    print(f'TX LED_REQUEST req={rid} {args.action}')
    finite = args.action == 'blink' and args.count > 0
    wait = args.count * ((args.on_ms or 250) + (args.off_ms or 250)) / 1000 + 2 if finite else 2
    seen = set()
    def done(m):
        if m.get_type() != 'LED_STATUS' or m.request_id != rid or m.ground_session != session:
            return False
        seen.add(m.result)
        return m.result in (1, 2, 3) if finite else True
    reply = drain(box, wait, until=done)
    ok = bool(reply and 0 in seen and (not finite or 3 in seen))
    print('PASS: LED request' if ok else 'FAIL: LED request')
    return ok


def cmd_watch(box, args):
    counts = Counter()
    latest = {}
    def record(m):
        counts[m.get_type()] += 1
        latest[m.get_type()] = m
    drain(box, args.seconds, observe=record)
    print('Summary counts:', ', '.join(f'{k}={v}' for k, v in sorted(counts.items())) or 'no frames')
    health = latest.get('NODE_HEALTH')
    if health:
        print(f'SD storage: {"offline" if health.fault_flags & 1 else "online"}; log loss: {"yes" if health.fault_flags & 2 else "no"}; GPS NMEA: {"stale" if health.fault_flags & 4 else "live"}')
    else:
        print('SD status: unknown (no NODE_HEALTH)')
    gps = latest.get('GPS_RAW_INT')
    if gps:
        print(f'GPS: {"no fix" if gps.fix_type <= 1 else "fix"} (type {gps.fix_type}), sats={gps.satellites_visible}, lat={gps.lat / 1e7:.7f}, lon={gps.lon / 1e7:.7f}')
    else:
        print('no GPS frames')
    return bool(counts)


def cmd_imu_loop(box, args):
    print('Waiting for an IMU_REQUEST addressed to the Pi...')
    req = drain(box, args.seconds, until=lambda m: m.get_type() == 'IMU_REQUEST' and m.ground_session == 0 and (m.target_system, m.target_component) == (1, 1))
    if not req:
        print('FAIL: no local IMU_REQUEST observed')
        return False
    boot = random.randint(1, 0xffffffff)
    sample = box.mav.imu_sample_encode(req.ground_session, req.request_id, int(time.monotonic() * 1000) & 0xffffffff,
        1, boot, boot, 0, 7, 100, 200, 1000, 10, 20, 30, 40, 50, 60, 1, 0, 1, 1, 159)
    box.send(sample)
    print('TX synthetic IMU_SAMPLE')
    response = drain(box, 2, until=lambda m: m.get_type() == 'IMU_SAMPLE' and m.request_id == req.request_id and m.ground_session == req.ground_session)
    print('Pico response:', describe(response) if response else 'no matching sample observed')
    return response is not None and response.status == 1 and response.valid_fields == sample.valid_fields


def cmd_stress(box, args):
    start = time.monotonic()
    ok = errors = malformed = frames = 0
    for seq in range(args.count):
        try:
            box.send(box.mav.ping_encode(int(time.time() * 1e6), seq, 0, 0))
            deadline = time.monotonic() + 1
            while time.monotonic() < deadline:
                m = box.read()
                if m:
                    frames += 1
                    if m.get_type() == 'PING' and m.seq == seq:
                        ok += 1
                        break
                time.sleep(0.002)
        except OSError:
            errors += 1
        except ValueError:
            malformed += 1
    print(f'Stress: ok={ok}/{args.count} OSErrors={errors} malformed={malformed} frames read={frames} seconds={time.monotonic() - start:.2f}')
    return ok == args.count and not errors and not malformed


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--bus', type=int, default=1)
    p.add_argument('--address', type=lambda v: int(v, 0), default=ADDRESS)
    sub = p.add_subparsers(dest='cmd', required=True)
    for name in ('scan', 'ping', 'all'):
        sub.add_parser(name)
    watch = sub.add_parser('watch'); watch.add_argument('--seconds', type=float, default=5)
    led = sub.add_parser('led'); led.add_argument('action', choices=LED_ACTIONS)
    led.add_argument('--count', type=int, default=5); led.add_argument('--on-ms', type=int, default=200); led.add_argument('--off-ms', type=int, default=200)
    imu = sub.add_parser('imu-loop'); imu.add_argument('--seconds', type=float, default=15)
    stress = sub.add_parser('stress'); stress.add_argument('--count', type=int, default=200)
    args = p.parse_args()
    if args.cmd == 'scan':
        return 0 if cmd_scan(args) else 1
    box = Mailbox(args.bus, args.address)
    try:
        if args.cmd != 'all':
            return 0 if {'ping': cmd_ping, 'watch': cmd_watch, 'led': cmd_led, 'imu-loop': cmd_imu_loop, 'stress': cmd_stress}[args.cmd](box, args) else 1
        results = []
        def run(name, fn):
            try:
                results.append((name, bool(fn())))
            except (OSError, ValueError) as exc:
                print(f'{name}: {exc}')
                results.append((name, False))
        run('scan', lambda: cmd_scan(args))
        run('ping', lambda: cmd_ping(box, args))
        for action in ('on', 'blink', 'off'):
            run('LED ' + action, lambda action=action: cmd_led(box, argparse.Namespace(action=action, count=3, on_ms=200, off_ms=200)))
        run('watch', lambda: cmd_watch(box, argparse.Namespace(seconds=5)))
        run('stress', lambda: cmd_stress(box, argparse.Namespace(count=200)))
        print('\nResults:')
        for name, ok in results:
            print(f'  {name:12} {"PASS" if ok else "FAIL"}')
        return 0 if all(ok for _, ok in results) else 1
    finally:
        box.close()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        sys.exit(f'Sensor I2C bench failed: {exc}')
