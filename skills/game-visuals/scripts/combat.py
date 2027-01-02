"""Check one combat beat against rendered anatomy and the runtime contact log.

These are scale-relative screening tolerances, not a dynamics simulation.
"""
import math
from statistics import median

from backdrop import dot, number, vec
from scene import need, specific


def delta(a, b):
    return [x-y for x,y in zip(a,b)]


def unit(v):
    length = math.hypot(*v)
    need(0 < length < math.inf, 'degenerate combat axis')
    return [x/length for x in v]


def incoming(spec, beat, rows):
    """World motion of the striking surface just before the logged contact."""
    p=beat['peak']-beat['start']
    side=spec['side']
    if spec['kind']=='sword':
        grip=rows[p]['grip']
        axis=delta(rows[p]['tip'],grip)
        t=max(0,min(1,dot(delta(beat['point'],grip),axis)/dot(axis,axis)))
        def surface(r):
            return [a+t*b for a,b in zip(r['grip'],delta(r['tip'],r['grip']))]
    else:
        def surface(r):
            return r['foot' if spec.get('limb')=='foot' else 'wrist'][side]
    return unit(delta(surface(rows[p]),surface(rows[p-1])))


def lock(spec):
    need(specific(spec.get('reference')), 'identify the combat motion reference')
    kind, result = spec.get('kind'), spec.get('outcome')
    need(kind in ('sword','strike','hit') and result in ('hit','block','miss'),
         'declare combat kind and outcome')
    if kind == 'hit':
        need(result != 'miss' and vec(spec.get('direction')), 'lock incoming hit direction')
        unit(spec['direction'])
    else:
        need(type(spec.get('side')) is int and spec['side'] in (0,1), 'choose an attacking side')
        need(spec.get('limb','hand') in (('hand','foot') if kind == 'strike' else ('hand',)),
             'choose the striking limb')
    event = spec.get('event')
    if result == 'miss':
        need('event' not in spec, 'a miss has no contact event')
    else:
        need(isinstance(event,str) and event and event == event.strip(), 'lock the contact event ID')


def blade(rows, side, load, peak, h):
    need(all(vec(r.get('grip')) and vec(r.get('tip')) for r in rows),
         'track sword grip and tip throughout the swing')
    need(all(math.dist(r['grip'],r['wrist'][side]) <= .075*h for r in rows),
         'sword grip leaves the hand')
    axes = [delta(r['tip'],r['grip']) for r in rows]
    lengths = [math.hypot(*v) for v in axes]
    rest = median(lengths)
    need(rest > .10*h and all(abs(x-rest) <= .03*rest for x in lengths),
         'invalid or changing sword length')
    directions = list(map(unit,axes))
    need(all(dot(a,b) >= 0 for a,b in zip(directions,directions[1:])), 'blade flips between samples')
    need(min(dot(directions[load],d) for d in directions[load:peak+1]) < .96,
         'missing blade rotation during swing')
    return [r['tip'] for r in rows]


def attack(spec, beat, rows, peak, h, fps):
    need(type(beat.get('load')) is int and beat['start'] < beat['load'] < beat['peak'],
         'show the loaded pose before the strike')
    load = beat['load'] - beat['start']
    side, sword = spec['side'], spec['kind'] == 'sword'
    kick = spec.get('limb') == 'foot'
    chain = ('shoulder','hip','knee','ankle') if kick else ('hip','shoulder','elbow','wrist')
    def link(i, parent, child):
        return delta(rows[i][child][side],rows[i][parent][side])
    for a,b in ((0,load),(load,peak)):
        changes = [math.dist(link(a,p,c),link(b,p,c)) for p,c in zip(chain,chain[1:])]
        need(sum(x > .01*h for x in changes) >= 2, 'show linked load and drive beyond root travel')
    if kick:
        need(not rows[peak]['planted'][side], 'striking foot still planted')
    points = (blade(rows,side,load,peak,h) if sword else
              [r['foot' if kick else 'wrist'][side] for r in rows])
    # Remove body translation. A moving platform or a running root cannot sell the swing.
    local = [delta(p,r['root']) for p,r in zip(points,rows)]
    drive = delta(local[peak],local[load])
    need(math.hypot(*drive) > .06*h, 'no clear strike path')
    speeds = [math.dist(a,b)*fps/h for a,b in zip(local,local[1:])]
    fast = max(speeds[load:peak])
    need(fast > min(speeds[:load]) and speeds[peak-1] > .15*fast,
         'drive must accelerate into the active pose')
    need(math.dist(local[-1],local[peak]) > .03*h and speeds[-1] < fast,
         'missing follow-through and braking')
    if spec['outcome'] == 'miss':
        return
    point = beat.get('point')
    need(vec(point), 'export the gameplay contact point')
    if sword:
        # Closest point on the rendered blade, including its ends.
        grip = rows[peak]['grip']
        axis = delta(points[peak],grip)
        t = max(0,min(1,dot(delta(point,grip),axis)/dot(axis,axis)))
        need(math.dist(point,[a+t*b for a,b in zip(grip,axis)]) <= .035*h,
             'contact misses the blade')
    else:
        need(math.dist(point,points[peak]) <= .09*h, 'contact misses the striking limb')
    if spec['outcome'] == 'block':
        incoming = unit(delta(local[peak],local[peak-1]))
        need(min(dot(delta(p,local[peak]),incoming) for p in local[peak+1:]) < -.01*h,
             'show recoil from the block')


def reaction(spec, rows, contact, peak, h):
    direction = unit(spec['direction'])
    # Use pose relative to the pelvis, so sliding a rigid sprite cannot count as recoil.
    joints = ('shoulder','wrist') if spec['outcome'] == 'block' else ('shoulder',)
    responded = False
    for joint in joints:
        for side in (0,1):
            track = [dot(delta(r[joint][side],r['hip'][side]),direction) for r in rows]
            recoil = [x-track[contact] for x in track]
            extent = recoil[peak]
            if extent > .012*h and max(recoil[:contact]) < .5*extent and max(recoil) <= 1.1*extent:
                responded = True
                if recoil[-1] < .8*extent and any(.1*extent < d < .9*extent for d in recoil[contact+1:]):
                    return
    need(responded, 'show directional recoil after the contact event')
    need(False, 'missing sampled recovery from impact')


def check(spec, beat, rows, h, fps):
    """Rows span the inclusive absolute frame range and have passed anatomy checks."""
    lock(spec)
    need(number(h) and h > 0 and number(fps) and fps > 0, 'invalid combat scale or rate')
    need(beat.get('id') == spec.get('id') and all(type(beat.get(k)) is int for k in ('start','peak','end'))
         and 0 <= beat['start'] < beat['peak'] < beat['end'] and len(rows) == beat['end']-beat['start']+1
         and all(r['index'] == beat['start']+i for i,r in enumerate(rows)), 'invalid combat frames')
    peak = beat['peak'] - beat['start']
    events = []
    for r in rows:
        ids = r.get('events',[])
        need(isinstance(ids,list) and all(isinstance(e,str) and e.strip() for e in ids),
             'log combat events as ID lists')
        events.extend((r['index'],e) for e in ids)
    if spec['outcome'] == 'miss':
        need(not events and 'contact' not in beat and 'point' not in beat, 'false contact on miss')
    else:
        contact = beat.get('contact')
        need(type(contact) is int and events == [(contact,spec['event'])],
             'fire the gameplay event exactly once on contact')
        if spec['kind'] == 'hit':
            need(beat['start'] < contact < beat['peak'], 'show baseline, contact, then peak response')
            return reaction(spec,rows,contact-beat['start'],peak,h)
        need(contact == beat['peak'], 'strike peak and gameplay contact disagree')
    attack(spec,beat,rows,peak,h,fps)
