"""Validate explicit cuts, frame-by-frame camera intent and independent world poses."""
import math

import backdrop


def need(ok, message):
    if not ok:
        raise ValueError('shot camera: ' + message)


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def vec(v):
    return isinstance(v, list) and len(v) == 3 and all(map(number, v))


def shots(data, count):
    seq = data['shots']
    need(isinstance(seq, list) and seq and type(count) is int and count > 0, 'missing shots')
    end, ids = 0, set()
    for shot in seq:
        key = shot['id']
        need(isinstance(key, str) and key.strip() == key and key and key not in ids, 'invalid shot ID')
        need(type(shot['start']) is int and type(shot['end']) is int
             and shot['start'] == end and shot['end'] > end, 'shots must partition the clip')
        need(shot['camera_mode'] in ('locked', 'cue'), 'unknown camera mode')
        ids.add(key)
        end = shot['end']
    need(end == count, 'shots must cover every frame')
    return seq


def axes(yaw, pitch):
    y, p = map(math.radians, (yaw, pitch))
    sy, cy, sp, cp = math.sin(y), math.cos(y), math.sin(p), math.cos(p)
    return ([cy, 0, sy], [-sy*sp, cp, cy*sp], [sy*cp, sp, -cy*cp])


def pose(value):
    need(isinstance(value, dict) and value, 'missing world pose')
    for key, actor in value.items():
        need(isinstance(key, str) and key.strip() == key and key and isinstance(actor, dict),
             'invalid world actor')
        need(vec(actor['root']), 'invalid world root')
        joints = actor['joints']
        need(isinstance(joints, dict) and len(joints) >= 2
             and all(isinstance(k, str) and k.strip() == k and k and vec(v)
                     for k, v in joints.items()), 'need world-space joint positions')


def within(field, value, low, high, frame):
    need(number(value) and low-1e-5 <= value <= high+1e-5,
         'unauthorized ' + field + ' at frame ' + str(frame))


def check(art, data, count=None):
    track = data['camera_track']
    need(isinstance(track, list) and track, 'missing per-frame track')
    count = len(track) if count is None else count
    need(len(track) == count, 'track must cover every decoded frame')
    seq = shots(data, count)
    lock = data['camera_lock']
    fields = ('yaw_deg', 'pitch_deg', 'zoom')
    need(all(number(lock[k]) for k in fields) and abs(lock['pitch_deg']) <= 90
         and lock['zoom'] > 0, 'invalid camera lock')
    cues = art.get('camera_cues', {})
    need(isinstance(cues, dict) and set(cues) == {s['id'] for s in seq if s['camera_mode'] == 'cue'},
         'authorize each cue and only those cues')
    for shot in seq:
        cue = None
        if shot['camera_mode'] == 'cue':
            cue = cues[shot['id']]
            src = cue['source']
            need(isinstance(src, str) and src.startswith(('message:', 'project:'))
                 and len(src.split(':', 1)[1].strip()) >= 8, 'cue needs a prior authorization source')
            for k in fields:
                r = cue[k]
                need(isinstance(r, list) and len(r) == 2 and all(map(number, r)) and r[0] <= r[1],
                     'invalid authorized range: ' + k)
            need(-90 <= cue['pitch_deg'][0] <= cue['pitch_deg'][1] <= 90
                 and cue['zoom'][0] > 0, 'invalid pitch or zoom range')
        for i in range(shot['start'], shot['end']):
            row = track[i]
            need(type(row['frame']) is int and row['frame'] == i and vec(row['position']),
                 'unordered or invalid camera track')
            need(all(number(row[k]) for k in fields) and abs(row['pitch_deg']) <= 90 and row['zoom'] > 0,
                 'invalid camera orientation or zoom')
            for k in fields:
                lo, hi = cue[k] if cue else (lock[k], lock[k])
                within(k, row[k], lo, hi, i)
            pose(row['world_pose'])
            if data.get('actor')=='sprite':
                ids=row['pose_ids']
                need(isinstance(ids,dict) and ids and ids.keys() <= row['world_pose'].keys()
                     and all(isinstance(entry['atlas'],str) and entry['atlas'].strip()
                             and type(entry['index']) is int and entry['index']>=0
                             for entry in ids.values()),'record each visible sprite frame')
    seen = set()
    for sample in data['samples']:
        i = sample['frame']
        need(type(i) is int and 0 <= i < count and i not in seen, 'invalid camera sample frame')
        seen.add(i)
        row = track[i]
        need(vec(sample['camera']) and math.dist(sample['camera'], row['position']) <= .001,
             'sample position differs from track')
        for k in ('yaw_deg', 'pitch_deg', 'zoom'):
            val = sample.get(k, data.get({'yaw_deg':'yaw_degrees', 'pitch_deg':'pitch_degrees',
                                          'zoom':'zoom'}[k]))
            if val is not None:
                need(number(val) and abs(val-row[k]) <= .001, 'sample differs from track: ' + k)
        if data.get('world') == 'mesh':
            actual = backdrop.basis(sample)
            expected = axes(row['yaw_deg'], row['pitch_deg'])
            need(max(math.dist(a, b) for a, b in zip(actual, expected)) <= .002,
                 'camera basis differs from track')
    return seq


def compare(data_a, data_b):
    """Compare world-space animation at equal frame times across camera alternatives."""
    def cuts(data):
        return [(s['id'],s['start'],s['end']) for s in data.get('shots',[])]
    need(cuts(data_a)==cuts(data_b),'world comparisons require identical shot boundaries')
    a, b = data_a['camera_track'], data_b['camera_track']
    need(isinstance(a, list) and isinstance(b, list) and len(a) == len(b) and len(a) > 0,
         'alternatives need matching frame counts')

    def same(x, y):
        if isinstance(x, dict) and isinstance(y, dict):
            return x.keys() == y.keys() and all(same(x[k], y[k]) for k in x)
        if isinstance(x, list) and isinstance(y, list):
            return len(x) == len(y) and all(same(p, q) for p, q in zip(x, y))
        return number(x) and number(y) and abs(x-y) <= .0001

    for i, (x, y) in enumerate(zip(a, b)):
        need(type(x['frame']) is int and type(y['frame']) is int and x['frame'] == y['frame'] == i,
             'alternatives need aligned frames')
        pose(x['world_pose'])
        pose(y['world_pose'])
        need(x.get('pose_ids') == y.get('pose_ids'), 'world pose changed at frame '+str(i))
        need(same(x['world_pose'], y['world_pose']), 'world pose changed at frame ' + str(i))
    return True
