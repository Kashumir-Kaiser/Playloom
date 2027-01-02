"""Run independent, preapproved checks on a frozen candidate. Never execute registry commands."""
import hashlib
import json
import os
import re
import secrets
import signal
import subprocess
import sys
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate JSON key {key}')
        result[key] = value
    return result


def parse(raw):
    value = json.loads(raw, object_pairs_hook=unique)
    canonical(value)  # rejects non-finite numbers, including overflow
    return value


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))


def fingerprint(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def tree_digest(entries):
    return hashlib.sha256(canonical(entries).encode('utf-8')).hexdigest()


def snapshot(root):
    # Separate read-only trees. Never follow links into the runner or other workspaces.
    entries = {}
    for folder, dirs, files in os.walk(root, onerror=raise_walk_error):
        for name in dirs:
            require(not (Path(folder)/name).is_symlink(), f'link in frozen inputs: {name}')
        for name in files:
            path = Path(folder)/name
            require(not path.is_symlink() and path.is_file(), f'invalid input: {name}')
            entries[path.relative_to(root).as_posix()] = fingerprint(path)
    return entries


def raise_walk_error(error):
    raise error


def exact(value, keys, label):
    require(isinstance(value, dict) and set(value) == set(keys.split()), f'{label}: missing or extra fields')


def meaningful(value):
    if isinstance(value, str):
        return bool(value.strip()) and not re.search(
            r'(?i)\b(placeholder|todo|fixme|tbd|stub|mock|dummy|skipped|xfail|unimplemented|'
            r'sorry|admit|admitted|unverified|unsupported|unknown|pending)\b|^\s*(?:n/a|pass(?:ed)?|ok|\.\.\.|<.*>)\s*$',
            value)
    if isinstance(value, dict):
        for key, item in value.items():
            if key.casefold() in ('skipped','errors','failures','ignored','xfail','xpass','deselected','retries'):
                if not (item == [] or type(item) is int and item == 0):
                    return False
            elif not meaningful(key) or not meaningful(item):
                return False
        return bool(value)
    if isinstance(value, list):
        return bool(value) and all(map(meaningful, value))
    return type(value) in (int, float, bool)


def validate(policy, rows, game, trusted):
    exact(policy, 'version files deliverables checks', 'policy')
    require(type(policy['version']) is int and policy['version'] == 1, 'unsupported check policy')
    require(policy['files'] == trusted, 'verification files changed or missing')
    declared = {r['id']: {key: r[key] for key in ('kind','dependencies','artifact_path')} for r in rows}
    animation_cases = set()
    for row in rows:
        if row['kind'] in ('hud','ui'):
            surface=row.get('surface_id')
            require(isinstance(surface,str) and surface and surface==surface.strip(),
                    f"{row['id']}: missing or invalid surface_id")
            declared[row['id']]['surface_id']=surface
        if row['kind'] == 'animation':
            owner, action = row['id'], row.get('action_id')
            require(isinstance(action, str) and action.strip(), f'{owner}: missing animation action_id')
            declared[owner]['action_id'] = action
            animation_cases.add(f'{owner}::{action}')
    require(policy['deliverables'] == declared, 'scope, action, dependency or artifact substitution')
    checks = policy['checks']
    require(isinstance(checks, list) and checks, 'no required checks')
    seen = {'inventory':set(), 'proof':set(), 'test':set(), 'runtime':set(), 'benchmark':set()}
    ids = set()
    for job in checks:
        exact(job, 'id kind driver args timeout expected control', 'check')
        key, kind, driver = job['id'], job['kind'], job['driver']
        require(isinstance(key, str) and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}', key)
                and key.casefold() not in ids, 'invalid or repeated check ID')
        ids.add(key.casefold())
        require(kind in seen and driver in trusted and driver.endswith('.py'), f'{key}: unpinned driver or kind')
        require(type(job['timeout']) is int and job['timeout'] > 0, f'{key}: set a positive timeout')
        expect, control = job['expected'], job['control']
        exact(control, 'args case observed', key)
        require(isinstance(expect, dict) and expect and all(meaningful(k) and meaningful(v)
                for k,v in expect.items()) and meaningful(control['observed']),
                f'{key}: missing or placeholder expectation')
        for args in (job['args'], control['args']):
            require(isinstance(args, list) and all(isinstance(x,str) and x.strip() for x in args),
                    f'{key}: invalid argument list')
        case = control['case']
        require(case in expect and job['args'] != control['args'] and
                canonical(expect[case]) != canonical(control['observed']), f'{key}: ineffective negative control')
        require(not seen[kind].intersection(expect), f'{key}: duplicate obligation')
        seen[kind].update(expect)
        for name, value in expect.items():
            if kind == 'inventory':
                require(isinstance(value, str) and value in game, f'{name}: missing production source')
            elif kind == 'proof':
                exact(value, 'tool theorem scope', name)
                require(all(isinstance(v, str) for v in value.values()), f'{name}: describe tool, theorem and scope')
            else:
                owner, sep, label = name.partition('::')
                require(owner in declared and sep and label.strip(), f'{name}: missing owner or case')
    require(seen['inventory'] and seen['inventory'] == seen['proof'], 'prove every inventoried function exactly once')
    for kind in ('test','runtime'):
        require({s.partition('::')[0] for s in seen[kind]} == set(declared), f'{kind} coverage incomplete')
        require(animation_cases <= seen[kind], f'{kind} coverage missing approved animation action')
    return checks


def invoke(job, negative, root, trust, output):
    key = job['id']
    control = job['control']
    mode = 'control' if negative else 'candidate'
    label = f'{key}.{mode}'
    args = control['args'] if negative else job['args']
    nonce = secrets.token_hex(24)
    env = {'PATH':os.defpath, 'PLAYLOOM_NONCE':nonce, 'PLAYLOOM_CHECK_ID':key}
    if os.name == 'nt':
        env['SystemRoot'] = os.environ['SystemRoot']
    argv = [sys.executable, '-I', '-B', str(trust/job['driver']), *args]
    stdout, stderr = output/(label+'.json'), output/(label+'.stderr')
    with stdout.open('xb') as out, stderr.open('xb') as err:
        with subprocess.Popen(argv, cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=out,
                              stderr=err, start_new_session=(os.name == 'posix')) as proc:
            try:
                code = proc.wait(timeout=job['timeout'])
            except subprocess.TimeoutExpired:
                if os.name == 'posix':
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    proc.kill()
                raise ValueError(f'{label}: timeout') from None
    require(code == (1 if negative else 0) and stderr.stat().st_size == 0,
            f'{label}: wrong exit status ({code}) or unexpected diagnostics')
    actual = parse(stdout.read_bytes())
    exact(actual, 'nonce id cases', label)
    require(actual['nonce'] == nonce and actual['id'] == key, f'{label}: stale or substituted run')
    expected = {control['case']:control['observed']} if negative else job['expected']
    cases = actual['cases']
    require(isinstance(cases,list) and len(cases)==len(expected), f'{label}: missing or extra cases')
    remaining = set(expected)
    for case in cases:
        exact(case, 'name status observed', label)
        name = case['name']
        require(name in remaining, f'{label}: duplicate or substituted case')
        remaining.remove(name)
        require(case['status'] == ('failed' if negative else 'passed') and
                canonical(case['observed']) == canonical(expected[name]), f'{label}: unexpected result for {name}')
    return dict(id=key, mode=mode, exit_code=code, argv=argv, sha256=fingerprint(stdout))


def run(registry, policy_path, output, check_registry):
    """The caller must protect this program, the policy pin and the approved drivers."""
    pin = os.environ.get('PLAYLOOM_POLICY_SHA256', '')
    require(re.fullmatch('[a-f0-9]{64}',pin), 'missing protected PLAYLOOM_POLICY_SHA256')
    root, trust = registry.parent.resolve(), policy_path.parent.resolve()
    output = output.resolve()
    for a,b in ((root,trust),(root,output),(trust,output)):
        require(not a.is_relative_to(b) and not b.is_relative_to(a), 'use separate game, policy and output trees')
    require(not output.exists(), 'use a fresh output directory')
    frozen, trusted = snapshot(root), snapshot(trust)
    require(trusted.get(policy_path.name)==pin, 'policy digest mismatch')
    require(tree_digest(frozen)==os.environ.get('PLAYLOOM_CANDIDATE_SHA256'), 'missing or changed approved candidate')
    policy = parse(policy_path.read_bytes())
    doc = parse(registry.read_bytes())
    issues = check_registry(doc, root)
    require(not issues, ' / '.join(issues))
    files = {k:v for k,v in trusted.items() if k != policy_path.name}
    checks = validate(policy, doc['deliverables'], frozen, files)
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for job in checks:
        for negative in (True, False):
            require(snapshot(trust)==trusted and snapshot(root)==frozen, 'inputs changed during verification')
            results.append(invoke(job, negative, root, trust, output))
    require(snapshot(trust)==trusted and snapshot(root)==frozen, 'inputs changed during verification')
    report = dict(status='passed', policy_sha256=pin, candidate_sha256=tree_digest(frozen), inputs=frozen, runs=results)
    with (output/'receipt.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
    return len(checks)
