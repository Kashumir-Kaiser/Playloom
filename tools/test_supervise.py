"""A failed run survives worker termination, self-approval and process restart."""
import json
import os
from pathlib import Path
import shlex
import shutil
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

    def test_external_image_index_is_pinned_on_every_attempt(self):
        proof=self.control/'index.json'
        proof.write_text('{"entries":[]}')
        key='PLAYLOOM_HOST_INDEX'
        self.config['evidence']={key:dict(path=str(proof),sha256=checks.fingerprint(proof))}
        job=self.load()
        self.assertEqual(job.environment()[key],str(proof))
        self.assertEqual(job.environment()[key+'_SHA256'],checks.fingerprint(proof))
        proof.write_text('{"entries":["replacement"]}')
        with self.assertRaisesRegex(ValueError,'changed external'):
            job.check_plan()
        self.config['evidence'][key]['path']=str(self.work/'game.py')
        with self.assertRaisesRegex(ValueError,'external evidence required'):
            self.load()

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

    def skin_replay(self):
        replay=self.work/'replay.json'
        host.save(replay, dict(schema='playloom.skin-replay.v1', actor='boy',
                              commit=host.host_image_adapter().LOCK['commit'],
                              runtime={'game.py':checks.fingerprint(self.work/'game.py')}))
        return checks.fingerprint(replay)

    def skin_setup(self):
        forge_host=host.host_image_adapter()
        fixture=forge_host.location()/'tests/fixtures/real/saku-step-pose.png'
        source=self.root/'generated_images/exec-8227846f-5af8-41f0-b531-235acbd0382b.png'
        source.parent.mkdir()
        shutil.copyfile(fixture,source)
        proof=self.control/'proof'
        request=dict(prompt='Paint the village boy taking one step.',sha256=checks.fingerprint(source))
        pin=forge_host.capture(self.root,{source.name:request},proof)
        shutil.copytree(proof/source.stem,self.work/'image')
        self.config['evidence']=dict(PLAYLOOM_HOST_INDEX=dict(path=str(proof/'index.json'),sha256=pin))
        adapter=self.control/'observer.py'
        # A miniature observer for the controller protocol. Derive the expected record
        # from the build separately, refuse the replay if the build has changed.
        adapter.write_text("""import hashlib, json, os, sys
from pathlib import Path
work, plan, output = map(Path, sys.argv[1:])
context = json.loads(os.environ['PLAYLOOM_REFRESH_CONTEXT'])
assert 'PLAYLOOM_SKIN_TRUST' not in os.environ and 'PLAYLOOM_SKIN_TRUST_SHA256' not in os.environ
assert context['plan_sha256'] == hashlib.sha256(plan.read_bytes()).hexdigest()
observed = {'game.py':hashlib.sha256((work/'game.py').read_bytes()).hexdigest()}
raw = (work/'replay.json').read_bytes()
assert json.loads(raw)==dict(schema='playloom.skin-replay.v1', actor='boy',
                             commit=context['commit'], runtime=observed), 'build changed'
with output.open('x') as stream:
    json.dump(dict(context,entries=[hashlib.sha256(raw).hexdigest()]),stream)
""")
        self.config['skin_refresh']=dict(path=str(adapter),sha256=checks.fingerprint(adapter))
        self.skin_replay()
        return source,fixture,adapter

    def test_skin_refresh_is_pinned_and_attempt_bound(self):
        _,_,adapter=self.skin_setup()
        pin=self.config['skin_refresh']
        for path in [self.work/'game.py',self.private/'observe.py']:
            self.config['skin_refresh']=dict(path=str(path),sha256=pin['sha256'])
            with self.assertRaisesRegex(ValueError,'independent skin refresh'):
                self.load()
        self.config['skin_refresh']=pin
        self.config['evidence']['PLAYLOOM_SKIN_TRUST']=self.config['evidence']['PLAYLOOM_HOST_INDEX']
        with self.assertRaisesRegex(ValueError,'override'):
            self.load()
        del self.config['evidence']['PLAYLOOM_SKIN_TRUST']
        job=self.load()
        candidate=host.digest(self.work)
        folder=self.private/'attempt-one'
        folder.mkdir()
        with (folder/'observer.log').open('xb') as log:
            sha=job.refresh_skin(folder,candidate,log)
        files=checks.snapshot(self.work)
        path=folder/'proof/skin.json'
        self.assertEqual(sha,checks.fingerprint(path))
        index=checks.parse(path.read_bytes())
        for key in ('attempt','candidate','commit','tree','plan_sha256','policy','entries'):
            host.save(path,dict(index,**{key:['0'*64] if key=='entries' else 'wrong'}))
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'stale or unbound'):
                job.skin_pin(folder,candidate,files)
        path.unlink()
        path.symlink_to(self.work/'replay.json')
        with self.assertRaisesRegex(ValueError,'private replay'):
            job.skin_pin(folder,candidate,files)
        adapter.write_text('raise SystemExit(0)')
        with self.assertRaisesRegex(ValueError,'changed external'):
            job.check_plan()
        with self.assertRaisesRegex(ValueError,'changed skin refresh'):
            job.refresh_skin(folder,candidate,None)

    def test_stop_rechecks_entire_set_and_logs(self):
        # Unit-test the receipt reader separately from the publisher and film inspection.
        cli=self.checkout()
        self.config['repair']='chatgpt'
        source,fixture,adapter=self.skin_setup()
        self.job=self.load()
        wait=[*cli,'wait',self.policy,self.pin,'--seconds','0']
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
        with (folder/'observer.log').open('xb') as log:
            pin=self.job.refresh_skin(folder,candidate,log)
        self.job.record(folder,'published',delivery=host.digest(out),candidate=candidate,skin_sha256=pin)
        self.assertTrue(self.job.accepted())
        self.assertEqual(checks.parse(subprocess.check_output(wait)),dict(phase='published',output=str(out)))
        resume=[*cli,'resume',self.policy,self.pin]
        self.assertEqual(subprocess.check_output(resume,timeout=6).decode().strip(),str(out))
        for path in [self.work/'game.py',out/'mesh.mp4',runner/'motion.log',self.plan,
                     folder/'proof/skin.json',folder/'proof/observe.py',adapter,self.policy]:
            original=path.read_bytes()
            path.write_bytes(original+b' ')
            with self.subTest(path=path):
                try:
                    ok=self.job.accepted()
                except ValueError:
                    ok=False
                self.assertFalse(ok)
                self.assertNotEqual(subprocess.run(wait,capture_output=True,timeout=6).returncode,0)
            path.write_bytes(original)
        self.assertTrue(self.job.accepted())
        # Keep the index and published candidate fixed, vary only the host original.
        stamp=source.stat().st_mtime_ns
        def reject_original():
            with self.assertRaises((ValueError,OSError)):
                self.job.accepted()
            self.assertNotEqual(subprocess.run(wait,capture_output=True,timeout=6).returncode,0)
        source.write_bytes(b'changed')
        os.utime(source,ns=(stamp,stamp))
        reject_original()
        shutil.copyfile(fixture,source)
        os.utime(source,ns=(stamp,stamp+1_000_000_000))
        reject_original()
        source.unlink()
        reject_original()
        source.symlink_to(self.work/'image/generated.png')
        reject_original()
        source.unlink()
        shutil.copyfile(fixture,source)
        os.utime(source,ns=(stamp,stamp))
        self.assertTrue(self.job.accepted())
        self.assertEqual(checks.parse(subprocess.check_output(wait)),dict(phase='published',output=str(out)))

    def test_live_skin_refresh_retries_on_corrected_candidate(self):
        cli=self.checkout()
        self.skin_setup()
        verifier="""import hashlib, json, os, sys
from pathlib import Path
work, plan, results = map(Path,sys.argv[1:])
index = Path(os.environ['PLAYLOOM_SKIN_TRUST'])
assert index == results.parent.parent/'proof/skin.json'
assert hashlib.sha256(index.read_bytes()).hexdigest() == os.environ['PLAYLOOM_SKIN_TRUST_SHA256']
assert json.loads(index.read_text())['entries']==[hashlib.sha256((work/'replay.json').read_bytes()).hexdigest()]
assert (work/'game.py').read_text()=='def score(): return 1', 'wrong score'
print('Observed corrected build')
results.write_text('{}')
"""
        self.config.update(repair='chatgpt',verify=[sys.executable,'-I','-c',verifier],
                           timeout_seconds=dict(verify=8,repair=30,publish=8))
        job=self.load()
        env=dict(os.environ,PLAYLOOM_SKIN_TRUST=str(self.work/'replay.json'),PLAYLOOM_SKIN_TRUST_SHA256='0'*64)
        proc=subprocess.Popen([*cli,'run',self.policy,self.pin],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        def ticket(after=None):
            args=['--after',after] if after else []
            result=subprocess.run([*cli,'wait',self.policy,self.pin,'--seconds','12',*args],
                                  capture_output=True,timeout=20)
            self.assertEqual(result.returncode,3,(result.stdout,result.stderr))
            event=checks.parse(result.stdout)
            return event['attempt'],Path(event['log']).read_text()
        try:
            first,log=ticket()
            self.assertIn('wrong score',log)
            (self.work/'game.py').write_text('def score(): return 1')
            stale,log=ticket(first)
            self.assertIn('build changed',log)
            self.assertFalse((self.private/stale/'proof/skin.json').exists())
            updated=self.skin_replay()
            fresh,log=ticket(stale)
            self.assertIn('Observed corrected build',log)
            self.assertIn('publication blocked',log)
            old,new=[checks.parse((self.private/k/'proof/skin.json').read_bytes()) for k in (first,fresh)]
            self.assertNotEqual(old['candidate'],new['candidate'])
            self.assertEqual(new['candidate'],host.digest(self.work))
            self.assertEqual(new['entries'],[updated])
            self.assertFalse(job.accepted())
            self.assertFalse(list(self.private.glob('attempt-*/output')))
        finally:
            proc.terminate()
            proc.communicate(timeout=10)

    def checkout(self):
        tree=self.root/'checkout'
        for name in ['tools','skills']:
            shutil.copytree(host.ROOT/name,tree/name,ignore=shutil.ignore_patterns('__pycache__'))
        def git(*args):
            return subprocess.check_output(['git','-C',str(tree),*args])
        git('init','-q')
        git('add','.')
        git('-c','user.name=CI','-c','user.email=ci@example.org','commit','-qm','test checkout')
        self.config['tree']=git('rev-parse','HEAD^{tree}').decode().strip()
        return [sys.executable,'-I','-B',tree/'tools/supervise.py']

    def test_live_controller_rechecks_after_failed_worker_and_publisher(self):
        import time
        cli=self.checkout()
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
        command=[*cli,'run',self.policy,self.pin]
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

    def test_chatgpt_without_hooks_retries_idle_resumes_and_detects_edits(self):
        cli=self.checkout()
        self.config.update(repair='chatgpt',timeout_seconds=dict(verify=6,repair=4,publish=6),
            verify=[sys.executable,'-I','-c',
                    'from pathlib import Path; import sys;'
                    'assert Path(sys.argv[1],"game.py").read_text()=="def score(): return 1";'
                    'print("Score fixed")'])
        job=self.load()

        def start(action):
            return subprocess.Popen([*cli,action,self.policy,self.pin],stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE)

        def event(code,after=None,seconds=10):
            args=['--after',after] if after else []
            proc=subprocess.run([*cli,'wait',self.policy,self.pin,'--seconds',str(seconds),*args],
                                capture_output=True,timeout=seconds+6)
            self.assertEqual(proc.returncode,code,(proc.stdout,proc.stderr))
            return checks.parse(proc.stdout)

        def interrupt(proc):
            proc.terminate()
            proc.communicate(timeout=6)
            self.assertNotEqual(proc.returncode,0)

        self.assertEqual(event(5,seconds=0)['phase'],'inactive')
        proc=start('run')
        try:
            first=event(3)
            self.assertIn('AssertionError',Path(first['log']).read_text())
            self.assertEqual(event(3),first)
            self.assertEqual(event(4,first['attempt'],0)['phase'],'active')
            # No work returned, no signal file, no edit. The deadline re-runs verification.
            idle=event(3,first['attempt'])
            self.assertIn('AssertionError',Path(idle['log']).read_text())
            self.assertEqual(checks.parse((self.private/first['attempt']/'recheck.json').read_bytes())
                             ['reason'],'repair deadline')
        finally:
            interrupt(proc)
        self.assertFalse(job.accepted())
        self.assertEqual(event(5,seconds=0)['phase'],'inactive')
        proc=start('resume')
        try:
            fresh=event(3,idle['attempt'])
            self.assertIn('AssertionError',Path(fresh['log']).read_text())
            (self.work/'game.py').write_text("def score(): return 1")
            repaired=event(3,fresh['attempt'])
            self.assertEqual(checks.parse((self.private/fresh['attempt']/'recheck.json').read_bytes())
                             ['reason'],'candidate changed')
            self.assertIn('Score fixed',Path(repaired['log']).read_text())
            self.assertIn('missing runner evidence',repaired['error'])
            self.assertFalse(list(self.private.glob('attempt-*/output')))
            self.assertFalse(job.accepted())
        finally:
            interrupt(proc)

    def test_managed_mode_still_requires_a_trusted_verifier_and_checkout(self):
        self.config.update(repair='chatgpt',verify='chatgpt')
        with self.assertRaisesRegex(ValueError,'external host commands'):
            self.load()
        cli=self.checkout()
        self.config['verify']=[sys.executable,'-I','-c','raise SystemExit(1)']
        self.load()
        Path(cli[-1]).with_name('release.py').write_text('raise SystemExit(0)')
        for action in ('wait','resume'):
            result=subprocess.run([*cli,action,self.policy,self.pin],capture_output=True,timeout=6)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'changed validator',result.stderr)
        self.assertFalse(self.job.state.exists())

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
