"""Exercise independent pins, native approvals and decoded raster/joint identity."""
import gzip
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from forge_bridge import LOCK, digest, location, read, verify
import forge_skin as skin


class SkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = location()
        verify(cls.home)
        cls.fixture = cls.home/'tests/fixtures/real'

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)/'candidate'
        self.root.mkdir()
        self.bind = self.root.joinpath

    def test_native_approval_rejects_rehashed_substitution(self):
        source = 'saku-step-pose.png'
        original = self.bind(source)
        original.write_bytes((self.fixture/source).read_bytes())
        prompt = self.bind('source.txt')
        prompt.write_text(next(r['content'] for r in read(self.fixture/'PROVENANCE.json')['fixtures']
                               if r['file']==source))
        output = self.bind('approval')
        options = dict(name='saku', subject='Village boy', identity='Boy in a blue outfit',
                       pose='Step toward viewer', finish='pixel', facing='front', key='green')
        options.update({'class':'hero','subject-height':'470','top-margin':'277'})
        skin.approve(self.home, original, prompt, options, 'existing', output)
        record = dict(path='approval/master.json', options=options,
                      files={p.name:digest(p) for p in output.iterdir()})
        def replay():
            return skin.master(record, source, dict(route='existing', prompt='source.txt'),
                               {digest(original)}, self.home, self.bind)
        self.assertEqual(replay(), [])
        (output/'master.png').write_bytes(original.read_bytes())
        record['files']['master.png'] = digest(original)
        with self.assertRaisesRegex(ValueError,'pixels or spec'):
            replay()

    def test_pixels_and_order(self):
        original = Image.open(self.fixture/'saku-step-master.png').convert('RGBA')
        frames, camera = [], []
        path = self.bind('frames.gz')
        with gzip.open(path, 'wb') as stream:
            for f in range(3):
                image = Image.new('RGBA',(24,32))
                image.paste(original,(f,1))
                pixels = image.tobytes()
                stream.write(pixels)
                pose = dict(root=[f,0,0])
                frames.append(dict(frame=f, sha256=skin.sha(pixels), size=image.size,
                                   pose=skin.pose_hash(pose), used=['saku.png']))
                marker = dict(atlas='boy',index=int(skin.sha(pixels)[:12],16))
                camera.append(dict(frame=f, pose_ids=dict(boy=marker), world_pose=dict(boy=pose)))
        replay = dict(actor='boy', frames=frames, archive=path.name, archive_sha256=digest(path),
                      markers=[1], actions=['step'])
        def run():
            skin.pixels(replay, camera, self.bind, {'saku.png'})
        run()
        replay['markers'] = []
        with self.assertRaisesRegex(ValueError,'missing or unordered'):
            run()
        replay['markers'] = [1]
        camera[1]['world_pose']['boy']['root'][0] += 1
        with self.assertRaisesRegex(ValueError,'joint pose'):
            run()
        camera[1]['world_pose']['boy']['root'][0] -= 1
        frames[0]['sha256'] = frames[1]['sha256']
        with self.assertRaisesRegex(ValueError,'pixels changed'):
            run()
        frames.pop(1)
        with self.assertRaisesRegex(ValueError,'interrupted'):
            run()

    def test_index_outside_candidate(self):
        source = self.fixture/'saku-step-master.png'
        for name in ('asset','receipt','clip','build','input'):
            self.bind(name).write_bytes(source.read_bytes())
        art = dict(assets=['asset'], clip='clip', build='build', replay='input', forge='jobs',
                   inventory={'prop':dict(sources=['asset'])})
        job = dict(kind='skin', actor='boy', replay='record', receipt='receipt')
        self.bind('jobs').write_text(json.dumps(dict(jobs=dict(boy=job))))
        record = dict(schema='playloom.skin-replay.v1', actor='boy', commit=LOCK['commit'],
                      receipt=digest(source), attachments={'prop':'asset'},
                      runtime={k:digest(source) for k in ('asset','clip','build','input')},
                      frames=[dict(frame=i,used=['asset'] if i>4 else []) for i in range(3,8)])
        self.bind('record').write_text(json.dumps(record))
        index = self.root.parent/'index'
        index.write_text(json.dumps(dict(schema='playloom.skin-trust.v1',commit=LOCK['commit'],
                                         entries=[digest(self.bind('record'))])))
        with patch.dict(os.environ, PLAYLOOM_SKIN_TRUST=str(index), PLAYLOOM_SKIN_TRUST_SHA256=digest(index)):
            self.assertEqual(skin.verified_spans(art,self.bind), {'boy':[3,7],'prop':[5,7]})
            self.bind('clip').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'no longer matches'):
                skin.verified_spans(art,self.bind)
            self.bind('record').write_text('{}')
            with self.assertRaisesRegex(ValueError,'missing independent'):
                skin.verified_spans(art,self.bind)
            index.rename(self.bind('index'))
            os.environ['PLAYLOOM_SKIN_TRUST'] = str(self.bind('index'))
            with self.assertRaisesRegex(ValueError,'independent skin replay index'):
                skin.verified_spans(art,self.bind)
