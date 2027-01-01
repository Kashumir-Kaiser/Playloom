"""Derive resident-memory results from the external probe. Never trust a reported peak."""
from functools import lru_cache
import base64
import hashlib
import json
import re
import statistics
import subprocess

from memory_probe import grid
from scene import need


def inputs(art):
    keys = [art[k] for k in ('build','replay','clip','driver')] + art['assets']
    if 'geometry_source' in art:
        keys.append(art['geometry_source'])
    return set(keys)


def revision(art, files):
    keys = inputs(art)
    data = json.dumps({k:files[k] for k in keys}, sort_keys=True)
    return hashlib.sha256(data.encode()).hexdigest()


@lru_cache(maxsize=16)
def reference(path, sha, width, height, count):
    # Decode sparse samples using the original dimensions. Never execute the submitted command.
    step = count//12
    try:
        video = subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file',
            '-i',str(path),'-vf',f'select=not(mod(n\\,{step}))+eq(n\\,{count-1})',
            '-fps_mode','passthrough','-pix_fmt','rgba','-f','rawvideo','-'],
            timeout=45,check=True,capture_output=True)
    except subprocess.SubprocessError as e:
        raise ValueError('cannot compare benchmark frames to footage') from e
    size = width*height*4
    need(not video.stderr and len(video.stdout)==13*size,'benchmark reference frame count')
    return [grid(video.stdout[i:i+size],width,height) for i in range(0,len(video.stdout),size)]


def positive(n):
    return type(n) is int and n>0


def inspect(p, clip, digest, expected, count, viewport):
    need(isinstance(p,dict) and p.get('protocol')=='rgba-rss-v1' and positive(p.get('pid')),'require external memory probe')
    need(p['revision']==expected, 'benchmark covers different runtime, replay or footage')
    need(positive(p['fps']) and p['fps'] in (30,60) and p['fps']*4==count
         and p['viewport']==viewport and all(map(positive,p['viewport'])), 'wrong benchmark cadence or size')
    need(isinstance(p['command'],list) and p['command'] and all(isinstance(s,str) and s.strip()
         for s in p['command']), 'missing reproducible invocation')
    need(all(isinstance(p[k],str) and len(p[k].strip())>=8 for k in ('host','boot','renderer')),
         'identify host, boot and runtime')
    need(isinstance(p['internal'],list) and len(p['internal'])==2 and all(map(positive,p['internal'])),
         'record native render dimensions')
    rows = p['rows']
    need(isinstance(rows,list) and len(rows)==count*4, 'need warm-up and three uninterrupted measured loops')
    peak,elapsed = 0,0
    for i,row in enumerate(rows):
        need(isinstance(row,list) and len(row)==5,'invalid memory sample')
        n,rss,hwm,ns,sha = row
        need(type(n) is int and n==i and all(map(positive,(rss,hwm,ns))) and hwm>=rss,
             f'missing or inconsistent RSS sample at {i}')
        need(isinstance(sha,str) and re.fullmatch('[a-f0-9]{64}',sha)
             and sha==rows[i%count][4], f'nonrepeatable framebuffer at {i}')
        # Preserve the largest OS observation even when later /proc counters recede.
        peak = max(peak,hwm)
        elapsed += ns
    need(len({r[4] for r in rows})>=12,'frozen or missing replay')
    need(positive(p['start_ns']) and positive(p['end_ns']) and p['end_ns']-p['start_ns']>=elapsed,
         'inconsistent probe interval')
    need(isinstance(p['samples'],list) and len(p['samples'])==count,'missing replay samples')
    checks = [base64.b64decode(s,validate=True) for s in p['samples']]
    need(all(len(s)==432 for s in checks),'invalid RGB grid')
    actual = reference(clip,digest,*viewport,count)
    for i,a in zip([*range(0,count,count//12), count-1],actual):
        need(statistics.fmean(abs(x-y) for x,y in zip(a,checks[i]))<=12,
             f'replay differs from captured clip at frame {i}')
    medians = [statistics.median(r[1] for r in rows[i:i+count]) for i in range(count,4*count,count)]
    growth = medians[-1]-medians[0]
    need(growth<=max(8192,medians[0]*.05),'unstable memory across measured loops')
    need(rows[-1][1]-rows[count-1][1]<=max(16384,rows[count-1][1]*.10),
         'resident memory keeps growing after warm-up')
    return dict(host=[p['host'],p['boot']],viewport=viewport,fps=p['fps'],internal=p['internal'],
                renderer=p['renderer'],start_ns=p['start_ns'],end_ns=p['end_ns'],
                warm_kib=rows[count-1][1],median_kib=medians,peak_kib=peak,growth_kib=growth)


def compare(results):
    need(len(results)>=2,'compare at least two memory runs')
    first = results[0]
    for item in results:
        need(all(item[k]==first[k] for k in ('host','viewport','fps')),
             'benchmark host, output and cadence must match')
    ordered = sorted(results,key=lambda x:x['start_ns'])
    need(all(a['end_ns']<=b['start_ns'] for a,b in zip(ordered,ordered[1:])),
         'overlapping or reused memory runs')
