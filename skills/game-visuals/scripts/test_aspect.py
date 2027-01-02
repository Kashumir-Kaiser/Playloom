"""Exercise parallax gating against the pinned Forge validator and real images."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

import grounding
from forge_bridge import DEFAULT, digest


class Aspect(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = Path(os.environ.get('PLAYLOOM_FORGE_HOME', DEFAULT))
        self.tool = self.home / 'skills/generate2dmap/scripts/validate_parallax.py'
        self.plan = self.root / 'plan.json'
        self.report = self.root / 'report.json'
        self.size = [96,54]
        self.art = dict(parallax_plan='plan.json', parallax='report.json', inventory={
            'sky': dict(layer=0,sources=['sky.png']),
            'verge': dict(layer=1,sources=['verge.png'])})
        self.plan_data = dict(schema='generate2dmap.parallax_plan.v1', viewport=self.size,
            camera=dict(x=[0,12],y=[0,0],zoom=[1,1],pivot='top-left'),
            aspects=['16:9'], pixel_art=True, layers=[
                dict(id='sky',role='sky',image='sky.png',alpha='opaque',
                     offset=[-10,-10],scroll_factor=[.5,0]),
                dict(id='verge',role='near',image='verge.png',alpha='transparent',
                     offset=[-10,-10],scroll_factor=[1,0])])
        self.images(120)
        self.generate()

    def images(self, height):
        Image.new('RGB',(160,height),(24,43,65)).save(self.root/'sky.png')
        im = Image.new('RGBA',(160,height))
        ImageDraw.Draw(im).rectangle((2,30,150,45),fill=(40,180,60,255))
        im.save(self.root/'verge.png')

    def generate(self):
        self.plan.write_text(json.dumps(self.plan_data))
        if self.report.exists():
            self.report.unlink()
        subprocess.run([sys.executable,'-B',str(self.tool),'--strict-seams','--spec',str(self.plan),
                        '--report',str(self.report)],check=True,capture_output=True,text=True)
        r = json.loads(self.report.read_text())
        r.update(source_plan='plan.json',source_plan_sha256=digest(self.plan))
        self.report.write_text(json.dumps(r))
        self.camera = dict(parallax=dict(viewport=self.size,
            camera=self.plan_data['camera'], layers=[
                {k:l[k] for k in ('id','scale','offset','anchor_px','scroll_factor','repeat')}
                for l in r['layers']]), samples=[])
        for frame,x in enumerate((0,6,12)):
            bounds = {}
            for l in r['layers']:
                start = [l['offset'][i]-l['anchor_px'][i]*l['scale']-v*l['scroll_factor'][i]
                         for i,v in enumerate((x,0))]
                bounds[l['id']] = start + [start[i]+l['display_size'][i] for i in range(2)]
            self.camera['samples'].append(dict(frame=frame,parallax_camera=[x,0,1],
                                                 parallax_bounds=bounds))

    def check(self):
        assets = {digest(self.root/n) for n in ('sky.png','verge.png')}
        return grounding.maps(self.art,dict(view='side'),assets,self.size,self.root.joinpath,
                              camera=self.camera,home=self.home)

    def test_real_report_and_unrelated_warning(self):
        # Fractional scroll produces an upstream pixel-grid warning, which is allowed.
        self.assertTrue(any('sub-pixels' in w for w in self.check()))

    def test_optional_four_three_failure(self):
        self.images(54)
        self.plan_data['layers'][0]['offset'] = [-10,0]
        self.plan_data['layers'][1]['offset'] = [-10,0]
        self.generate()
        r = json.loads(self.report.read_text())
        self.assertTrue(r['passed'])
        self.assertTrue(any('4:3' in w for w in r['warnings']))
        with self.assertRaisesRegex(ValueError,'coverage failed'):
            self.check()

    def test_declared_aspect_failure(self):
        self.plan_data.update(aspects=['16:9','1:2'],aspect_policy='fixed-height')
        self.generate()
        # The original fixed-height sweep passes, but expanding exposes missing canvas.
        with self.assertRaisesRegex(ValueError,'coverage failed'):
            self.check()

    def test_wrong_viewport(self):
        self.size = [96,55]
        with self.assertRaisesRegex(ValueError,'viewport'):
            self.check()

    def test_draw_order(self):
        self.art['inventory']['verge']['layer'] = 0
        with self.assertRaisesRegex(ValueError,'order'):
            self.check()

    def test_missing_samples_and_wrong_camera(self):
        self.camera['samples'] = []
        with self.assertRaisesRegex(ValueError,'sampled'):
            self.check()
        self.generate()
        self.camera['parallax']['camera'] = dict(x=[0,120],y=[0,0],zoom=[1,1],pivot='top-left')
        with self.assertRaisesRegex(ValueError,'envelope'):
            self.check()

    def test_bad_sample_and_transform(self):
        self.camera['samples'][1]['parallax_bounds']['sky'][0] += 5
        with self.assertRaisesRegex(ValueError,'bounds'):
            self.check()
        self.generate()
        self.camera['samples'][1]['parallax_camera'][0] = 13
        with self.assertRaisesRegex(ValueError,'outside'):
            self.check()
        self.generate()
        self.camera['parallax']['layers'][1]['offset'] = [0,0]
        with self.assertRaisesRegex(ValueError,'transform'):
            self.check()

    def test_path_and_hash_binding(self):
        r = json.loads(self.report.read_text())
        other = self.root/'other.json'
        other.write_bytes(self.plan.read_bytes())
        r['source_plan'] = 'other.json'
        self.report.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError,'path and hash'):
            self.check()
        r.update(source_plan='plan.json',source_plan_sha256='0'*64)
        self.report.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError,'path and hash'):
            self.check()

    def test_omitted_result_and_forged_warning(self):
        r = json.loads(self.report.read_text())
        r['aspect_sweep']['aspects'] = []
        r['warnings'] = []
        self.report.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError,'differs from the bound plan'):
            self.check()

    def test_wrong_image_and_unbound_plan_image(self):
        self.art['inventory']['verge']['sources'] = ['sky.png']
        with self.assertRaisesRegex(ValueError,'differs from runtime layer'):
            self.check()
        self.art['inventory']['verge']['sources'] = ['verge.png']
        self.plan_data['layers'][1]['image'] = '../outside.png'
        self.plan.write_text(json.dumps(self.plan_data))
        r = json.loads(self.report.read_text())
        r['source_plan_sha256'] = digest(self.plan)
        self.report.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError,'differs from runtime layer'):
            self.check()

    def test_coverage_cannot_be_disabled(self):
        self.plan_data['layers'][1]['require_canvas_coverage'] = False
        self.generate()
        with self.assertRaisesRegex(ValueError,'coverage disabled'):
            self.check()


if __name__ == '__main__':
    unittest.main()
