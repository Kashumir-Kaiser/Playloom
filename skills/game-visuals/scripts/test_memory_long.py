"""Real lossless footage and native procfs collection for extended replay benchmarks."""
import base64
from contextlib import redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import memory_gate
import memory_probe

W,H=32,18
PROGRAM = """
import sys
n=0
while True:
    c=sys.stdin.buffer.read(1)
    if c==b'!': break
    if c!=b'+': sys.exit(2)
    i=n%COUNT
    pixel=bytes((i%256,(i//256*91+33)%256,(i*17+69)%256,255))
    sys.stdout.buffer.write(pixel*(W*H))
    sys.stdout.buffer.flush()
    n+=1
"""


def footage(path,fps,seconds):
    frames=[]
    for i in range(fps*seconds):
        pixel=bytes((i%256,(i//256*91+33)%256,(i*17+69)%256,255))
        frames.append(pixel*(W*H))
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba',
        '-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','ffv1','-pix_fmt','bgra',str(path)],
        input=b''.join(frames),check=True,timeout=30)


class LongMemory(unittest.TestCase):
    def test_30_seconds_at_24_native_probe(self):
        with tempfile.TemporaryDirectory() as d:
            clip=Path(d)/'clip.mkv'
            footage(clip,24,30)
            program=f'COUNT=720\nW={W}\nH={H}\n'+PROGRAM
            with redirect_stdout(io.StringIO()):
                data=memory_probe.collect([sys.executable,'-I','-c',program],W,H,24,30)
            self.assertEqual(data['protocol'],'rgba-rss-v2')
            self.assertEqual(len(data['samples']),720)
            data.update(revision='revision',internal=[W,H],renderer='Python native test')
            def inspect():
                return memory_gate.inspect(data,clip,'digest','revision',720,[W,H])
            result=inspect()
            self.assertEqual((result['seconds'],result['fps']),(30,24))
            # Frame 17 is outside the old sparse comparison indices.
            raw=base64.b64decode(data['samples'][17])
            data['samples'][17]=base64.b64encode(bytes(255-x for x in raw)).decode()
            with self.assertRaisesRegex(ValueError,'differs from captured clip at frame 17'):
                inspect()

    def test_real_clock_for_other_cadences(self):
        with tempfile.TemporaryDirectory() as d:
            for fps in (24,30,60):
                clip=Path(d)/f'{fps}.mkv'
                footage(clip,fps,5)
                samples=memory_gate.reference_all(clip,str(fps),W,H,5*fps,fps)
                self.assertEqual(len(samples),5*fps)
                with self.assertRaisesRegex(ValueError,'cadence or frame count'):
                    memory_gate.reference_all(clip,'wrong',W,H,5*fps,60 if fps!=60 else 30)
                with self.assertRaisesRegex(ValueError,'cadence or frame count'):
                    memory_gate.reference_all(clip,'wrong-count',W,H,5*fps-1,fps)

    def test_legacy_mode_and_invalid_options(self):
        for fps in (30,60):
            program=f'COUNT={4*fps}\nW={W}\nH={H}\n'+PROGRAM
            with redirect_stdout(io.StringIO()):
                data=memory_probe.collect([sys.executable,'-I','-c',program],W,H,fps)
            self.assertEqual(data['protocol'],'rgba-rss-v1')
            self.assertNotIn('seconds',data)
            self.assertEqual(len(data['samples']),4*fps)
        for fps,seconds in ((25,4),(24,4),(30,3),(24,True)):
            with self.assertRaises(ValueError):
                memory_probe.collect([],W,H,fps,seconds)


if __name__=='__main__':
    unittest.main()
