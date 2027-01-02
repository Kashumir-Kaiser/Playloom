"""Integration tests with an actual decoded, cleaned and packaged Forge clip."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

import forge_video
from forge_bridge import DEFAULT, digest


class VideoGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='video-gate-test-')
        cls.root = Path(cls.tmp.name)
        cls.home = Path(os.environ.get('PLAYLOOM_FORGE_HOME',DEFAULT))
        cls.scripts = cls.home/'skills/video2dsprite/scripts'
        def run(tool,*args):
            subprocess.run([sys.executable,'-B',str(cls.scripts/tool),*map(str,args)],
                           check=True,capture_output=True,text=True,timeout=180)
        try:
            for i in range(4):
                im = Image.new('RGBA',(64,64))
                d = ImageDraw.Draw(im)
                d.ellipse((23+i,12,38+i,30),fill=(210,135,74,255))
                d.rectangle((26+i,29,36+i,50),fill=(40,107,170,255))
                im.save(cls.root/f'input{i:02d}.png')
            cls.video = cls.root/'source.mov'
            subprocess.run(['ffmpeg','-v','error','-y','-framerate','12','-i',
                            str(cls.root/'input%02d.png'),'-c:v','qtrle','-pix_fmt','argb',str(cls.video)],
                           check=True,capture_output=True)
            cls.master = cls.root/'master.png'
            cls.master.write_bytes((cls.root/'input00.png').read_bytes())
            run('video2dsprite.py','process','--video',cls.video,'--output-dir',cls.root/'processed',
                '--key-mode','none','--frame-counts','2','--cell-size','64',
                '--body-height','38','--foot-y','56')
            cls.pipeline = cls.root/'processed/pipeline-meta.json'
            clean = sorted((cls.root/'processed/frames-clean').glob('clean_*.png'))
            sha = hashlib.sha256(''.join(digest(p)+'\n' for p in clean).encode('ascii')).hexdigest()
            cls.review = cls.root/'review.json'
            cls.review.write_text(json.dumps(dict(schema='video2dsprite.review_verdict.v1',
                status='accepted',reviewedSha256=sha,issues=[])))
            cls.package = cls.root/'package/animation.json'
            run('engine_export.py','package','--clean-dir',clean[0].parent,'--output-dir',cls.package.parent,
                '--name','walk','--fps','12','--loop-policy','oneshot','--formats','png,packed',
                '--art-source','video','--review',cls.review)
            run('engine_export.py','verify','--package',cls.package.parent)
            cls.visual = cls.root/'visual.json'
            cls.visual.write_text(json.dumps(dict(schema='playloom.video_review.v1',status='accepted',
                sha256={k:digest(p) for k,p in [('master',cls.master),('video',cls.video),('package',cls.package)]},
                identity='The dark blue coat and round head match the approved still.',
                motion='The body moves steadily through all four poses.',
                contact='The feet meet the ground on the same line.',
                edges='The transparent edges are clear over light and dark backgrounds.')))
            manifest = json.loads(cls.package.read_text())
            media = [manifest['poster'],*manifest['fallback']['pages'],manifest['packedAlpha']]
            cls.import_paths = [str((cls.package.parent/r['file']).relative_to(cls.root)) for r in media]
            cls.job = dict(kind='video',imports=cls.import_paths,
                **{k:str(p.relative_to(cls.root)) for k,p in [
                    ('video',cls.video),('master',cls.master),('pipeline',cls.pipeline),
                    ('package',cls.package),('review',cls.review),('visual_review',cls.visual)]},
                files=[str(p.relative_to(cls.root)) for folder in ('processed','package')
                       for p in (cls.root/folder).rglob('*') if p.is_file()])
        except BaseException:
            cls.tmp.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, job=None, refs=None):
        return forge_video.check(job or self.job,self.root.joinpath,self.home,
                                 {digest(self.root/p) for p in self.import_paths},
                                 refs or {digest(self.master)})

    def test_real_package(self):
        self.assertIsInstance(self.check(),list)

    def test_unapproved_master(self):
        with self.assertRaisesRegex(ValueError,'not approved'):
            self.check(refs={'0'*64})

    def test_wrong_runtime_import(self):
        job = dict(self.job,imports=self.import_paths[:-1])
        with self.assertRaisesRegex(ValueError,'runtime imports'):
            self.check(job)

    def test_stale_visual_review(self):
        visual = self.visual.read_text()
        try:
            data = json.loads(visual)
            data['sha256']['package'] = '0'*64
            self.visual.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'visual video review'):
                self.check()
        finally:
            self.visual.write_text(visual)

    def test_registered_hd_finish(self):
        def run(tool,*args):
            p = subprocess.run([sys.executable,'-B',str(self.scripts/tool),*map(str,args)],
                               capture_output=True,text=True,timeout=180)
            self.assertEqual(p.returncode,0,p.stderr+p.stdout)
        prep,reg,finish,pkg = (self.root/n for n in ('prep','reg','finish','hd-package'))
        run('prepare_i2v_input.py','prepare','--master',self.master,'--action','idle',
            '--output-dir',prep,'--canvas','64,64','--anchor','32,50','--scale','1','--margin','0')
        run('register_clip.py','apply','--job',prep/'registration_job.json',
            '--frames',self.root/'processed/frames-clean','--output-dir',reg,
            '--rest-frames','none')
        run('finish_frames.py','hd','--frames',reg,'--output-dir',finish,
            '--target-height','28','--loop-policy','oneshot')
        frames = sorted((finish/'frames').glob('*.png'))
        review = self.root/'hd-review.json'
        sha = hashlib.sha256(''.join(digest(p)+'\n' for p in frames).encode('ascii')).hexdigest()
        review.write_text(json.dumps(dict(schema='video2dsprite.review_verdict.v1',status='accepted',
                                           reviewedSha256=sha,issues=[])))
        run('engine_export.py','package','--clean-dir',finish/'frames','--output-dir',pkg,
            '--name','idle','--fps','12','--loop-policy','oneshot','--formats','png,packed',
            '--art-source','video','--review',review)
        run('engine_export.py','verify','--package',pkg)
        package = pkg/'animation.json'
        visual = self.root/'hd-visual.json'
        visual.write_text(json.dumps(dict(schema='playloom.video_review.v1',status='accepted',
            sha256={k:digest(p) for k,p in [('master',self.master),('video',self.video),('package',package)]},
            identity='The coat and head match the approved design.',
            motion='The body moves through the selected poses.',
            contact='The feet stay on the ground line.',
            edges='Edges are clean on light and dark backgrounds.')))
        manifest = json.loads(package.read_text())
        media = [manifest['poster'],*manifest['fallback']['pages'],manifest['packedAlpha']]
        imports = [str((pkg/r['file']).relative_to(self.root)) for r in media]
        job = dict(self.job,imports=imports,package=str(package.relative_to(self.root)),
                   review=str(review.relative_to(self.root)),visual_review=str(visual.relative_to(self.root)),
                   registration=str((reg/'registration.json').relative_to(self.root)),
                   registration_job=str((prep/'registration_job.json').relative_to(self.root)),
                   finish=str((finish/'finish.json').relative_to(self.root)))
        job['files'] = self.job['files'] + [str(p.relative_to(self.root))
            for folder in (prep,reg,finish,pkg) for p in folder.rglob('*') if p.is_file()]
        self.assertIsInstance(forge_video.check(job,self.root.joinpath,self.home,
                              {digest(self.root/p) for p in imports},{digest(self.master)}),list)


if __name__ == '__main__':
    unittest.main()
