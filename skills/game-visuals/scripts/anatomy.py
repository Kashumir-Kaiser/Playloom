"""Check the joints used to draw every biped, before perspective or pixel rounding."""
import math
import statistics

from backdrop import number, vec
from scene import need

SEGMENTS = (('hip','knee'), ('knee','ankle'), ('shoulder','elbow'), ('elbow','wrist'))
JOINTS = ('hip','knee','ankle','foot','shoulder','elbow','wrist')


def delta(a, b):
    return [x-y for x,y in zip(a,b)]


def check(trace, count, camera):
    h, rows = trace['height'], trace['frames']
    scale = trace['units_per_world']
    need(number(h) and h>0 and number(scale) and scale>0, 'invalid anatomy scale')
    need(isinstance(rows,list) and len(rows)==count and count>=3, 'one pose per decoded frame')
    for i, r in enumerate(rows):
        need(type(r['index']) is int and r['index']==i and vec(r['root'])
             and vec(r.get('support',[0,0,0])), f'invalid anatomy frame {i}')
        for k in JOINTS:
            need(isinstance(r[k],list) and len(r[k])==2 and all(map(vec,r[k])),
                 f'{k} missing at frame {i}, export both sides from the rig')
        need(isinstance(r['planted'],list) and len(r['planted'])==2
             and all(type(v) is bool for v in r['planted']), 'invalid foot contacts')
    # Rigid changes of basis and a fixed unit conversion preserve distances.
    samples = camera['samples']
    for a,b in zip(samples,samples[1:]):
        measured = math.dist(rows[a['frame']]['root'],rows[b['frame']]['root'])
        need(abs(measured-scale*math.dist(a['hero'],b['hero']))<=.025*h,
             'pose travel differs from the camera log')
    for side in (0,1):
        for parent,child in SEGMENTS:
            lengths = [math.dist(r[parent][side],r[child][side]) for r in rows]
            rest = statistics.median(lengths)
            need(.045*h<rest<.40*h, f'invalid {parent}-{child} proportion')
            for i,length in enumerate(lengths):
                need(abs(length-rest)<=rest*.06,
                     f'{parent}-{child} changes length on side {side} at frame {i}')
    roots = [delta(r['root'],r.get('support',[0,0,0])) for r in rows]
    speeds = [0.] + [math.dist(a,b)/h for a,b in zip(roots,roots[1:])]
    moving = [i for i,v in enumerate(speeds) if v>.0001] if sum(speeds)>.05 else []
    if moving:
        need(len(moving)>=6 and len(rows)-moving[-1]>3
             and all(all(r['planted']) for r in rows[-3:]), 'show a grounded stop after travel')
        for side in (0,1):
            need(any(rows[i]['planted'][side] and not rows[i]['planted'][1-side] for i in moving),
                 'show alternating single-foot support')
    else:
        need(all(any(r['planted']) for r in rows),'stationary actor lacks support')
        need(any(math.dist(rows[0]['wrist'][s],r['wrist'][s])>.04*h for s in (0,1) for r in rows),
             'stationary actor has no articulated action')
    for i,(a,b) in enumerate(zip(rows,rows[1:]),1):
        for k in JOINTS:
            for side in (0,1):
                travel = math.dist(delta(a[k][side],a['root']),delta(b[k][side],b['root']))
                need(travel<=.22*h, f'{k} pops at frame {i}')
        if speeds[i]<.005 and i>=2 and speeds[i-1]<.005:
            need(any(b['planted']), f'unsupported stop at frame {i}')
    for side in (0,1):
        contact = None
        moving_plant = False
        for i,r in enumerate(rows):
            sole = delta(r['foot'][side],r.get('support',[0,0,0]))
            need(-.02*h<=sole[1] and math.dist(r['foot'][side],r['ankle'][side])<.17*h,
                 f'foot penetrates support or separates at frame {i}')
            if not r['planted'][side]:
                contact = None
                continue
            if contact is None:
                contact, start = sole, i
            need(sole[1]<=.025*h and math.dist(contact,sole)<=.035*h,
                 f'floating or sliding planted foot at frame {i}')
            if i-start>=2 and math.dist(roots[i],roots[start])>.025*h:
                moving_plant = True
        if moving:
            need(moving_plant and max(rows[i]['foot'][side][1]-rows[i].get('support',[0,0,0])[1]
                                      for i in moving)>.04*h, 'missing moving support or swing')
            # Each arm should oppose its own foot along the line of travel.
            def offsets(joint, parent):
                return [rows[i][joint][side][0]-rows[i][parent][side][0] for i in moving]
            hand, foot = offsets('wrist','shoulder'),offsets('foot','hip')
            need(max(hand)-min(hand)>.08*h and max(foot)-min(foot)>.12*h,
                 'rigid stride or arm swing')
            need(statistics.correlation(hand,foot)<-.30, 'arm and leg must counter-swing')
    return {'pose_frames':count,'moving_frames':len(moving)}


def visible_contacts(trace, viewport, bind):
    """A correct world-space foot may still be clipped by the floor during drawing."""
    width,height = viewport
    rows = trace['frames']
    seen, steps = set(), set()
    for sample in trace['contacts']:
        i = sample['index']
        need(type(i) is int and 0<=i<len(rows) and i not in seen,'bad contact frame')
        seen.add(i)
        mask = bind(sample['mask']).read_bytes()
        area = mask.count(1)
        need(len(mask)==width*height and mask.count(0)+area==len(mask)
             and 16<=area<.85*len(mask),'need visible actor-only mask at capture size')
        extent = mask.rfind(b'\x01')//width - mask.find(b'\x01')//width + 1
        radius = max(2, math.ceil(extent*.015))
        feet = sample['soles']
        need(isinstance(feet,list) and len(feet)==2 and all(vec(p,2) for p in feet)
             and any(rows[i]['planted']), 'supply both projected soles at a real contact')
        for side,(x,y) in enumerate(feet):
            if not rows[i]['planted'][side]:
                continue
            need(0<=x<width and 0<=y<height and any(
                mask[v*width+u] and math.hypot(u-x,v-y)<=radius
                for v in range(max(0,round(y)-radius),min(height,round(y)+radius+1))
                for u in range(max(0,round(x)-radius),min(width,round(x)+radius+1))),
                f'visible sole missing on side {side} at frame {i}')
            if not rows[i]['planted'][1-side]:
                steps.add(side)
    need(len(rows)-1 in seen,'inspect the final hold for clipped soles')
    if any(not all(r['planted']) for r in rows):
        need(steps=={0,1},'check each support foot in motion')
    return sorted(seen)
