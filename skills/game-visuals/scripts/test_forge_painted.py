"""Exercise real pinned painted-motion tools with the upstream offline fixture."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
import forge_painted


class PaintedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = Path(os.environ['PLAYLOOM_FORGE_HOME']).resolve()
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name).resolve()
        # The upstream test fixture paints genuine sheets and runs its ask/read/join
        # commands. No provider or network is involved.
        code = ('import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); '
                'from test_painted_motion import make_thrust; make_thrust(Path(sys.argv[2]))')
        subprocess.run([sys.executable, '-B', '-c', code, str(cls.home/'tests'), str(cls.root)],
                       check=True, capture_output=True, text=True, timeout=600)
        motion = json.loads((cls.root/'set/motion.json').read_text())
        cls.job = dict(kind='painted', plan='plan.json', move='thrust', master='guard.png',
                       legs=2, frames=[f'set/clean/frame_{i:03d}.png' for i in range(len(motion['drawings']))],
                       ticks=motion['ticks'], asks={s:f'ask-{s}/ask.json' for s in ('k','a','b','m')})

    def bind(self, name):
        path = (self.root/name).resolve(strict=True)
        path.relative_to(self.root)
        return path

    def hashes(self, names):
        return {forge_painted.sha(self.bind(name)) for name in names}

    def check(self):
        return forge_painted.check(self.job, self.bind, self.home, self.hashes(self.job['frames']),
                                   self.hashes([self.job['master']]))

    def test_replay_and_sources(self):
        self.assertIsInstance(self.check(), list)
        self.assertEqual(set(forge_painted.source_paths(self.job, self.bind)),
                         {'keys.png','a.png','b.png','m.png'})

    def test_wrong_runtime_pixels(self):
        old = self.job['frames'][0]
        with tempfile.TemporaryDirectory(dir=self.root) as folder:
            path = Path(folder)/'changed.png'
            Image.new('RGBA', (10, 10), 'red').save(path)
            self.job['frames'][0] = path.relative_to(self.root).as_posix()
            try:
                with self.assertRaisesRegex(ValueError, 'runtime pose differs'):
                    self.check()
            finally:
                self.job['frames'][0] = old

    def test_unapproved_master(self):
        with self.assertRaisesRegex(ValueError, 'master is not approved'):
            forge_painted.check(self.job, self.bind, self.home, self.hashes(self.job['frames']), set())

    def test_living_idle(self):
        idle = {'sprite':'guard.png', 'sets':{'breath':'set'}, 'every':2,
                'parts':{'head':{'area':[0,0,40,16]},
                         'boots':{'area':[0,50,70,57], 'still':True}}}
        path = self.root/'idle.json'
        path.write_text(json.dumps(idle), encoding='utf-8')
        output = self.root/'living'
        tool = self.home/'skills/generate2dsprite/scripts/living_idle.py'
        subprocess.run([sys.executable, '-B', str(tool), 'join', '--parts', str(path),
                        '--output-dir', str(output)], check=True, capture_output=True, text=True, timeout=600)
        motion = json.loads((output/'motion.json').read_text())
        frames = [f'living/clean/frame_{i:03d}.png' for i in range(len(motion['drawings']))]
        job = dict(self.job, idle='idle.json', frames=frames, ticks=motion['ticks'])
        self.assertIsInstance(forge_painted.check(job, self.bind, self.home, self.hashes(frames),
                                                 self.hashes([job['master']])), list)

    def test_timing_mismatch(self):
        ticks = self.job['ticks']
        self.job['ticks'] = [1] * len(ticks)
        try:
            with self.assertRaisesRegex(ValueError, 'timing differs'):
                self.check()
        finally:
            self.job['ticks'] = ticks

    def test_tampered_drawing(self):
        path = self.bind('a/a1.png')
        before = path.read_bytes()
        try:
            Image.new('RGBA', (10, 10), 'red').save(path)
            with self.assertRaisesRegex(ValueError, 'drawing pixels differ'):
                self.check()
        finally:
            path.write_bytes(before)


if __name__ == '__main__':
    unittest.main()
