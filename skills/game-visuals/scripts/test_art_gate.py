"""Offline contract tests. No network, model, or generated files required."""
import json
import subprocess
import tempfile
import sys
from memory_probe import collect
from memory_gate import revision
import unittest
from pathlib import Path
from unittest.mock import patch

import art_gate as gate
import forge_bridge as bridge
from test_backdrop import fixture


def spec(fmt='3d', view='third-person', proj='perspective'):
    return dict(format=fmt, view=view, projection=proj, style='pixel', kind=fmt,style_sha256='c'*64)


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

    def test_hd2d_is_layered(self):
        s=spec('hd-2d','side','orthographic')
        d=trace('hd-2d','orthographic')
        d['samples'][0]['light']=0
        d['samples'][1]['light']=1
        d.update(hd2d=dict(frame=60,pixel_sampling='nearest',light_before=0,light_after=1,
                           regions=dict(hero=[.1,.1,.1,.2],receiver=[.3,.2,.2,.2],control=[.6,.2,.1,.2])))
        d.pop('geometry')
        gate.camera(s,d)
        with self.assertRaises(ValueError):
            gate.camera(s,dict(d,geometry={'staticTriangles':24}))
        with self.assertRaises(ValueError):
            gate.camera(s,dict(d,world='mesh'))
        with self.assertRaises(ValueError):
            gate.intent(dict(s,projection='perspective'))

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
    @classmethod
    def setUpClass(cls):
        # The same procedural moving bars drive the real video encoder and external RSS probe.
        cls.program = """import sys
for i in range(480):
    x = (i%120)*6
    row = b'\\x30\\x70\\x80\\xff'*x + b'\\xff\\xcc\\x30\\xff'*80 + b'\\x33\\x44\\x88\\xff'*(720-x)
    if sys.stdin.buffer.read(1)!=b'+': raise RuntimeError('frame request')
    sys.stdout.buffer.write(row*400)
    sys.stdout.buffer.flush()
if sys.stdin.buffer.read(1)!=b'!': raise RuntimeError('completion')
"""
        cls.command = [sys.executable,'-I','-c',cls.program]
        cls.profile = collect(cls.command,800,400,30)
        once = [*cls.command[:-1],cls.program.replace('range(480)','range(120)')]
        raw = subprocess.run(once,input=b'+'*120+b'!',stdout=subprocess.PIPE,check=True).stdout
        cls.video = subprocess.check_output(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgba',
            '-s','800x400','-r','30','-i','pipe:0','-c:v','mpeg4','-f','matroska','-'],
            input=raw)

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        for name in ('game','input','asset','model','master'):
            (self.root/name).write_text(name)
        (self.root/'video').write_bytes(self.video)
        _, camera = fixture()
        camera.update(format='3d', projection='perspective', world='mesh', actor='mesh',
                      geometry=dict(staticTriangles=100, dynamicTriangles=12),
                      occlusion='Gate passes in front of the runner.')
        for row, frame in zip(camera['samples'], (0,60,119)):
            row.update(frame=frame,hero=[0,0,-1],near_px=20,far_px=10,
                       draws=dict(gate=[.35,.25,.14,.5],castle=[.5,.35,.12,.3],
                                  hero=[.45,.6,.1,.3],sky=[0,0,1,.2]))
        framing = dict(shots=[dict(id='gate',start=0,end=120,camera_mode='locked')],
                       camera_lock=dict(yaw_deg=0,pitch_deg=0,zoom=1))
        camera.update(framing)
        camera['camera_track'] = [
            dict(frame=f,position=[f/60 if f<=60 else 1+(f-60)/59,0,0],
                 world_pose=dict(hero=dict(root=[0,0,-1],
                     joints=dict(lip=[min(f,120-f)/100,0,-1],pivot=[0,0,0]))),
                 **framing['camera_lock']) for f in range(120)]
        self.write('camera',camera)
        (self.root/'reference.ppm').write_bytes(b'P6\n64 36\n255\n' + bytes(range(256))*27)
        book=dict(settlement=dict(kind='none'), cameras={'3d':framing}, style='pixel', key='reference.ppm', key_sha256=gate.digest(self.root/'reference.ppm'),
                  palette=dict(light='#FDD590',shadow='#2A3344',accent='#FF8920'))
        book['interface'] = dict(none='No overlays in this camera study.')
        for k in ('design','scale','edges','materials','lighting','depth','ui_fx'):
            book[k]=k+' concrete art direction fixture'
        book['spatial']=dict(foliage=[],reference=book['key'],sha256=book['key_sha256'],
                             motion='other',rig='hinged gates on a pivot',ratios=dict(width=.3,arm=.5))
        spec_action=dict(id='open',kind='articulation',reference='Iron hinge fixture raises and closes')
        book['spatial']['takes']={'gate':dict(hero='hero',actors=dict(hero=dict(
            motion='other',rig='hinged gates on a pivot',actions=[spec_action],
            assembly=dict(contour='Tall panel between the posts',layers='Band over the panel face',
                          joints='Rolled lip covers the edge',parts=dict(band='panel')))))}
        (self.root/'rig.ppm').write_bytes(b'P6\n64 36\n255\n'+bytes(reversed(range(256)))*27)
        self.write('quality',dict(actor='hero',height=1,
            beats=[dict(id='open',start=0,peak=60,end=119)],
            **{k+'_sha256':gate.digest(self.root/n) for k,n in
               [('build','game'),('clip','video'),('replay','input')]},neutral='rig.ppm',foliage=[],
            action=dict(start=0,peak=60,end=119),ratios=book['spatial']['ratios'],
            motion=[dict(frame=f,root=[0,0,-1],joints=[[min(f,120-f)/100,0,-1],[0,0,0]]) for f in range(120)]))
        self.write('book',book)
        self.art=dict(traces=dict(hero='quality'),quality='quality',stage='demo',author='one',intent=spec(),camera='camera',clip='video',
                      build='game',geometry_source='model',assets=['asset'],references=['master'],
                      review='review',motion_review='director',blind_motion='blind',raster=False,source_credit='original model',replay='input',profile='profile',placeholders=False,
                      approval=dict(source='director:test',status='approved',
                                    sha256=[gate.digest(self.root/'master')]))
        self.art['intent'].update(take='gate',stylebook='book',style_sha256=gate.digest(self.root/'book'))
        self.art['references'].append(book['key'])
        self.art['approval']['sha256'].append(book['key_sha256'])
        self.art['inventory']={k:dict(role=role,sources=[source]) for k,role,source in
                               [('hero','actor','model'),('gate','surface','model'),
                                ('castle','scenery','asset'),('sky','sky','game')]}
        self.art['driver']='driver.py'
        (self.root/'driver.py').write_text(self.program)
        files = {k:gate.digest(self.root/k) for k in ('game','input','video','driver.py','asset','model')}
        self.write('profile',dict(self.profile,revision=revision(self.art,files),
                                  renderer='Python procedural bars', internal=[800,400]))
        self.art['assemblies'] = dict(hero='draws')
        (self.root/'turn.ppm').write_bytes(b'P6\n64 36\n255\n' + (b'\x30\x70\x80'*12 +
            b'\xff\xcc\x30'*6 + b'\x33\x44\x88'*46)*36)
        self.write('draws', dict(actor='hero', sheet='turn.ppm',
            **{k+'_sha256':files[n] for k,n in [('build','game'),('clip','video'),('replay','input')]},
            parts=dict(band=dict(owner='panel',local=[[0,0,0],[79,0,0],[0,399,0]],frames=[
                dict(matrix=[[1,0,0,x],[0,1,0,0],[0,0,0,1]],pixels=[[x,0],[x+79,0],[x,399]])
                for x in range(0,720,6)]))))
        self.write('art',self.art)
        self.review=dict(reviewer='two',model='gpt-6-luna',fork_turns='none',status='pass',
                         first_read=dict(interface={},light_and_scale='Small figures lit from upper left.',
                                         weakest_join='Stone posts meet river foam below.',mismatches=[]),
                         observed=dict(spec(),low_poly=False,motion='other'),motion_frames=[0,119],frames=[0,60,119],blockers=[],
                         notes={k:k+' independent synthetic fixture' for k in (*gate.CHECKS,'background','character_scale','animation','foliage_stability','render_treatment')},
                         assets={k:dict(frame=60,fit='pass',appearance=k+' synthetic appearance fixture',
                                        integration=k+' synthetic integration fixture') for k in self.art['inventory']})
        self.review['assemblies'] = dict(hero=dict(fit='pass',defects=[],
            silhouette='Panel is taller than wide',construction='The golden band defines the moving face',
            deformation='The parallel edges retain their separation',
            parts=dict(band=dict(frame=0,observation='The band meets the left post'))))
        self.review['first_read']['place']='none'
        self.review['first_read']['actions']=[dict(kind='articulation',observation='A hinged panel rises then returns')]
        self.review['actions']=dict(open=dict(read=0,frames=[0,60,119],fit='pass',
            weight='The panel slows under its own load',continuity='The hinge remains fixed through the swing'))
        self.freeze()

    def write(self,name,data):
        (self.root/name).write_text(json.dumps(data))

    def freeze(self,production=False):
        self.review['snapshot']=gate.inspect(self.root,'art',production,True)['snapshot']
        self.write('review',self.review)
        decision=dict(snapshot=self.review['snapshot'],span=[0,119],status='pass',blockers=[])
        self.blind=dict(decision,reviewer='three',model='gpt-6-luna',fork_turns='none',clip_only=True,
            clip_sha256=gate.digest(self.root/'video'),outcome='The passage closes at the end',
            weakest='The far edge is hard to read',actions=[dict(kind='articulation',frame=60,
            weight='The gate eases as it rises',continuity='The edge stays on the pivot')])
        self.director=dict(decision,director='four',actions=dict(open=dict(status='pass',blockers=[],
            read=0,reference='https://example.org/hinge',landmark='Top hinge and the lower rim',
            silhouette='Bar is clear against the wall',contact='Axle remains in its housing',
            secondary='Rigid metal retains its shape',outcome_fit='The viewer identified the closing gate',
            phases=[dict(frame=i,comparison=note) for i,note in zip([0,60,119],[
            'Closed against the left stop','Rotates to the raised position','Returns to the original stop'])])))
        self.write('blind',self.blind)
        self.write('director',self.director)

    def test_spatial_review_preserves_place_veto(self):
        result=gate.inspect(self.root,'art')
        self.assertEqual(result['quality']['settlement'],dict(kind='none',sites={}))
        self.assertIn('foliage_luma_error',result['quality'])
        self.write('review',dict(self.review,first_read=dict(self.review['first_read'],place='village')))
        with self.assertRaisesRegex(ValueError,'blind place'):
            gate.inspect(self.root,'art')

    def test_motion_veto(self):
        for patch in [dict(reviewer='one'),dict(reviewer='two'),dict(reviewer='four'),
                      dict(span=[1,119]),dict(clip_only=False),dict(snapshot='old'),
                      dict(clip_sha256='changed'),dict(blockers=['rigid']),dict(status='fail'),
                      dict(actions=[]),dict(weakest='TODO write this later')]:
            self.write('blind',dict(self.blind,**patch))
            with self.assertRaises(ValueError):
                gate.inspect(self.root,'art')
        self.write('blind',self.blind)
        for patch in [dict(actions={}),dict(status='fail'),dict(blockers=['detached'])]:
            self.write('director',dict(self.director,**patch))
            with self.assertRaises(ValueError):
                gate.inspect(self.root,'art')
        self.director['actions']['open']['phases'].pop()
        self.write('director',self.director)
        with self.assertRaisesRegex(ValueError,'every marked phase'):
            gate.inspect(self.root,'art')

    def test_assembly_capture_is_mandatory(self):
        self.write('art',dict(self.art,assemblies={}))
        with self.assertRaisesRegex(ValueError,'renderer observations'):
            self.freeze()
        self.write('art',self.art)
        data=gate.read(self.root/'draws')
        self.write('draws',dict(data,clip_sha256='d'*64))
        with self.assertRaisesRegex(ValueError,'wrong assembly'):
            self.freeze()
        data['parts']['band']['frames'][38]['pixels'][1][0] += 2
        self.write('draws',data)
        with self.assertRaisesRegex(ValueError,'band frame 38 detached'):
            self.freeze()

    def test_board_places_attachment_on_decoded_frame(self):
        data=gate.inspect(self.root,'art',prepare=True)
        path=self.root/'board.html'
        gate.board.write(path,self.root,data)
        page=path.read_text()
        self.assertIn('band on panel',page)
        self.assertIn('left:9.875%;top:0.0%',page)
        self.assertIn('left:0.0%;top:99.75%',page)

    def test_assembly_review_veto(self):
        actor=self.review['assemblies']['hero']
        for change in (dict(defects=['loose band']),dict(parts={}),dict(fit='fail'),
                       dict(parts=dict(band=dict(frame=1,observation='Edge misses the post')))):
            self.write('review',dict(self.review,assemblies=dict(hero=dict(actor,**change))))
            with self.subTest(change=change),self.assertRaises(ValueError):
                gate.inspect(self.root,'art')
        sheet=self.root/'turn.ppm'
        sheet.write_bytes(sheet.read_bytes()[:-3] + bytes([100,130,170]))
        with self.assertRaisesRegex(ValueError,'stale'):
            gate.inspect(self.root,'art')

    def test_approved(self):
        self.assertEqual(gate.inspect(self.root,'art')['reviewer'],'two')

    def test_action_review_is_specific(self):
        for key,v in [('frames',[0,55,119]),('read',False),('fit','fail'),('weight','ok')]:
            self.write('review',dict(self.review,actions={'open':dict(self.review['actions']['open'],**{key:v})}))
            with self.assertRaises(ValueError):
                gate.inspect(self.root,'art')
        self.review['first_read']['actions'][0]['kind']='run'
        self.write('review',self.review)
        with self.assertRaisesRegex(ValueError,'action mismatch'):
            gate.inspect(self.root,'art')

    def test_missing_actor_or_wrong_replay(self):
        self.write('art',dict(self.art,traces={}))
        with self.assertRaisesRegex(ValueError,'every registered actor'):
            self.freeze()
        self.write('art',self.art)
        trace=gate.read(self.root/'quality')
        self.write('quality',dict(trace,replay_sha256='a'*64))
        with self.assertRaisesRegex(ValueError,'wrong actor'):
            self.freeze()

    def test_reject_unapproved_facets_and_partial_motion_review(self):
        for change in (dict(observed=dict(spec(),low_poly=True,motion='other')),dict(motion_frames=[0,60])):
            self.write('review',dict(self.review,**change))
            with self.assertRaises(ValueError):
                gate.inspect(self.root,'art')

    def test_reject_stale_motion_or_neutral(self):
        self.write('quality',dict(gate.read(self.root/'quality'),height=1.01))
        with self.assertRaisesRegex(ValueError,'stale'):
            gate.inspect(self.root,'art')
        self.freeze()
        (self.root/'rig.ppm').write_bytes((self.root/'reference.ppm').read_bytes())
        with self.assertRaisesRegex(ValueError,'neutral render'):
            self.freeze()


    def reject_profile(self, pattern, **changes):
        previous = gate.read(self.root/'profile')
        self.write('profile',dict(previous,**changes))
        try:
            with self.assertRaisesRegex(ValueError,pattern):
                self.freeze()
        finally:
            self.write('profile',previous)

    def test_launcher_cannot_exclude_a_renderer(self):
        program = """import subprocess,sys
child = subprocess.Popen([sys.executable, '-I','-c','import time;time.sleep(20)'])
try:
    while sys.stdin.buffer.read(1)==b'+':
        sys.stdout.buffer.write(bytes(16*9*4))
        sys.stdout.buffer.flush()
finally:
    child.terminate()
    child.wait()
"""
        with self.assertRaisesRegex(ValueError,'another process'):
            collect([sys.executable,'-I','-c',program],16,9,30)

    def test_changed_geometry_invalidates_benchmark(self):
        files = {k:gate.digest(self.root/k) for k in ('game','input','video','driver.py','asset','model')}
        old=revision(self.art,files)
        self.assertNotEqual(old,revision(self.art,dict(files,model='0'*64)))
        self.reject_profile('different runtime',revision=revision(self.art,dict(files,model='0'*64)))

    def test_memory_growth(self):
        rows = [r[:] for r in self.profile['rows']]
        for r in rows:
            r[1] += r[0]*256
            r[2] += r[0]*256
        self.reject_profile('unstable memory',rows=rows)

    def test_incomplete_or_different_work(self):
        rows = [r[:] for r in self.profile['rows']]
        self.reject_profile('uninterrupted',rows=rows[:-1])
        self.reject_profile('cadence or size',viewport=[320,180])
        self.reject_profile('different runtime',revision='c'*64)
        rows[240][4]=rows[241][4]
        self.reject_profile('nonrepeatable',rows=rows)

    def test_wrong_clip_and_invalid_measurements(self):
        self.reject_profile('differs from captured',samples=list(reversed(self.profile['samples'])))
        rows = [r[:] for r in self.profile['rows']]
        rows[140][1]=True
        self.reject_profile('RSS sample',rows=rows)

    def test_incompatible_or_overlapping_comparisons(self):
        p=gate.inspect(self.root,'art')['memory']
        next_run=dict(p,start_ns=p['end_ns']+1,end_ns=p['end_ns']+10)
        gate.memory_gate.compare([p,next_run])
        with self.assertRaisesRegex(ValueError,'overlapping'):
            gate.memory_gate.compare([p,p])
        for change in (dict(host=['other','machine']),dict(fps=60),dict(viewport=[1280,720])):
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'must match'):
                gate.memory_gate.compare([p,dict(next_run,**change)])

    def test_rig_cannot_be_downgraded_in_review(self):
        self.write('review',dict(self.review,observed=dict(spec(),low_poly=False,motion='biped')))
        with self.assertRaisesRegex(ValueError,'same rig'):
            gate.inspect(self.root,'art')

    def test_unmapped_assets(self):
        for field in ('asset','game','model'):
            with self.subTest(field=field):
                for group in self.art['inventory'].values():
                    if field in group['sources']:
                        group['sources']=['asset' if field != 'asset' else 'game']
                self.write('art',self.art)
                with self.assertRaisesRegex(ValueError,'unmapped'):
                    self.freeze()
                self.set_inventory()

    def set_inventory(self):
        for name,src in dict(hero='model',gate='model',castle='asset',sky='game').items():
            self.art['inventory'][name]['sources']=[src]

    def test_missing_visible_group(self):
        self.art['inventory']['ripple']=dict(role='fx', sources=['game'])
        self.write('art', self.art)
        with self.assertRaisesRegex(ValueError,'no in-scene sample'):
            self.freeze()

    def test_samples_must_exist_in_video(self):
        camera=gate.read(self.root/'camera')
        camera['samples'][-1]['frame']=120
        self.write('camera',camera)
        with self.assertRaisesRegex(ValueError,'exist in the clip'):
            self.freeze()

    def test_misplaced_probe(self):
        camera=gate.read(self.root/'camera')
        camera['samples'][0]['draws']['castle']=[.1,.1,.1,.1]
        self.write('camera',camera)
        with self.assertRaisesRegex(ValueError,'probe misses'):
            self.freeze()

    def test_missing_or_duplicated_observation(self):
        for wrong in [dict(frame=22),dict(fit='fail'),dict(appearance='great'),
                      dict(integration=self.review['assets']['hero']['integration'])]:
            assets=self.review['assets'].copy()
            assets['gate']=dict(assets['gate'],**wrong)
            self.write('review',dict(self.review,assets=assets))
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                gate.inspect(self.root,'art')
        self.write('review',dict(self.review,assets={}))
        with self.assertRaisesRegex(ValueError,'each visible asset'):
            gate.inspect(self.root,'art')

    def test_common_book(self):
        a=self.art['intent']
        b=dict(a,format='2d',kind='2d',view='side',projection='orthographic')
        gate.briefs('visual_dimension',['A','B'],dict(A=a,B=b))
        with self.assertRaisesRegex(ValueError,'style_sha256'):
            gate.briefs('visual_dimension',['A','B'],dict(A=a,B=dict(b,style_sha256='f'*64)))
        (self.root/'book').write_text((self.root/'book').read_text()+' ')
        with self.assertRaisesRegex(ValueError,'style book changed'):
            self.freeze()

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
                    ('first_read',dict(self.review['first_read'],mismatches=['floating pier'])),('blockers',['slides']), ('observed',spec(view='side')), ('frames',[0,60]),
                    ('notes',dict.fromkeys((*gate.CHECKS,'background'),'all of these look great'))]:
            self.write('review',dict(self.review,**{k:v}))
            with self.subTest(field=k), self.assertRaises(ValueError):
                gate.inspect(self.root,'art')

    def test_changes(self):
        for name in ('asset','input','game','video','master','model','profile'):
            original=(self.root/name).read_bytes()
            (self.root/name).write_text('changed')
            with self.subTest(name=name), self.assertRaises(ValueError):
                gate.inspect(self.root,'art')
            (self.root/name).write_bytes(original)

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
