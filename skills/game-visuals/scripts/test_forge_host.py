"""Exercise ChatGPT adoption with the real pinned Forge decoder and publisher."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import forge_cell
import forge_host
import forge_media
from forge_bridge import location, digest, read


class WorkspaceAdoption(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace=Path(temp.name).resolve()
        self.project=self.workspace/'game'
        self.project.mkdir()
        self.src=self.workspace/'generated_images/exec-8227846f-5af8-41f0-b531-235acbd0382b.png'
        self.src.parent.mkdir()
        home=location()
        shutil.copyfile(home/'tests/fixtures/real/saku-step-pose.png',self.src)
        doctor=self.workspace/'doctor.json'
        subprocess.run([sys.executable,'-B',home/'skills/generate2dmedia/scripts/forge_doctor.py',
                       '--no-exec','--host-tools','image_gen','--save',doctor],check=True,
                       cwd=self.workspace,capture_output=True)
        self.doc=forge_media.doctor(doctor)
        self.prompt='Paint the village boy taking one step.'
        self.request=dict(prompt=self.prompt,sha256=digest(self.src))

    def adopt(self):
        out=self.workspace/'proof'
        pin=forge_host.capture(self.workspace,{self.src.name:self.request},out)
        shutil.copytree(out/self.src.stem,self.project/'proof')
        env=patch.dict(os.environ,PLAYLOOM_HOST_INDEX=str(out/'index.json'),PLAYLOOM_HOST_INDEX_SHA256=pin)
        env.start()
        self.addCleanup(env.stop)
        self.record=dict(job='proof/job.json',prompt='proof/prompt.txt',sha256=digest(self.src),
                         prompt_sha256=hashlib.sha256(self.prompt.encode()).hexdigest(),route='host_image')

    def check(self):
        forge_media.source('proof/generated.png',self.record,self.doc,self.project.joinpath)

    def test_live_source_and_pinned_job_must_still_agree(self):
        self.adopt()
        self.check()
        self.src.write_bytes(b'overwritten')
        with self.assertRaisesRegex(ValueError,'host output'):
            self.check()

    def test_coordinated_prompt_rewrite_and_legacy_downgrade(self):
        self.adopt()
        (self.project/'proof/prompt.txt').write_text('altered')
        self.record['prompt_sha256']=hashlib.sha256(b'altered').hexdigest()
        with self.assertRaisesRegex(ValueError,'receipt or prompt'):
            self.check()
        path=self.project/self.record['job']
        job=read(path)
        job['promptSha256']=self.record['prompt_sha256']
        job['adoption'].update(method='codex-thread-folder',threadId='replacement')
        job['route']='codex-cli'
        path.write_text(json.dumps(job))
        with self.assertRaisesRegex(ValueError,'receipt or prompt'):
            self.check()

    def test_no_self_issued_index_or_missing_pin(self):
        self.adopt()
        index=Path(os.environ['PLAYLOOM_HOST_INDEX'])
        os.environ.pop('PLAYLOOM_HOST_INDEX_SHA256')
        with self.assertRaisesRegex(ValueError,'untrusted'):
            self.check()
        os.environ['PLAYLOOM_HOST_INDEX_SHA256']=digest(index)
        os.environ['PLAYLOOM_HOST_INDEX']=str(shutil.copy(index,self.project))
        with self.assertRaisesRegex(ValueError,'independent'):
            self.check()

    def test_reject_renamed_linked_and_invalid_artifacts(self):
        out=self.workspace/'receipt'
        for bad in ('../'+self.src.name,'result.png','exec-0000.png'):
            with self.assertRaisesRegex(ValueError,'invalid host'):
                forge_host.original(self.workspace,bad)
        target=self.src.rename(self.workspace/'outside.png')
        self.src.symlink_to(target)
        with self.assertRaisesRegex(ValueError,'linked'):
            forge_host.original(self.workspace,self.src.name)
        self.src.unlink()
        self.src.write_bytes(b'not an image'*500)
        self.request['sha256']=digest(self.src)
        with self.assertRaisesRegex(Exception,'format|PNG|image|size'):
            forge_host.capture(self.workspace,{self.src.name:self.request},out)
        self.assertFalse((out/'index.json').exists())


class Region(unittest.TestCase):
    def test_requires_lossless_static_cell_with_clear_gutter(self):
        with tempfile.TemporaryDirectory() as folder:
            master=Path(folder)/'master.png'
            cell=Path(folder)/'cell.png'
            opts=dict(cycle='none',rows=1,cols=1,role='prop',background='chroma_key',key='green')
            atlas=Image.new('RGB',(50,30),'green')
            atlas.paste('brown',(9,9,18,20))
            atlas.save(master)
            rect=[0,0,24,30]
            atlas.crop(rect).save(cell)
            forge_cell.check(master,cell,rect,opts)
            with self.assertRaisesRegex(ValueError,'altered'):
                forge_cell.check(master,cell,[1,0,25,30],opts)
            with self.assertRaisesRegex(ValueError,'prop'):
                forge_cell.check(master,cell,rect,dict(opts,role='hero'))
            atlas.crop([0,0,17,30]).save(cell)
            with self.assertRaisesRegex(ValueError,'gutter'):
                forge_cell.check(master,cell,[0,0,17,30],opts)
