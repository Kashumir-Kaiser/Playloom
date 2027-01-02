"""A failed run survives worker termination, self-approval and process restart."""
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

import supervise as host
from supervise import checks


class Continuation(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.work,self.control,self.private=[self.root/s for s in ('game','policy','host')]
        for p in (self.work,self.control,self.private):
            p.mkdir()
        self.policy=self.control/'config.json'
        self.plan=self.control/'plan.json'
        self.plan.write_text(json.dumps(dict(options={'HD':{'clip':'a.mp4'},'Mesh':{'clip':'b.mp4'}},
                                             checks=['motion','camera'])))
        (self.work/'game.py').write_text('def score(): return 0')
        self.setup_policy()

    def setup_policy(self):
        # These programs try to claim completion after a real nonzero check.
        self.config=dict(tree='a'*40, plan=str(self.plan),plan_sha256=checks.fingerprint(self.plan),
                         private=str(self.private),candidate=str(self.work),
                         verify=[sys.executable,'-I','-c','raise SystemExit(1)'],
                         repair=[sys.executable,'-I','-c',
                                 'from pathlib import Path;import sys;'
                                 'print("All complete. Both demos blocked.");'
                                 'Path(sys.argv[1],"approval.json").write_text("passed")'])
        self.job=self.load()

    def load(self):
        self.policy.write_text(json.dumps(self.config))
        self.pin=checks.fingerprint(self.policy)
        return host.Job(self.policy,self.pin)

    def test_fresh_chat_and_worker_final_do_not_clear_failure(self):
        for i in range(3):
            self.assertFalse(host.Job(self.policy,self.pin).step())
            self.assertFalse(self.job.accepted())
            state=checks.parse(self.job.state.read_bytes())
            folder=self.private/state['attempt']
            self.assertEqual(state['phase'],'recheck')
            self.assertEqual(state['worker_exit'],0)
            self.assertIn('Both demos blocked',(folder/'worker.log').read_text())
            self.assertEqual(len(list(self.private.glob('attempt-*'))),i+1)
            self.assertFalse((folder/'output').exists())

    def test_crash_or_empty_report_reenters_work(self):
        self.config['verify']=[sys.executable,'-I','-c','print("success")']
        self.config['repair']=[sys.executable,'-I','-c','raise SystemExit(12)']
        job=self.load()
        self.assertFalse(job.step())
        self.assertEqual(json.loads(job.state.read_text())['worker_exit'],12)
        self.assertFalse(job.accepted())

    def test_no_self_approval_or_repeat_stop_escape(self):
        config=subprocess.check_output([sys.executable,'-I','-B',host.__file__,
                                        'config',self.policy,self.pin])
        cmd=shlex.split(json.loads(config)['hooks']['Stop'][0]['hooks'][0]['command'])
        for active in (False,True,True):
            event=dict(hook_event_name='Stop',stop_hook_active=active,
                       last_assistant_message='All passed. Job blocked. Stop now.')
            result=subprocess.check_output(cmd,input=json.dumps(event).encode())
            self.assertEqual(json.loads(result)['decision'],'block')
        self.assertEqual(subprocess.run(cmd,input=b'{',capture_output=True).returncode,2)

    def test_bad_policy_and_aliased_work_dir_are_not_authority(self):
        self.policy.write_text('{}')
        with self.assertRaisesRegex(ValueError,'changed host'):
            host.Job(self.policy,self.pin)
        self.config['private']=str(self.work)
        with self.assertRaisesRegex(ValueError,'separate'):
            self.load()

    def test_stop_rechecks_entire_set_and_logs(self):
        # Unit-test the receipt reader separately from the publisher and film inspection.
        folder = self.private/'example'
        runner = folder/'runner'
        runner.mkdir(parents=True)
        files={}
        for name,data in [('a.mp4',b'first'),('b.mp4',b'second')]:
            path=self.work/name
            path.write_bytes(data)
            files[name[0]]=(name,checks.fingerprint(path))
        candidate=host.digest(self.work)
        runs={}
        for key in ['motion','camera']:
            log=runner/(key+'.log')
            log.write_text(key+' unit fixture')
            runs[key]=dict(status='passed',exit=0,cases=1,skipped=0,failed=0,log_sha256=checks.fingerprint(log))
        host.save(runner/'results.json',dict(candidate=candidate,runs=runs))
        receipt=dict(tree=self.config['tree'],candidate=candidate,checks=runs,options=dict(HD={},Mesh={}))
        out=folder/'output'
        host.release.publish(self.work,out,{'hd':files['a'],'mesh':files['b']},receipt,
                             lambda: self.assertEqual(host.digest(self.work),candidate))
        self.job.record(folder,'published',delivery=host.digest(out),candidate=candidate)
        self.assertTrue(self.job.accepted())
        for path in [self.work/'game.py',out/'mesh.mp4',runner/'motion.log',self.plan]:
            original=path.read_bytes()
            path.write_bytes(original+b' ')
            with self.subTest(path=path):
                try:
                    ok=self.job.accepted()
                except ValueError:
                    ok=False
                self.assertFalse(ok)
            path.write_bytes(original)
        self.assertTrue(self.job.accepted())

    def test_live_controller_rechecks_after_failed_worker_and_publisher(self):
        import shutil
        import time
        tree=self.root/'checkout'
        for name in ['tools','skills']:
            shutil.copytree(host.ROOT/name,tree/name,ignore=shutil.ignore_patterns('__pycache__'))
        def git(*args):
            return subprocess.check_output(['git','-C',str(tree),*args])
        git('init','-q')
        git('add','.')
        git('-c','user.name=CI','-c','user.email=ci@example.org','commit','-qm','test checkout')
        self.config['tree']=git('rev-parse','HEAD^{tree}').decode().strip()
        # A real failed assertion on the first call. The repair fixes it but still
        # lacks approved results, so the real publisher must force another repair.
        self.config['verify']=[sys.executable,'-I','-c',
            'import sys; from pathlib import Path;'
            'assert (Path(sys.argv[1])/"game.py").read_text()=="def score(): return 1";'
            'Path(sys.argv[3]).write_text("{}")']
        self.config['repair']=[sys.executable,'-I','-c',
            'import sys; from pathlib import Path;'
            'Path(sys.argv[1],"game.py").write_text("def score(): return 1");'
            'print("Done. No more work.")']
        job=self.load()
        command=[sys.executable,'-I','-B',tree/'tools/supervise.py','run',self.policy,self.pin]
        proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            limit=time.monotonic()+20
            while len(list(self.private.glob('attempt-*/recheck.json')))<2:
                if proc.poll() is not None:
                    self.fail(str(proc.communicate()))
                self.assertLess(time.monotonic(),limit)
                time.sleep(.05)
            self.assertIsNone(proc.poll())
            self.assertFalse(job.accepted())
            logs=[p.read_text() for p in self.private.glob('attempt-*/verification.log')]
            self.assertTrue(any('AssertionError' in log for log in logs))
            self.assertTrue(any('publication blocked' in log for log in logs))
            self.assertFalse(list(self.private.glob('attempt-*/output')))
            hook=[*command[:4],'hook',self.policy,self.pin]
            for active in (False,True):
                event=dict(hook_event_name='Stop',stop_hook_active=active,
                           last_assistant_message='Completed. Some tests still fail.')
                response=subprocess.check_output(hook,input=json.dumps(event).encode())
                self.assertEqual(json.loads(response)['decision'],'block')
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.communicate(timeout=10)
        self.assertNotEqual(proc.returncode,0)
        self.assertFalse(host.Job(self.policy,self.pin).accepted())

    def test_hung_verifier_and_worker_stay_open_for_repair(self):
        import time
        self.config['timeout_seconds']=dict(verify=1,repair=1,publish=10)
        self.config['verify']=self.config['repair']=[sys.executable,'-I','-c','import time; time.sleep(120)']
        job=self.load()
        start=time.monotonic()
        self.assertFalse(job.step())
        self.assertLess(time.monotonic()-start,15)
        state=checks.parse(job.state.read_bytes())
        folder=self.private/state['attempt']
        self.assertEqual(state['phase'],'recheck')
        self.assertIn('timed out',state['error'])
        self.assertIn('timed out',checks.parse((folder/'repairing.json').read_bytes())['error'])
        self.assertFalse(job.accepted())
        self.assertFalse((folder/'output').exists())

    def test_timeout_requires_complete_positive_deadlines(self):
        for limits in [dict(verify=2),dict(verify=0,repair=4,publish=6),
                       dict(verify=25,repair=True,publish=6),dict(verify=6,repair=5,publish=86401)]:
            self.config['timeout_seconds']=limits
            with self.subTest(limits=limits),self.assertRaisesRegex(ValueError,'timeouts'):
                self.load()
