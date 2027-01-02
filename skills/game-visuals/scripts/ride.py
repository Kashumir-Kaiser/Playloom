"""Seated riders in a moving car or plane. Thresholds screen animation, not safety."""
import math

from anatomy import delta
from backdrop import cross, dot, number, vec
from scene import need, specific


def lock(spec):
    kind, role = spec.get('kind'), spec.get('role')
    mount = spec.get('mount')
    need(kind in ('car', 'plane') and specific(spec.get('reference'))
         and isinstance(mount, str) and mount and mount == mount.strip()
         and number(spec.get('gravity')) and spec['gravity'] > 0
         and spec.get('restraint') in ('seat', 'lap', 'harness'),
         'lock the vehicle, rider reference, gravity and restraint')
    need((role == 'passenger' and 'side' not in spec) or
         (role == ('driver' if kind == 'car' else 'pilot')
          and type(spec.get('side')) is int and spec['side'] in (0, 1)),
         'identify a passenger or the operator and control hand')


def center(pair):
    return [(a+b)/2 for a,b in zip(*pair)]


def project(vector, axes):
    return [dot(vector, axis) for axis in axes]


def seat(row, restraint, h):
    f, u, origin = (row.get(k) for k in ('forward', 'up', 'seat'))
    need(vec(origin) and vec(f) and vec(u) and abs(dot(f,f)-1) < .001
         and abs(dot(u,u)-1) < .001 and abs(dot(f,u)) < .001, 'invalid moving seat basis')
    axes = (f, u, cross(f,u))
    hips, shoulders = center(row['hip']), center(row['shoulder'])
    torso = project(delta(shoulders, hips), axes)
    need(row['planted'] == [False,False] and math.dist(hips,origin) <= .025*h
         and math.dist(row['root'],origin) < .6*h and .1*h < torso[1] < .45*h
         and all(dot(delta(knee,hip),f) > .05*h for knee,hip in zip(row['knee'],row['hip'])),
         'seat the pelvis and thighs in the vehicle, without world foot plants')
    if restraint != 'seat':
        need(vec(row.get('belt')) and math.dist(row['belt'],hips) < .12*h,
             'lap belt misses pelvis')
    if restraint == 'harness':
        need(vec(row.get('strap')) and math.dist(row['strap'],shoulders) < .15*h
             and dot(delta(row['strap'],row['belt']),u) > .06*h,
             'harness misses upper torso')
    return axes, torso


def response(path, peak, direction, minimum):
    """Require sampled motion into and out of the marked response."""
    sizes = [dot(delta(pt,path[0]),direction) for pt in path]
    extent = sizes[peak]
    return (extent > minimum and max(sizes) <= 1.25*extent and sizes[-1] < .7*extent
            and all(any(.05*extent < s < .95*extent for s in part)
                    for part in (sizes[1:peak],sizes[peak+1:-1])))


def check(spec, beat, rows, h, fps):
    lock(spec)
    start, peak, end = (beat.get(k) for k in ('start','peak','end'))
    need(number(h) and h > 0 and number(fps) and fps > 0 and spec['id'] == beat['id']
         and all(type(x) is int for x in (start,peak,end)) and 0 <= start and start+2 <= peak <= end-2
         and len(rows) == end-start+1 and all(r['index'] == start+i for i,r in enumerate(rows)),
         'invalid ride timing')
    p = peak-start
    axes, torso = zip(*(seat(r,spec['restraint'],h) for r in rows))
    seats = [r['seat'] for r in rows]
    need(max(math.dist(s,seats[0]) for s in seats) > .1*h, 'show vehicle travel')
    # Derive acceleration at the seat, including changes in direction. Transform
    # apparent gravity (g - a) into that instant's seat frame before comparing.
    loads = []
    for i in range(1,len(rows)-1):
        a = [(x-2*y+z)*fps**2/spec['gravity'] for x,y,z in zip(*seats[i-1:i+2])]
        load = project(delta([0,-1,0],a),axes[i])
        need(all(map(number,load)) and (load[1] < -.02 or spec['restraint'] != 'seat'),
             'unloaded rider needs a restraint')
        loads.append(load)
    if spec['role'] == 'passenger':
        change = delta(loads[p-1],loads[0])
        magnitude = math.hypot(*change)
        need(magnitude > .03 and any(dot(delta(loads[j],loads[0]),change) > .25*magnitude**2
             for j in (p-2,p)), 'show sustained change in apparent load, not speed alone')
        # A coordinated bank increases pressure into the seat, without side load.
        direction = [v/magnitude for v in change]
        need(response(torso,p,direction,.002*h), 'missing load-aligned passenger response')
        if abs(direction[2]) < .1:
            need(abs(torso[p][2]-torso[0][2]) < .01*h, 'false lateral sway without side load')
    else:
        controls, hands = [], []
        for r,frame in zip(rows,axes):
            wrist = r['wrist'][spec['side']]
            need(vec(r.get('control')) and math.dist(wrist,r['control']) < .06*h,
                 'hand leaves the vehicle control')
            controls.append(project(delta(r['control'],r['seat']),frame))
            hands.append(project(delta(wrist,r['shoulder'][spec['side']]),frame))
        drive = delta(controls[p],controls[0])
        length = math.hypot(*drive)
        need(length > .012*h, 'show an actual control input')
        direction = [v/length for v in drive]
        need(response(controls,p,direction,.012*h) and response(hands,p,direction,.006*h),
             'articulate the control hand through input and release')
