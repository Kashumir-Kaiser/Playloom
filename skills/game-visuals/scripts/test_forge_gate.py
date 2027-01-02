"""Offline release tests against real Forge outputs, including strict rejection paths."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from forge_bridge import digest, read, LOCK, location, verify
import forge_code
import forge_gate
import forge_media


class Project(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve()
        cls.home = location()
        verify(cls.home)
        cls.media = cls.home/'skills/generate2dmedia/scripts'
        cls.real = cls.home/'tests/fixtures/real'
        cls.bridge = Path(__file__).with_name('forge_bridge.py')
        cls.invoke(cls.media/'forge_doctor.py', '--no-exec', '--host-tools', 'image_gen', '--save','doctor.json')
        cls.doctor = forge_media.doctor(cls.root/'doctor.json')

    @classmethod
    def invoke(cls, *argv, **kwargs):
        return subprocess.run([sys.executable, '-B', *argv], cwd=cls.root, check=True,
                              capture_output=True, text=True, timeout=180, **kwargs)

    def bind(self, key):
        p = (self.root/key).resolve(strict=True)
        p.relative_to(self.root)
        return p

    def test_host_adoption_and_changed_prompt(self):
        thread = '0199aa11-2222-7333-8444-955556666777'
        folder = self.root/'codex/generated_images'/thread
        folder.mkdir(parents=True)
        shutil.copyfile(self.real/'saku-step-pose.png', folder/'step.png')
        self.invoke(self.media/'cli_media.py', 'adopt', '--codex-thread', thread,
                    '--output-dir', 'adopted', env=dict(os.environ, CODEX_HOME=str(self.root/'codex')))
        prompt = self.root/'prompt.txt'
        prompt.write_text('One step pose for the village boy')
        src = 'adopted/generated.png'
        record = dict(route='host_image', job='adopted/job.json', sha256=digest(self.bind(src)),
                      prompt=prompt.name, prompt_sha256=digest(prompt))
        forge_media.source(src, record, self.doctor, self.bind)
        prompt.write_text('A completely different image')
        with self.assertRaisesRegex(ValueError,'prompt'):
            forge_media.source(src, record, self.doctor, self.bind)

    def test_sheet_replay_and_exact_warning_resolution(self):
        src = 'saku-step-pose.png'
        shutil.copyfile(self.real/src, self.root/src)
        self.invoke(self.bridge, '--home', self.home, 'build', '--route','existing','--credit','Forge fixture',
                    '--subject','Village boy','--identity','Brown boots and dark hair','--master',src,
                    '--sheet',src, '--rows','1','--cols','1','--cell','256','--key','green','--finish','pixel',
                    '--out','step')
        job = dict(kind='sheet', master=src, sheet=src, receipt='step/forge.json',
                   imports=['step/sprite/sheet-1.png'])
        refs = {digest(self.bind(src))}
        assets = {digest(self.bind(job['imports'][0]))}
        warnings = forge_gate.replay(job, self.bind, self.home, assets, refs)
        self.assertTrue(any('safe_frame' in w for w in warnings))
        with self.assertRaises(ValueError):
            forge_gate.resolutions(warnings,'all warnings reviewed')
        with self.assertRaises(ValueError):
            forge_gate.resolutions(warnings, [{'warning':w,'resolution':'One note reused for every entry.'}
                                               for w in warnings])
        with self.assertRaisesRegex(ValueError,'master'):
            forge_gate.replay(job,self.bind,self.home,assets,set())
        receipt = self.bind(job['receipt'])
        meta = read(receipt)
        spill = self.bind('step/spill/sheet-qc.json')
        edited = read(spill)
        edited['checks'][0]['value'] = 100
        spill.write_text(json.dumps(edited))
        meta['outputs']['spill/sheet-qc.json'] = digest(spill)
        receipt.write_text(json.dumps(meta))
        with self.assertRaisesRegex(ValueError,'replay report differs'):
            forge_gate.replay(job,self.bind,self.home,assets,refs)

    def test_actual_spill_stops_before_publication(self):
        src = self.real/'raw-fox-run-v1.png'
        with self.assertRaises(subprocess.CalledProcessError) as failure:
            self.invoke(self.bridge,'--home',self.home,'build','--route','existing','--credit','Forge fixture',
                        '--master',src,'--subject','Fox','--identity','Orange coat and white muzzle',
                        '--sheet',src,'--background','native_alpha','--rows','2','--cols','4','--out','fox')
        self.assertIn('spill',failure.exception.stderr)
        self.assertFalse((self.root/'fox/forge.json').exists())
        self.assertFalse((self.root/'fox/sprite').exists())

    def test_extra_local_code_rejected(self):
        cache = self.root/'extra'
        cache.mkdir()
        (cache/'sitecustomize.py').write_text('print(1)')
        with self.assertRaisesRegex(ValueError,'unpinned'):
            verify(cache)

    def test_plate_replay_and_uncovered_import(self):
        src = 'meadow-prop-pack-crop.png'
        shutil.copyfile(self.real/src, self.root/src)
        self.invoke(self.bridge,'--home',self.home,'build','--route','existing','--credit','Forge plate',
                    '--map',src,'--size','512x512','--out','plate')
        picture = 'plate/map/background.png'
        record = dict(route='existing', origin='project:Forge regression fixture',sha256=digest(self.bind(src)))
        job = dict(kind='plate', map=src, imports=[picture], receipt='plate/forge.json', media={src:record})
        plan = dict(world='stage', jobs=dict(meadow=dict(groups=['sky'],kind='plate',route='existing')))
        manifest = dict(commit=LOCK['commit'], jobs=dict(meadow=job),doctor='doctor.json')
        art = dict(intent=dict(format='2d', view='side'), assets=[picture],
                   inventory=dict(sky=dict(role='sky',sources=[picture])))
        def check():
            return forge_gate.check(self.root, manifest, art, dict(forge={'2d':plan}),
                                    dict(actor='vector',world='layers'), self.bind, set())
        self.assertIsInstance(check(), list)
        shutil.copyfile(self.real/'saku-step-pose.png',self.root/'hidden.bin')
        art['assets'].append('hidden.bin')
        self.assertTrue(forge_gate.required(dict(art,raster=False),{'actor':'mesh'},self.bind))
        with self.assertRaisesRegex(ValueError,'unverified pictures'):
            check()
        art['assets'].pop()
        record['sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError,'source changed'):
            check()

    def test_no_silent_code_fallback(self):
        with self.assertRaisesRegex(ValueError,'explicit request'):
            forge_media.code_allowed({}, self.doctor, self.home, self.root, self.bind)
        request = self.root/'request'
        request.write_text('Please use code-drawn pixel art.')
        fixed = dict(request='request',request_sha256=digest(request))
        forge_media.code_allowed(fixed,self.doctor,self.home,self.root,self.bind)
        request.write_text('Please use painted art.')
        with self.assertRaisesRegex(ValueError,'request changed'):
            forge_media.code_allowed(fixed,self.doctor,self.home,self.root,self.bind)


class CodeArt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve()
        cls.home = location()
        verify(cls.home)
        shutil.copytree(cls.home/'skills/codeart2d/examples',cls.root,dirs_exist_ok=True)
        material = (cls.root/'dirt-path.material.json').read_text()
        (cls.root/'material.json').write_text(material.replace('"dirt"', '"path"'))

    def render(self, kind, **kwargs):
        out = self.root/kind
        job = dict(kind=kind,**kwargs)
        rows, warnings = forge_code.render(job,self.root.joinpath,self.home,out)
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(digest(out/row['path']),row['sha256'])
        self.assertIsInstance(warnings,list)
        return out

    def test_pixel_rebuild_and_substitution(self):
        job = dict(kind='pixels',spec='slime.pixelspec.json',
                   disclosure='code-drawn, no image model')
        out = self.render('pixels',spec=job['spec'])
        paths = list((out/'green/frames').glob('*.png'))
        self.assertEqual(len(paths),3)
        imports = {digest(p) for p in paths}
        job.update(action='idle',clips='green/clips.json',
                   imports=[p.relative_to(self.root).as_posix() for p in paths],
                   playback=[dict(file=f'pixels/green/frames/{name}.png', duration_ms=ms)
                             for name,ms in zip(('rest','squash','rest','stretch'), (180,120,140,160))])
        with self.assertRaisesRegex(ValueError,'select an exported action'):
            forge_code.check(dict(job, action=None),self.root.joinpath,self.home,imports,set())
        self.assertIsInstance(forge_code.check(job,self.root.joinpath,self.home,imports,set()),list)
        imports.add(digest(self.root/'palette.json'))
        with self.assertRaisesRegex(ValueError,'strict rebuild'):
            forge_code.check(job,self.root.joinpath,self.home,imports,set())

    def test_rig(self):
        out = self.render('rig', rig='hero.rig.svg', anim='hero.anim.json')
        self.assertTrue((out/'frames/walk-00.png').is_file())
        rows = read(out/'codeart-meta.json')['outputs']
        paths = [f'rig/frames/walk-{i:02}.png' for i in range(8)]
        play = [dict(file=p,duration_ms=100) for p in paths]
        job = dict(kind='rig',action='walk',imports=paths,playback=play)
        forge_code.playback(job,self.root.joinpath,rows,out)
        for broken in (play[:1],play[::-1],play[:-1]+[dict(file='rig/frames/idle-00.png',duration_ms=100)],
                       [dict(x,duration_ms=90) for x in play]):
            with self.assertRaisesRegex(ValueError,'wrong clip'):
                forge_code.playback(dict(job,playback=broken,imports=[r['file'] for r in broken]),
                                    self.root.joinpath, rows, out)

    def test_vector(self):
        out = self.render('svg',svg='potion-icons.svg',palette='palette.json')
        self.assertTrue((out/'health/potion-icons.png').is_file())

    def test_fx_runtime(self):
        out = self.render('fx',spec='slash.fx.json')
        self.assertEqual(read(out/'fx-verify.json')['status'],'pass')

    def test_real_tiles_and_playable_layout(self):
        out = self.render('layout',spec='meadow-layout.json',tileset='water-grass-path-wang81.tileset.json',
                          **{'material-spec':'material.json'})
        self.assertTrue(read(out/'map-bundle.json')['tilesets'])

    def test_parallax_and_ambient(self):
        out = self.render('parallax',spec='parallax-gen.json')
        self.assertTrue(read(out/'validate-parallax.json')['passed'])
        plate = 'backdrop.png'
        shutil.copyfile(self.home/'tests/fixtures/real/meadow-prop-pack-crop.png',self.root/plate)
        baked = self.render('ambient',plate=plate,spec='plate-effects.json')
        self.assertEqual(len(read(baked/'ambient-loop.json')['frames']),48)
