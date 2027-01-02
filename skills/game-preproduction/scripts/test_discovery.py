"""Exercise the real CLI and ledger. test_visual_gate covers the media decoder."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import plan_gate


SOURCE = ('--source', 'message:fixture', '--why', 'direct choice')
AXIS = 'visual_dimension'


class Discovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ledger = self.root / 'decisions.json'
        # This suite exercises ordering. Media and independent art receipts have separate suites.
        receipt = patch('visual_gate.art_receipt', side_effect=lambda o,root,b:
                        dict(reviewer='review-' + o['run_id'], snapshot='fixture', review_sha256='fixture', frames=[0,60,119],
                             memory=dict(host=['test','local'], viewport=[800,400],fps=30,
                                         start_ns=2*ord(o['id']),end_ns=2*ord(o['id'])+1)))
        receipt.start()
        self.addCleanup(receipt.stop)
        image = self.root/'scene.ppm'
        image.write_bytes(b'P6\n64 36\n255\n' + bytes(range(256))*27)
        for style in ('pixel','ink','pastel'):
            book = dict(style=style, key='scene.ppm', key_sha256=plan_gate.file_hash(self.root, image.name),
                        palette=dict(light='#ffc552', shadow='#331a63', accent='#fc5500'))
            book['settlement'] = dict(kind='none')
            book['cameras'] = {fmt:dict(shots=[dict(id='approach',start=0,end=120,camera_mode='locked')],
                camera_lock=dict(yaw_deg=0,pitch_deg=0,zoom=1)) for fmt in ('2d','hd-2d','2.5d','3d')}
            book['acting'] = dict(props={},actors=dict(hero=dict(rig='biped',front='nose',back='neck',
                links=[['nose','neck'],['neck','hip']],actions=[dict(id='step',kind='travel',
                start=0,peak=60,end=119,reference='Reference walk with grounded stop')])))
            book['forge'] = {fmt:dict(world='mesh' if fmt=='2.5d' else 'stage',
                jobs=dict(hero=dict(kind='painted',groups=['hero'],action='walk',route='existing')))
                for fmt in ('2d','2.5d','hd-2d')}
            book['spatial'] = dict(props=[], foliage=[], motion='biped',
                                   takes=dict(approach=dict(hero='hero',actors=dict(hero=dict(
                                       motion='biped',assembly=dict(
                                           contour='Short hood above broad sleeves',
                                           layers='Sash over the travelling coat',
                                           joints='Boot overlaps the bent shin',
                                           parts=dict(clasp='torso',buckle='foot')),
                                       actions=[dict(id='step',kind='walk',
                                       reference='Reference walk with grounded stop')])))),
                                   ratios=dict(head=.4, hip=.32, shoulders=.29),
                                   reference=book['key'], sha256=book['key_sha256'])
            book['interface'] = dict(none='No overlays in this camera study.')
            for k in ('design','scale','edges','materials','lighting','depth','ui_fx'):
                book[k] = k + ' specific art direction fixture'
            (self.root/(style+'.json')).write_text(json.dumps(book))
        self.cli('init')

    def cli(self, operation, *args, blocked=False):
        before = self.ledger.read_bytes() if blocked else None
        if operation == 'options' and '--brief' not in args:
            axis, *ids = args
            specs = {}
            for i, name in enumerate(ids):
                fmt = ('2d', '2.5d','3d')[i] if axis == AXIS else '2d'
                prior = self.data().get('comparisons', {}).get(AXIS, {})
                chosen = self.data()['decisions'][AXIS].get('choice')
                if axis != AXIS and chosen in prior.get('briefs', {}):
                    fmt = prior['briefs'][chosen]['format']
                if axis!='visual_dimension' and plan_gate.full_3d(self.data()):
                    fmt='3d'
                view = ('top-down','side','oblique')[i] if axis == 'camera' else 'side'
                if self.data()['decisions']['camera'].get('choice') == 'A':
                    view = 'top-down'
                style = ('pixel','ink','pastel')[i] if axis == 'art_direction' else 'pixel'
                kind = {AXIS:fmt,'camera':view,'art_direction':style}.get(axis, name)
                specs[name] = dict(format=fmt, view=view, style=style, stylebook=style+'.json', kind=kind, projection='orthographic')
            path = self.root / 'brief.json'
            path.write_text(json.dumps(specs))
            args = (*args, '--brief', str(path))
        argv = ['plan_gate.py', operation, str(self.ledger), *args]
        with patch('sys.argv', argv), redirect_stdout(io.StringIO()) as output:
            code = plan_gate.main()
        result = json.loads(output.getvalue())
        if blocked:
            self.assertNotEqual(code, 0, argv)
            self.assertEqual(self.ledger.read_bytes(), before, argv)
        else:
            self.assertEqual(code, 0, (argv, result))
        if result.get('action') in ('ask', 'show_and_ask'):
            self.assertEqual(result['question'].count('?'), 1)
        return result

    def data(self):
        return json.loads(self.ledger.read_text())

    def concept(self):
        first = self.cli('prefill', 'genre', 'JRPG', '--source',
                         'message:old style japanese rpg', '--why', 'explicit genre')
        self.assertEqual(first['decision'], 'idea')
        self.assertEqual(first, self.cli('next'))
        step = self.cli('record', 'idea', 'Defeat the Demon King', *SOURCE)
        self.assertEqual(step['decision'], 'core_loop')
        step = self.cli('record', 'core_loop', 'Explore and battle', *SOURCE)
        self.assertEqual((step['decision'], step['action']), (AXIS, 'plan_demos'))
        self.assertNotIn('question', step)

    def present(self, key, kinds=('2d', '2.5d', '3d'), blocked=False):
        items = []
        for name, kind in zip('ABC', kinds):
            clip = self.root / f'{key}-{name}.mp4'
            clip.write_bytes(clip.name.encode())
            items.append(dict(id=name, model='gpt-6-luna', kind=kind,
                              run_id=clip.stem, clip=clip.name))
        path = self.root / 'manifest.json'
        path.write_text(json.dumps(dict(axis=key, options=items)))
        with patch('visual_gate._inspect', return_value=None):
            return self.cli('present', key, str(path), blocked=blocked)

    def test_pixel_jrpg_needs_distinct_hd2d_preview(self):
        self.cli('prefill','idea','pixel rpg japanese streotypical demon king conquest gig',*SOURCE)
        self.cli('prefill','genre','JRPG',*SOURCE)
        self.cli('prefill','art_direction','pixel art',*SOURCE)
        step = self.cli('record','core_loop','Explore and battle',*SOURCE)
        self.assertEqual(step['include_formats'], ['2.5d','hd-2d'])
        self.cli('options',AXIS,'A','B','C',blocked=True)
        path = self.root/'directions.json'
        dirs = {k:dict(kind=fmt,format=fmt,style='pixel',stylebook='pixel.json',view='oblique',projection='orthographic')
                for k,fmt in [('B','2.5d'),('D','hd-2d')]}
        path.write_text(json.dumps(dirs))
        step = self.cli('options',AXIS,'B','D','--brief',str(path))
        self.assertEqual(step['action'],'capture_demos')
        self.assertNotIn('question',step)
        self.assertNotEqual(step['briefs']['B']['format'],step['briefs']['D']['format'])
        self.cli('record',AXIS,'HD-2D','--choice','D',*SOURCE,blocked=True)

    def test_honors_explicit_rendering_limits(self):
        self.cli('prefill','art_direction','Pixel art',*SOURCE)
        self.concept()
        path = self.root/'limits.json'
        path.write_text(json.dumps({k:dict(kind=fmt,format=fmt,style='pixel',stylebook='pixel.json',view='side',
                        projection='orthographic') for k,fmt in [('A','2d'),('B','2.5d')]}))
        args = ('options',AXIS,'A','B','--brief',str(path),'--scope-source')
        self.cli(*args,'message:',blocked=True)
        step = self.cli(*args,'message:only compare plain 2D and plain 2.5D')
        self.assertEqual(step['action'],'capture_demos')
        self.assertEqual(self.data()['comparisons'][AXIS]['excluded_formats'],['hd-2d'])

    def test_old_style_japanese_rpg(self):
        self.concept()
        for key in ('narrative', 'factions_npcs', 'progression', 'engine_runtime', AXIS):
            self.cli('record', key, 'premature', *SOURCE, blocked=True)
        for key in (AXIS, 'art_direction', 'camera'):
            step = self.cli('options', key, 'A', 'B', 'C')
            self.assertEqual(step['action'], 'capture_demos')
            self.assertNotIn('question', step)
            self.present(key, ('2d', '3d'), blocked=True)
            self.cli('record', key, '2d', '--choice', 'A', *SOURCE, blocked=True)
            kinds = {AXIS: ('2d', '2.5d', '3d'), 'art_direction': ('pixel', 'ink', 'pastel'),
                     'camera': ('top-down', 'side', 'oblique')}[key]
            step = self.present(key, kinds)
            self.assertEqual(step['action'], 'show_and_ask')
            self.cli('record', key, 'invalid', '--choice', 'Z', *SOURCE, blocked=True)
            step = self.cli('record', key, kinds[0], '--choice', 'A', *SOURCE)
        for key, answer in [('platforms', 'Windows 11'), ('distribution', 'download'),
                            ('network', 'offline'), ('hardware', 'integrated graphics'),
                            ('budgets', '60 FPS'), ('controls', 'keyboard')]:
            self.assertEqual(step['decision'], key)
            step = self.cli('record', key, answer, *SOURCE)
        self.assertEqual(step['decision'], 'combat_mode')

    def test_mislabelled_geometry_or_camera_blocks_registration(self):
        self.concept()
        path = self.root / 'bad.json'
        spec = dict(kind='2d',format='2d',style='pixel',projection='orthographic',view='side')
        path.write_text(json.dumps(dict(A=spec,B=dict(spec,kind='3d'))))
        self.cli('options', AXIS,'A','B','--brief',str(path),blocked=True)
        self.cli('options', AXIS,'A','B','C')
        self.present(AXIS)
        self.cli('record', AXIS,'2d','--choice','A',*SOURCE)
        path.write_text(json.dumps(dict(A=dict(spec,kind='pixel',format='3d'),
                                        B=dict(spec,kind='ink',style='ink',stylebook='ink.json',format='3d'))))
        self.cli('options','art_direction','A','B','--brief',str(path),blocked=True)

    def test_reject_changed_reference_before_build_and_after_selection(self):
        self.concept()
        self.cli('options', AXIS, 'A', 'B', 'C')
        book = self.root/'pixel.json'
        original = book.read_text()
        book.write_text(original+' ')
        self.cli('next', blocked=True)
        book.write_text(original)
        self.present(AXIS)
        self.cli('record', AXIS,'2d','--choice','A',*SOURCE)
        self.cli('options','art_direction','A','B','C')
        self.present('art_direction', ('pixel','ink','pastel'))
        self.cli('record','art_direction','pixel','--choice','A',*SOURCE)
        # Receipt lookup is stubbed in this ordering suite. The new camera batch
        # must independently reject a replacement book with the same style label.
        book.write_text(original+' ')
        self.cli('options','camera','A','B','C',blocked=True)

    def test_stale_media_before_or_after_selection(self):
        self.concept()
        self.cli('options', AXIS, 'A', 'B', 'C')
        self.present(AXIS)
        clip = self.root / f'{AXIS}-B.mp4'
        original = clip.read_bytes()
        clip.unlink()
        self.cli('next', blocked=True)
        self.cli('record', AXIS, '2d', '--choice', 'A', *SOURCE, blocked=True)
        clip.write_bytes(original)
        self.cli('record', AXIS, '2d', '--choice', 'A', *SOURCE)
        clip.write_bytes(b'changed')
        self.cli('next', blocked=True)

    def test_known_visuals_skip_to_platform(self):
        self.concept()
        for key, value in [('visual_dimension', 'Flat 2D'), ('art_direction', 'Pixel art'),
                           ('camera', 'Fixed top-down'), ('platforms', 'Windows 11'),
                           ('distribution', 'Standalone')]:
            self.assertEqual(self.cli('next')['decision'], key)
            self.cli('prefill', key, value, *SOURCE)
        self.assertIn('offline', self.cli('next')['allowed_values'])
        step = self.cli('record', 'network', 'offline single player', *SOURCE)
        self.assertEqual(step['decision'], 'hardware')
        self.assertEqual(self.data()['decisions']['network']['value'], 'offline')

    def test_full_3d_asks_style_immediately_and_reopens_dependents(self):
        self.concept()
        self.cli('options', AXIS, 'A', 'B', 'C')
        self.present(AXIS)
        step = self.cli('record', AXIS, '3D', '--choice', 'C', *SOURCE)
        self.assertEqual((step['decision'], step['action']), ('art_direction', 'ask'))
        self.assertIn('3D rendering style', step['question'])
        self.assertIn('see options', step['question'])
        self.assertEqual(step, self.cli('next'))
        for answer in ('3D', 'not sure', 'show options','skip','not cel-shaded','anything is fine',
                       'pixel art','cel-shaded or realistic','either ink or cel-shaded'):
            self.cli('record', 'art_direction', answer, *SOURCE, blocked=True)
        self.cli('record', 'camera', 'side', *SOURCE, blocked=True)
        step = self.cli('record', 'art_direction', 'Painterly with textured materials', *SOURCE)
        self.assertEqual((step['decision'], step['action']), ('camera', 'plan_demos'))
        self.cli('reopen', AXIS, '--why', 'Use 2.5D instead')
        self.assertEqual(self.data()['decisions']['art_direction']['status'], 'pending')
        self.cli('prefill', AXIS, '2.5D with 3D environments', *SOURCE)
        self.assertEqual(self.cli('next')['action'], 'plan_demos')

    def test_plain_3d_and_upfront_style(self):
        self.concept()
        step = self.cli('prefill', AXIS, 'Fully 3D', *SOURCE)
        self.assertEqual((step['decision'], step['action']), ('art_direction', 'ask'))
        step = self.cli('prefill', 'art_direction', 'Cel-shaded', *SOURCE)
        self.assertEqual(step['decision'], 'camera')
        self.cli('reopen', 'art_direction', '--why', 'Change the style')
        self.assertEqual(self.cli('next')['action'], 'ask')
        step = self.cli('options', 'art_direction', 'A', 'B', 'C')
        self.assertEqual(step['action'], 'capture_demos')
        step = self.present('art_direction', ('pixel', 'ink', 'pastel'))
        self.assertEqual(step['action'], 'show_and_ask')
        step = self.cli('record', 'art_direction', 'ink', '--choice', 'B', *SOURCE)
        self.assertEqual(step['decision'], 'camera')

    def test_upfront_dimension_and_style_in_either_order(self):
        for first in ('style', 'dimension'):
            with self.subTest(first=first):
                self.ledger = self.root / (first + '.json')
                self.cli('init')
                values = [('art_direction', 'Realistic'), (AXIS, '3D')]
                if first == 'dimension':
                    values.reverse()
                for key, value in values:
                    self.cli('prefill', key, value, *SOURCE)
                self.cli('prefill', 'idea', 'A ranger quest', *SOURCE)
                self.cli('prefill', 'genre', 'RPG', *SOURCE)
                self.cli('prefill', 'core_loop', 'Explore and battle', *SOURCE)
                self.assertEqual(self.cli('next')['decision'], 'camera')

    def test_non_3d_formats_keep_visual_style_comparison(self):
        for fmt in ('2D', 'HD-2D', '2.5D', '2.5D with 3D models'):
            with self.subTest(fmt=fmt):
                if self.data()['decisions'][AXIS]['status'] != 'pending':
                    self.cli('reopen', AXIS, '--why', 'test format')
                self.cli('prefill', AXIS, fmt, *SOURCE)
                if self.data()['decisions']['idea']['status'] == 'pending':
                    self.cli('prefill', 'idea', 'A ranger quest', *SOURCE)
                    self.cli('prefill', 'genre', 'RPG', *SOURCE)
                    self.cli('prefill', 'core_loop', 'Explore and battle', *SOURCE)
                step = self.cli('next')
                self.assertEqual((step['decision'], step['action']), ('art_direction', 'plan_demos'))

    def test_low_poly_requires_affirmative_evidence(self):
        self.concept()
        self.cli('prefill', AXIS, '3D', *SOURCE)
        spec = dict(kind='low-poly', format='3d', style='low-poly', stylebook='pixel.json',
                    view='side', projection='orthographic')
        path = self.root / 'poly.json'
        path.write_text(json.dumps(dict(A=spec, B=dict(spec, kind='ink', style='ink', stylebook='ink.json'))))
        args = ('options', 'art_direction', 'A', 'B', '--brief', str(path))
        self.cli(*args, blocked=True)
        self.cli(*args, '--low-poly-source', 'message:avoid low-poly', blocked=True)
        self.cli(*args, '--low-poly-source', 'message:', blocked=True)
        spec['low_poly_request'] = 'message:use low-poly'
        path.write_text(json.dumps(dict(A=spec, B=dict(spec, kind='ink'))))
        self.cli(*args, blocked=True)
        del spec['low_poly_request']
        # Match the reference style so the evidence can be registered.
        book = json.loads((self.root/'pixel.json').read_text())
        book['style'] = 'low-poly'
        (self.root/'poly-book.json').write_text(json.dumps(book))
        spec['stylebook'] = 'poly-book.json'
        path.write_text(json.dumps(dict(A=spec, B=dict(spec, kind='ink', style='ink', stylebook='ink.json'))))
        step = self.cli(*args, '--low-poly-source', 'message:Please compare low-poly')
        self.assertEqual(step['briefs']['A']['low_poly_request'], 'message:Please compare low-poly')

    def test_user_selected_low_poly_is_preserved(self):
        self.concept()
        self.cli('prefill', AXIS, '3D', *SOURCE)
        step = self.cli('record', 'art_direction', 'Low-poly', '--source',
                        'message:Low-poly', '--why', 'User selected it')
        self.assertEqual(step['decision'], 'camera')
        self.cli('options', 'camera','A','B',blocked=True)
        book=json.loads((self.root/'pixel.json').read_text())
        book['style']='Low-poly'
        (self.root/'poly.json').write_text(json.dumps(book))
        path=self.root/'views.json'
        path.write_text(json.dumps({k:dict(format='3d',kind=v,view=v,projection='perspective',
                        style='Low-poly',stylebook='poly.json') for k,v in [('A','oblique'),('B','side')]}))
        step=self.cli('options','camera','A','B','--brief',str(path))
        self.assertEqual(step['briefs']['A']['low_poly_request'], 'message:Low-poly')

    def test_ambiguous_permission_and_earlier_pixel_prefill(self):
        self.concept()
        self.cli('prefill','art_direction','pixel art',*SOURCE)
        self.assertEqual(self.cli('prefill',AXIS,'3D',*SOURCE)['action'],'ask')
        for source in ('Maybe low-poly, not sure', 'full 3D', 'low-poly is unwanted', 'no low poly',
                       'I dislike low-poly', 'low-poly? no thanks', 'Could use low poly or realistic',
                       'Low-poly is optional', 'why low poly?', 'the previous clip was low-poly'):
            self.cli('record','art_direction','low-poly','--source','message:'+source,
                     '--why','Unclear request',blocked=True)
        self.assertEqual(self.cli('next')['decision'],'art_direction')

    def test_style_with_exclusion(self):
        self.concept()
        self.cli('prefill',AXIS,'3D',*SOURCE)
        step=self.cli('record','art_direction','cel-shaded, no low-poly',
                      '--source','message:Use cel-shaded, no low-poly','--why','Explicit preference')
        self.assertEqual(step['decision'],'camera')
        self.assertEqual(self.data()['decisions']['art_direction']['value'],'cel-shaded')

    def test_reject_undecided_geometry(self):
        self.concept()
        for answer in ['not full 3D','maybe 3D','3D or 2.5D','no 3D please']:
            self.cli('prefill',AXIS,answer,*SOURCE,blocked=True)
        self.assertEqual(self.cli('prefill',AXIS,'3D pixel art',*SOURCE)['action'],'ask')

    def test_no_prefill_after_visual_batch_opens(self):
        self.concept()
        self.cli('options', AXIS, 'A', 'B')
        self.cli('prefill', AXIS, 'flat', *SOURCE, blocked=True)
        self.cli('options', AXIS, 'A', 'C', blocked=True)
        self.cli('record', 'art_direction', 'pixel art', *SOURCE, blocked=True)

    def test_existing_ledger_and_resume(self):
        legacy = plan_gate.blank()
        legacy['decisions']['genre'].update(status='confirmed', value='JRPG',
            source='message:old style japanese rpg', rationale='supplied')
        self.ledger.write_text(json.dumps(legacy))
        self.assertEqual(self.cli('next')['decision'], 'idea')
        self.cli('record', 'idea', 'Travel to the castle', *SOURCE)
        edited = self.data()
        edited['decisions']['genre']['value'] = 'simulation'
        self.ledger.write_text(json.dumps(edited))
        self.cli('next', blocked=True)
        self.cli('check', blocked=True)

    def test_agreement_before_delegated_selection(self):
        self.concept()
        self.cli('delegate', 'dimensionality', '--why', 'reach 60 FPS',
                 '--source', 'message:choose dimension for me')
        self.cli('options', AXIS, 'A', 'B', 'C')
        step = self.present(AXIS)
        self.assertEqual(step['action'], 'select_delegated')
        self.assertNotIn('question', step)
        self.cli('record', AXIS, '2d', *SOURCE, blocked=True)
        self.cli('record', AXIS, '2d', '--choice', 'A', *SOURCE)
        self.cli('reopen', AXIS, '--why', 'test new alternatives')
        self.cli('options', AXIS, 'A', 'B', 'C')
        self.present(AXIS, blocked=True)  # archived reviewer IDs cannot be reused

    def test_offline_then_online(self):
        self.cli('prefill', 'network', 'offline', *SOURCE)
        self.cli('prefill', 'player_scale', '1000', *SOURCE, blocked=True)
        rows = self.data()['decisions']
        excluded = [k for k, r in rows.items() if r['status'] == 'not_applicable']
        self.assertEqual(len(excluded), 6)
        self.cli('reopen', 'network', '--why', 'scope changed')
        self.cli('prefill', 'network', 'dedicated', *SOURCE)
        rows = self.data()['decisions']
        self.assertTrue(all(rows[k]['status'] == 'pending' for k in excluded))
        self.assertEqual(self.cli('next')['decision'], 'idea')

    def test_contradictory_prefill(self):
        self.cli('prefill', 'player_scale', '5000 concurrent online', *SOURCE)
        self.cli('prefill', 'network', 'offline', *SOURCE, blocked=True)

    def test_delegation(self):
        self.cli('delegate', 'concept', '--why', 'short sessions', '--source', 'message:', blocked=True)
        step = self.cli('delegate', 'concept', '--why', 'short sessions', '--source', 'message:you choose')
        self.assertEqual(step['action'], 'research')
        self.assertNotIn('question', step)
        self.cli('record', 'idea', 'A ten-minute quest', *SOURCE)
        self.assertEqual(self.data()['decisions']['idea']['status'], 'delegated')
        self.assertEqual(self.cli('next')['decision'], 'genre')

    def test_full_interview_approval_and_revision(self):
        approval = ('approve', 'plan.md', '--source', 'message:I approve')
        self.cli(*approval, blocked=True)
        step = self.cli('next')
        visited = []
        for _ in range(64):
            key = step['decision']
            if step['phase'] not in visited:
                visited.append(step['phase'])
            choice = []
            value = 'dedicated' if key == 'network' else 'fixture'
            if step['action'] == 'plan_demos':
                self.cli('options', key, 'A', 'B', 'C')
                self.present(key)
                value = '2d'
                choice = ['--choice', 'A']
            if step['action'] == 'research':
                self.cli('record', key, value, *SOURCE, blocked=True)
            step = self.cli('record', key, value, *SOURCE, *choice, '--evidence', 'message:test')
        self.assertEqual(step['action'], 'request_approval')
        self.assertEqual(step['question'].count('?'), 1)
        self.assertEqual(visited + [step['phase']], [
            'concept', 'dimensionality', 'art', 'camera', 'platform', 'distribution',
            'network', 'hardware', 'input', 'gameplay', 'scope', 'progression',
            'narrative', 'presentation', 'architecture', 'verification', 'approval'])
        self.cli(*approval, blocked=True)
        plan = self.root / 'plan.md'
        plan.write_text('reviewed plan')
        self.assertEqual(self.cli(*approval)['action'], 'approved')
        self.cli('check', '--require-approval')
        plan.write_text('different plan')
        self.cli('check', '--require-approval', blocked=True)
        plan.write_text('reviewed plan')
        step = self.cli('reopen', 'platforms', '--why', 'mobile requested')
        self.assertEqual(step['decision'], 'platforms')
        data = self.data()
        for key in ('controls', 'hardware', 'engine_runtime', 'verification', 'planning'):
            self.assertEqual(data['decisions'][key]['status'], 'pending')
        self.assertEqual(data['decisions']['art_direction']['status'], 'confirmed')
        self.assertEqual(data['plan_approval']['status'], 'pending')
        self.assertEqual(data['history'][-1]['approval']['status'], 'approved')


if __name__ == '__main__':
    unittest.main()
