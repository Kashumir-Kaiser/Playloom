"""Host-side comparison runner. A worker exit always returns control to the verifier."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'skills/game-production/scripts')]
import release
import strict_checks as checks
from release import require


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(checks.canonical(value).encode())
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def digest(root):
    require(root.is_dir() and not root.is_symlink(), 'missing working directory')
    files = checks.snapshot(root)
    require(files, 'empty candidate')
    return checks.tree_digest(files)


def execute(command, timeout, **kw):
    """Cancel a stalled adapter together with its local process group."""
    proc = subprocess.Popen(command, start_new_session=True, **kw)
    try:
        proc.wait(timeout=timeout)
    except BaseException:
        # A timeout is a failed attempt. A user interruption leaves the job unfinished.
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(timeout=2)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            pass
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
        raise
    return proc


class Job:
    def __init__(self, policy, pin):
        raw = policy.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == pin, 'changed host policy')
        p = checks.parse(raw)
        self.pin = pin
        self.root, self.work, self.plan = [Path(p[k]).resolve(strict=True)
                                          for k in ('private', 'candidate', 'plan')]
        release.disjoint([ROOT, self.root, self.work, self.plan.parent])
        require(not policy.resolve().is_relative_to(self.work), 'worker cannot supply policy')
        self.state = self.root/'state.json'
        self.tree, self.plan_sha = p['tree'], p['plan_sha256']
        require(re.fullmatch('[0-9a-f]{40}', self.tree) and
                re.fullmatch('[0-9a-f]{64}', self.plan_sha), 'missing pins')
        self.repair, self.verify = p['repair'], p['verify']
        for cmd in (self.repair, self.verify):
            require(isinstance(cmd, list) and cmd and all(isinstance(s, str) and s for s in cmd)
                    and Path(cmd[0]).is_absolute() and not Path(cmd[0]).resolve().is_relative_to(self.work),
                    'use external host commands')
        self.timeouts=p.get('timeout_seconds',dict(verify=3600,repair=3600,publish=3600))
        require(isinstance(self.timeouts,dict) and self.timeouts.keys()=={'verify','repair','publish'}
                and all(type(v) is int and 0<v<=86400 for v in self.timeouts.values()),
                'set finite timeouts for all three commands')
        self.check_plan()

    def check_plan(self):
        require(checks.fingerprint(self.plan) == self.plan_sha, 'changed plan')

    def accepted(self):
        """Missing, stale and partial results never authorize a stop."""
        if not self.state.is_file():
            return False
        state = checks.parse(self.state.read_bytes())
        require(state['policy'] == self.pin, 'job belongs to another policy')
        if state['phase'] != 'published':
            return False
        self.check_plan()
        out = self.root/state['attempt']/'output'
        require(out.resolve().is_relative_to(self.root) and digest(out) == state['delivery'],
                'delivery changed')
        receipt = checks.parse((out/'receipt.json').read_bytes())
        plan = checks.parse(self.plan.read_bytes())
        release.attest(plan, dict(candidate=receipt['candidate'],runs=receipt['checks']), state['candidate'])
        keys = set(plan['options'])
        require(len(keys)>=2 and set(receipt['options']) == keys and receipt['tree']==self.tree
                and {p.name for p in out.iterdir()} == {'receipt.json'}|{k.lower()+'.mp4' for k in keys},
                'incomplete delivery')
        runner=out.parent/'runner'
        result=checks.parse((runner/'results.json').read_bytes())
        release.attest(plan,result,state['candidate'])
        require(receipt['checks']==result['runs'], 'runner and release differ')
        for key,run in result['runs'].items():
            require(re.fullmatch('[a-zA-Z0-9_-]+',key) and
                    checks.fingerprint(runner/(key+'.log'))==run['log_sha256'], 'changed runner log')
        current = checks.snapshot(self.work)
        for key, option in plan['options'].items():
            require(checks.fingerprint(out/(key.lower()+'.mp4')) == current[option['clip']],
                    'stale clip')
        return checks.tree_digest(current) == state['candidate']

    def record(self, folder, phase, **fields):
        row = dict(policy=self.pin, attempt=folder.name, phase=phase, **fields)
        save(folder/(phase+'.json'), row)
        save(self.state, row)

    def inspect(self, folder):
        self.check_plan()
        candidate = digest(self.work)
        runner = folder/'runner'
        runner.mkdir()
        results, out = runner/'results.json', folder/'output'
        with (folder/'verification.log').open('xb') as log:
            # Only the host runner has access to this fresh results directory.
            check = execute([*self.verify, self.work, self.plan, results], self.timeouts['verify'], cwd=runner,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            require(check.returncode==0, 'approved runner failed')
            require(results.is_file() and not results.is_symlink(), 'missing runner evidence')
            env = dict(os.environ, PLAYLOOM_TREE=self.tree, PLAYLOOM_RELEASE_SHA256=self.plan_sha,
                       PLAYLOOM_CANDIDATE_SHA256=candidate, PLAYLOOM_RESULTS_SHA256=checks.fingerprint(results))
            proc = execute([sys.executable, '-I', '-B', ROOT/'tools/release.py',
                                   self.work, self.plan, results, out], self.timeouts['publish'], env=env, cwd=folder,
                                  stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            require(proc.returncode==0 and out.is_dir(), 'native publisher refused comparison')
        require(digest(self.work)==candidate, 'source changed after review')
        self.record(folder, 'published', delivery=digest(out), candidate=candidate)
        require(self.accepted(), 'delivery changed during publication')

    def step(self):
        folder = Path(tempfile.mkdtemp(dir=self.root, prefix='attempt-'))
        self.record(folder, 'checking')
        try:
            self.inspect(folder)
        except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            self.record(folder, 'repairing', error=str(exc))
            # Host bridge reads the log, dispatches isolated repairs and waits for the worker.
            # Do not send raw diagnostic text to a model as trusted instructions.
            log = folder/'verification.log'
            if not log.exists():
                log.touch()
            with (folder/'worker.log').open('xb') as output:
                try:
                    proc = execute([*self.repair, self.work, folder/'repairing.json', log],
                                   self.timeouts['repair'], cwd=folder, stdin=subprocess.DEVNULL,
                                   stdout=output, stderr=subprocess.STDOUT)
                except (OSError, subprocess.TimeoutExpired) as failure:
                    self.record(folder, 'recheck', error=str(failure))
                else:
                    self.record(folder, 'recheck', worker_exit=proc.returncode)
            return False
        return True

    def run(self):
        import fcntl
        with (self.root/'lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
            release.trusted_checkout(ROOT, self.tree)
            try:
                if self.accepted():
                    return
            except (OSError, ValueError, KeyError, TypeError):
                # A changed delivery must be verified from scratch.
                require(checks.parse(self.state.read_bytes())['policy']==self.pin, 'different job')
            wait = 1
            while not self.step():
                time.sleep(wait)
                wait = min(60, wait*2)


def stop(event, load):
    if event.get('hook_event_name') != 'Stop':
        raise ValueError('expected Stop')
    try:
        job = load()
        release.trusted_checkout(ROOT, job.tree)
        if job.accepted():
            return {}
    except Exception:
        pass
    return {'decision':'block', 'reason':(
        'The independent publisher has no complete current release. Continue the active comparison. '
        'Read the latest failed check, repair its source, recapture and request fresh review. '
        'If a job is running, wait for it. No final handoff, previews, test substitutions or self-approval.')}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action', choices=['run','hook','config'])
    parser.add_argument('policy', type=Path)
    parser.add_argument('sha256')
    args=parser.parse_args()
    def load():
        require(sys.flags.isolated and sys.dont_write_bytecode, 'use python3 -I -B')
        return Job(args.policy, args.sha256)
    if args.action=='config':
        load()
        cmd=shlex.join([sys.executable,'-I','-B',str(Path(__file__).resolve()),'hook',
                        str(args.policy.resolve()),args.sha256])
        print(json.dumps({'hooks':{'Stop':[{'hooks':[{'type':'command','command':cmd,'timeout':120}]}]}}))
    elif args.action=='hook':
        try:
            print(json.dumps(stop(checks.parse(sys.stdin.read()),load)))
        except Exception:
            print('Invalid completion event. Continue verification.', file=sys.stderr)
            return 2
    else:
        def terminate(signum, frame):
            raise SystemExit(128+signum)
        signal.signal(signal.SIGTERM, terminate)
        job = load()
        job.run()
        require(job.accepted(), 'no current receipt')
        print(job.root/checks.parse(job.state.read_bytes())['attempt']/'output')
    return 0


if __name__=='__main__':
    sys.exit(main())
