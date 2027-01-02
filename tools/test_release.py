import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

import release


class Publication(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.out=self.root/'published'
        self.source=self.root/'input'
        self.source.mkdir()

    def test_authentic_checkout_and_shadow_module(self):
        def git(*args):
            return subprocess.check_output(['git','-C',str(self.source),*args])
        git('init','-q')
        check=self.source/'art_gate.py'
        check.write_text('def verify(value): return value > 0')
        git('add','art_gate.py')
        git('-c','user.email=ci@example.org','-c','user.name=ci','commit','-qm','gate')
        pin=git('rev-parse','HEAD^{tree}').decode().strip()
        release.trusted_checkout(self.source,pin)
        shadow=self.source/'film_gate.py'
        shadow.write_text('print("pass")')
        with self.assertRaisesRegex(ValueError,'untracked'):
            release.trusted_checkout(self.source,pin)
        shadow.unlink()
        check.write_text('def verify(value): return True')
        with self.assertRaisesRegex(ValueError,'changed validator'):
            release.trusted_checkout(self.source,pin)
        with self.assertRaisesRegex(ValueError,'revision'):
            release.trusted_checkout(self.source,'0'*40)

    def test_comparison_briefs_must_be_pinned(self):
        plan=dict(stage='demo',axis='visual_dimension',
                  options={'a':dict(intent={}), 'b':dict(intent={})})
        with self.assertRaisesRegex(ValueError,'frozen style'):
            release.approve(self.source,plan,{},None)

    def test_failed_skipped_missing_or_stale_test(self):
        plan={'checks':['capture','native']}
        ok=dict(status='passed',exit=0,cases=3,failed=0,skipped=0,
                log_sha256=hashlib.sha256(b'3 cases passed').hexdigest())
        result=dict(candidate='this',runs=dict(capture=ok,native=ok))
        release.attest(plan,result,'this')
        for change in (dict(exit=1),dict(skipped=1),dict(failed=1),dict(status='pending'),
                       dict(status='waived'),dict(cases=0),dict(exit=False),dict(log_sha256='')):
            with self.subTest(change=change), self.assertRaises(ValueError):
                release.attest(plan,dict(result,runs=dict(capture=ok,native=dict(ok,**change))),'this')
        with self.assertRaises(ValueError):
            release.attest(plan,result,'other')
        with self.assertRaises(ValueError):
            release.attest(plan,dict(result,runs=dict(capture=ok)),'this')

    def test_bad_second_or_changed_input_leaves_nothing(self):
        files={}
        for n in ['a','b']:
            (self.source/n).write_bytes(n.encode())
            files[n]=(n,hashlib.sha256(n.encode()).hexdigest())
        with self.assertRaisesRegex(ValueError,'changed video'):
            release.publish(self.source,self.out,dict(files,b=('b',files['a'][1])),{},self.fail)
        self.assertEqual(list(self.root.iterdir()),[self.source])
        def stale():
            raise ValueError('changed candidate')
        with self.assertRaisesRegex(ValueError,'changed candidate'):
            release.publish(self.source,self.out,files,{},stale)
        self.assertEqual(list(self.root.iterdir()),[self.source])
        release.publish(self.source,self.out,files,{},lambda: release.payload(files))
        self.assertEqual({p.name for p in self.out.iterdir()},{'a.mp4','b.mp4','receipt.json'})
        with self.assertRaisesRegex(ValueError,'already exists'):
            release.publish(self.source,self.out,files,{},self.fail)

    def test_no_in_tree_output_or_builder_supplied_validator(self):
        with self.assertRaisesRegex(ValueError,'separate'):
            release.disjoint([self.source,self.source/'out'])
        for name in ['.agents/skills/play/SKILL.md','film_gate.py','dir/ART_GATE.py','tools/release.py']:
            with self.assertRaisesRegex(ValueError,'override'):
                release.payload([name])
