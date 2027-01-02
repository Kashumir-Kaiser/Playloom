"""Check one referenced gesture in a validated slice of a biped trace."""
import math

from backdrop import cross, dot, number, vec
from scene import need, specific


def pair(points):
    return isinstance(points, list) and len(points) == 2 and all(map(vec, points))


def lock(spec):
    need(spec.get('kind') in ('chant', 'prayer', 'cast') and specific(spec.get('reference'))
         and specific(spec.get('cue')), 'name the gesture reference and its visible or audible cue')
    need(spec.get('mode') in ('stroke', 'hold') and ('contact' not in spec or spec['contact'] == 'palms'),
         'lock stroke or hold, and omit contact unless the palms meet')
    if spec['mode'] == 'hold':
        need(spec['kind'] != 'cast' and pair(spec.get('pose'))
             and spec.get('channel') in ('breath', 'mouth'),
             'hold needs a prayer or chant, two wrist targets and a breath or mouth channel')


def turn(values, p, minimum):
    """One sampled excursion, in either direction. A single-frame spike is not a stroke."""
    sign = 1 if values[p] > values[0] else -1
    for phase in (values[:p+1], values[p:][::-1]):
        span = sign * (phase[-1] - phase[0])
        if span < minimum:
            return False
        progress = [sign * (x - phase[0]) / span for x in phase]
        if max(progress) > 1.1 or not any(.1 < x < .9 for x in progress):
            return False
    return True


def offset(row, joint, side, h):
    return [(a-b)/h for a,b in zip(row[joint][side], row['shoulder'][side])]


def wrist(row, side, h):
    # Express the stroke in the torso's axes so a rigid turn cannot pass as articulation.
    lateral = [a-b for a,b in zip(*row['shoulder'])]
    up = [a-b for a,b in zip(row['shoulder'][side], row['hip'][side])]
    forward = cross(up, lateral)
    axes = (forward, cross(lateral, forward), lateral)
    need(all(0 < math.hypot(*axis) < math.inf for axis in axes), 'degenerate gesture torso')
    point = offset(row, 'wrist', side, h)
    return [dot(point, axis)/math.hypot(*axis) for axis in axes]


def check(spec, beat, rows, h, fps):
    lock(spec)
    start, peak, end, cue = (beat.get(k) for k in ('start', 'peak', 'end', 'cue'))
    need(number(h) and h > 0 and number(fps) and fps > 0 and beat.get('id') == spec.get('id')
         and all(type(i) is int for i in (start, peak, end, cue))
         and 0 <= start < peak < end and start < cue < end and abs(peak-cue) <= 1
         and len(rows) == end-start+1 and all(r['index'] == start+i for i,r in enumerate(rows)),
         'gesture cue must align with the peak in the recorded frame range')
    p = peak-start
    hold = spec['mode'] == 'hold'
    if 'contact' in spec:
        for r in (rows if hold else [rows[p]]):
            points = r.get('palm')
            need(pair(points) and math.dist(*points) <= .008*h
                 and all(math.dist(a,b) <= .14*h for a,b in zip(points, r['wrist'])),
                 f"lost palm contact at frame {r['index']}")
    if not hold:
        for side in (0, 1):
            points = [wrist(r, side, h) for r in rows]
            if turn([math.dist(x, points[0]) for x in points], p, .02):
                return
        need(False, 'show a wrist stroke with preparation and recovery at the cue')

    for side, target in enumerate(spec['pose']):
        for joint in ('wrist', 'elbow'):
            points = [offset(r, joint, side, h) for r in rows]
            anchor = target if joint == 'wrist' else points[0]
            travel = sum(map(math.dist, points, points[1:]))
            need(max(math.dist(x, anchor) for x in points) <= .025
                 and travel <= .025 + .10*(end-start)/fps, f'unsteady or missed {joint} hold')
    channel = spec['channel']
    signal = []
    for r in rows:
        marks = r.get(channel)
        need(pair(marks) and all(math.dist(a,b) <= .45*h for a,b in zip(marks, r['shoulder'])),
             f"missing or detached {channel} markers at frame {r['index']}")
        signal.append(math.dist(*marks)/h)
    need(turn(signal, cue-start, .0005), f'no measured {channel} change around held cue')
