"""Exercise the coverage gate against resolved, inconsistent and incomplete data."""
import tempfile
import unittest
from pathlib import Path
from plan_gate import blank, catalog, check

class Coverage(unittest.TestCase):
    def make(self, net='offline'):
        raw=blank()
        for i,rule in catalog().items():
            row=raw['decisions'][i]
            row.update(status='confirmed', value='fixture decision',source='message:fixture',rationale='fixture acceptance rule', evidence=['evidence.txt'] if rule['evidence_required'] else [])
            if rule.get('applies_if') and net not in rule['applies_if']['one_of']:
                row.update(status='not_applicable',value=None,rationale='offline excludes online features')
        raw['decisions']['network']['value']=net
        return raw
    def run_check(self,raw):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'evidence.txt').write_text('fixture evidence')
            return check(raw,root)
    def test_offline_resolved_pass(self): self.assertEqual(self.run_check(self.make()),[])
    def test_online_resolved_pass(self): self.assertEqual(self.run_check(self.make('dedicated')),[])
    def test_empty_message_source(self):
        for source in ('message:', ' message:  ', 'MESSAGE: \t', 'message: TBD', True):
            with self.subTest(source=source):
                data=self.make()
                data['decisions']['genre']['source']=source
                self.assertTrue(any('genre: source' in issue for issue in self.run_check(data)))

    def test_approval_source(self):
        import json
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'evidence.txt').write_text('fixture')
            ledger=root/'ledger.json'
            data=self.make()
            for source,code in [('message:  ',2),('message:approved',0)]:
                data['plan_approval']={'status':'approved','source':source}
                ledger.write_text(json.dumps(data))
                result=subprocess.run([sys.executable, str(Path(__file__).with_name('plan_gate.py')),
                                       'check', str(ledger), '--require-approval'],capture_output=True)
                self.assertEqual(result.returncode,code,result.stdout)

    def test_blank_fails(self): self.assertGreater(len(self.run_check(blank())),50)
    def test_unknown_player_count_fails_online(self):
        data=self.make('dedicated');data['decisions']['player_scale']['status']='pending'
        self.assertTrue(any('player_scale: unresolved' in x for x in self.run_check(data)))
    def test_excluded_branch_conflict_fails(self):
        data=self.make();data['decisions']['net_rules']['status']='confirmed'
        self.assertTrue(any('branch excluded' in x for x in self.run_check(data)))
    def test_missing_required_evidence_fails(self):
        data=self.make();data['decisions']['engine_runtime']['evidence']=[]
        self.assertIn('engine_runtime: evidence is required',self.run_check(data))
    def test_nonexistent_evidence_fails(self):
        data=self.make();data['decisions']['engine_runtime']['evidence']=['missing.log']
        self.assertTrue(any('missing evidence' in x for x in self.run_check(data)))
    def test_unresolved_preference_fails(self):
        data=self.make();data['decisions']['genre']['value']='TBD'
        self.assertTrue(any('genre: value is missing' in x for x in self.run_check(data)))
    def test_na_core_fails(self):
        data=self.make();data['decisions']['genre']['status']='not_applicable'
        self.assertTrue(any('genre: cannot mark' in x for x in self.run_check(data)))
    def test_cycle_fails(self):
        data=self.make();data['decisions']['idea']['dependencies']=['genre'];data['decisions']['genre']['dependencies']=['idea']
        self.assertTrue(any('dependency cycle' in x for x in self.run_check(data)))
    def test_unknown_network_blocks_branch(self):
        data=self.make();data['decisions']['network']['value']='magic'
        self.assertTrue(any('network: invalid selector' in x for x in self.run_check(data)))
    def test_path_escape_fails(self):
        data=self.make();data['decisions']['engine_runtime']['evidence']=['../outside.txt']
        self.assertTrue(any('missing evidence' in x for x in self.run_check(data)))
    def test_dependency_pending_fails(self):
        data=self.make();data['decisions']['genre']['status']='pending';data['decisions']['core_loop']['dependencies']=['genre']
        self.assertIn('core_loop: dependency genre not resolved',self.run_check(data))
if __name__=='__main__': unittest.main()
