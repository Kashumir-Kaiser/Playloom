"""Visual-gate contracts and small, real runtime media checks."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from visual_gate import validate_media as validate, validate as complete_gate, _inspect


class VisualGate(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'plan'
        self.root.mkdir()
        self.manifest = {'axis': 'visual_dimension', 'options': [
            dict(id='A', kind='2d', run_id='one', model='gpt-6-luna', clip='A.mp4'),
            dict(id='B', kind='HD-2D', run_id='two', model='gpt-6-luna', clip='B.mp4')]}
        self.first, self.second = self.manifest['options']
        for name in ('A.mp4', 'B.mp4'):
            (self.root / name).write_text(name)

    def issues(self):
        return validate(self.manifest, self.root)

    @patch('visual_gate._inspect', return_value=None)
    def test_clip_only_fails_full_gate(self, _):
        self.assertTrue(complete_gate(self.manifest, self.root))
        specs = {o['id']: dict(kind=o['kind'], format=f, style='pixel', style_sha256='a'*64, view='side',
                 projection='orthographic') for o, f in zip(self.manifest['options'], ('2d','hd-2d'))}
        self.assertIn('art blocked', complete_gate(self.manifest, self.root, specs)[0])

    def test_shape(self):
        for value in (None, {}, {'axis': 'camera', 'options': [self.first]}):
            self.assertTrue(validate(value, self.root))

    @patch('visual_gate._inspect', return_value=None)
    def test_distinct_options(self, _):
        self.assertEqual(self.issues(), [])
        for key, value in [('model', 'other'), ('id', ' A '), ('run_id', 'one '),
                           ('kind', ' 2D'), ('kind', 'coastal'), ('kind', ' ')]:
            with self.subTest(key=key):
                old = self.second[key]
                self.second[key] = value
                self.assertTrue(self.issues())
                self.second[key] = old
        self.first['kind'] = '2.5d'
        self.assertEqual(self.issues(), [])
        for spelling in ('hd2d', 'HD 2D', 'HD‑2D', 'hd-2d'):
            self.first['kind'] = spelling
            self.assertTrue(self.issues())

    @patch('visual_gate._inspect', return_value=None)
    def test_footage(self, _):
        (self.root.parent / 'other.mp4').write_text('outside')
        shutil.copy(self.root / 'A.mp4', self.root / 'copy.mp4')
        for clip in ('../other.mp4', 'missing', '.', 'copy.mp4', str(self.root / 'B.mp4')):
            with self.subTest(clip=clip):
                self.second['clip'] = clip
                self.assertTrue(self.issues())

    @patch('visual_gate.subprocess.run', side_effect=FileNotFoundError(2, 'absent', 'ffprobe'))
    def test_absent_tool(self, _):
        self.assertIn('ffprobe', self.issues()[0])

    def test_real_clips(self):
        self.assertTrue(shutil.which('ffmpeg'), 'FFmpeg required')
        self.assertTrue(shutil.which('ffprobe'), 'FFprobe required')

        def render(name, image, frames):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                            image + ':size=96x64:rate=30', '-frames:v', str(frames),
                            '-c:v', 'mpeg4', str(self.root / name)], check=True)
        render('A.mp4', 'testsrc2=duration=4', 120)
        render('B.mp4', 'testsrc=duration=4', 120)
        self.assertEqual(self.issues(), [])
        self.assertIn('within the clip', _inspect(self.root/'A.mp4', [0,60,126]))
        self.assertIn('within the clip', _inspect(self.root/'A.mp4', [0,2,119]))
        self.assertIsNone(_inspect(self.root/'A.mp4', [0,60,119]))
        render('B.mp4', 'testsrc=duration=4', 119)
        self.assertIn('4.0 seconds', self.issues()[0])
        render('B.mp4', 'color=blue', 120)
        self.assertIn('motion', self.issues()[0])
        (self.root / 'B.mp4').write_bytes(b'invalid')
        self.assertTrue(self.issues())


if __name__ == '__main__':
    unittest.main()
