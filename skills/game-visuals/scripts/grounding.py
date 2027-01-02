"""Test rendered support, load response and actual occlusion at the gameplay camera."""
import math
import subprocess
from statistics import median
from contextlib import contextmanager

from scene import digest, media, need, specific


@contextmanager
def frames(path, first, last, viewport):
    """Read full-size grayscale frames without retaining a clip in memory."""
    size = math.prod(viewport)
    args = ['ffmpeg','-nostdin','-v','error','-xerror','-protocol_whitelist','file',
            '-threads','2','-i',str(path),'-map','0:v:0','-vf',f'trim=start_frame={first}:end_frame={last+1}',
            '-vsync','0','-threads','1','-pix_fmt','gray','-f','rawvideo','-']
    with subprocess.Popen(args, stdout=subprocess.PIPE) as proc:
        def read():
            image = proc.stdout.read(size)
            need(len(image)==size, 'truncated contact or layer capture')
            return image
        try:
            yield read
            need(not proc.stdout.read(1) and proc.wait()==0, 'wrong frame count or decode error')
        finally:
            if proc.poll() is None:
                proc.kill()


def point(p, viewport):
    return isinstance(p,list) and len(p)==2 and all(
        type(x) in (float,int) and 4 <= x < v-5 for x,v in zip(p,viewport))


def edge(image, plate, xy, width):
    """Find a supported silhouette edge. A contact shadow alone cancels in subtraction."""
    x,y = map(round,xy)
    columns = 0
    for u in range(x-3,x+4):
        def changed(dy):
            i = (y+dy)*width+u
            return abs(image[i]-plate[i]) >= 20
        if any(changed(dy) for dy in (-1,0,1)) and changed(-3) and not changed(4):
            columns += 1
    return columns >= 3


def shoe_offset(image, clean, base, width):
    """Track the lower silhouette relative to the projected landing patch."""
    x,y = map(round,base)
    offsets = []
    for v in (y-1,y-2,y-3):
        def changed(u):
            return abs(image[v*width+u]-clean[v*width+u]) >= 20
        if not changed(x):
            continue
        a = b = x
        while a>0 and changed(a-1):
            a -= 1
        while b<width-1 and changed(b+1):
            b += 1
        offsets.append((a+b)/2-base[0])
    return median(offsets) if offsets else None


def contacts(clip, plate, viewport, start, rows, height):
    last = start+len(rows)-1
    count, size = media(clip, digest(clip))
    need(0 <= start <= last < count and viewport == size and media(plate,digest(plate))==(count,size),
         'match the full horse-free pass to the gameplay clip')
    runs = [[] for _ in range(4)]
    loaded = []
    support = []
    air = []
    with frames(clip,start,last,size) as game, frames(plate,start,last,size) as ground:
        for f,row in enumerate(rows,start):
            image, clean = game(),ground()
            need(sum(abs(i-j)>20 for i,j in zip(image[::103],clean[::103])) < len(image)/103*.55,
                 'horse-free pass changes most of the scene')
            mount = row['mount']
            screen = mount.get('screen')
            need(isinstance(screen,list) and len(screen)==4, 'need four rendered hoof records')
            flags = mount['planted']
            visible = 0
            for j,s in enumerate(screen):
                sole,base,joint = (s.get(k) for k in ('sole','ground','fetlock'))
                need(all(point(p,size) for p in (sole,base,joint)), 'show the hoof and ground in frame')
                if not flags[j]:
                    continue
                need(math.dist(sole,base)<=.85, f'hoof {j} misses the track at frame {f}')
                if f==start or not rows[f-start-1]['mount']['planted'][j]:
                    runs[j].append([])
                run = runs[j][-1]
                foot = mount['hoof'][j]
                if run:
                    need(math.dist(foot,run[0][1])<=.005*height, 'hoof slides within stance')
                seen = edge(image,clean,base,size[0])
                visible += seen
                offset = shoe_offset(image,clean,base,size[0]) if seen else None
                run.append((f,foot,sole[1]-joint[1],seen,offset))
            if any(flags):
                need(visible, f'no readable sole touches ground at frame {f}')
                support.append(mount['saddle'][1])
            else:
                air.append(mount['saddle'][1])
    for j,leg in enumerate(runs):
        complete = [r for r in leg if r[0][0]>start and r[-1][0]<last]
        need(complete, 'capture a complete stance for every hoof')
        for run in leg:
            offsets = [r[4] for r in run if r[4] is not None]
            need(len(offsets)>=max(1,len(run)-1), f'hidden contact for hoof {j}')
            need(max(offsets)-min(offsets)<=2, f'visible shoe slides on the road at {run[0][0]}')
        for run in complete:
            heights = [r[2] for r in run]
            need(len(run)>=3 and min(heights)>0 and
                 min(heights[0],heights[-1])-min(heights[1:-1]) >= 1,
                 f'hoof {j} lacks compression and release at frame {run[0][0]}')
            low = heights.index(min(heights))
            loaded.append([j,run[0][0],run[low][0],run[-1][0]])
    if air:
        need(bool(support) and sum(air)/len(air)-sum(support)/len(support) >= .01*height,
             'no visible body drop onto support')
    # A walk has no airborne phase but still needs a mass response.
    else:
        need(max(support)-min(support)>=.005*height, 'rigid saddle through weight transfer')
    return sorted(loaded, key=lambda r:r[1])


def layers(clip, viewport, samples, bind):
    """Compare the final frame and three same-pose layer ablations."""
    need(isinstance(samples,list) and len(samples)>=2, 'show two separate layer crossings')
    stats = []
    w,h = viewport
    for sample in samples:
        f = sample['frame']
        need(type(f) is int and f>=0 and (not stats or f>stats[-1]['frame']), 'unordered layer frames')
        x,y,a,b = sample['bounds']
        need(all(type(v) is int for v in (x,y,a,b)) and min(a,b)>=8 and
             0<=x<=w-a and 0<=y<=h-b, 'invalid prop bounds')
        with frames(clip,f,f,viewport) as read:
            final = read()
        images = []
        for k in ('without_prop','without_front','without_both'):
            path = bind(sample[k])
            need(media(path,digest(path))==(1,viewport), 'use full resolution layer stills')
            with frames(path,0,0,viewport) as read:
                images.append(read())
        behind,uncovered,empty = images
        visible, hidden, exposed = 0,0,0
        for v in range(y,y+b):
            for u in range(x,x+a):
                i = v*w+u
                # The exposed post is present with the foreground disabled.
                if abs(uncovered[i]-empty[i]) < 24:
                    continue
                if abs(final[i]-behind[i])>=18 and abs(final[i]-uncovered[i])<16:
                    visible += 1
                    exposed += v>=y+.55*b
                elif v>=y+.65*b and abs(final[i]-behind[i])<12 and abs(final[i]-uncovered[i])>=24:
                    hidden += 1
        need(visible>=max(12,.03*a*b) and exposed>=4, 'missing prop or buried footing')
        need(hidden>=max(4,.001*a*b), 'foreground never crosses the prop base')
        stats.append(dict(frame=f,visible=visible,covered=hidden))
    return stats


def inspect(art, plan, mounts, clip, viewport, visible, bind):
    inventory = art['inventory']
    props = {k for k,v in inventory.items() if v['role']=='prop'} - mounts
    clear = plan.get('clear_props',{})
    need(isinstance(clear,dict) and clear.keys() <= props and all(specific(v) for v in clear.values()),
         'justify every prop without a foreground crossing in the locked plan')
    joins = plan.get('joins',{})
    proof = art.get('layer_probes',{})
    need(isinstance(joins,dict) and isinstance(proof,dict) and
         props-clear.keys() == joins.keys() and joins.keys()==proof.keys(), 'cover every locked prop join')
    result = {}
    for prop, join in joins.items():
        rear,front = join['rear'],join['front']
        ids = [rear,prop,front]
        need(len(set(ids))==3 and set(ids)<=inventory.keys() and specific(join.get('footing')),
             'separate backdrop, prop footing and foreground')
        need(inventory[rear]['role'] in ('surface','scenery','sky') and
             inventory[front]['role'] in ('scenery','surface','prop'), 'use world layers at the base')
        if art['intent']['format'] in ('2d','hd-2d'):
            a,b,c = (inventory[k]['layer'] for k in ids)
            need(a<b<c, 'wrong layer order at the prop base')
        for sample in proof[prop]:
            f = sample['frame']
            need(all(f in visible[k] for k in ids), 'missing layer draw at inspection frame')
            x,y,w,h = sample['bounds']
            u,v,s,t = visible[prop][f]
            need(abs(x-u*viewport[0])<=2 and abs(y-v*viewport[1])<=2 and
                 abs(w-s*viewport[0])<=2 and abs(h-t*viewport[1])<=2, 'wrong layer probe bounds')
        result[prop] = layers(clip,viewport,proof[prop],bind)
        for stats, sample in zip(result[prop],proof[prop]):
            stats['passes'] = {k:sample[k] for k in ('without_prop','without_front','without_both')}
    return result


def maps(art, spec, assets, viewport, bind):
    """Attach upstream validation to the same layer images used by this build."""
    from forge_bridge import read
    warnings = []
    if spec['view']=='side' or 'parallax' in art:
        report = read(bind(art['parallax']))
        layers = report['layers']
        need(report['schema']=='generate2dmap.parallax_validation.v2' and report['passed'] is True
             and not report['issues'] and report['viewport']==viewport and len(layers)>=2,
             'failed Forge parallax or wrong viewport')
        order = []
        for layer in layers:
            group = art['inventory'][layer['id']]
            need(layer['source_sha256'] in assets and
                 any(digest(bind(path))==layer['source_sha256'] for path in group['sources']),
                 'Forge image differs from runtime layer')
            order.append(group['layer'])
        need(all(a<b for a,b in zip(order,order[1:])), 'runtime order differs from the Forge plan')
        warnings.extend(report['warnings'])
    if 'map_bundle' in art or 'bundle_report' in art:
        bundle = digest(bind(art['map_bundle']))
        report = read(bind(art['bundle_report']))
        inputs = report['inputs']
        need(report['schema']=='generate2dmap.map_bundle_report.v1' and report['status']=='pass'
             and report['checks'] and all(c['status']=='pass' for c in report['checks'])
             and inputs[0]['sha256']==bundle and all(f['sha256'] in assets for f in inputs[1:]),
             'invalid map bundle or changed map assets')
    return warnings
