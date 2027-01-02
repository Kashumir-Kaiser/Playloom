"""Independent, atomic publication of a complete Playloom comparison."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def trusted_checkout(root, tree):
    """Run from an independently provisioned read-only Git checkout, before importing skills."""
    require(re.fullmatch('[a-f0-9]{40}', tree), 'missing trusted Playloom tree')
    def git(*args):
        return subprocess.check_output(['git','--no-replace-objects','-C',str(root),*args])
    require(git('rev-parse','HEAD^{tree}').decode().strip() == tree, 'wrong Playloom revision')
    entries = git('ls-tree','-rz',tree).split(b'\0')[:-1]
    expected = set()
    for entry in entries:
        meta, name = entry.split(b'\t',1)
        mode, kind, sha = meta.split()
        p = root/os.fsdecode(name)
        require(mode in (b'100644',b'100755') and kind == b'blob' and not p.is_symlink(),
                'unsupported validator entry')
        raw = p.read_bytes()
        actual = hashlib.sha1(b'blob %d\0'%len(raw) + raw).hexdigest()
        require(sha.decode()==actual, 'changed validator: '+str(p))
        expected.add(p)
    for item in root.iterdir():
        if item.name == '.git':
            continue
        for p in [item, *item.rglob('*')]:
            require(not p.is_symlink() and (p.is_dir() or p in expected),
                    'untracked validator input: '+str(p))


def disjoint(paths):
    for i,a in enumerate(paths):
        for b in paths[i+1:]:
            require(not (a.is_relative_to(b) or b.is_relative_to(a)), 'separate publisher inputs and output')


def payload(files):
    for name in files:
        p = Path(name.casefold())
        require(not set(p.parts) & {'.agents','.codex','__pycache__'} and
                p.name not in ('skill.md','release.py','strict_checks.py') and
                not p.name.endswith(('_gate.py','.pyc')), 'submitted validator or override: '+name)


def attest(plan, attestations, candidate):
    """Require the independent runner's complete test set on these exact bytes."""
    required = plan['checks']
    require(isinstance(required,list) and required and len(set(required))==len(required)
            and all(isinstance(x,str) and x.strip() for x in required), 'empty or duplicate check plan')
    require(set(attestations)=={'candidate','runs'} and attestations['candidate']==candidate,
            'test evidence does not cover this candidate')
    runs = attestations['runs']
    require(isinstance(runs,dict) and set(runs)==set(required), 'missing or unexpected checks')
    for key,run in runs.items():
        require(set(run)=={'status','exit','cases','failed','skipped','log_sha256'}
                and run['status']=='passed' and type(run['cases']) is int and run['cases']>0
                and all(type(run[k]) is int and run[k]==0 for k in ('exit','failed','skipped'))
                and re.fullmatch('[a-f0-9]{64}',run['log_sha256']), 'blocked check: '+key)


def approve(root, plan, files, gate):
    options = plan['options']
    require(isinstance(options,dict) and len(options)>=2, 'need the full comparison')
    require(plan['stage'] in ('demo','production'), 'invalid release stage')
    axis=plan['axis']
    require(axis in ('visual_dimension','art_direction','camera','combat_mode','animation','ui_direction'),
            'unknown comparison axis')
    briefs={k:spec['intent'] for k,spec in options.items()}
    require(all('style_sha256' in spec for spec in briefs.values()), 'missing frozen style digest')
    gate.register(root,axis,list(options),briefs)
    people, receipts, media, worlds, replays = set(), {}, {}, [], set()
    for key, spec in options.items():
        require(re.fullmatch('[a-zA-Z0-9_-]+',key) and key.casefold() not in media, 'invalid option ID')
        name = spec['art']
        report = gate.inspect(root,name,production=plan['stage']=='production')
        require(report['intent']==spec['intent'] and report['author']==spec['author']
                and report['clip']==spec['clip'], 'option differs from independent brief')
        art = gate.read(gate.local(root,name))
        replays.add(files[art['replay']])
        roles = [report['author'],report['reviewer']]
        if 'blind_motion_reviewer' in report:
            roles.append(report['blind_motion_reviewer'])
        for who in roles:
            require(who.casefold() not in people, 'author or reviewer reused')
            people.add(who.casefold())
        if report['intent']['view'] != 'screen':
            worlds.append(gate.read(gate.local(root,art['camera'])))
        path = report['clip']
        require(path.endswith('.mp4') and files[path] not in [s[1] for s in media.values()],
                'missing or duplicate footage')
        media[key.casefold()] = (path,files[path])
        receipts[key] = report
    require(len(replays)==1,'alternatives must replay identical inputs')
    if plan['stage']=='demo':
        gate.memory_gate.compare([v['memory'] for v in receipts.values()])
    for other in worlds[1:]:
        gate.shot_camera.compare(worlds[0],other)
    return media,receipts


def publish(root, dest, media, receipts, unchanged):
    require(not dest.exists(), 'output already exists')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'complete'
        stage.mkdir()
        for key,(name,expected) in media.items():
            path = stage/(key+'.mp4')
            shutil.copyfile(root/name,path)
            with path.open('rb') as stream:
                require(hashlib.file_digest(stream,'sha256').hexdigest()==expected, 'changed video')
        (stage/'receipt.json').write_text(json.dumps(receipts,sort_keys=True,allow_nan=False))
        unchanged()
        require(not dest.exists(), 'output appeared during checks')
        stage.rename(dest)


def run(root, plan_path, results, dest):
    require(sys.flags.isolated and sys.dont_write_bytecode, 'run with python -I -B')
    tree = os.environ.get('PLAYLOOM_TREE','')
    trusted_checkout(ROOT,tree)
    sys.path[:0] = [str(ROOT/'skills'/s/'scripts') for s in ('game-visuals','game-production')]
    import art_gate
    import strict_checks as checks
    disjoint([ROOT,root,plan_path.parent,results.parent,dest])
    require(not dest.exists() and dest.parent.is_dir(), 'use a fresh output under a private parent')
    files = checks.snapshot(root)
    payload(files)
    candidate = checks.tree_digest(files)
    pins = {plan_path:'PLAYLOOM_RELEASE_SHA256', results:'PLAYLOOM_RESULTS_SHA256'}
    def unchanged():
        require(checks.snapshot(root)==files and candidate==os.environ.get('PLAYLOOM_CANDIDATE_SHA256'),
                'candidate changed or missing approval')
        for path,env in pins.items():
            require(checks.fingerprint(path)==os.environ.get(env), 'missing or changed '+env)
    unchanged()
    plan = checks.parse(plan_path.read_bytes())
    attestation = checks.parse(results.read_bytes())
    attest(plan,attestation,candidate)
    for key,run in attestation['runs'].items():
        require(re.fullmatch('[a-zA-Z0-9_-]+',key), 'invalid check ID')
        log = results.parent/(key+'.log')
        require(log.is_file() and not log.is_symlink() and log.stat().st_size>0 and
                checks.fingerprint(log)==run['log_sha256'], 'unbound test log: '+key)
    media,receipts = approve(root,plan,files,art_gate)
    trusted_checkout(ROOT,tree)
    publish(root,dest,media,dict(tree=tree,candidate=candidate,options=receipts,
             checks=attestation['runs']),unchanged)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('candidate','plan','results','output'):
        parser.add_argument(field,type=Path)
    args=parser.parse_args()
    try:
        run(*(path.resolve() for path in vars(args).values()))
    except Exception as exc:
        parser.error('publication blocked: '+str(exc))
