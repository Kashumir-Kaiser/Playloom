"""Validate offline records. Only the non-generating resolver may execute here."""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

from forge_bridge import digest, read


def require(ok, error):
    if not ok:
        raise ValueError(error)


def doctor(path):
    report = read(path)
    require(report['schema'] == 'generate2dmedia.doctor.v1' and report['overall'] in ('OK','WARN')
            and report['host']['declared'] is True and not report['host']['unrecognised']
            and report['checks'] and all(c['status'] != 'FAIL' for c in report['checks']),
            'Forge capability preflight missing or failed')
    return report


def code_allowed(plan, doc, home, root, bind):
    if plan.get('request'):
        request = bind(plan['request'])
        quote = request.read_text('utf8').strip().casefold()
        require(digest(request)==plan['request_sha256'], 'code art request changed')
        require(re.search(r'\b(code[- ]?(drawn|art|generated)|draw (it )?(in|with) code|procedural art)\b',quote)
                and not re.search(r"\b(no|never|avoid|without|not|don.t|stop|skip)\b",quote),
                'need the affirmative code art request excerpt')
        return
    require(not doc['host']['tools'] and doc['routeOrder']['image'] == ['codeart2d'],
            'code art requires explicit request or no media route')
    result = subprocess.run([sys.executable, '-B', str(home / 'skills/generate2dmedia/scripts/route_media.py'),
                             'resolve', '--kind', 'image', '--route', 'auto'],
                            cwd=root, env=dict(os.environ, PYTHONPATH=''),
                            text=True, capture_output=True, timeout=45)
    require(result.returncode == 3, 'no-route exit 3 required, no fallback on error or refusal')
    msg = json.loads(result.stdout)
    require(msg['status']=='no-route' and msg['kind']=='image' and msg['fallback']=='codeart2d',
            'invalid code fallback')


def source(path, record, doc, bind, kind='image'):
    sha = digest(bind(path))
    route = record['route']
    require(record['sha256'] == sha, 'media source changed')
    if route == 'existing':
        require(record['origin'].startswith(('user:', 'project:', 'license:'))
                and len(record['origin'].split(':',1)[1].strip()) >= 4, 'existing media needs origin')
        return
    job_path = bind(record['job'])
    job = read(job_path)
    require(job['schemaVersion']==2 and job['status']=='done' and job['kind']==kind
            and job['artifact']['sha256']==sha and job['provider'] and job['requestedModel']
            and job['receipt']['completedAt'], 'wrong, incomplete or dry-run media job')
    usd = job['estimate']['usd']
    require(usd is None or (type(usd) in (int,float) and math.isfinite(usd) and usd>=0),
            'invalid cost estimate')
    prompt = bind(record['prompt']).read_text('utf-8-sig').strip()
    require(prompt and hashlib.sha256(prompt.encode()).hexdigest()==record['prompt_sha256'],
            'prompt missing or changed')
    if route=='host_image':
        require(kind=='image' and 'image_gen' in doc['host']['tools'] and job['artSource']=='host_image'
                and job['receipt']['outcomeCode']=='adopted'
                and job['adoption']['sourceSha256']==sha, 'missing host adoption')
        import forge_host
        if (job['adoption'].get('method') == forge_host.METHOD or job.get('route') == forge_host.METHOD
                or 'PLAYLOOM_HOST_INDEX' in os.environ or 'PLAYLOOM_HOST_INDEX_SHA256' in os.environ):
            root = job_path.resolve().parents[len(Path(record['job']).parts)-1]
            forge_host.check(job, job_path, sha, record['prompt_sha256'], root)
        else:
            require(job['adoption']['threadId'], 'missing host adoption')
        return
    require(job['promptSha256']==record['prompt_sha256'], 'different generation prompt')
    require((route=='api' and job['route']=='rest' and job['execution']=='execute')
            or (route=='cli' and job['route'] in ('codex-cli','grok-cli','antigravity-cli','grok-acp')),
            'wrong generation route')
    lines = [json.loads(line) for line in bind(record['ledger']).read_text('utf8').splitlines() if line.strip()]
    matching = [r for r in lines if r['reservationId']==job['ledger']['reservationId']]
    require(matching and matching[0]['status']=='reserved' and matching[-1]['status']=='done'
            and (matching[-1].get('sha256')==sha or (route=='cli' and 'sha256' not in matching[-1])) and matching[-1]['fingerprint']==job['fingerprint']
            and matching[-1]['provider']==job['provider'] and matching[-1]['route']==job['route'],
            'media ledger does not confirm this output')
