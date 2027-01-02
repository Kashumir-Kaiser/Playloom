"""Screen sustained, level riding in the rider's world axes. Hoof order LH, RH, LF, RF."""
import math
from statistics import mean

from backdrop import number, vec
from scene import need

# Broad game tolerances in seconds per stride, not target animation tempos.
PERIOD = {'walk':(.65,1.8), 'trot':(.35,1.25), 'canter':(.35,.95), 'gallop':(.24,.65)}


def lock(spec):
    gait, seat, mount = (spec.get(k) for k in ('gait','seat','mount'))
    need(spec.get('kind') == 'horse' and isinstance(mount,str) and mount.strip() == mount and mount
         and gait in tuple(PERIOD) and seat in ('seated','posting','two-point')
         and number(spec.get('seat_height')) and 0 < spec['seat_height'] <= .20,
         'lock mount, gait, riding seat and normalized seated hip height')
    need(spec.get('lead') in ('left','right') if gait in ('canter','gallop') else 'lead' not in spec,
         'specify a lead only for canter or gallop')
    need((gait == 'trot' and spec.get('rise_on') in ('LH+RF','RH+LF'))
         if seat == 'posting' else 'rise_on' not in spec, 'lock the raised diagonal only for posting trot')


def rider(spec, row, h):
    mount = row.get('mount')
    need(isinstance(mount,dict) and mount.get('id') == spec['mount'] and vec(mount.get('saddle'))
         and row['planted'] == [False,False], 'bind the saddle and clear rider ground contacts')
    saddle, irons = mount['saddle'], mount.get('stirrup')
    need(isinstance(irons,list) and len(irons)==2 and all(map(vec,irons))
         and math.dist(*irons) > .08*h, 'export separate stirrups')
    for foot, iron in zip(row['foot'], irons):
        need(math.dist(foot,iron) <= .025*h and 0 < iron[1] < saddle[1]-.08*h
             and math.dist(iron,saddle) < .65*h, 'boot leaves stirrup or stirrup leaves saddle')
    x,y,z = map(mean, zip(*row['hip']))
    gap = (y-saddle[1])/h - spec['seat_height']
    lo,hi = {'seated':(-.025,.035), 'posting':(-.025,.18), 'two-point':(.005,.22)}[spec['seat']]
    need(y > saddle[1] and math.hypot(x-saddle[0],z-saddle[2]) <= .18*h and lo <= gap <= hi,
         'rider hips miss the declared saddle seat')
    return gap


def footfalls(mounts, h):
    landings = [[] for _ in range(4)]
    anchors = [None]*4
    for i,m in enumerate(mounts):
        feet, down = m.get('hoof'), m.get('planted')
        need(isinstance(feet,list) and len(feet)==4 and all(map(vec,feet))
             and isinstance(down,list) and len(down)==4 and all(type(v) is bool for v in down),
             'export four hoof soles and ground flags')
        need(any(down) or min(p[1] for p in feet) > 0, 'suspension needs four clear hooves')
        for j,p in enumerate(feet):
            need(p[1] >= -.015*h and math.dist(p,m['saddle']) < 2*h, 'buried or detached hoof')
            if not down[j]:
                anchors[j] = None
                continue
            if anchors[j] is None:
                anchors[j] = p
                if i:
                    landings[j].append(i)
            need(p[1] <= .02*h and math.dist(p,anchors[j]) <= .035*h, 'floating or sliding hoof')
    return landings


def stride(spec, cycle, hits, gaps, h, fps):
    gait = spec['gait']
    n = len(cycle)
    low, high = PERIOD[gait]
    need(low <= n/fps <= high, 'check horse stride duration')
    # Mirror the trailing hind, leading hind, trailing fore and leading fore on left lead.
    a,b,c,d = hits
    tol = max(1,round(.035*fps))
    order = {'walk': a<c<b<d and max(abs(x/n-p) for x,p in zip((c,b,d),(.25,.5,.75))) < .15,
             'trot': abs(d-a)<=tol and abs(c-b)<=tol and .35<b/n<.65,
             'canter': a<min(b,c) and abs(c-b)<=tol and max(b,c)<d,
             'gallop': a<b<c<d}
    need(order[gait], 'wrong hoof order, lead or diagonal timing')
    down = [r['mount']['planted'] for r in cycle]
    air = [not any(flags) for flags in down]
    flights = sum(v and not air[i-1] for i,v in enumerate(air))
    need(flights == {'walk':0,'trot':2,'canter':1,'gallop':1}[gait]
         and (gait != 'walk' or min(map(sum,down)) >= 2)
         and (gait not in ('canter','gallop') or air[-1]), 'wrong support or suspension pattern')
    saddles = [r['mount']['saddle'] for r in cycle]
    need(math.dist(saddles[0],saddles[-1]) > .2*h, 'saddle fails to advance')
    if flights:
        need(mean(p[1] for p,f in zip(saddles,air) if f) > mean(p[1] for p in saddles),
             'saddle must rise into suspension')
    for j in range(4):
        need(sum(f[j] for f in down)>=2 and max(r['mount']['hoof'][j][1] for r in cycle)>.02*h,
             'show hoof support and swing')
    if spec['seat']=='posting':
        heights = []
        for j in (0,1):
            stance = [g for g,f in zip(gaps,down) if f[j] and f[3-j]]
            need(stance, 'no overlapping diagonal stance')
            heights.append(mean(stance))
        up, seated = heights if spec['rise_on']=='LH+RF' else heights[::-1]
        need(seated<=.02 and up>=.025 and up-seated>=.02, 'posting misses the raised diagonal')
    # Distances survive rigid transforms. A parented mannequin cannot pass by pitching with the saddle.
    for j in (0,1):
        motion = [math.dist(r['hip'][j],r['ankle'][j]) for r in cycle]
        need(max(motion)-min(motion) > .002*h, 'rigid rider legs, show absorption through the joints')


def check(spec, beat, rows, h, fps):
    lock(spec)
    need(number(fps) and fps > 0 and number(h) and h > 0 and beat.get('id')==spec.get('id')
         and len(rows)==beat['end']-beat['start']+1, 'horse take mismatch')
    gaps = [rider(spec,r,h) for r in rows]
    mounts = [r['mount'] for r in rows]
    hits = footfalls(mounts,h)
    if spec.get('lead') == 'left':
        hits = [hits[j^1] for j in range(4)]
    need(len(hits[0]) >= 2, 'capture a full stride between two hind touchdowns')
    peak = beat['peak']-beat['start']
    need(hits[0][0] <= peak <= hits[0][-1], 'horse peak outside a measured stride')
    tol = max(1, round(.035*fps))
    if spec['seat']=='posting':
        j = int(spec['rise_on']=='RH+LF')
        down = mounts[peak]['planted']
        need(gaps[peak]>=.025 and down[j] and down[3-j], 'peak must show the raised diagonal')
    else:
        need(any(abs(i-peak)<=tol for events in hits for i in events), 'mark a hoof touchdown at peak')
    for a,z in zip(hits[0],hits[0][1:]):
        times = []
        for j,events in enumerate(hits):
            # A diagonal forefoot may touch just before its hind partner.
            early = tol if spec['gait']=='trot' and j==3 else 0
            selected = [t-a for t in events if a-early <= t < z-early]
            need(len(selected)==1, 'each hoof must touch down once per stride')
            times.append(selected[0])
        stride(spec, rows[a:z], times, gaps[a:z], h, fps)
