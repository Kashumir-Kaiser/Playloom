"""Exercise the actual command against disposable skill suites."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


FIRST = "def test_first(self): self.assertEqual(normalize(' Hero '), 'hero')"
PROBE = f"""import unittest
def normalize(name):
    return name.strip().casefold()

class Probe(unittest.TestCase):
    {FIRST}
    def test_second(self): self.assertEqual(normalize('   '), '')
"""


class Runner(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.cli = root / 'tools' / 'test_playloom.py'
        self.cli.parent.mkdir()
        shutil.copyfile(Path(__file__).with_name(self.cli.name), self.cli)
        self.cli.with_name('playloom-tests.txt').write_text(
            'test_probe.Probe.test_first\ntest_probe.Probe.test_second\n')
        self.module = root / 'skills' / 'probe' / 'scripts' / 'test_probe.py'
        self.module.parent.mkdir(parents=True)

    def invoke(self, code, *args, **env):
        self.module.write_text(code)
        settings = os.environ.copy()
        settings.pop('PLAYLOOM_TEST_IDS_SHA256', None)
        settings.pop('PLAYLOOM_TEST_SOURCE_SHA256', None)
        return subprocess.run([sys.executable, str(self.cli), *args], timeout=15,
                              capture_output=True, text=True, env={**settings, **env})

    def test_stop_at_first_nonpass(self):
        result = self.invoke(PROBE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Ran 2 tests', result.stderr)
        for first, message in [
            ('def test_first(self): self.fail()', 'failures=1'),
            ('def test_first(self): raise RuntimeError()', 'errors=1'),
            ('def test_first(self): self.skipTest("reason")', 'skipped=1'),
            ('def test_first(self):\n        with self.subTest(): self.skipTest("reason")', 'skipped=1'),
            ('@unittest.expectedFailure\n    def test_first(self): self.fail()', 'expected failures=1'),
            ('@unittest.expectedFailure\n    ' + FIRST, 'unexpected successes=1'),
        ]:
            with self.subTest(first=first):
                result = self.invoke(PROBE.replace(FIRST, first))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertNotIn('test_second', result.stderr)

    def test_discovery_and_inputs(self):
        for body in ('pass', '...', '"documentation"', 'return', 'return None',
                     'assert True', 'assert 1 == 1', 'self.assertTrue(True)',
                     'self.assertEqual(1, 1)', '"doc"; pass; return'):
            with self.subTest(body=body):
                result = self.invoke(PROBE.replace(FIRST, 'def test_first(self): ' + body))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('placeholder test', result.stderr)
        for code, args, env, message in [
            ('', [], {}, 'empty test module'),
            (PROBE.replace('test_first', 'helper'), [], {}, 'missing='),
            (PROBE + 'Alias = Probe\n', [], {}, 'duplicate test ID'),
            (PROBE + '    ' + FIRST + '\n', [], {}, 'duplicate test definition'),
            (PROBE + 'def load_tests(*args): return []\n', [], {}, 'load_tests'),
            (PROBE, ['-k', 'first'], {}, 'no filters'),
            (PROBE, [], {'PATH': ''}, 'ffmpeg is required'),
            (PROBE, [], {'PLAYLOOM_TEST_SOURCE_SHA256': '0' * 64}, 'sources differ'),
            (PROBE, [], {'PLAYLOOM_TEST_IDS_SHA256': '0' * 64}, 'inventory differs'),
        ]:
            with self.subTest(message=message):
                result = self.invoke(code, *args, **env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertNotIn('Ran ', result.stderr)
