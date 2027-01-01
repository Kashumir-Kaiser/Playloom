"""Offline contract tests. No network, model, or generated files required."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import art_gate as gate
import forge_bridge as bridge


def spec(fmt='3d', view='third-person', proj='perspective'):
    return dict(format=fmt, view=view, projection=proj, style='pixel', kind=fmt)


def trace(fmt='3d', proj='perspective'):
    actor, world = gate.LAYOUT[fmt]
    return dict(format=fmt, projection=proj, actor=actor, world=world,
                geometry=dict(staticTriangles=80, dynamicTriangles=12),
                vertical_fov_deg=58, occlusion='Pier passes in front of actor.',
                samples=[dict(hero=[i,0,0], camera=[i,3,-2], frame=i, near_px=20,
                              far_px=10 if proj=='perspective' else 20, pitch_deg=24)
                         for i in (0,60,119)])


class Views(unittest.TestCase):
    def test_all_geometries(self):
        for fmt, view, proj in [('2d','side','orthographic'),('2.5d','oblique','perspective'),
                                ('3d','third-person','perspective')]:
            gate.camera(spec(fmt,view,proj), trace(fmt,proj))

    def test_wrong_geometry(self):
        for field, value in [('world','layers'),('actor','sprite'),('format','2d'),
                             ('projection','orthographic'), ('vertical_fov_deg',0)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.camera(spec(), dict(trace(), **{field:value}))

    def test_perspective_evidence(self):
        for key,value in [('far_px',20),('far_px',35),('near_px',float('nan')),
                          ('camera',[0,0,0]),('hero',[2,3]),('frame',60)]:
            data=trace()
            data['samples'][0][key]=value
            with self.subTest(field=key), self.assertRaises(ValueError):
                gate.camera(spec(),data)

    def test_flat_and_static(self):
        d=trace('2d','orthographic')
        d['samples'][1]['far_px']=18
        with self.assertRaises(ValueError):
            gate.camera(spec('2d','side','orthographic'),d)
        d=trace()
        for row in d['samples']:
            row.update(hero=[0,0,0],camera=[1,2,3])
        with self.assertRaises(ValueError):
            gate.camera(spec(),d)

    def test_isometric(self):
        d=trace('3d','orthographic')
        s=spec('3d','isometric','orthographic')
        for row in d['samples']:
            row.update(yaw_deg=45,pitch_deg=35.26)
        gate.camera(s,d)
        d['samples'][1]['yaw_deg']=22
        with self.assertRaises(ValueError):
            gate.camera(s,d)

    def test_xr(self):
        with self.assertRaises(KeyError):
            gate.camera(spec(view='xr'),trace())
        gate.camera(spec(view='xr'),dict(trace(),stereo=True,ipd_m=.063))

    def test_overhead(self):
        with self.assertRaises(ValueError):
            gate.camera(spec(view='top-down'),trace())

    def test_brief_locks(self):
        with self.assertRaises(ValueError):
            gate.briefs('camera',['a'],{'a':dict(spec(),kind='top-down')})
        with self.assertRaises(ValueError):
            gate.briefs('visual_dimension',['a'],{'a':dict(spec(),kind='2d')})
        with self.assertRaises(ValueError):
            gate.briefs('art_direction',['a','b'],{
                'a':dict(spec(),kind='pixel'),'b':dict(spec(view='oblique'),kind='ink',style='ink')})


class Evidence(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        for name in ('video','game','input','profile','asset','model','master'):
            (self.root/name).write_text(name)
        self.write('camera',trace())
        self.art=dict(stage='demo',author='one',intent=spec(),camera='camera',clip='video',
                      build='game',geometry_source='model',assets=['asset'],references=['master'],
                      review='review',raster=False,source_credit='original model',replay='input',profile='profile',placeholders=False,
                      approval=dict(source='director:test',status='approved',
                                    sha256=[gate.digest(self.root/'master')]))
        self.write('art',self.art)
        self.review=dict(reviewer='two',model='gpt-6-luna',fork_turns='none',status='pass',
                         observed=spec(),frames=[0,60,119],blockers=[],
                         notes={k:k+' independent synthetic fixture' for k in gate.CHECKS})
        self.freeze()

    def write(self,name,data):
        (self.root/name).write_text(json.dumps(data))

    def freeze(self,production=False):
        self.review['snapshot']=gate.inspect(self.root,'art',production,True)['snapshot']
        self.write('review',self.review)

    def test_approved(self):
        self.assertEqual(gate.inspect(self.root,'art')['reviewer'],'two')

    def test_production_approval(self):
        self.art['stage']='production'
        self.write('art',self.art)
        with self.assertRaises(ValueError):
            self.freeze(True)
        self.art['approval']['source']='message:approval of the final design'
        self.write('art',self.art)
        self.freeze(True)
        gate.inspect(self.root,'art',True)

    def test_bad_review(self):
        for k,v in [('reviewer','one'), ('model','other'),('status','fail'), ('fork_turns','all'),
                    ('blockers',['slides']), ('observed',spec(view='side')), ('frames',[0,60]),
                    ('notes',dict.fromkeys(gate.CHECKS,'all of these look great'))]:
            self.write('review',dict(self.review,**{k:v}))
            with self.subTest(field=k), self.assertRaises(ValueError):
                gate.inspect(self.root,'art')

    def test_changes(self):
        for name in ('asset','input','game','video','master','model','profile'):
            (self.root/name).write_text('changed')
            with self.subTest(name=name), self.assertRaises(ValueError):
                gate.inspect(self.root,'art')
            (self.root/name).write_text(name)

    def test_placeholder_and_path(self):
        for field,value in [('placeholders',True),('build',str(self.root/'game')),
                            ('assets',[]), ('references',[])]:
            self.write('art',dict(self.art,**{field:value}))
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.inspect(self.root,'art')

    def test_sprite_requires_forge(self):
        self.write('art',dict(self.art,intent=spec('2.5d','oblique')))
        self.write('camera',trace('2.5d'))
        with self.assertRaisesRegex(KeyError,'forge'):
            self.freeze()

    def test_install_lock(self):
        with patch.dict(bridge.LOCK,files={'game':gate.digest(self.root/'game')}):
            cache=self.root/'cache'
            bridge.install(cache,self.root)
            bridge.verify(cache)
            (cache/'game').write_text('tampered')
            with self.assertRaises(ValueError):
                bridge.verify(cache)
            with self.assertRaises(ValueError):
                bridge.install(self.root/'broken',cache)
            self.assertFalse((self.root/'broken').exists())

    def test_pinned_forge(self):
        self.write('forge',dict(commit='latest'))
        with self.assertRaisesRegex(ValueError,'Forge revision'):
            gate.forge(self.root/'forge',set(),set(),True)
        self.write('forge',dict(commit=bridge.LOCK['commit'],route='existing',credit='artist',
                                outputs={'game':'bad'}))
        with self.assertRaisesRegex(ValueError,'changed Forge output'):
            gate.forge(self.root/'forge',set(),set(),True)


if __name__ == '__main__':
    unittest.main()
