"""Match final draw vertices to independently captured parent transforms."""
import math

from scene import check_image, digest, need, read, specific


def named(s):
    return isinstance(s, str) and s.strip() == s and s.lower() not in (
        '', 'unknown', 'todo', 'tbd', 'placeholder', 'none', 'n/a')


def descriptions(notes):
    need(all(named(s) and specific(s) for s in notes)
         and len({s.casefold() for s in notes}) == len(notes),
         'describe the distinct forms, layers and seams')


def lock(rig, mounts):
    design = rig.get('assembly')
    need(isinstance(design, dict), 'design the actor and its attachments before building')
    descriptions([design.get(k) for k in ('contour', 'layers', 'joints')])
    parts = design.get('parts')
    need(isinstance(parts, dict) and parts and all(named(k) and named(v) for k,v in parts.items()),
         'map each rigid detail to its owner')
    owners = set(parts.values())
    for mount in mounts:
        need(any(v.startswith(mount + '/') and named(v.split('/', 1)[1]) for v in owners),
             'probe the mount as well as its rider')
    if rig['motion'] == 'biped':
        need(len({v for v in owners if v.split('/')[0] not in mounts}) >= 2,
             'probe two independently moving body regions')


def vector(p, n):
    return isinstance(p, list) and len(p) == n and all(
        type(x) in (int, float) and math.isfinite(x) for x in p)


def project(matrix, p):
    x,y,w = [math.fsum(a*b for a,b in zip(row, [*p, 1])) for row in matrix]
    need(w > 0 and math.isfinite(w), 'invalid depth for attachment')
    return x/w, y/w


def check(trace, count, viewport, expected, intervals=None):
    """Check every vertex, including points away from the pivot and between beats."""
    parts = trace['parts']
    need(parts and set(parts) == set(expected), 'missing or unexpected rigid details')
    owners, report = {}, {}
    for name, part in parts.items():
        owner, local, frames = part['owner'], part['local'], part['frames']
        need(named(name) and named(owner) and owner == expected[name], 'changed attachment owner')
        need(isinstance(local, list) and len(local) >= 3 and all(vector(p, 3) for p in local),
             'capture three local landmarks')
        start,end = (intervals or {}).get(name,[0,count-1])
        need(isinstance(frames, list) and 0<=start<=end<count and len(frames)==end-start+1,
             'incomplete draw timeline')
        worst, area, change = 0, 0, -1
        for i, frame in enumerate(frames):
            m, pixels = frame['matrix'], frame['pixels']
            need(isinstance(m, list) and len(m) == 3 and all(vector(r, 4) for r in m),
                 'invalid owner transform')
            need(owners.setdefault((owner, start+i), m) == m, 'split transforms on a shared owner')
            need(isinstance(pixels, list) and len(pixels) == len(local)
                 and all(vector(p, 2) for p in pixels), 'incomplete or invalid draw vertices')
            points = [project(m, p) for p in local]
            error = max(math.dist(a,b) for a,b in zip(points,pixels))
            need(error <= .75, f'{name} frame {i} detached by {error:.3f}px')
            worst = max(worst, error)
            x,y = points[0]
            edges = [(a-x, b-y) for a,b in points[1:]]
            if not i:
                rest = edges
            if all(0 <= a < viewport[0] and 0 <= b < viewport[1] for a,b in points):
                area = max(area, abs(edges[0][0]*edges[1][1] - edges[0][1]*edges[1][0]))
                delta = max(math.dist(a,b) for a,b in zip(rest,edges))
                if delta > change:
                    change, extreme = delta, i
        need(area >= 2, f'{name} needs three separated, non-collinear landmarks in view')
        landmarks = [[x/viewport[0], y/viewport[1]] for x,y in frames[extreme]['pixels']]
        report[name] = dict(owner=owner, extreme=start+extreme, max_error_px=worst, landmarks=landmarks)
    return report


def inspect(take, art, files, bind, count, viewport, lifetimes=None):
    paths = art.get('assemblies')
    need(isinstance(paths, dict) and set(paths) == set(take['actors']),
         'supply renderer observations for every actor')
    result = {}
    for actor, rig in take['actors'].items():
        trace = read(bind(paths[actor]))
        need(trace['actor'] == actor and all(trace[k+'_sha256'] == files[art[k]]
             for k in ('build','clip','replay')), 'wrong assembly capture')
        path = bind(trace['sheet'])
        sha = digest(path)
        need(sha not in {files[k] for k in art['references'] + [art['clip']]},
             'render a separate in-engine turn sheet')
        check_image(path, sha)
        design=rig['assembly']
        fixed=design.get('active_frames',{})
        need(fixed.keys()<=design['parts'].keys(),'unknown timed attachment')
        intervals={}
        for part, owner in design['parts'].items():
            key=owner.split('/')[0] if '/' in owner else actor
            span=fixed.get(part,rig.get('active_frames',[0,count-1]))
            need(span==(lifetimes or {}).get(key,[0,count-1]) and
                 all(type(v) is int for v in span), 'attachment timeline differs from replay')
            intervals[part]=span
        result[actor] = dict(sheet=trace['sheet'],
                             parts=check(trace, count, viewport, design['parts'],intervals))
    return result


def review(result, review):
    observations = review.get('assemblies')
    need(isinstance(observations, dict) and set(observations) == set(result),
         'inspect every assembled actor')
    for actor, evidence in result.items():
        row = observations[actor]
        need(row.get('fit') == 'pass' and row.get('defects') == [], 'unresolved assembly defects')
        notes = [row.get(k) for k in ('silhouette','construction','deformation')]
        parts = row.get('parts')
        need(isinstance(parts, dict) and set(parts) == set(evidence['parts']), 'inspect every seam')
        for name, probe in evidence['parts'].items():
            entry = parts[name]
            need(type(entry.get('frame')) is int and entry['frame'] == probe['extreme'],
                 'inspect the largest projected shape change')
            notes.append(entry.get('observation'))
        descriptions(notes)
