"""Validate a sprite's light response against the actual set and a solid prop's depth."""
import math
import statistics
import subprocess

import hd2d
from scene import contains, need, specific

W, H = hd2d.SIZE


def gray(path):
    p = subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(path),
                        '-vf',f'scale={W}:{H}:flags=neighbor','-frames:v','1','-pix_fmt','gray',
                        '-f','rawvideo','-'], timeout=25, check=True, capture_output=True)
    need(not p.stderr and len(p.stdout) == W*H, 'bad ID or depth pass')
    return p.stdout


def response(on, off, frame, pixels, label, control=False):
    need(len(pixels) >= 64, 'not enough visible pixels for ' + label)
    # Limit work on large surfaces, but use the whole projected extent.
    sample = pixels[::max(1,len(pixels)//2048)]
    channels = [[],[],[]]
    albedo = [[],[],[]]
    change, base, errors = [], [], []
    for i in sample:
        a, b, clip = (p[3*i:3*i+3] for p in (on,off,frame))
        delta = [x-y for x,y in zip(a,b)]
        for values,d in zip(channels,delta):
            values.append(d)
        for values,v in zip(albedo,b):
            values.append(v)
        change.append(.213*delta[0]+.715*delta[1]+.072*delta[2])
        base.append(.213*b[0]+.715*b[1]+.072*b[2])
        errors.append(abs(sum(k*(x-y) for k,x,y in zip((.213,.715,.072),a,clip))))
    mean = statistics.fmean
    need(mean(errors) <= 10, 'light evidence differs locally from gameplay on ' + label)
    if control:
        need(max(mean(map(abs,v)) for v in channels) <= 3, 'control changed under relighting')
        return
    need(mean(change) >= 4 and statistics.pstdev(change) >= 1.25
         and statistics.pstdev(base) >= 3 and sum(x>2 for x in change) >= len(change)*.24,
         'flat, missing or sparse light response on ' + label)
    # Uniform gain on an already textured sprite also produces varying deltas.
    # Reject a single per-channel gain and bias, allowing for highlight clipping.
    residuals = []
    for values,deltas in zip(albedo,channels):
        pairs = [(v,d) for v,d in zip(values,deltas) if 0 < v+d < 255]
        if len(pairs)<32:
            continue
        x,y = map(mean,zip(*pairs))
        variance = sum((v-x)**2 for v,d in pairs)
        slope = sum((v-x)*(d-y) for v,d in pairs)/variance if variance else 0
        residuals.append(mean(abs(d-y-slope*(v-x)) for v,d in pairs))
    need(residuals and max(residuals)>1, 'uniform tint or gain on '+label)
    return list(map(mean,channels))


def depth_check(prop, depth, pixels, name):
    """Reject constant or planar depth, including a tilted sprite card."""
    need(prop['kind'] == 'mesh' and type(prop['triangles']) is int and prop['triangles'] >= 4,
         'model close solid prop ' + name)
    need(specific(prop['contact']) and all(map(hd2d.number,(prop['base_y'],prop['ground_y'],prop['height'])))
         and prop['height']>0 and abs(prop['base_y']-prop['ground_y']) <= .025*prop['height'],
         'prop separated from support: ' + name)
    visible = [i for i in pixels if depth[i]]
    need(len(visible) >= .9*len(pixels) and len(visible)>=64
         and sum(bool(x) for x in depth) <= 1.15*len(pixels), 'depth mask disagrees with ' + name)
    points = [(i%W,i//W,depth[i]) for i in visible[::max(1,len(visible)//4096)]]
    # Least-squares planar fit in centered pixel coordinates.
    mx,my,mz = map(statistics.fmean,zip(*points))
    x,y,z = zip(*[(a-mx,b-my,c-mz) for a,b,c in points])
    def dot(a,b):
        return sum(i*j for i,j in zip(a,b))
    xx,yy,xy,xz,yz = dot(x,x),dot(y,y),dot(x,y),dot(x,z),dot(y,z)
    det = xx*yy-xy*xy
    need(det>0, 'degenerate prop silhouette')
    ax,ay = (xz*yy-yz*xy)/det,(yz*xx-xz*xy)/det
    residual = statistics.fmean(abs(c-ax*a-ay*b) for a,b,c in zip(x,y,z))
    need(max(z)-min(z)>=32 and residual>=3, 'flat prop depth on ' + name)
    return round(residual,2)


def inspect(q, art, plan, bind, visible, clip, *, weightless=False):
    actor,ground = q['actor'],q['surface']
    roles = {key:group['role'] for key,group in art['inventory'].items()}
    need(roles[actor]=='actor' and (roles[ground]=='surface' or weightless and roles[ground]=='scenery'), 'light the hero and a supporting surface')
    props = q['props']
    need(isinstance(props,dict) and set(props)==set(plan['props'])=={k for k in roles if roles[k]=='prop'},
         'prove every locked solid prop')
    tests = q['lights']
    need(isinstance(tests,list) and len(tests)>=2, 'relight two different gameplay poses')
    frames, poses, checked = set(), set(), {}
    for test in tests:
        n = test['frame']
        need(type(n) is int and n not in frames and n in visible[actor] and n in visible[ground],
             'use distinct visible lighting samples')
        frames.add(n)
        on,off = (hd2d.thumbnail(bind(test[k])) for k in ('on','off'))
        actual = hd2d.thumbnail(clip,n)
        need(sum(abs(x-y) for x,y in zip(on,actual)) <= len(on)*8, 'on pass differs from clip')
        mask = gray(bind(test['mask']))
        groups = {1:actor,2:ground,3:None}
        for i,name in enumerate(plan['props'],4):
            if props[name]['frame']==n or i in mask:
                groups[i]=name
        need(set(mask) <= {0,*groups}, 'undeclared light mask ID')
        colors = {}
        for code,key in groups.items():
            pixels = [i for i,v in enumerate(mask) if v==code]
            if key is not None:
                box = visible[key].get(n)
                need(box and all(contains(box,(i%W+.5)/W,(i//W+.5)/H) for i in pixels),
                     'mask outside draw for '+key)
                # Reject tiny cherry-picked pieces of a character or prop.
                if key!=ground:
                    need(len(pixels) >= .06*W*H*box[2]*box[3], 'partial silhouette for '+key)
            colors[key] = response(on,off,actual,pixels,key or 'control',key is None)
            if key==actor:
                origin=min(pixels)
                poses.add(tuple(i-origin for i in pixels))
            if key in props and props[key]['frame']==n:
                prop=props[key]
                need(type(prop['frame']) is int, 'invalid prop sample')
                checked[key]=depth_check(prop,gray(bind(prop['depth'])),pixels,key)
        for key,c in colors.items():
            if key is None or key==ground:
                continue
            d=colors[ground]
            cosine = sum(a*b for a,b in zip(c,d))/(math.hypot(*c)*math.hypot(*d))
            need(cosine>=.65, 'light color disagrees with ground on '+key)
    need(len(poses)>1, 'relight a second sprite pose')
    need(set(checked)==set(props), 'missing visible prop depth')
    return {'frames':sorted(frames),'depth_residual':checked}
