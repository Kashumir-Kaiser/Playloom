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
                        dict(reviewer='review-' + o['run_id'], snapshot='fixture', review_sha256='fixture', frames=[0,60,119]))
        receipt.start()
        self.addCleanup(receipt.stop)
        image = self.root/'scene.ppm'
        image.write_bytes(b'P6\n64 36\n255\n' + bytes(range(256))*27)
        for style in ('pixel','ink','pastel'):
            book = dict(style=style, key='scene.ppm', key_sha256=plan_gate.file_hash(self.root, image.name),
                        palette=dict(light='#ffc552', shadow='#331a63', accent='#fc5500'))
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
