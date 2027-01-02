"""Protocol regressions using a two-state game rule in a disposable candidate."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import strict_checks as gate

# The example rule toggles a bit. Check the complete two-state truth table.
DRIVER = """
import ast, json, os, runpy, sys, time
from pathlib import Path

kind, mode = sys.argv[1:]
key = os.environ['PLAYLOOM_CHECK_ID']
nonce = os.environ['PLAYLOOM_NONCE']
path = Path('switch.py')
source = path.read_text()
control = mode == 'mutant'
if control:
    source = source.replace('toggle','other') if kind == 'inventory' else source.replace('1-x','x')
fn = {}
exec(source,fn)
name = 'toggle'
if kind == 'inventory':
    names = [f.name for f in ast.parse(source).body if isinstance(f,ast.FunctionDef)]
    good = names == ['toggle']
    observed = path.name if good else names
elif kind == 'proof':
    values = [fn['toggle'](v) for v in (0,1)]
    good = values == [1,0]
    observed = dict(tool='truth table v1',theorem='output complements input',scope='one bit') if good else values
else:
    name = 'switch::'+kind
    if kind == 'runtime' and not control:
        fn = runpy.run_path(str(path))
    observed = fn['toggle'](0)
    good = observed == 1

row = dict(name=name,status='passed' if good else 'failed',observed=observed)
result = dict(id=key,nonce=nonce,cases=[row])
if mode == 'stale': result['nonce']='old'
if mode == 'replace': row['name']='different'
if mode == 'extra': result['skipped']=1
if mode == 'wrong': row['observed']=True
if mode == 'empty': result['cases']=[]
if mode == 'duplicate': result['cases']*=2
if mode == 'warning': print('failed assertion',file=sys.stderr)
if mode == 'timeout': time.sleep(20)
if mode == 'write': path.write_text('def toggle(x): return x')
if mode in ('skipped','ignored','xfail','xpass','failed'): row['status']=mode
if mode == 'blank': sys.exit(0)
print(json.dumps(result))
sys.exit(1 if not good or mode=='nonzero' else 0)
"""


class StrictChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.game, self.trust = self.base/'game', self.base/'trust'
        self.game.mkdir()
        self.trust.mkdir()
        (self.trust/'check.py').write_text(DRIVER)
        (self.game/'switch.py').write_text('def toggle(x): return 1-x\n')
        sha = gate.fingerprint(self.game/'switch.py')
        row = dict(kind='technical',dependencies=[],artifact_path='switch.py')
        self.policy = dict(version=1,files=gate.snapshot(self.trust),deliverables={'switch':row},checks=[])
        for kind, expected, wrong in (
            ('inventory','switch.py',['other']),
            ('proof',dict(tool='truth table v1',theorem='output complements input',scope='one bit'),[0,1]),
            ('test',1,0), ('runtime',1,0)):
            case = 'toggle' if kind in ('inventory','proof') else 'switch::'+kind
            self.policy['checks'].append(dict(id=kind,kind=kind,driver='check.py',args=[kind,'run'],
                timeout=5,expected={case:expected},control=dict(case=case,observed=wrong,args=[kind,'mutant'])))
        # Unit fixtures exercise receipt parsing only. They never represent a production playtest.
        (self.game/'evidence.txt').write_text('Unit test evidence for the two-state protocol fixture.')
        attempt = dict(reviewer_run_id='unit-review',actual_model_id='unit-test',context_mode='fresh_no_parent_history',
                       contaminated=False,spawn_parameters={'fork_turns':'none'},artifact_sha256=sha,dependency_digests={},
                       status='passed',observed_real_artifact=True,isolation_evidence='evidence.txt',
                       player_report='evidence.txt',observation_evidence='evidence.txt',parent_reconciliation='evidence.txt')
        self.doc=dict(schema_version=2,model_policy=dict(requested_label='Luna 6.0',resolved_model_id='unit-test',
                      catalog_evidence='evidence.txt'),expected_deliverables=['switch'],deliverables=[
                      dict(row,id='switch',artifact_sha256=sha,acceptance_evidence='evidence.txt',
                           status='passed',attempts=[attempt])])
        self.registry = self.game/'registry.json'
        self.path = self.trust/'policy.json'
        self.output = self.base/'result'
        self.save()

    def save(self):
        self.registry.write_text(json.dumps(self.doc))
        self.path.write_text(json.dumps(self.policy))
        self.env = dict(os.environ,PLAYLOOM_POLICY_SHA256=gate.fingerprint(self.path),
                        PLAYLOOM_CANDIDATE_SHA256=gate.tree_digest(gate.snapshot(self.game)))

    def cli(self, ok=False):
        cmd=[sys.executable,'-B',str(Path(__file__).with_name('qa_gate.py')),str(self.registry),
             '--policy',str(self.path),'--output',str(self.output)]
        process=subprocess.run(cmd,capture_output=True,text=True,timeout=20,env=self.env)
        self.assertEqual(process.returncode, 0 if ok else 2, process.stdout+process.stderr)
        doc=json.loads(process.stdout)
        self.assertEqual(doc['status'],'passed' if ok else 'blocked')
        self.assertEqual((self.output/'receipt.json').exists(), ok)
        return doc

    def test_actual_cli_and_controls(self):
        self.assertEqual(self.cli(ok=True)['checks'],4)
        receipt=json.loads((self.output/'receipt.json').read_text())
        self.assertEqual([r['exit_code'] for r in receipt['runs']],[1,0]*4)

    def test_plan_and_candidate_cannot_approve_themselves(self):
        pin=self.env.pop('PLAYLOOM_POLICY_SHA256')
        self.assertIn('protected',self.cli()['error'])
        self.env['PLAYLOOM_POLICY_SHA256']=pin
        self.path.write_text(self.path.read_text()+' ')
        self.assertIn('policy digest',self.cli()['error'])
        self.save()
        (self.game/'evidence.txt').write_text('changed')
        self.assertIn('candidate',self.cli()['error'])

    def test_changed_driver_before_run(self):
        (self.trust/'check.py').write_text('print(1)')
        self.assertIn('files changed',self.cli()['error'])
        self.assertFalse(self.output.exists())

    def test_legacy_logs_do_not_count(self):
        self.doc['deliverables'][0]['technical_evidence']='evidence.txt'
        self.save()
        self.assertIn('legacy',self.cli()['error'])

    def test_reduced_scope_and_missing_proof(self):
        self.policy['deliverables']['another']=dict(self.policy['deliverables']['switch'])
        self.save()
        self.assertIn('scope',self.cli()['error'])
        del self.policy['deliverables']['another']
        self.policy['checks'].pop(1)
        self.save()
        self.assertIn('every inventoried function',self.cli()['error'])

    def test_interface_surface_pinned_in_policy(self):
        rows=self.doc['deliverables']; rows[0].update(kind='hud',surface_id='fuel-gauge')
        scope=self.policy['deliverables']['switch'];scope.update(kind='hud',surface_id='fuel-gauge')
        game, trusted=gate.snapshot(self.game),self.policy['files']
        gate.validate(self.policy,rows,game,trusted)
        rows[0]['surface_id']='other-gauge'
        with self.assertRaisesRegex(ValueError,'scope'): gate.validate(self.policy,rows,game,trusted)
        rows[0]['surface_id']=' fuel-gauge'
        with self.assertRaisesRegex(ValueError,'surface_id'): gate.validate(self.policy,rows,game,trusted)

    def test_animation_action_pinned_in_policy_and_cases(self):
        rows = self.doc['deliverables']
        rows[0].update(kind='animation', action_id='lever-pull')
        scope = self.policy['deliverables']['switch']
        scope.update(kind='animation', action_id='lever-pull')
        game, trusted = gate.snapshot(self.game), self.policy['files']
        def validate():
            return gate.validate(self.policy, rows, game, trusted)
        for job in self.policy['checks'][2:]:
            with self.assertRaisesRegex(ValueError, job['kind']+' coverage missing approved animation'):
                validate()
            job['control']['case'] = 'switch::lever-pull'
            job['expected'] = {'switch::lever-pull': 1}
        self.assertEqual(validate(), self.policy['checks'])
        rows[0]['action_id'] = 'lever-release'
        with self.assertRaisesRegex(ValueError, 'scope'):
            validate()
        del scope['action_id']
        with self.assertRaisesRegex(ValueError, 'scope'):
            validate()

    def test_no_control_no_pass(self):
        first=self.policy['checks'][0]
        first['control']['args']=first['args']
        self.save()
        self.assertIn('ineffective',self.cli()['error'])

    def test_control_must_fail_for_approved_reason(self):
        self.policy['checks'][0]['control']['observed']=['a different defect']
        self.save()
        self.assertIn('unexpected result',self.cli()['error'])
        self.assertFalse((self.output/'inventory.candidate.json').exists())

    def test_input_change_stops_run(self):
        self.policy['checks'][0]['args'][1]='write'
        self.save()
        self.assertIn('inputs changed',self.cli()['error'])
        self.assertFalse((self.output/'proof.control.json').exists())

    def test_substitutions_and_nonpasses(self):
        for mode in ('stale','replace','duplicate','empty','extra','warning','skipped','failed',
                     'ignored','xpass','xfail','nonzero','blank','wrong','timeout'):
            with self.subTest(mode=mode):
                self.output=self.base/mode
                job=self.policy['checks'][2].copy()
                job['args']=['test',mode]
                job['timeout']=1 if mode=='timeout' else 5
                self.output.mkdir()
                with self.assertRaises(ValueError):
                    gate.invoke(job,False,self.game,self.trust,self.output)

    def test_no_unreviewed_path_or_placeholder(self):
        for value in ('TODO','placeholder','...','sorry','admit','skipped','pass',None,{'errors':1}):
            with self.subTest(value=value):
                self.assertFalse(gate.meaningful(value))
        self.assertTrue(gate.meaningful({'skipped':0,'errors':[],'observed':4}))
        for source in ('{"ok":1,"ok":2}', '{"score":NaN}', '{"score":1e9999}'):
            with self.assertRaises(ValueError):
                gate.parse(source)

    def test_missing_runtime_and_dropped_case(self):
        self.policy['checks'].pop()
        self.save()
        self.assertIn('runtime coverage',self.cli()['error'])
        self.policy['checks'][2]['expected']['switch::extra']=42
        with self.assertRaisesRegex(ValueError,'missing or extra cases'):
            self.output.mkdir()
            gate.invoke(self.policy['checks'][2],False,self.game,self.trust,self.output)
