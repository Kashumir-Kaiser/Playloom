"""Grounded quadruped combat. All coordinates come from the rendered rig."""
import math
from statistics import median

from backdrop import dot, number, vec
from scene import need, specific

PAIRS = ('shoulder','elbow','wrist','hip','knee','hock')
CENTER = ('neck','head','muzzle','tail_base','tail_mid','tail_tip')
LINKS = (('shoulder','elbow'),('elbow','wrist'),('wrist','paw'),
         ('hip','knee'),('knee','hock'),('hock','paw'),('shoulder','hip'))
SPINE = (('neck','head'),('head','muzzle'),('tail_base','tail_mid'),('tail_mid','tail_tip'),
         ('neck','tail_base'))
KINDS = ('strike','hit','recover','defeat')


def sub(a,b):
    return [x-y for x,y in zip(a,b)]


def mid(a,b):
    return [(x+y)/2 for x,y in zip(a,b)]


def unit(a):
    n=math.hypot(*a)
    need(number(n) and n>0,'invalid fox direction')
    return [x/n for x in a]


def lock(spec):
    kind=spec.get('kind')
    need(kind in KINDS and specific(spec.get('reference')),'lock fox action reference')
    if kind in ('strike','hit'):
        outcome=spec.get('outcome')
        need(outcome in ('hit','block','miss') and (kind!='hit' or outcome!='miss'),
             'lock fox combat outcome')
        if outcome=='miss':
            need('event' not in spec,'a miss has no event')
        else:
            e=spec.get('event')
            need(isinstance(e,str) and e.strip()==e and bool(e),'lock fox contact event')
    if kind=='strike':
        limb=spec.get('limb')
        need(limb in ('paw','bite'),'choose fox paw or bite')
        if limb=='paw':
            need(type(spec.get('side')) is int and spec['side'] in (0,1),'choose forepaw side')
        else:
            need('side' not in spec,'bite has no side')
    if kind in ('hit','defeat'):
        need(vec(spec.get('direction')),'lock incoming fox direction')
        unit(spec['direction'])


def point(r,key,side=None):
    value=r['joints'][key]
    return value if side is None else value[side]


def center(r,key):
    a,b=r['joints'][key]
    return mid(a,b)


def limb_point(r,limb,side=None):
    return point(r,'muzzle') if limb=='bite' else point(r,'paw',side)


def paws(r):
    return r['joints']['paw']  # fore0, fore1, hind0, hind1


def link_point(r,key,side,parent=None):
    return point(r,key,side+2 if key=='paw' and parent=='hock' else side)


def relative(r,p):
    return sub(p,r['root'])


def validate(trace,count,camera,fps,spans):
    h,rows,scale=trace['height'],trace['frames'],trace['units_per_world']
    need(number(h) and h>0 and number(scale) and scale>0 and number(fps) and fps>0
         and isinstance(rows,list) and len(rows)==count,'invalid fox scale or frames')
    for i,r in enumerate(rows):
        need(type(r.get('index')) is int and r['index']==i and vec(r.get('root'))
             and vec(r.get('com')) and vec(r.get('support',[0,0,0])), 'invalid fox frame')
        j=r.get('joints')
        need(isinstance(j,dict) and set(j)==set(PAIRS+CENTER+('paw',))
             and all(isinstance(j[k],list) and len(j[k])==2 and all(map(vec,j[k])) for k in PAIRS)
             and all(vec(j[k]) for k in CENTER)
             and isinstance(j['paw'],list) and len(j['paw'])==4 and all(map(vec,j['paw'])),
             'export the complete fox skeleton')
        need(isinstance(r.get('planted'),list) and len(r['planted'])==4
             and all(type(v) is bool for v in r['planted']), 'invalid fox paw contacts')
        need(math.dist(r['com'],mid(center(r,'shoulder'),center(r,'hip')))<=.14*h,
             'fox mass center leaves torso')
        need(math.dist(point(r,'neck'),center(r,'shoulder'))<.30*h
             and math.dist(point(r,'tail_base'),center(r,'hip'))<.12*h,
             'fox neck or tail separates from torso')
        support=r.get('support',[0,0,0])
        body=r.get('body_contact')
        if body is not None:
            need(any(k=='defeat' and a<=i<=z for k,a,z in spans)
                 and isinstance(body,dict) and body.get('joint') in ('neck','head','tail_base','shoulder','hip')
                 and vec(body.get('point')), 'body contact is reserved for fox defeat')
            k=body['joint']
            candidates=r['joints'][k] if k in PAIRS else [point(r,k)]
            q=sub(body['point'],support)
            need(min(math.dist(body['point'],p) for p in candidates)<=.10*h and abs(q[1])<=.015*h,
                 'fox body contact floats')
            if i and rows[i-1].get('body_contact') and rows[i-1]['body_contact']['joint']==k:
                old=rows[i-1]
                need(math.dist(q,sub(old['body_contact']['point'],old.get('support',[0,0,0])))<=.025*h,
                     'fox body contact slides')
        for n,p in enumerate(paws(r)):
            q=sub(p,support)
            need(q[1]>=-.02*h,'fox paw penetrates ground')
            if r['planted'][n]:
                need(abs(q[1])<=.015*h,'fox paw floats')
                if i and rows[i-1]['planted'][n]:
                    old=sub(paws(rows[i-1])[n],rows[i-1].get('support',[0,0,0]))
                    need(math.dist(q,old)<=.012*h,'fox planted paw slides')
        grounded=[p for n,p in enumerate(paws(r)) if r['planted'][n]]
        if body is not None:
            grounded.append(body['point'])
        need(grounded,'grounded fox needs a supporting paw or defeat contact')
        # A falling body may pass outside the support polygon during the roll.
        margin=.60*h if any(k=='defeat' and a<=i<=z for k,a,z in spans) else .30*h
        for axis in (0,2):
            lo=min(p[axis] for p in grounded)
            hi=max(p[axis] for p in grounded)
            need(lo-margin<=r['com'][axis]<=hi+margin,'fox mass outside supported balance')
    for a,b in zip(camera['samples'],camera['samples'][1:]):
        need(abs(math.dist(rows[a['frame']]['root'],rows[b['frame']]['root'])
                 -scale*math.dist(a['hero'],b['hero']))<=.025*h,'fox travel differs from camera')
    links=[(a,b,s) for a,b in LINKS for s in (0,1)]
    links += [(a,b,None) for a,b in SPINE]
    for k in ('shoulder','hip'):
        widths=[math.dist(point(r,k,0),point(r,k,1)) for r in rows]
        rest=median(widths)
        need(.04*h<rest<.65*h and all(abs(v-rest)<=.06*rest for v in widths),
             'fox bilateral torso width changes: '+k)
    for a,b,s in links:
        lengths=[math.dist(link_point(r,a,s),link_point(r,b,s,a)) for r in rows]
        rest=median(lengths)
        need(.025*h<rest<.85*h and all(abs(v-rest)<=.06*rest for v in lengths),
             'fox link changes length: '+a+'-'+b)
    for a,b in zip(rows,rows[1:]):
        need(math.dist(a['root'],b['root'])<=.16*h*30/fps
             and math.dist(a['com'],b['com'])<=.16*h*30/fps,'fox body pops between frames')
        for k in PAIRS+CENTER:
            for s in ((0,1) if k in PAIRS else (None,)):
                need(math.dist(relative(a,point(a,k,s)),relative(b,point(b,k,s)))<=.22*h*30/fps,
                     'fox joint pops: '+k)
        for x,y in zip(paws(a),paws(b)):
            need(math.dist(relative(a,x),relative(b,y))<=.22*h*30/fps,'fox paw pops')


def incoming(spec,b,rows):
    """World-space motion of the contacted point immediately before impact."""
    p=b['peak']-b['start']
    return unit(sub(limb_point(rows[p],spec['limb'],spec.get('side')),
                    limb_point(rows[p-1],spec['limb'],spec.get('side'))))


def check(spec,b,rows,h,fps,into_defeat=False):
    lock(spec)
    need(number(h) and h>0 and number(fps) and fps>0 and len(rows)==b['end']-b['start']+1
         and all(r['index']==b['start']+i for i,r in enumerate(rows)), 'invalid fox action frames')
    p=b['peak']-b['start']
    need(2<=p<=len(rows)-3,'fox action needs preparation and recovery')
    kind=spec['kind']
    events=[]
    for r in rows:
        ids=r.get('events',[])
        need(isinstance(ids,list) and all(isinstance(e,str) and e.strip() for e in ids),
             'invalid fox events')
        events.extend((r['index'],e) for e in ids)
    if kind in ('strike','hit') and spec['outcome']!='miss':
        c=b.get('contact')
        need(type(c) is int and events==[(c,spec['event'])], 'fox event must fire exactly once')
        if kind=='strike':
            need(c==b['peak'],'fox strike contact must be at peak')
        else:
            need(b['start']<c<b['peak'],'fox reaction must follow contact')
    else:
        need(not events and 'contact' not in b and 'point' not in b,'unexpected fox contact')
    if kind=='strike':
        load=b.get('load')
        need(type(load) is int and b['start']<load<b['peak'],'fox strike needs a loaded pose')
        l=load-b['start']
        limb,side=spec['limb'],spec.get('side')
        chain=('shoulder','elbow','wrist','paw') if limb=='paw' else ('hip','neck','head','muzzle')
        def segment(r,a,c):
            def loc(k):
                if k=='paw':
                    return point(r,k,side)
                if k in PAIRS:
                    return point(r,k,side) if limb=='paw' else center(r,k)
                return point(r,k)
            return sub(loc(c),loc(a))
        for x,y in ((0,l),(l,p)):
            changes=[math.dist(segment(rows[x],a,c),segment(rows[y],a,c))
                     for a,c in zip(chain,chain[1:])]
            need(sum(d>.012*h for d in changes)>=2,'fox strike needs linked articulation')
        if limb=='paw':
            need(not rows[p]['planted'][side],'striking fox paw is planted')
            support=[v for n,v in enumerate(paws(rows[p])) if rows[p]['planted'][n]]
            need(len(support)>=2,'fox paw strike needs two supporting paws')
            base=[sum(v[k] for v in support)/len(support) for k in range(3)]
            lateral=sub(base,paws(rows[p])[side])
            lateral[1]=0
            shift=sub(rows[p]['com'],rows[l]['com'])
            shift[1]=0
            need(dot(shift,unit(lateral))>.008*h,'fox paw strike lacks weight transfer')
        else:
            drive=sub(center(rows[p],'shoulder'),center(rows[p],'hip'))
            drive[1]=0
            drive=unit(drive)
            need(dot(sub(rows[p]['com'],rows[l]['com']),drive)>.008*h,
                 'fox bite lacks weight transfer')
        points=[limb_point(r,limb,side) for r in rows]
        local=[relative(r,q) for r,q in zip(rows,points)]
        need(math.dist(local[p],local[l])>.07*h,'fox strike lacks drive')
        speeds=[math.dist(a,c)*fps/h for a,c in zip(local,local[1:])]
        fast=max(speeds[l:p])
        need(fast>min(speeds[:l]) and speeds[p-1]>.15*fast
             and math.dist(local[-1],local[p])>.035*h and speeds[-1]<fast,
             'fox strike needs acceleration and braking')
        if spec['outcome']!='miss':
            need(vec(b.get('point')) and math.dist(b['point'],points[p])<=.075*h,
                 'fox contact misses striking surface')
        if spec['outcome']=='block':
            d=unit(sub(local[p],local[p-1]))
            need(min(dot(sub(q,local[p]),d) for q in local[p+1:])<-.012*h,
                 'fox blocked strike needs recoil')
    elif kind=='hit':
        c=b['contact']-b['start']
        direction=unit(spec['direction'])
        responded=False
        for key in ('head','neck','tail_base'):
            track=[dot(relative(r,point(r,key)),direction) for r in rows]
            recoil=[v-track[c] for v in track]
            extent=recoil[p]
            finish=(recoil[-1]>=.8*extent if into_defeat else recoil[-1]<.8*extent)
            if (extent>.015*h and max(recoil[:c])<.5*extent and max(recoil)<=1.1*extent
                and finish and any(.1*extent<v<.9*extent for v in recoil[c+1:])):
                responded=True
        need(responded,'fox hit needs directional recoil and sampled recovery or collapse')
        hip=[relative(r,center(r,'hip')) for r in rows]
        shoulder=[relative(r,center(r,'shoulder')) for r in rows]
        need(max(math.dist(sub(s,t),sub(shoulder[c],hip[c])) for s,t in zip(shoulder,hip))>.012*h,
             'fox hit needs torso articulation')
    elif kind=='recover':
        need(sum(rows[-1]['planted'])>=3 and sum(rows[-2]['planted'])>=3,
             'fox recovery must settle on paws')
        local=[relative(r,point(r,'head')) for r in rows]
        need(math.dist(local[0],local[p])>.045*h and math.dist(local[p],local[-1])>.025*h
             and math.dist(local[-2],local[-1])<.025*h,'fox recovery needs a measured settle')
    elif kind=='defeat':
        d=unit(spec['direction'])
        com=[r['com'] for r in rows]
        need(com[0][1]-com[p][1]>.13*h and dot(sub(com[p],com[0]),d)>.04*h,
             'fox defeat needs directed loss of height')
        torso=[sub(center(r,'shoulder'),center(r,'hip')) for r in rows]
        head=[relative(r,point(r,'head')) for r in rows]
        need(math.dist(torso[0],torso[p])>.06*h or math.dist(head[0],head[p])>.09*h,
             'fox defeat needs articulated collapse')
        for a,c,e in (('shoulder','elbow','wrist'),('hip','knee','hock')):
            def bend(r,s):
                return dot(unit(sub(point(r,a,s),point(r,c,s))),
                           unit(sub(point(r,e,s),point(r,c,s))))
            need(max(abs(bend(rows[p],s)-bend(rows[0],s)) for s in (0,1))>.10,
                 'fox defeat needs foreleg and hindleg collapse')
        need(all(r.get('body_contact') for r in rows[-2:]),
             'fox defeat needs sustained body contact')
        need(all(v[1]<=com[p][1]+.035*h for v in com[p:])
             and math.dist(com[-1],com[-2])<.025*h,'fox defeat must stay down and settle')


def contacts(trace,viewport,bind,spans):
    """Check projected planted paws against the actor-only rendered masks."""
    width,height=viewport
    rows=trace['frames']
    seen=set()
    for sample in trace['contacts']:
        i=sample['index']
        need(type(i) is int and 0<=i<len(rows) and i not in seen,'invalid fox contact sample')
        seen.add(i)
        mask=bind(sample['mask']).read_bytes()
        area=mask.count(1)
        need(len(mask)==width*height and mask.count(0)+area==len(mask)
             and 16<=area<.85*len(mask),'invalid fox actor mask')
        extent=mask.rfind(b'\x01')//width-mask.find(b'\x01')//width+1
        radius=max(2,math.ceil(extent*.015))
        pts=sample['paws']
        need(isinstance(pts,list) and len(pts)==4 and all(vec(p,2) for p in pts),
             'project all four fox paws')
        for n,(x,y) in enumerate(pts):
            if not rows[i]['planted'][n]:
                continue
            need(0<=x<width and 0<=y<height and any(mask[v*width+u]
                 and math.hypot(u-x,v-y)<=radius
                 for v in range(max(0,round(y)-radius),min(height,round(y)+radius+1))
                 for u in range(max(0,round(x)-radius),min(width,round(x)+radius+1))),
                 'fox planted paw missing in render')
        if rows[i].get('body_contact'):
            need(vec(sample.get('body_point'),2),'project the fox body contact')
            x,y=sample['body_point']
            need(0<=x<width and 0<=y<height and any(mask[v*width+u]
                 and math.hypot(u-x,v-y)<=radius
                 for v in range(max(0,round(y)-radius),min(height,round(y)+radius+1))
                 for u in range(max(0,round(x)-radius),min(width,round(x)+radius+1))),
                 'fox body contact missing in render')
    for _,a,z in spans:
        need(z in seen,'inspect fox paws at each action end')
