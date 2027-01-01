#!/usr/bin/env python3
"""Deterministic coverage gate. Does not judge the truth of design or evidence."""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

CATALOG = Path(__file__).resolve().parents[1] / 'assets' / 'decision-catalog.json'
TERMINAL = {'confirmed', 'delegated', 'not_applicable'}

def catalog():
    data = json.loads(CATALOG.read_text(encoding='utf-8'))
    rows = data['decisions']
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('duplicate catalog IDs')
    return {r['id']:r for r in rows}

def blank():
    rows = catalog()
    return {'schema_version':1, 'planning_version':1, 'decisions':{
        i:{'status':'pending', 'value':None, 'source':'', 'rationale':'',
           'evidence':[], 'dependencies':[], 'next_action':r['question']}
        for i,r in rows.items()}, 'history':[], 'plan_approval':{'status':'pending','source':''}}

def nonempty(v):
    if isinstance(v,str): return bool(v.strip()) and v.strip().lower() not in {'tbd','todo','unknown','pending','n/a','none yet'}
    return v is not None and (bool(v) if isinstance(v,(list,dict)) else True)

def source_ok(source):
    if not isinstance(source, str) or not nonempty(source):
        return False
    prefix, separator, reference = source.partition(':')
    if separator and prefix.strip().casefold() == 'message':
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
            if not isinstance(sel,dict) or sel.get('status') not in {'confirmed','delegated'}:
                issues.append(f"{i}: applicability unresolved; settle {branch['id']} first")
                continue
            applies=sel.get('value') in branch['one_of']
        if status not in TERMINAL:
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
        for dependency in deps:
            dep=ledger.get(dependency,{})
            if dependency==i or dependency not in rows:
                issues.append(f'{i}: invalid dependency {dependency}')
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
            for x in deps:
                if isinstance(x,str) and x in rows: visit(x)
        visiting.remove(i);done.add(i)
    for i in rows: visit(i)
    return issues

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=['init','check'])
    parser.add_argument('ledger',type=Path)
    parser.add_argument('--require-approval',action='store_true',help='also require a recorded user plan approval; never treat this as real authorization without checking it')
    args=parser.parse_args()
    try:
        if args.operation=='init':
            args.ledger.parent.mkdir(parents=True,exist_ok=True)
            with args.ledger.open('x',encoding='utf-8') as f:
                json.dump(blank(),f,indent=2,ensure_ascii=False);f.write('\n')
            print(json.dumps({'status':'initialized','file':str(args.ledger),'decisions':len(catalog())}))
            return 0
        data=json.loads(args.ledger.read_text(encoding='utf-8'))
        if not isinstance(data,dict): raise ValueError('ledger must be a JSON object')
        issues=check(data,args.ledger.parent)
        if args.require_approval:
            a=data.get('plan_approval',{})
            if not isinstance(a,dict) or a.get('status')!='approved' or not source_ok(a.get('source')):
                issues.append('plan approval not recorded')
        print(json.dumps({'status':'blocked' if issues else 'coverage_pass','issues':issues,'decision_count':len(catalog()),'caution':'Coverage only; parent must verify evidence, user approvals and suitability.'},indent=2))
        return 2 if issues else 0
    except (ValueError, OSError, KeyError, TypeError) as err:
        print(json.dumps({'status':'error','error':str(err)}))
        return 1

if __name__=='__main__': sys.exit(main())
