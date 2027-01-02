#!/usr/bin/env python3
"""Order discovery turns and verify structural coverage of the recorded plan."""
import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlparse

import visual_gate
from scene import LOW_POLY, explicit_low_poly_source, low_poly
from visual_gate import art_gate
from phases import ORDER, PHASES, PROMPTS, VISUAL, prerequisites, validate_order

CATALOG = Path(__file__).resolve().parents[1] / 'assets' / 'decision-catalog.json'
TERMINAL = {'confirmed', 'delegated', 'not_applicable'}

def catalog():
    data = json.loads(CATALOG.read_text(encoding='utf-8'))
    rows = data['decisions']
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('duplicate catalog IDs')
    result = {r['id']:r for r in rows}
    validate_order(result)
    return result

def blank():
    rows = catalog()
    return {'schema_version':1, 'planning_version':1, 'decisions':{
        i:{'status':'pending', 'value':None, 'source':'', 'rationale':'',
           'evidence':[], 'dependencies':[], 'next_action':PROMPTS.get(i, r['question'])}
        for i,r in rows.items()}, 'history':[], 'plan_approval':{'status':'pending','source':''}}

def nonempty(v):
    if isinstance(v,str): return bool(v.strip()) and v.strip().lower() not in {'tbd','todo','unknown','pending','n/a','none yet'}
    return v is not None and (bool(v) if isinstance(v,(list,dict)) else True)

def source_ok(source):
    if not isinstance(source, str) or not nonempty(source):
        return False
    prefix, separator, reference = source.partition(':')
    if separator and prefix.strip().casefold() in ('message', 'project'):
        return nonempty(reference)
    return True

def evidence_ok(e, root):
    if not isinstance(e,str) or not nonempty(e): return False
    if e.startswith(('https://','http://')):
        return bool(urlparse(e).netloc) # factual verification still manual
    if e.startswith('message:'):
        return nonempty(e.split(':',1)[1])
    candidate = (root / e).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError: return False
    return candidate.is_file() and candidate.stat().st_size > 0

def check(data, root):
    rows = catalog()
    issues=[]
    if data.get('schema_version') != 1:
        issues.append('unsupported ledger schema_version')
    ledger = data.get('decisions')
    if not isinstance(ledger,dict):
        return issues + ['decisions must be an object']
    for i in sorted(set(ledger)-set(rows)):
        issues.append(f'{i}: unknown decision ID; put extensions in project-specific requirements, not an invented catalog key')
    positions = {key: n for n, key in enumerate(ORDER)}
    for i,rule in rows.items():
        row=ledger.get(i)
        if not isinstance(row,dict):
            issues.append(f'{i}: missing decision')
            continue
        status=row.get('status')
        branch = rule.get('applies_if')
        applies = True
        if branch:
            sel=ledger.get(branch['id'],{})
            if not isinstance(sel,dict) or sel.get('status') not in ('confirmed','delegated'):
                issues.append(f"{i}: applicability unresolved; settle {branch['id']} first")
                continue
            applies=sel.get('value') in branch['one_of']
        if not isinstance(status, str) or status not in TERMINAL:
            issues.append(f'{i}: unresolved status {status!r}')
            continue
        if not applies and status != 'not_applicable':
            issues.append(f'{i}: branch excluded but active; resolve contradictory scope')
            continue
        if status=='not_applicable':
            if applies and not rule.get('allow_na'):
                issues.append(f'{i}: cannot mark an applicable required decision N/A')
            if not nonempty(row.get('rationale')):
                issues.append(f'{i}: N/A rationale missing')
            continue
        for field in ('value','source','rationale'):
            valid = source_ok if field == 'source' else nonempty
            if not valid(row.get(field)):
                issues.append(f'{i}: {field} is missing or unresolved')
        if i == 'art_direction' and full_3d(data) and not row.get('choice') and not style_answer(row.get('value')):
            issues.append(f'{i}: specify a 3D rendering style or compare options')
        if rule.get('options') and row.get('value') not in rule['options']:
            issues.append(f'{i}: invalid selector {row.get("value")!r}; use {rule["options"]}')
        evidence = row.get('evidence',[])
        if not isinstance(evidence,list):
            issues.append(f'{i}: evidence must be a list')
            evidence=[]
        if rule.get('evidence_required') and not evidence:
            issues.append(f'{i}: evidence is required')
        for e in evidence:
            if not evidence_ok(e,root):
                issues.append(f'{i}: malformed/missing evidence {e!r}')
        deps=row.get('dependencies',[])
        if not isinstance(deps,list) or not all(isinstance(x,str) for x in deps):
            issues.append(f'{i}: dependencies must be a list of catalog IDs')
            continue
        for dependency in set(deps + prerequisites(i, rows)):
            dep=ledger.get(dependency,{})
            if dependency==i or dependency not in rows:
                issues.append(f'{i}: invalid dependency {dependency}')
            elif positions[dependency] >= positions[i]:
                issues.append(f'{i}: dependency {dependency} is later in the interview')
            elif not isinstance(dep,dict) or dep.get('status') not in {'confirmed','delegated'}:
                issues.append(f'{i}: dependency {dependency} not resolved')
    # Detect cycles between recorded dependencies.
    done=set(); visiting=set()
    def visit(i):
        if i in visiting:
            issues.append(f'{i}: dependency cycle')
            return
        if i in done: return
        visiting.add(i)
        row=ledger.get(i,{})
        deps=row.get('dependencies',[]) if isinstance(row,dict) else []
        if isinstance(deps,list):
            for x in deps + prerequisites(i, rows):
                if isinstance(x,str) and x in rows: visit(x)
        visiting.remove(i);done.add(i)
    for i in rows: visit(i)
    for key, batch in data.get('comparisons', {}).items():
        if key not in rows:
            issues.append(f'unknown comparison {key}')
            continue
        if 'options' not in batch:
            try:
                for spec in batch['briefs'].values():
                    art_gate.scene.lock(spec, lambda name: art_gate.local(root, name))
            except art_gate.ERRORS as exc:
                issues.append(f'{key}: missing or changed style book, reopen comparison ({exc})')
        if any(low_poly(s.get('style', '') + ' ' + s.get('kind', ''))
               for s in batch.get('briefs', {}).values()):
            if not (low_poly_authorized(data['decisions']) or
                    explicit_low_poly_source(batch.get('low_poly_source'))):
                issues.append(f'{key}: low-poly needs an explicit user request or selection')
        for spec in batch.get('briefs', {}).values():
            request = spec.get('low_poly_request')
            if request and request not in (low_poly_evidence(data['decisions']), batch.get('low_poly_source')):
                issues.append(f'{key}: unverified low-poly request')
        if 'options' in batch:
            if not batch.get('options'):
                issues.append(f'{key}: empty comparison')
            for item in batch['options']:
                if not item.get('sha256') or file_hash(root, item['clip']) != item['sha256']:
                    issues.append(f'{key}: missing or changed clip, reopen the comparison')
                try:
                    current = visual_gate.art_receipt(item, root, batch['briefs'][item['id']])
                    require(current == item['inspection'], 'inspection changed')
                except art_gate.ERRORS as exc:
                    issues.append(f'{key}: stale or missing art review, reopen comparison ({exc})')
    return issues


def file_hash(root, name):
    path = (root / name).resolve()
    if Path(name).is_absolute() or root.resolve() not in path.parents or not path.is_file():
        return None
    if path.stat().st_size == 0:
        return None
    digest = sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def approved(data, root):
    a = data.get('plan_approval')
    if not isinstance(a, dict) or a.get('status') != 'approved' or not source_ok(a.get('source')):
        return False
    if 'workflow_digest' not in data and 'plan' not in a:
        return True  # Legacy v1 coverage checks.
    return bool(a.get('sha256')) and file_hash(root, a['plan']) == a['sha256']


def pixel_rpg(decisions):
    brief = ' '.join(str(decisions[k].get('value') or '') for k in
                     ('idea', 'genre', 'art_direction')).casefold()
    return bool(re.search(r'\bpixel(?:s|ated|art)?\b', brief)
                and re.search(r'\b(?:j?rpgs?|role[ -]?playing)\b', brief))


def low_poly_authorized(ledger):
    return bool(low_poly_evidence(ledger))


def low_poly_evidence(ledger):
    for key in ('idea', 'genre', 'visual_dimension', 'art_direction'):
        row = ledger[key]
        source = row.get('source') or ''
        if row.get('status') != 'confirmed' or not isinstance(source, str) or not source.startswith(('message:', 'project:')):
            continue
        if explicit_low_poly_source(row.get('low_poly_request')):
            return row['low_poly_request']
        if explicit_low_poly_source(source):
            return source
    return None


def style_answer(value):
    if not isinstance(value, str) or not nonempty(value):
        return False
    label = ' '.join(value.casefold().strip('.!? ').split())
    if label in {'3d', '3-d', 'full 3d', 'fully 3d', '3d rendering', '3d style',
                 'pixel', 'pixel art', 'pixelated', 'retro', 'options', 'show options',
                 'show me options', 'whatever', 'you decide', 'no preference',
                 'anything', 'anything is fine', 'yes', 'no', 'idk', 'dunno', 'pass'}:
        return False
    return not re.search(r"^(?:skip|avoid|not|no|never|without)\b|\b(?:maybe|unsure|not sure|"
                         r"don['’]t know|not decided|undecided|your choice|up to you|or|either)\b", label)


def clear_dimension(value):
    label = ' '.join(value.casefold().split())
    # A mixed 2.5D pipeline may mention both 2D sprites and 3D models.
    return not re.search(r"\b(?:not|no|avoid|without|maybe|unsure|or|undecided|skip|perhaps)\b|\?", label)


def full_3d(data):
    row = data['decisions']['visual_dimension']
    if row.get('status') not in ('confirmed', 'delegated'):
        return False
    batch = data.get('comparisons', {}).get('visual_dimension', {})
    choice = row.get('choice')
    if choice and choice in batch.get('briefs', {}):
        return batch['briefs'][choice]['format'] == '3d'
    value = str(row.get('value') or '').casefold()
    return bool(re.search(r'\b3[ -]?d\b', value) and not
                re.search(r'\b(?:2[ .-]?5[ -]?d|hd[ -]?2[ -]?d|2[ -]?d)\b', value))


def next_step(data, root):
    """Recompute from validated coverage. There is no cursor to advance manually."""
    issues = check(data, root)
    per_id = {}
    for issue in issues:
        key = issue.partition(':')[0]
        if key not in ORDER:
            return dict(action='repair', issues=issues)
        per_id.setdefault(key, []).append(issue)
    remaining = [key for key in ORDER if key in per_id]
    if not remaining:
        if approved(data, root):
            return dict(phase='approval', action='approved', remaining=0)
        return dict(phase='approval', action='request_approval', remaining=0,
                    question='Do you approve this plan?')
    key = remaining[0]
    phase = ORDER[key]
    out = dict(phase=phase, decision=key, remaining=len(remaining),
               gates_left=[name for name, _ in PHASES if any(ORDER[i] == name for i in remaining)])
    row = data['decisions'].get(key)
    if not isinstance(row, dict) or row.get('status') != 'pending' or len(per_id[key]) > 1:
        return dict(out, action='repair', issues=per_id[key])
    rule = catalog()[key]
    if rule.get('options'):
        out['allowed_values'] = rule['options']
    if excluded(rule, data['decisions']):
        return dict(out, action='exclude')
    delegation = data.get('delegations', {}).get(phase)
    if delegation:
        out['delegation'] = delegation
    batch = data.get('comparisons', {}).get(key)
    if key == 'art_direction' and full_3d(data) and batch is None and not delegation:
        return dict(out, action='ask', question=(
            'Do you have a 3D rendering style in mind, such as realistic, stylized or cel-shaded, '
            'or would you like to see options?'))
    if key in VISUAL or batch is not None:
        if batch is None:
            if key == 'visual_dimension' and pixel_rpg(data['decisions']):
                out['include_formats'] = ['2.5d', 'hd-2d']
            return dict(out, action='plan_demos')
        if 'options' not in batch:
            return dict(out, action='capture_demos', candidates=batch['candidates'], briefs=batch.get('briefs'))
        out['options'] = batch['options']
        if delegation:
            return dict(out, action='select_delegated')
        return dict(out, action='show_and_ask', question=PROMPTS[key])
    if rule['kind'] == 'technical' or delegation:
        return dict(out, action='research', task=rule['question'])
    return dict(out, action='ask', question=PROMPTS[key])


def excluded(rule, ledger):
    branch = rule.get('applies_if')
    if not branch:
        return False
    selector = ledger[branch['id']]
    return selector['status'] in ('confirmed', 'delegated') and selector['value'] not in branch['one_of']


def invalidate(data, key, reason):
    rows = catalog()
    ledger = data['decisions']
    fresh = blank()['decisions']
    changed = {key}
    for other in ORDER:
        deps = prerequisites(other, rows) + ledger[other].get('dependencies', [])
        origin = data.get('comparisons', {}).get(other, {}).get('low_poly_origin')
        if changed.intersection(deps) or origin in changed:
            changed.add(other)
    # A new design choice requires the plan and its acceptance checks to be reviewed.
    if key != 'planning':
        changed.update(('verification', 'planning'))
    prior = {k: ledger[k] for k in sorted(changed) if ledger[k]['status'] != 'pending'}
    batches = data.get('comparisons', {})
    data['history'].append(dict(reason=reason, reopened=key, previous=prior,
                                comparisons={k: batches.pop(k) for k in changed if k in batches},
                                approval=data['plan_approval']))
    for k in changed:
        ledger[k] = fresh[k]
    data['planning_version'] += 1


def sync_branches(data):
    ledger = data['decisions']
    if ledger['network']['value'] not in catalog()['network']['options']:
        return
    for key, rule in catalog().items():
        if excluded(rule, ledger) and ledger[key]['status'] == 'pending':
            ledger[key].update(status='not_applicable', rationale='Excluded by network mode ' +
                               ledger['network']['value'], next_action='')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def present(data, root, args, step):
    key = args.key
    require(step['action'] == 'capture_demos', 'register candidates first')
    manifest = json.loads(Path(args.manifest).read_text(encoding='utf-8'))
    errors = visual_gate.validate(manifest, root, step['briefs'])
    require(not errors, ' | '.join(errors))
    require(manifest['axis'] == key, 'wrong comparison axis')
    options = manifest['options']
    require({o['id'].strip() for o in options} == set(step['candidates']),
            'every planned option must be included')
    batches = [data['comparisons']] + [h.get('comparisons', {}) for h in data['history'] if isinstance(h, dict)]
    previous = [o for group in batches for b in group.values() for o in b.get('options', [])]
    used = {o['run_id'] for o in previous} | {o.get('inspection',{}).get('reviewer') for o in previous}
    used.update(o['inspection']['blind_motion_reviewer'] for o in previous
                if 'blind_motion_reviewer' in o.get('inspection',{}))
    footage = {o.get('sha256') for o in previous}
    for option in options:
        option['id'] = option['id'].strip()
        option['run_id'] = option['run_id'].strip()
        require(option['run_id'] not in used and option['inspection']['reviewer'] not in used
                and option['inspection'].get('blind_motion_reviewer','') not in used,
                'each comparison needs fresh agents')
        option['sha256'] = file_hash(root, option['clip'])
        require(option['sha256'] not in footage, 'reused footage from an earlier comparison')
    data['comparisons'][key]['options'] = options


def record(data, root, args, step, rows):
    op, key = args.operation, args.key
    ledger = data['decisions']
    require(ledger[key]['status'] == 'pending', 'reopen before replacing a choice')
    require(source_ok(args.source) and nonempty(args.why), 'need a source and rationale')
    status = 'confirmed'
    if op == 'prefill':
        require(not data.get('comparisons', {}).get(key), 'a comparison is already in progress')
        require(args.source.startswith(('message:', 'project:')) and
                nonempty(args.source.partition(':')[2]), 'cite an existing explicit requirement')
        require(not excluded(rows[key], ledger), 'contradiction with network selection')
    else:
        require(step['action'] in ('ask','show_and_ask','research','select_delegated','exclude'),
                'complete the current gate before recording a choice')
        if 'delegation' in step:
            status = 'delegated'
        if 'options' in step:
            require(args.choice in {o['id'] for o in step['options']}, 'need a verified option ID')
        if args.na:
            require(rows[key]['allow_na'] or excluded(rows[key], ledger), 'N/A forbidden')
            status = 'not_applicable'
    if status != 'not_applicable':
        require(step['action'] != 'exclude' or op == 'prefill', 'this branch must be marked N/A')
        require(nonempty(args.value), 'missing decision value')
        if key in ('visual_dimension','art_direction'):
            # Keep the full exclusion in the source, never interpret it as a requested style.
            args.value = re.sub(r'[, ]+\s*(?:without|avoid|no|not)\s+' + LOW_POLY +
                                r'(?:\s+(?:please|style|rendering))?[.!]?\s*$', '', args.value, flags=re.I)
            require(nonempty(args.value), 'missing positive visual choice')
        if key == 'visual_dimension' and op == 'prefill':
            require(clear_dimension(args.value), 'prefill one explicit rendering format')
        if key in ('visual_dimension', 'art_direction') and low_poly(args.value):
            choosing = op=='record' and 'options' in step
            chosen = data['comparisons'][key]['briefs'][args.choice] if choosing else {}
            require(explicit_low_poly_source(args.source) or
                    (explicit_low_poly_source(chosen.get('low_poly_request')) and
                     low_poly(chosen['style']+' '+chosen['kind'])),
                    'low-poly needs affirmative user evidence')
        if key == 'art_direction' and full_3d(data) and not (op=='record' and 'options' in step):
            require(style_answer(args.value) and args.source.startswith(('message:','project:')),
                    'specify a 3D rendering style or register comparisons')
        if key == 'network' and args.value.strip().casefold() in ('offline single player', 'offline single-player'):
            args.value = 'offline'
        if rows[key].get('options'):
            require(args.value in rows[key]['options'],
                    'invalid selector, use one of: ' + ', '.join(rows[key]['options']))
        require(not rows[key]['evidence_required'] or args.evidence, 'evidence required')
        require(all(evidence_ok(e,root) for e in args.evidence), 'invalid evidence')
    if key == 'network':
        for child, rule in rows.items():
            branch = rule.get('applies_if')
            if branch and args.value not in branch['one_of']:
                require(ledger[child]['status'] in ('pending','not_applicable'),
                        f'contradiction with supplied {child}, reconcile first')
    row = ledger[key]
    row.update(status=status, value=args.value, source=args.source, rationale=args.why,
               evidence=args.evidence, next_action='', origin=op)
    if status == 'delegated':
        row['delegation'] = step['delegation']
    if op == 'record' and 'options' in step:
        row['choice'] = args.choice
        batch = data['comparisons'][key]
        spec = batch['briefs'][args.choice]
        if low_poly(spec.get('style', '') + ' ' + spec.get('kind', '')):
            row['low_poly_request'] = spec['low_poly_request']

    if key == 'visual_dimension' and full_3d(data):
        prior=ledger['art_direction']
        if prior['status']=='confirmed' and not style_answer(prior['value']):
            invalidate(data,'art_direction','Clarify 3D rendering while retaining the original aesthetic in history')


def update(data, root, args):
    op, key = args.operation, args.key
    step = next_step(data, root)
    current = step.get('decision')
    rows = catalog()
    if op == 'approve':
        require(step['action'] == 'request_approval', 'finish all phases before approval')
        digest = file_hash(root, args.plan)
        require(digest and source_ok(args.source), 'need the reviewed plan and explicit approval source')
        data['plan_approval'] = dict(status='approved', source=args.source, plan=args.plan, sha256=digest)
        return
    if op == 'delegate':
        require(key in ORDER.values(), 'use an exact phase name')
        require(nonempty(args.why) and source_ok(args.source), 'need express delegation and a criterion')
        data.setdefault('delegations', {})[key] = dict(source=args.source, criterion=args.why)
    else:
        require(key in rows, 'unknown decision')
        if op == 'reopen':
            require(nonempty(args.why), 'explain the change')
            invalidate(data, key, args.why)
        else:
            if op != 'prefill':
                require(key == current, f'out of order: {current or step["action"]} comes first')
            if op == 'options':
                candidates = [s.strip() for s in args.ids]
                require(step['action']=='plan_demos' or
                        (step['action']=='ask' and key=='art_direction' and full_3d(data)),
                        'cannot replace a batch without reopening')
                require(len(candidates) >= 2 and all(candidates) and len(set(candidates)) == len(candidates),
                        'plan at least two distinct option IDs')
                require(args.brief, 'register proposed views using --brief')
                specs = json.loads(Path(args.brief).read_text(encoding='utf-8'))
                for spec in specs.values():
                    require('low_poly_request' not in spec, 'low-poly evidence is set by the runner')
                request = args.low_poly_source or low_poly_evidence(data['decisions'])
                if request:
                    require(explicit_low_poly_source(request), 'cite an explicit user request for low-poly')
                    for spec in specs.values():
                        spec['low_poly_request'] = request
                uses_low_poly = any(low_poly(s.get('style', '') + ' ' + s.get('kind', ''))
                                    for s in specs.values())
                require(not uses_low_poly or low_poly_authorized(data['decisions']) or
                        explicit_low_poly_source(args.low_poly_source),
                        'low-poly needs an explicit user request or selection')
                if full_3d(data) and key in ('art_direction','camera'):
                    require(all(s['format']=='3d' for s in specs.values()), 'keep the selected 3D format')
                art_gate.register(root, key, candidates, specs)
                missing = set(step.get('include_formats', [])) - {s['format'] for s in specs.values()}
                if missing:
                    source = args.scope_source or ''
                    require(source.startswith(('message:', 'project:')) and source_ok(source),
                            'pixel RPG needs separate 2.5D and HD-2D options unless the brief limits the scope')
                locks = {'visual_dimension': ('format',), 'art_direction': ('style',),
                         'camera': ('view','projection')}
                # A standalone UI comparison has its own screen-space camera.
                if key == 'ui_direction' and all(s['view'] == 'screen' for s in specs.values()):
                    locks = {}
                for axis, fields in locks.items():
                    prior = data.get('comparisons', {}).get(axis, {})
                    chosen = data['decisions'][axis].get('choice')
                    if chosen and 'briefs' in prior:
                        for field in fields:
                            locked = prior['briefs'][chosen][field]
                            require(all(s[field] == locked for s in specs.values()),
                                    f'{field} differs from selection')
                # Only an art direction comparison may replace the visual standard.
                style = data['decisions']['art_direction']
                if (key=='camera' and full_3d(data) and style.get('status')=='confirmed' and not style.get('choice')):
                    require(all(s['style'].casefold().strip()==style['value'].casefold().strip() for s in specs.values()),
                            'use the confirmed rendering style as the camera study style')
                if key != 'art_direction':
                    for prior_axis in ('art_direction', 'visual_dimension', *ORDER):
                        prior = data.get('comparisons', {}).get(prior_axis, {})
                        chosen = data['decisions'][prior_axis].get('choice')
                        if prior_axis=='visual_dimension' and full_3d(data) and style.get('status')=='confirmed':
                            continue
                        if chosen and 'briefs' in prior:
                            pinned = prior['briefs'][chosen]['style_sha256']
                            require(all(s['style_sha256'] == pinned for s in specs.values()),
                                    'scene reference differs from selection')
                            break
                batch = dict(candidates=candidates, briefs=specs)
                if request and not args.low_poly_source:
                    for origin in ('idea', 'genre', 'visual_dimension', 'art_direction'):
                        row = data['decisions'][origin]
                        if row.get('status') == 'confirmed' and (
                                request in (row.get('source'), row.get('low_poly_request'))):
                            batch['low_poly_origin'] = origin
                            break
                if args.low_poly_source:
                    require(explicit_low_poly_source(args.low_poly_source),
                            'cite an explicit user request for low-poly')
                    batch['low_poly_source'] = args.low_poly_source
                if missing:
                    batch.update(scope_source=args.scope_source, excluded_formats=sorted(missing))
                data.setdefault('comparisons', {})[key] = batch
            elif op == 'present':
                present(data, root, args, step)
            else:
                record(data, root, args, step, rows)
    sync_branches(data)
    data['plan_approval'] = dict(status='pending', source='')


def fingerprint(data):
    # Detect accidental manual changes between turns, not malicious forgery.
    payload = {k:v for k,v in data.items() if k != 'workflow_digest'}
    return sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def save(path, data):
    data['workflow_digest'] = fingerprint(data)
    with NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf-8') as temp:
        json.dump(data, temp, indent=2, ensure_ascii=False)
        temp.write('\n')
    Path(temp.name).replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='operation', required=True)
    for op in ('init','next','check','record','prefill','delegate','options','present','reopen','approve'):
        cmd = commands.add_parser(op)
        cmd.add_argument('ledger', type=Path)
        cmd.set_defaults(key=None)
        if op == 'check':
            cmd.add_argument('--require-approval', action='store_true')
        if op not in ('init','next','check','approve'):
            cmd.add_argument('key')
        if op in ('record','prefill'):
            cmd.add_argument('value', nargs='?')
            cmd.add_argument('--evidence', action='append', default=[])
        if op == 'record':
            cmd.add_argument('--choice')
            cmd.add_argument('--na', action='store_true')
        if op in ('record','prefill','delegate','approve'):
            cmd.add_argument('--source', required=True)
        if op in ('record','prefill','delegate','reopen'):
            cmd.add_argument('--why', required=True)
        if op == 'options':
            cmd.add_argument('ids', nargs='+')
            cmd.add_argument('--brief')
            cmd.add_argument('--scope-source', help='explicit message or project constraint limiting formats')
            cmd.add_argument('--low-poly-source', help='explicit message or project request for low-poly')
        if op == 'present':
            cmd.add_argument('manifest')
        if op == 'approve':
            cmd.add_argument('plan')
    args = parser.parse_args()
    path, op = args.ledger, args.operation
    root = path.parent.resolve()
    try:
        if op == 'init':
            root.mkdir(parents=True, exist_ok=True)
            data = blank()
            data['workflow_digest'] = fingerprint(data)
            with path.open('x',encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        else:
            data = json.loads(path.read_text(encoding='utf-8'))
            require(isinstance(data, dict) and data.get('schema_version') == 1, 'invalid ledger schema')
            require('workflow_digest' not in data or data['workflow_digest'] == fingerprint(data),
                    'ledger changed outside the workflow, restore the last valid copy')
        if op == 'check':
            issues = check(data, root)
            if args.require_approval and not approved(data, root):
                issues.append('plan approval not recorded or reviewed plan changed')
            print(json.dumps(dict(status='blocked' if issues else 'coverage_pass',
                                  issues=issues, decision_count=len(ORDER))))
            return 2 if issues else 0
        if op not in ('init','next'):
            update(data, root, args)
        result = next_step(data, root)
        if op not in ('init','next') and result['action'] != 'repair':
            save(path, data)
        print(json.dumps(result, ensure_ascii=False))
        return 2 if result['action'] == 'repair' else 0
    except art_gate.ERRORS as err:
        print(json.dumps(dict(status='blocked', error=str(err))))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
