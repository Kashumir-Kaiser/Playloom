"""Check the joints used to draw every biped, before perspective or pixel rounding."""
import math
import statistics

from backdrop import dot, number, vec
from scene import need

SEGMENTS = (('hip','knee'), ('knee','ankle'), ('shoulder','elbow'), ('elbow','wrist'))
CARRIERS = ('horse','sword_ride','car','plane','zero_g')
JOINTS = ('hip','knee','ankle','foot','shoulder','elbow','wrist')


def delta(a, b):
    return [x-y for x,y in zip(a,b)]


def check(trace, count, camera, spans=None, fps=30):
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
    if spans is None:
        spans = [('run',0,count-1)]
    carried=set()
    for kind,start,end in spans:
        if kind in CARRIERS:
            carried.update(range(start,end+1))
        elif kind in ('walk','run'):
            gait(rows[start:end+1], roots[start:end+1], h, fps, kind)
        elif kind=='idle':
            idle(rows[start:end+1],h)
        elif kind!='jump':
            anchors(rows[start:end+1],h)
    for i,(a,b) in enumerate(zip(rows,rows[1:]),1):
        for k in JOINTS:
            for side in (0,1):
                travel = math.dist(delta(a[k][side],a['root']),delta(b[k][side],b['root']))
                need(travel<=.22*h*30/fps, f'{k} pops at frame {i}')
    for side in (0,1):
        contact = None
        for i,r in enumerate(rows):
            sole = delta(r['foot'][side],r.get('support',[0,0,0]))
            need((i in carried or -.02*h<=sole[1]) and math.dist(r['foot'][side],r['ankle'][side])<.17*h,
                 f'foot penetrates support or separates at frame {i}')
            if i in carried or not r['planted'][side]:
                contact = None
                continue
            if contact is None:
                contact = sole
            need(abs(sole[1])<=.01*h and math.dist(contact,sole)<=.01*h,
                 f'floating or sliding planted foot at frame {i}')
    return {'pose_frames':count,'moving_frames':len(moving)}


def visible_contacts(trace, viewport, bind, spans=None):
    """A correct world-space foot may still be clipped by the floor during drawing."""
    width,height = viewport
    rows = trace['frames']
    seen = set()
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
    if spans is None:
        spans=[('run',0,len(rows)-1)]
    for kind,start,end in spans:
        grounded=[i for i in range(start,end+1) if any(rows[i]['planted'])]
        if grounded:
            need(grounded[-1] in seen, f'inspect the final hold for clipped soles at {grounded[-1]}')
        if kind in ('walk','run'):
            for side in (0,1):
                need(any(start<=i<=end and rows[i]['planted'][side] and not rows[i]['planted'][1-side]
                         for i in seen),'check each support foot in motion')
    return sorted(seen)


def anchors(rows,h):
    """Require a real support contact, including kneeling or seated poses."""
    previous={}
    for r in rows:
        if any(r['planted']):
            previous={}
            continue
        a=r.get('anchor',{})
        k,j,p=a.get('joint'),a.get('side'),a.get('point')
        need(k in ('hip','knee','wrist') and type(j) is int and j in (0,1) and vec(p)
             and math.dist(p,r[k][j])<=.10*h, f"missing load-bearing contact at {r['index']}")
        q=delta(p,r.get('support',[0,0,0]))
        need(abs(q[1])<=.02*h and math.dist(previous.get((k,j),q),q)<=.02*h,
             'anchor floats or slides')
        previous[(k,j)]=previous.get((k,j),q)


def flex(a,b,c):
    u,v=delta(b,a),delta(c,b)
    cosine=sum(x*y for x,y in zip(u,v))/(math.hypot(*u)*math.hypot(*v))
    return math.degrees(math.acos(min(1,max(-1,cosine))))


def idle(rows,h):
    for r in rows:
        for joint in ('hip','shoulder','elbow','wrist'):
            for j in (0,1):
                need(math.dist(delta(r[joint][j],r['root']),delta(rows[0][joint][j],rows[0]['root']))<.08*h,
                     'large action hidden in idle')
        need(all(r['planted']),'idle needs both feet planted')
        for j in (0,1):
            need(flex(r['hip'][j],r['knee'][j],r['ankle'][j])<=23,
                 f"crouched neutral stance at {r['index']}")
        for axis in (0,2):
            center=statistics.mean(p[axis] for p in r['hip'])
            lo,hi=sorted(p[axis] for p in r['ankle'])
            need(lo-.06*h<=center<=hi+.06*h,'idle pelvis outside stance')
    need(max(math.dist(delta(r['root'],r.get('support',[0,0,0])),
                       delta(rows[0]['root'],rows[0].get('support',[0,0,0]))) for r in rows)
         <=.04*h,'idle travels across support')


def cadence(rows, fps, kind):
    hits=[(i,j) for i in range(1,len(rows)) for j in (0,1)
          if rows[i]['planted'][j] and not rows[i-1]['planted'][j]]
    need(len(hits)>=4 and all(a[1]!=b[1] for a,b in zip(hits,hits[1:])),
         'show four alternating footfalls')
    gaps=[b[0]-a[0] for a,b in zip(hits,hits[1:])]
    need(min(gaps)>0,'simultaneous footfalls are not alternating support')
    typical=statistics.median(gaps)
    low,high=(1.0,2.7) if kind=='walk' else (2.4,4.4)
    need(low<=fps/typical<=high,'implausible ordinary step rate')
    need(all(abs(g-typical)<=max(1,.25*typical) for g in gaps),
         'uneven step spacing in steady gait')


def gait(rows,roots,h,fps,kind):
    speeds=[0.]+[math.dist(a,b)/h for a,b in zip(roots,roots[1:])]
    moving=[i for i,v in enumerate(speeds) if v>.0001]
    need(len(moving)>=6 and len(rows)-moving[-1]>3 and all(all(r['planted']) for r in rows[-3:]),
         'show a grounded stop after travel')
    for i in range(2,len(rows)):
        if max(speeds[i-1:i+1])<.005:
            need(any(rows[i]['planted']),f"unsupported stop at frame {rows[i]['index']}")
    # Exclude acceleration and braking from the cadence estimate, but check
    # every contact for drift and every joint for discontinuities.
    cruise=statistics.median(speeds[i] for i in moving)
    steady=[i for i in moving if .8*cruise<=speeds[i]<=1.2*cruise]
    need(steady and len(steady)>=.6*len(moving),'show a sustained gait')
    cadence(rows[steady[0]-1:steady[-1]+1],fps,kind)
    direction=delta(roots[-1],roots[0])
    direction[1]=0
    length=math.hypot(*direction)
    need(length>.1*h,'capture a straight gait pass')
    for side in (0,1):
        need(any(rows[i]['planted'][side] and not rows[i]['planted'][1-side] for i in moving),
             'show alternating single-foot support')
        start=None
        stance=False
        for i,r in enumerate(rows):
            if not r['planted'][side]:
                start=None
            elif start is None:
                start=i
            elif i-start>=2 and math.dist(roots[i],roots[start])>.025*h:
                stance=True
        need(stance and max(rows[i]['foot'][side][1]-rows[i].get('support',[0,0,0])[1]
                            for i in moving)>.04*h,'missing moving support or swing')
        def offsets(joint,parent):
            return [sum(a*b for a,b in zip(direction,delta(rows[i][joint][side],
                        rows[i][parent][side])))/length for i in moving]
        hand,foot=offsets('wrist','shoulder'),offsets('foot','hip')
        need(max(hand)-min(hand)>.08*h and max(foot)-min(foot)>.12*h,
             'rigid stride or arm swing')
        need(statistics.correlation(hand,foot)<-.30,'arm and leg must counter-swing')


def joint_planes(rows):
    """The animator supplies independent, rest-rig knee poles, not estimated bend vectors."""
    for r in rows:
        need(all(math.dist(*r[k])>0 for k in ('hip','shoulder')),'collapsed rig width')
        poles=r.get('knee_forward')
        need(isinstance(poles,list) and len(poles)==2 and all(vec(v) and
             abs(math.hypot(*v)-1)<.01 for v in poles),'export unit knee poles')
        for j,pole in enumerate(poles):
            hip,knee,ankle=(r[k][j] for k in ('hip','knee','ankle'))
            axis=delta(ankle,hip)
            bend=flex(hip,knee,ankle)
            need(bend<170 and flex(r['shoulder'][j],r['elbow'][j],r['wrist'][j])<170,
                 f"check folded limb at frame {r['index']}")
            if bend>8:
                thigh=delta(knee,hip)
                t=dot(thigh,axis)/dot(axis,axis)
                projected=delta(thigh,[x*t for x in axis])
                need(dot(projected,pole)>.05*math.hypot(*projected),
                     f"backward knee at frame {r['index']}")
