"""Check matched, spatially localized lighting on visible surfaces in every shot."""
import math
import statistics
import subprocess

import hd2d
from scene import contains
from shot_camera import shots

W, H = hd2d.SIZE


def need(ok, message):
    if not ok:
        raise ValueError('shot light: ' + message)


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def decode(path, frames):
    """Decode all requested video frames in one FFmpeg invocation."""
    expr = '+'.join(f'eq(n\\,{i})' for i in frames)
    p = subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(path),
                        '-map','0:v:0','-vf',f'select={expr},scale={W}:{H}:flags=neighbor',
                        '-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],
                       timeout=120, check=True, capture_output=True)
    size = W*H*3
    need(not p.stderr and len(p.stdout) == len(frames)*size, 'missing clip frames')
    return {f:p.stdout[j*size:(j+1)*size] for j,f in enumerate(frames)}


def mask(path):
    p = subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(path),
                        '-vf',f'scale={W}:{H}:flags=neighbor','-frames:v','1','-pix_fmt','gray',
                        '-f','rawvideo','-'], timeout=30, check=True, capture_output=True)
    need(not p.stderr and len(p.stdout) == W*H and set(p.stdout) <= {0,1,2,3},
         'mask must contain only IDs 0, 1, 2, 3')
    return p.stdout


def lum(rgb):
    return .2126*rgb[0] + .7152*rgb[1] + .0722*rgb[2]


def distance(i, center):
    return math.hypot(i%W + .5 - center[0]*W, i//W + .5 - center[1]*H)/W


def mean(xs):
    return statistics.fmean(xs)


def correlate(a, b):
    ma, mb = mean(a), mean(b)
    aa = sum((x-ma)**2 for x in a)
    bb = sum((y-mb)**2 for y in b)
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(aa*bb) if aa*bb > 1e-12 else 0


def measure(on, off, actual, ids, light, draws, hero, receiver):
    center, radius, power = light['center'], light['radius'], light['power']
    need(isinstance(center,list) and len(center)==2 and all(number(v) and 0 <= v <= 1 for v in center)
         and number(radius) and 0 < radius <= 1.5 and number(power) and power > 0,
         'invalid projected spotlight')
    need(len(on)==len(off)==len(actual)==W*H*3 and len(ids)==W*H, 'invalid image size')
    groups = {i:[] for i in range(4)}
    for i, v in enumerate(ids):
        need(v in groups, 'unknown mask ID')
        groups[v].append(i)
    responses, distances, gains, weighted, texture = [], [], [], [], {}
    for code, key in ((1,hero),(2,receiver),(3,None)):
        pixels = groups[code]
        need(len(pixels) >= 64, 'insufficient mask pixels for ' + (key or 'control'))
        if key:
            box = draws.get(key)
            need(isinstance(box,list) and len(box)==4, 'missing draw bounds for ' + key)
            need(len(pixels) >= .06*W*H*box[2]*box[3], 'partial mask for ' + key)
            need(all(contains(box,(i%W+.5)/W,(i//W+.5)/H) for i in pixels),
                 'mask outside draw bounds for ' + key)
        stride = max(1, len(pixels)//2048)
        sample = pixels[::stride]
        delta, err, channel = [], [], [[],[],[]]
        inside = 0
        for i in sample:
            a,b,v = (s[3*i:3*i+3] for s in (on,off,actual))
            d = lum(a)-lum(b)
            delta.append(d)
            err.append(abs(lum(a)-lum(v)))
            for k in range(3):
                channel[k].append(a[k]-b[k])
            dist = distance(i,center)
            inside += dist < radius
            if key and 20 < lum(b) < 210 and max(a) < 250:
                distances.append(dist/radius)
                gains.append(d/max(24,lum(b)))
                weighted.append((i, max(0,d)))
                if dist < .85*radius:
                    # Compare texture at similar distances from the light. A
                    # screen-space glow alone can otherwise imitate falloff.
                    texture.setdefault(int(32*dist/radius), []).append((lum(b),d))
        need(mean(err) <= 8, 'on pass differs from clip on ' + (key or 'control'))
        if not key:
            need(mean([abs(x) for x in delta]) <= 3.5
                 and max(mean([abs(x) for x in c]) for c in channel) <= 4,
                 'control changed under relighting')
            need(sum(distance(i,center) >= radius for i in sample) >= .8*len(sample),
                 'control must be outside the spotlight')
            continue
        need(inside >= .2*len(sample) and mean(delta) >= 4
             and sum(x>2 for x in delta) >= .24*len(delta), 'missing local response on ' + key)
        responses.append([mean(c) for c in channel])
    # The same pose and scene must be unchanged outside the light's footprint.
    far = [i for i in range(W*H) if distance(i,center) > radius*1.15][::8]
    need(len(far) >= 128, 'need an unlit area outside the spotlight')
    error = mean([sum(abs(on[3*i+k]-off[3*i+k]) for k in range(3))/3 for i in far])
    need(error <= 4, 'on/off changed outside the spotlight')
    a,b = responses
    cosine = sum(x*y for x,y in zip(a,b))/(math.hypot(*a)*math.hypot(*b))
    need(cosine >= .7, 'hero and receiver disagree on light color')
    need(len(gains) >= 64 and max(distances)-min(distances) >= .25
         and correlate(distances,gains) <= -.20, 'missing spatial falloff')
    albedo, change = [], []
    for pairs in texture.values():
        if len(pairs) < 20:
            continue
        base, delta = zip(*pairs)
        mb, md = mean(base), mean(delta)
        albedo.extend(v-mb for v in base)
        change.extend(v-md for v in delta)
    need(len(albedo) >= 64 and statistics.pstdev(albedo) >= 4
         and statistics.pstdev(change) >= 1
         and correlate(albedo,change) >= .18
         and sum(x*y for x,y in zip(albedo,change)) >= .02*sum(x*x for x in albedo),
         'light does not modulate surface texture')
    total = sum(w for _,w in weighted)
    need(total > 0, 'missing measured light')
    centroid = [sum((i%W+.5)*v for i,v in weighted)/total/W,
                sum((i//W+.5)*v for i,v in weighted)/total/H]
    return dict(gain=mean(gains), centroid=centroid)


def continuous(power, count):
    need(len(power)==count and all(number(p) and p>0 for p in power),
         'missing local lighting during the take')


def check(art, data, bind, count, clip):
    seq = shots(data, count)
    track = data['light_track']
    continuous([row['power'] for row in track],count)
    for i,row in enumerate(track):
        c,r = row['center'],row['radius']
        need(type(row['frame']) is int and row['frame']==i and number(r) and 0<r<=1.5
             and isinstance(c,list) and len(c)==2 and all(number(x) and 0<=x<=1 for x in c),
             'invalid light track at '+str(i))
    entries = art['shot_lights']
    need(isinstance(entries,list) and len(entries)==len(seq), 'cover every shot')
    table = {e['shot']:e for e in entries}
    need(len(table)==len(entries) and set(table)=={s['id'] for s in seq}, 'duplicate or missing shot')
    samples = {s['frame']:s for s in data['samples']}
    frames = []
    for s in seq:
        entry = table[s['id']]
        hero, receiver = entry['hero'], entry['receiver']
        roles = art['inventory']
        need(roles[hero]['role']=='actor' and roles[receiver]['role'] in ('surface','scenery'),
             'use a hero and a separate scene receiver')
        probes = entry['probes']
        need(isinstance(probes,list) and len(probes)>=2, 'relight at least two frames per shot')
        fs = [p['frame'] for p in probes]
        need(all(type(f) is int and s['start'] <= f < s['end'] and f in samples for f in fs)
             and fs == sorted(set(fs)), 'probes must be distinct ordered camera samples in their shot')
        need(fs[-1]-fs[0] >= max(1, (s['end']-s['start']-1)*.25),
             'lighting probes must span the shot')
        frames.extend(fs)
    actual = decode(clip, frames)
    results = {}
    for s in seq:
        entry = table[s['id']]
        measurements = []
        lights = []
        for p in entry['probes']:
            f = p['frame']
            need(all(track[f][k]==p['light'][k] for k in ('center','power','radius')),
                 'probe differs from light track')
            on, off = (hd2d.thumbnail(bind(p[k])) for k in ('on','off'))
            ids = mask(bind(p['mask']))
            measurements.append(measure(on,off,actual[f],ids,p['light'],samples[f]['draws'],
                                        entry['hero'],entry['receiver']))
            lights.append(p['light'])
        # A stationary source is valid when the moving surfaces traverse its falloff.
        moved = any(abs(a['gain']-b['gain']) >= .015
                    or math.hypot(a['centroid'][0]-b['centroid'][0],
                                  (a['centroid'][1]-b['centroid'][1])*H/W) >= .04
                    for i,a in enumerate(measurements) for b in measurements[i+1:])
        need(moved, 'no measured change in light response in ' + s['id'])
        results[s['id']] = measurements
    return results
