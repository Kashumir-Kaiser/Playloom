"""Keep the scene reference, runtime draw inventory and independent findings together."""
import json
import math
import re
import subprocess
from functools import lru_cache

from forge_bridge import digest, read
import backdrop


def need(ok, message):
    if not ok:
        raise ValueError(message)


def specific(value):
    return isinstance(value, str) and len(value.strip()) >= 16 and len(value.split()) >= 3


@lru_cache(maxsize=16)
def check_image(path, sha):
    # Cache decoding by file AND content. An edited reference must be checked again.
    try:
        p = subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file',
                            '-i',str(path),'-frames:v','1','-vf','scale=64:36',
                            '-pix_fmt','rgb24','-f','rawvideo','-'],
                           timeout=20, check=True, capture_output=True)
    except subprocess.SubprocessError as exc:
        raise ValueError('cannot decode scene reference') from exc
    need(not p.stderr and len(p.stdout) == 64*36*3 and max(p.stdout)-min(p.stdout) >= 12,
         'empty scene reference')


LOW_POLY = r'\blow[\s_‐‑‒–—-]*poly(?:gon(?:al)?s?)?\b'


def low_poly(value):
    return isinstance(value, str) and bool(re.search(LOW_POLY, value, re.I))


def explicit_low_poly_source(source):
    if not isinstance(source, str) or not source.startswith(('message:', 'project:')):
        return False
    words = ' '.join(source.partition(':')[2].casefold().split()).strip(' .!')
    if not low_poly(words):
        return False
    # Treat a mention, a complaint and an undecided alternative as insufficient evidence.
    blocked = (r"\b(?:no|not|avoid|without|never|exclude[ds]?|unless|don['’]t|isn['’]t|dislike|"
               r"hate|against|unwanted|off limits|forbidden|sucks?|bad|only if|maybe|possibly|"
               r"unsure|undecided|uncertain|optional|if requested|only when|perhaps|might)\b")
    if re.search(blocked, words):
        return False
    request = r"\b(?:include|compare|show|choose|want|use|make|prefer|pick|select|try|go with)\b"
    if re.search(r"\b(?:or|could|would)\b|\?", words) and not re.search(
            r"\b(?:please|compare|include|show me|could you|would you)\b", words):
        return False
    return bool(re.search(request,words) or re.fullmatch(
        r"(?:please |stylized |3d )*" + LOW_POLY +
        r"(?: (?:please|style|look|game|jrpg|rpg|3d|graphics|rendering|art|fantasy))*", words))


def spatial_lock(spec, book, resolve):
    fmt = spec['format']
    plan = book.get('spatial')
    if spec.get('view')!='screen' or plan is not None:
        need(isinstance(plan,dict) and plan.get('motion') in ('biped','other'),
             'lock the motion rig for every format')
        if plan['motion']=='other':
            need(specific(plan.get('rig')), 'describe the non-biped rig')
    if plan is not None:
        joins = plan.get('joins',{})
        clear = plan.get('clear_props',{})
        need(isinstance(joins,dict) and isinstance(clear,dict) and not joins.keys() & clear.keys()
             and all(specific(reason) for reason in clear.values()), 'lock the occlusion pairs')
        for prop,join in joins.items():
            ids = [prop,join['rear'],join['front']]
            need(all(isinstance(k,str) and k.strip() for k in ids) and len(set(ids))==3
                 and specific(join.get('footing')), 'specify the planes and prop footing')
    if fmt not in ('2.5d','3d'):
        return
    need(isinstance(plan,dict), 'lock the spatial art targets before building')
    key = 'props' if fmt == '2.5d' else 'foliage'
    names = plan[key]
    need(isinstance(names,list) and all(isinstance(k,str) and k.strip() for k in names)
         and len(set(names)) == len(names), 'list expected ' + key + ' IDs')
    if fmt != '3d':
        return
    if low_poly(spec['kind']) or low_poly(spec['style']) or any(
            low_poly(s) and not re.search(r'\b(?:avoid|no|without|never|not)\b.{0,32}'+LOW_POLY,s,re.I)
            for s in book.values() if isinstance(s,str)):
        need(explicit_low_poly_source(spec.get('low_poly_request')),
             'a low-poly treatment requires an explicit user request')
    ref = resolve(plan['reference'])
    need(digest(ref)==plan['sha256'], 'changed model reference')
    check_image(ref, plan['sha256'])
    need(plan['motion'] in ('biped','other'), 'declare the motion rig')
    ratios = plan['ratios']
    need(isinstance(ratios,dict) and len(ratios)>=2 and all(
         type(v) in (int,float) and math.isfinite(v) and 0 < v <= 1 for v in ratios.values()),
         'lock at least two normalized dimensions')
    if plan['motion']=='biped':
        need({'head','hip','shoulders'} <= ratios.keys(), 'missing biped dimensions')
    else:
        need(specific(plan.get('rig')), 'describe other rig and its motion')


def lock(spec, resolve, register=False):
    """Registration adds a digest to each brief. Subsequent reads only verify it."""
    path = resolve(spec['stylebook'])
    sha = digest(path)
    if register:
        spec.setdefault('style_sha256', sha)
    need(spec['style_sha256'] == sha, 'style book changed, reopen the art decision')
    book = read(path)
    if register:
        from forge_gate import plan_for
        plan_for(book,spec)
    need(book['style'] == spec['style'], 'style differs from scene reference')
    fields = ('design','scale','edges','materials','lighting','depth','ui_fx')
    descriptions = [book[key] for key in fields]
    need(all(map(specific, descriptions)) and len(set(descriptions)) == len(fields),
         'define the scene design, scale, edges, materials, lighting, depth and interface')
    palette = book['palette']
    need(isinstance(palette,dict) and {'light','shadow','accent'} <= palette.keys()
         and all(isinstance(c,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',c) for c in palette.values())
         and len({palette[k].lower() for k in ('light','shadow','accent')}) == 3,
         'give distinct light, shadow and accent swatches')
    image = resolve(book['key'])
    need(digest(image) == book['key_sha256'], 'scene reference changed')
    check_image(image, book['key_sha256'])
    spatial_lock(spec,book,resolve)
    if 'spatial' in book:
        import assembly
        import performance
        performance.lock(book['spatial'])
        for take in book['spatial']['takes'].values():
            for rig in take['actors'].values():
                assembly.lock(rig, {support['mount'] for spec in rig['actions']
                                    if (support := performance.carrier(spec)) and support['kind'] != 'zero_g'})
        takes=book['spatial']['takes']
        if register and len(takes)==1:
            spec.setdefault('take',next(iter(takes)))
        need(spec.get('take') in takes,'select a locked motion take')
    return book


@lru_cache(maxsize=32)
def media(path, sha):
    try:
        result = subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file','-i',str(path),
                                 '-select_streams','v:0','-count_frames','-show_entries',
                                 'stream=width,height,nb_read_frames','-of','json'],
                                timeout=300, check=True, capture_output=True)
        stream = json.loads(result.stdout)['streams'][0]
        need(not result.stderr, 'clip has decoding errors')
        return int(stream['nb_read_frames']), [stream['width'],stream['height']]
    except (subprocess.SubprocessError,IndexError,KeyError) as exc:
        raise ValueError('cannot decode the gameplay clip') from exc


def box(value):
    if not isinstance(value,list) or len(value) != 4 or any(type(x) not in (float,int) for x in value):
        return False
    x,y,w,h = value
    return 0 <= x < x+w <= 1 and 0 <= y < y+h <= 1


def contains(bounds, x, y):
    left,top,w,h = bounds
    return left <= x <= left+w and top <= y <= top+h


def inventory(art, data, landmarks, *, weightless=False):
    groups = art['inventory']
    need(isinstance(groups,dict) and groups, 'missing visual inventory')
    roles, sources = {}, set()
    for name, group in groups.items():
        need(isinstance(name,str) and name.strip() and name == name.strip(), 'invalid visual ID')
        role = group['role']
        need(role in ('actor','surface','prop','scenery','sky','fx','ui'), 'invalid role for ' + name)
        paths = group['sources']
        need(isinstance(paths,list) and paths and len(set(paths)) == len(paths), 'missing or repeated sources')
        roles[name] = role
        sources.update(paths)
    runtime = {art['build'], *art['assets']}
    if data['world'] == 'mesh':
        runtime.add(art['geometry_source'])
    need(sources == runtime, 'unmapped or undeclared runtime sources: ' + str(sorted(sources ^ runtime)))
    if art['intent']['view'] == 'screen':
        need('ui' in roles.values(), 'missing interface')
    else:
        need({'actor','scenery'} <= set(roles.values()) and (weightless or 'surface' in roles.values()),
             'separate character, supporting surface and environment')
    finite = {k for k,r in roles.items() if r in ('surface','prop','scenery')}
    if data['format'] in ('2d','hd-2d') and art['intent']['view']!='screen':
        layers = {name: item['layer'] for name,item in groups.items()}
        need(all(type(i) is int for i in layers.values()), 'log 2D draw order')
        rear = min(layers[k] for k,r in roles.items() if r == 'scenery')
        need(all(layers[k] > rear for k,r in roles.items() if r in ('actor','surface')),
             'separate distant scenery from the play plane')
    if landmarks:
        need(landmarks <= finite and any(roles[k]=='scenery' for k in landmarks),
             'track finite objects including distant scenery')
        skies = ([b['sky']['mode'] for b in data['backdrops'].values()]
                 if 'backdrops' in data else [data['backdrop']['sky']['mode']])
        need(('sky' in roles.values()) == any(sky != 'none' for sky in skies), 'sky inventory mismatch')
    # Use renderer visibility bounds, clipped and normalized to the submitted viewport.
    visible = {k: {} for k in groups}
    for row in data['samples']:
        draws = row['draws']
        need(isinstance(draws,dict) and draws and draws.keys() <= groups.keys(), 'unregistered draw')
        for name, rect in draws.items():
            need(box(rect), 'invalid bounds for ' + name)
            visible[name][row['frame']] = rect
        if landmarks:
            w,h = backdrop.viewport(data)
            for name in row['landmark_px']:
                x,y,_ = row['landmark_px'][name]
                need(name in draws and contains(draws[name],x/w,y/h), 'probe misses visible ' + name)
        if data['format'] == 'hd-2d' and row['frame'] == data['hd2d']['frame']:
            for area,allowed in [('hero',{'actor'}),('receiver',{'surface','prop','scenery'})]:
                x,y,w,h = data['hd2d']['regions'][area]
                need(any(roles[k] in allowed and contains(rect,x,y) and contains(rect,x+w,y+h) for k,rect in draws.items()),
                     'light probe misses ' + area)
    for name, frames in visible.items():
        need(frames, 'no in-scene sample for ' + name)
    return visible


def review(findings, visible, seen):
    need(isinstance(findings,dict) and findings.keys() == visible.keys(), 'review each visible asset')
    notes = set()
    for name, item in findings.items():
        frame = item['frame']
        need(type(frame) is int and frame in seen and frame in visible[name], 'unseen asset frame for ' + name)
        need(item['fit'] == 'pass', 'unresolved mismatch for ' + name)
        for field in ('appearance','integration'):
            value = item[field]
            need(specific(value) and value.strip().casefold() not in notes,
                 'give unique appearance and integration evidence for ' + name)
            notes.add(value.strip().casefold())
