"""Traction on a narrow flying platform, and momentum in a local free-fall frame."""
import math

from anatomy import delta
from backdrop import cross, dot, number, vec
from scene import need


def lock(spec):
    if spec['kind']=='zero_g':
        need(spec['mode'] in ('coast','push','catch','thrust'),'lock the source of momentum')
        if spec['mode'] in ('push','catch'):
            need(spec['limb'] in ('foot','wrist') and type(spec['side']) is int and spec['side'] in (0,1),
                 'identify push or catch contact')
        return
    need(spec['kind']=='sword_ride' and spec['mode'] in ('traction','bound')
         and all(number(spec[k]) and spec[k]>0 for k in ('length','width','gravity','friction'))
         and spec['width']<spec['length'],'lock blade size, gravity, friction and binding')


def scaled(v,s):
    return [x*s for x in v]


def deck(r,spec,h):
    origin,f,u=r['deck'],r['forward'],r['up']
    need(all(map(vec,(origin,f,u))) and abs(dot(f,u))<.001
         and all(abs(math.hypot(*d)-1)<.001 for d in (f,u)), 'invalid sword basis')
    axes=(f,u,cross(f,u))
    local=[[dot(delta(p,origin),d) for d in axes] for p in r['foot']]
    need(all(r['planted']) and all(abs(x)<=spec['length']/2 and abs(z)<=spec['width']/2
         and abs(y)<=.008*h for x,y,z in local),'feet leave the flying sword')
    return local


def ride(spec,rows,h,fps):
    base=deck(rows[0],spec,h)
    need(math.dist(*base)>.06*h,'separate the two support contacts')
    need(max(math.dist(r['deck'],rows[0]['deck']) for r in rows)>.1*h
         or any(dot(r['up'],rows[0]['up'])<.98 for r in rows),'show sword travel or banking')
    for r in rows:
        need(all(math.dist(a,b)<=.01*h for a,b in zip(base,deck(r,spec,h))),
             'sliding on the blade in its own frame')
        need(('field' in r)==(spec['mode']=='bound') and vec(r.get('field',[0,0,0])),
             'bind magical acceleration explicitly')
    field_used=False
    for a,r,b in zip(rows,rows[1:],rows[2:]):
        # The mass center already includes the movement caused by deck rotation.
        acc=scaled(delta(delta(b['com'],r['com']),delta(r['com'],a['com'])),fps**2)
        acc[1]+=spec['gravity']
        field=r.get('field',[0,0,0])
        field_used |= math.hypot(*field)>.01*spec['gravity']
        reaction=delta(acc,field)
        normal=dot(reaction,r['up'])
        tangent=delta(reaction,scaled(r['up'],normal))
        need(normal>=-.01*spec['gravity'] and
             math.hypot(*tangent)<=spec['friction']*max(0,normal)+.03*spec['gravity'],
             'required acceleration exceeds available blade traction')
    need(spec['mode']!='bound' or field_used,'missing binding force')


def interval(a,r,h,fps,dv=(0,0,0),dl=(0,0,0)):
    need(math.dist(delta(r['velocity'],a['velocity']),dv)<.0001*h
         and math.dist(delta(r['angular_momentum'],a['angular_momentum']),dl)<.0001*h*h,
         'unexplained change in linear or angular momentum')
    step=scaled(a['velocity'],1/fps)
    need(math.dist(delta(r['com'],a['com']),step)<.0002*h,
         'mass center drifts away from integrated trajectory')


def drift(spec,rows,h,fps):
    # Position at tick i precedes its impulse. Velocity and angular momentum are post-tick.
    need(all(not any(r['planted']) and vec(r['velocity']) and vec(r['angular_momentum'])
             for r in rows),'free flight requires ungrounded momentum samples')
    mode=spec['mode']
    events=[]
    for i,r in enumerate(rows):
        if not i:
            need('impulse' not in r,'record momentum before the event')
            continue
        a=rows[i-1]
        dv=dl=[0,0,0]
        if 'impulse' in r:
            event=r['impulse']
            dv,p=event['dv'],event['point']
            need(vec(p) and vec(dv) and math.hypot(*dv)>0 and i<len(rows)-1
                 and math.dist(p,r['com'])<=1.1*h,'invalid impulse or application point')
            need(mode!='coast','coasting cannot supply impulse')
            if mode in ('push','catch'):
                need(math.dist(p,r[spec['limb']][spec['side']])<=.085*h,
                     'impulse away from contact')
            dl=cross(delta(p,r['com']),dv)
            events.append(i)
        interval(a,r,h,fps,dv,dl)
    need(bool(events)==(mode!='coast'),'missing push, catch or thrust')
    if mode in ('push','catch'):
        need(events==list(range(events[0],events[-1]+1)),'split push or catch')
        before=math.hypot(*rows[events[0]-1]['velocity'])
        after=math.hypot(*rows[events[-1]]['velocity'])
        need((after-before)*(1 if mode=='push' else -1)>.01*h,'expected launch or arrest relative to rail')
    need(any(math.dist(r['com'],rows[0]['com'])>.01*h or
             math.dist(delta(r['wrist'][0],r['com']),delta(rows[0]['wrist'][0],rows[0]['com']))>.01*h
             for r in rows),'show a drift or reorientation')


def check(spec,beat,rows,h,fps):
    lock(spec)
    need(all(vec(r['com']) and math.dist(r['com'],r['hip'][0])<.55*h for r in rows),
         'track whole-body mass center')
    if spec['kind']=='sword_ride':
        ride(spec,rows,h,fps)
    else:
        drift(spec,rows,h,fps)
