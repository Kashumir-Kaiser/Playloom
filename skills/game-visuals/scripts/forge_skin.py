"""Verify live raster skins without executing any project-supplied renderer.

The coordinator observes a second run of the approved build, verifies material
extraction, records the RGBA and joint streams and pins their receipts outside
the candidate. The verifier only executes the locked Forge master tool.
"""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image

from forge_bridge import LOCK, digest, read
from forge_media import require


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pose_hash(value):
    return sha(json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':')).encode())


def trusted(job, art, bind):
    name = Path(job['replay'])
    path = bind(job['replay']).resolve()
    require(not name.is_absolute() and '..' not in name.parts
            and path.parts[-len(name.parts):]==name.parts, 'invalid skin replay location')
    candidate = path.parents[len(name.parts)-1]
    trust = Path(os.environ.get('PLAYLOOM_SKIN_TRUST', ''))
    require(trust.is_absolute() and trust == trust.resolve(strict=True) and trust.is_file()
            and trust.stat().st_nlink == 1 and not trust.is_relative_to(candidate),
            'require an independent skin replay index')
    raw = trust.read_bytes()
    require(sha(raw) == os.environ.get('PLAYLOOM_SKIN_TRUST_SHA256'), 'untrusted skin replay index')
    index = json.loads(raw)
    payload = path.read_bytes()
    require(index['schema']=='playloom.skin-trust.v1' and index['commit']==LOCK['commit']
            and isinstance(index['entries'], list) and sha(payload) in index['entries'],
            'missing independent skin replay')
    replay = json.loads(payload)
    paths = set(art['assets']) | {art[k] for k in ('build','replay','clip')}
    if 'driver' in art:
        paths.add(art['driver'])
    require(replay['schema']=='playloom.skin-replay.v1' and replay['commit']==LOCK['commit']
            and job['actor']==replay['actor'] and replay['receipt']==digest(bind(job['receipt']))
            and replay['runtime']=={p:digest(bind(p)) for p in paths},
            'skin replay no longer matches this actor, approval, build, assets, inputs or capture')
    return replay


def span(rows):
    require(rows and all(type(f) is int and f>=0 for f in rows)
            and all(a+1==b for a,b in zip(rows, rows[1:])), 'empty or interrupted skin interval')
    return [rows[0], rows[-1]]


def verified_spans(art, bind):
    """Return inclusive observed spawn and despawn frames, including mounted props."""
    result = {}
    if 'forge' not in art:
        return result
    for job in read(bind(art['forge']))['jobs'].values():
        if job['kind']!='skin':
            continue
        replay = trusted(job, art, bind)
        actor = replay['actor']
        require(actor not in result, 'repeated skin actor')
        rows = replay['frames']
        result[actor] = span([r['frame'] for r in rows])
        for group, source in replay['attachments'].items():
            require(group not in result and group in art['inventory']
                    and source in art['inventory'][group]['sources'], 'unbound skin attachment')
            result[group] = span([r['frame'] for r in rows if source in r['used']])
    return result


def approve(home, source, prompt, options, route, output):
    fields = {'name','subject','identity','pose','class','finish','facing','key'}
    require(fields <= options.keys() <= fields | {'subject-height','top-margin','lead'}
            and all(isinstance(v,str) and v.strip() and not v.startswith('-') for v in options.values()),
            'invalid Forge master options')
    tool = home/'skills/generate2dsprite/scripts/master_still.py'
    cmd = [sys.executable, '-B', str(tool), 'approve', '--still', str(source),
           '--route', route, '--prompt-file', str(prompt), '--output-dir', str(output)]
    for key, value in options.items():
        cmd += ['--'+key, value]
    subprocess.run(cmd, cwd=output.parent, check=True, timeout=180, stdout=subprocess.DEVNULL,
                   env=dict(os.environ, PYTHONPATH='', PYTHONDONTWRITEBYTECODE='1'))


def master(record, source, media, references, home, bind):
    original = bind(source)
    require(digest(original) in references, 'unapproved skin source')
    folder = Path(record['path']).parent
    require(record['path']==str(folder/'master.json'), 'wrong master record')
    prompt = bind(str(folder/'prompt.txt'))
    text = prompt.read_text('utf-8-sig').strip()
    require(text and text==bind(media['prompt']).read_text('utf-8-sig').strip(),
            'skin generation prompt mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp)/'fresh'
        approve(home, original, prompt, record['options'], media['route'], fresh)
        require({f.name for f in fresh.iterdir()}==record['files'].keys(), 'changed master output set')
        for name, expected in record['files'].items():
            old = bind(str(folder/name))
            require(digest(old)==expected, 'modified skin master output')
            if name=='master.json':
                a, b = read(old), read(fresh/name)
                for doc in (a,b):
                    require(doc.pop('created') and doc['schema']=='generate2dsprite.master.v1'
                            and doc['provenance']['source_sha256']==digest(original)
                            and doc['identity_recap'], 'invalid skin approval')
                require(a==b, 'skin master approval differs on replay')
            else:
                require(digest(fresh/name)==expected, 'skin master pixels or spec differ on replay')
        return read(fresh/'master.json')['warnings']


def pixels(replay, camera, bind, textures):
    actor = replay['actor']
    rows = replay['frames']
    frames = [r['frame'] for r in rows]
    span(frames)
    for channel in ('world_pose', 'pose_ids'):
        require(frames==[r['frame'] for r in camera if actor in r[channel]],
                'skin lifetime differs from captured poses')
    archive = bind(replay['archive'])
    require(digest(archive)==replay['archive_sha256'], 'skin frame archive changed')
    used = set()
    with gzip.open(archive,'rb') as stream:
        for row in rows:
            f = row['frame']
            sample = camera[f]
            w,h = row['size']
            require(all(type(i) is int and 0<i<=8192 for i in (w,h)), 'invalid skin dimensions')
            rgba = stream.read(w*h*4)
            require(len(rgba)==w*h*4 and sha(rgba)==row['sha256'], 'skin frame pixels changed')
            bounds = Image.frombytes('RGBA',(w,h),rgba).getbbox()
            require(bounds and row['used'] and set(row['used']) <= textures, 'empty or unbound skin frame')
            used.update(row['used'])
            identifier = dict(atlas=actor, index=int(row['sha256'][:12],16))
            require(sample['frame']==f and sample['pose_ids'][actor]==identifier
                    and pose_hash(sample['world_pose'][actor])==row['pose'],
                    'skin raster or joint pose differs from the recorded frame')
            if 'sprite_transforms' in sample:
                l,t,r,b = bounds
                x,y = row['position']
                require(sample['sprite_transforms'][actor]==dict(identifier,rect=[x+l,y+t,r-l,b-t]),
                        'projected skin position differs from capture')
        require(not stream.read(1), 'extra skin frames')
    require(used==textures, 'unused skin texture')
    markers = replay['markers']
    require(len(markers)==len(replay['actions'])>0 and all(type(i) is int and i in frames for i in markers)
            and markers==sorted(set(markers)), 'missing or unordered skin action')
    for marker in markers:
        sample = [r for r in rows if abs(r['frame']-marker)<=8]
        require(all(len({r[key] for r in sample})>=3 for key in ('sha256','pose')),
                'frozen skin or skeleton at action marker')


def check(job, bind, home, imports, references, art, data, fixed):
    replay = trusted(job, art, bind)
    actor = job['actor']
    require(actor==fixed['actor'] and actor in fixed['groups'] and fixed['route']=='host_image'
            and replay['actions']==fixed['actions'] and replay['actions']
            and len(set(replay['actions']))==len(replay['actions']), 'skin action plan changed')
    receipt = read(bind(job['receipt']))
    originals = job['originals']
    require(receipt['schema']=='playloom.skin.v1' and receipt['actor']==actor
            and receipt['commit']==LOCK['commit'] and originals and len(set(originals))==len(originals)
            and set(originals)==receipt['masters'].keys()==job['media'].keys(),
            'missing or extra skin master')
    derived = receipt['derived']
    require(not set(originals).intersection(derived) and derived.keys()<=set(art['assets'])
            and all(digest(bind(k))==v for k,v in derived.items()), 'skin extraction changed')
    textures = {k for k in derived if k.endswith('.png')} or set(originals)
    require(set(job['imports'])==textures | set(originals)
            and imports=={digest(bind(p)) for p in job['imports']}, 'unverified skin imports')
    pixels(replay, data['camera_track'], bind, textures)
    warnings = []
    for src in originals:
        media = job['media'][src]
        require(media['route']==fixed['route'], 'wrong skin source route')
        warnings.extend(master(receipt['masters'][src], src, media, references, home, bind))
    return warnings
