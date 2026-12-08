"""Exercise the Pi bench against the sensor firmware's raw mailbox harness."""
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from types import SimpleNamespace

from scripts import sensor_i2c_bench as bench

ROOT = Path(__file__).resolve().parents[1]
SENSOR = ROOT / 'boat/mcu/sensor-mcu'


class FakeMailbox:
    def __init__(self, executable):
        self.proc = subprocess.Popen(['stdbuf', '-oL', str(executable)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     text=True, bufsize=1)
        assert self.proc.stdout.readline().startswith('READY')
        self.mav = bench.arsem.MAVLink(None, srcSystem=1, srcComponent=1)
        self.now = 0

    def command(self, line):
        self.proc.stdin.write(line + '\n')
        self.proc.stdin.flush()
        result = self.proc.stdout.readline().strip()
        if not result or result.startswith('ERR'):
            raise RuntimeError(f'harness {line[:10]}: {result}')
        return result

    def advance(self, milliseconds):
        self.now += milliseconds
        assert self.command(f'T {self.now}') == 'OK'

    def send(self, message):
        frame = message.pack(self.mav)
        assert len(frame) <= bench.FRAME
        assert self.command('I ' + (frame + bytes(bench.FRAME - len(frame))).hex()) == 'OK'
        return frame

    def read(self):
        self.advance(20)
        raw = self.command('O')
        return bench.decode_frame(bytes(bench.FRAME) if raw == 'EMPTY' else bytes.fromhex(raw))

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=5)
        self.proc.stdout.close()


class SensorBenchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.executable = Path(cls.temp.name) / 'sensor-harness'
        includes = [SENSOR / 'host/fakes', SENSOR / 'include', ROOT / 'protocol',
                    ROOT / 'protocol/gen/C', ROOT / 'protocol/gen/C/arsem_standalone']
        sources = [SENSOR / 'sensor_node.c', ROOT / 'protocol/led_control.c',
                   SENSOR / 'mailbox_transport.c', SENSOR / 'host/fakes/i2c.c', SENSOR / 'host/harness.c']
        subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra',
                        *(f'-I{p}' for p in includes), *(str(p) for p in sources),
                        '-o', str(cls.executable)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.box = FakeMailbox(self.executable)
        self.addCleanup(self.box.close)

    def test_ping(self):
        self.assertTrue(bench.cmd_ping(self.box, SimpleNamespace()))

    def test_led_on_blink_off(self):
        for action in ('on', 'blink', 'off'):
            with self.subTest(action=action):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    result = bench.cmd_led(self.box, SimpleNamespace(action=action, count=3, on_ms=40, off_ms=40))
                self.assertTrue(result, output.getvalue())
                self.assertIn('ACCEPTED', output.getvalue())
                if action == 'blink':
                    self.assertIn('COMPLETED', output.getvalue())

    def test_watch_summary(self):
        self.box.advance(1000)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertTrue(bench.cmd_watch(self.box, SimpleNamespace(seconds=0.12)))
        self.assertIn('NODE_HEALTH', output.getvalue())
        self.assertIn('SD storage:', output.getvalue())
        self.assertIn('no GPS frames', output.getvalue())

    def test_stress(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertTrue(bench.cmd_stress(self.box, SimpleNamespace(count=20)))
        self.assertIn('ok=20/20', output.getvalue())
        self.assertIn('malformed=0', output.getvalue())


if __name__ == '__main__':
    unittest.main()
