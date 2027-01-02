"""Validate finite landscape and infinite sky projection evidence for mesh worlds."""
import math


def need(ok, message):
    if not ok:
        raise ValueError('backdrop: ' + message)


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def vec(v, n=3):
    return isinstance(v, list) and len(v) == n and all(map(number, v))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def basis(row):
    b = row['basis']
    r, u, f = (b[k] for k in ('right', 'up', 'forward'))
    need(all(vec(v) and abs(dot(v,v)-1) < .001 for v in (r,u,f))
         and max(abs(dot(r,u)), abs(dot(r,f)), abs(dot(u,f))) < .001
         and dot(cross(r,u), f) < -.999, 'invalid camera basis')
    return r, u, f


def viewport(data):
    """One output size across all shot-local worlds."""
    if 'backdrops' not in data:
        return data['backdrop']['viewport_px']
    need('backdrop' not in data,'choose a single backdrop or shot-local backdrops')
    shots=data['backdrops']
    need(isinstance(shots,dict) and len(shots)>=2
         and all(isinstance(k,str) and k.strip()==k and k for k in shots),
         'identify at least two shots')
    sizes=[b['viewport_px'] for b in shots.values()]
    need(all(s==sizes[0] for s in sizes),'shots must share the output viewport')
    return sizes[0]


def shot_backdrop(data,row):
    return data['backdrops'][row['shot']] if 'backdrops' in data else data['backdrop']


def validate(spec,data):
    """Validate each continuous shot in its own world and camera basis."""
    if spec['format'] in ('2d','hd-2d'):
        return set()
    if 'backdrops' not in data:
        return validate_single(spec,data)
    viewport(data)
    shots=data['backdrops']
    rows=data['samples']
    groups={}
    previous=None
    for row in rows:
        shot=row.get('shot')
        need(isinstance(shot,str) and shot in shots,'sample needs a registered shot')
        if shot!=previous:
            need(shot not in groups,'a shot must occupy one continuous interval')
            groups[shot]=[]
            previous=shot
        groups[shot].append(row)
    need(set(groups)==set(shots),'every shot needs camera samples')
    landmarks=set()
    for shot,group in groups.items():
        local=dict(data,backdrop=shots[shot],samples=group)
        del local['backdrops']
        landmarks.update(validate_single(spec,local))
    return landmarks


def validate_single(spec, data):
    """Return finite landmark IDs after checking rendered probes and camera motion."""
    if spec['format'] in ('2d', 'hd-2d'):
        return set()
    b = data['backdrop']
    viewport = b['viewport_px']
    need(vec(viewport, 2) and min(viewport) > 0, 'invalid viewport')
    w, h = viewport
    proj = spec['projection']
    if proj == 'perspective':
        fov = data.get('vertical_fov_deg', data.get('vertical_fov_degrees'))
        need(number(fov) and 0 < fov < 180, 'invalid FOV')
        scale = h / (2 * math.tan(math.radians(fov)/2))
    else:
        height = b['ortho_height']
        need(number(height) and height > 0, 'invalid orthographic height')
        scale = h / height

    landmarks = {}
    for item in b['landmarks']:
        key, pos, radius = item['id'], item['position'], item['radius']
        need(isinstance(key,str) and key.strip() == key and key and key not in landmarks,
             'landmark IDs must be unique')
        need(vec(pos) and number(radius) and radius > 0, 'invalid finite landmark')
        landmarks[key] = (pos, radius)
    need(len(landmarks) >= 2, 'need distinct near and far finite landmarks')
    sky = b['sky']
    mode = sky['mode']
    need(mode in ('none','solid','directional'), 'invalid sky mode')
    if mode == 'directional':
        direction = sky['direction']
        need(vec(direction) and abs(dot(direction,direction)-1) < .001, 'invalid sky direction')
        if proj == 'orthographic':
            sky_fov = sky['vertical_fov_deg']
            need(number(sky_fov) and 0 < sky_fov < 180, 'invalid sky FOV')
            sky_scale = h / (2 * math.tan(math.radians(sky_fov)/2))
        else:
            sky_scale = scale

    def project(v, axes, factor, perspective):
        r,u,f = axes
        depth = dot(v,f)
        need(depth > 0, 'probe behind camera')
        s = factor / depth if perspective else factor
        return [w/2 + dot(v,r)*s, h/2 - dot(v,u)*s], depth, s

    def check_row(row):
        cam = row['camera']
        need(vec(cam), 'invalid camera position')
        axes = basis(row)
        pitch = row.get('pitch_deg', data.get('pitch_degrees'))
        if pitch is not None:
            actual = math.degrees(math.asin(max(-1, min(1, axes[2][1]))))
            need(number(pitch) and abs(abs(pitch)-abs(actual)) <= 1,
                 'pitch contradicts camera basis')
        observed = row['landmark_px']
        hidden = row.get('hidden_landmarks', {})
        need(isinstance(observed,dict) and isinstance(hidden,dict)
             and not (observed.keys() & hidden.keys())
             and observed.keys() | hidden.keys() == landmarks.keys(),
             'missing landmark observations')
        expected, depths = {}, {}
        for key, (pos, radius) in landmarks.items():
            offset = [a-c for a,c in zip(pos,cam)]
            if key in hidden:
                outside = dot(offset,axes[2]) <= 0
                if not outside:
                    (x,y),_,_ = project(offset, axes, scale, proj == 'perspective')
                    outside = not (0 <= x < w and 0 <= y < h)
                need(hidden[key] == ('offscreen' if outside else 'occluded'),
                     'incorrect hidden landmark status: ' + key)
                continue
            xy, depth, s = project(offset, axes, scale, proj == 'perspective')
            px = observed[key]
            need(vec(px) and px[2] > 0 and 0 <= px[0] <= w and 0 <= px[1] <= h,
                 'invalid landmark observation')
            diameter = 2 * radius * s
            need(math.dist(px[:2],xy) <= 2.5 and abs(px[2]-diameter) <= max(2, .02*diameter),
                 'landmark projection mismatch: ' + key)
            expected[key], depths[key] = xy, depth
        if mode == 'directional':
            xy, _, _ = project(direction, axes, sky_scale, True)
            px = row['sky_px']
            need(vec(px,2) and 0 <= px[0] <= w and 0 <= px[1] <= h and math.dist(px,xy) <= 2.5,
                 'sky must follow rotation only')
        return cam, axes, expected, depths, observed, row.get('sky_px')

    samples = data['samples']
    need(isinstance(samples,list) and len(samples) >= 3, 'need at least three samples')
    main = [check_row(row) for row in samples]
    need(set().union(*(set(r[4]) for r in main)) == set(landmarks),
         'show each landmark in the gameplay clip')
    diagnostic = b.get('diagnostic', [])
    need(isinstance(diagnostic,list), 'invalid diagnostic')
    extra = [check_row(row) for row in diagnostic]
    # A lateral translation at fixed orientation separates finite scenery from sky.
    # Perspective additionally needs measurable depth-dependent motion.
    def useful(a, z):
        _, ba, pa, da, oa, _ = a
        _, bz, pz, _, oz, _ = z
        if max(math.dist(x,y) for x,y in zip(ba,bz)) > .001:
            return False
        common = pa.keys() & pz.keys()
        if len(common) < 2:
            return False
        near, far = min(common,key=da.get), max(common,key=da.get)
        if da[far] < 1.5*da[near]:
            return False
        def delta(points_a, points_z, k):
            return [points_z[k][i]-points_a[k][i] for i in range(2)]
        dn, df = delta(pa,pz,near), delta(pa,pz,far)
        if min(math.hypot(*dn), math.hypot(*df)) < 12:
            return False
        if proj == 'perspective' and math.dist(dn,df) < 4:
            return False
        # Require actual observed displacement, including for orthographic views.
        return all(math.dist(delta(oa,oz,k), delta(pa,pz,k)) <= 5
                   and math.hypot(*delta(oa,oz,k)) >= 7 for k in (near,far))
    need(any(useful(a,z) for group in (main,extra) for i,a in enumerate(group) for z in group[i+1:]),
         'need fixed-orientation translation probe; add diagnostic samples for a fixed camera')
    if mode == 'directional':
        # A directional sky feature must move when the camera turns.
        def sky_turn(rows):
            for i, a in enumerate(rows):
                for z in rows[i+1:]:
                    if max(math.dist(x,y) for x,y in zip(a[1],z[1])) > .01:
                        pa = project(direction, a[1], sky_scale, True)[0]
                        pz = project(direction, z[1], sky_scale, True)[0]
                        if math.dist(pa,pz) >= 5 and math.dist(a[5], z[5]) >= 4:
                            return True
            return False
        need(sky_turn(main + extra),
             'directional sky needs a rotation probe; add diagnostic samples')
    return set(landmarks)
