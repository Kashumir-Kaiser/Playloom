"""Controlled traces for an uninterrupted prayer and a moving, one-handed cast."""
import math
import unittest

import gesture


def trace(kind='prayer', mode='hold', channel='breath', steps=4):
    spec = dict(id='bell', kind=kind, mode=mode, reference='Actor take B, first bell',
                cue='The bell rings at the crest')
    if mode == 'hold':
        spec.update(channel=channel, pose=[[.16,-.06,-.08], [.16,-.06,.08]], contact='palms')
    beat = dict(id='bell', start=37, peak=37+steps, cue=37+steps, end=37+2*steps)
    rows = []
    for i in range(2*steps+1):
        phase = .5 - .5*math.cos(math.pi*i/steps)
        row = dict(index=i+37, shoulder=[], hip=[], elbow=[], wrist=[])
        for side in (1,-1):
            row['hip'].append([0,.48,.07*side])
            row['shoulder'].append([0,.75,.1*side])
            row['elbow'].append([0,.58,.1*side])
            angle = .8*phase if mode == 'stroke' and side == 1 else 0
            c, s = math.cos(angle), math.sin(angle)
            row['wrist'].append([.16*c-.11*s, .58+.11*c+.16*s, .02*side])
        if mode == 'hold':
            row['palm'] = [[.21,.70,.001], [.21,.70,-.001]]
            row['breath'] = [[-.06,.7,0], [.06+.003*phase,.7,0]]
            row['mouth'] = [[.06,.89,0], [.06,.88+.008*phase,0]]
        rows.append(row)
    return spec, beat, rows


class Gesture(unittest.TestCase):
    def test_still_prayer_and_chanted_closure(self):
        for kind, channel, steps, fps in [('prayer','breath',90,30), ('chant','mouth',8,60)]:
            spec, beat, rows = trace(kind, channel=channel, steps=steps)
            beat['peak'] -= 1
            gesture.check(spec, beat, rows, 1, fps)
            for row in rows:
                row[channel] = rows[0][channel]
            with self.assertRaisesRegex(ValueError, 'no measured'):
                gesture.check(spec, beat, rows, 1, fps)

    def test_unlocked_or_missing_markers(self):
        spec, beat, rows = trace()
        del rows[2]['breath']
        with self.assertRaisesRegex(ValueError, 'markers'):
            gesture.check(spec, beat, rows, 1, 30)
        for override in (dict(pose=[]), dict(kind='cast'), dict(channel='glow'),
                         dict(contact=False), dict(mode='idle'), dict(cue='')):
            with self.subTest(override=override), self.assertRaises(ValueError):
                gesture.lock({**spec, **override})

    def test_target_contact_and_jitter(self):
        spec, beat, rows = trace()
        for key, change, error in [('palm', .02, 'contact'), ('wrist', .04, 'wrist'),
                                   ('elbow', .04, 'elbow')]:
            rows[2][key][0][0] += change
            with self.assertRaisesRegex(ValueError, error):
                gesture.check(spec, beat, rows, 1, 30)
            rows[2][key][0][0] -= change
        for i,row in enumerate(rows):
            row['wrist'][1][1] += .01*(-1)**i
        with self.assertRaisesRegex(ValueError, 'wrist'):
            gesture.check(spec, beat, rows, 1, 30)

    def test_cast_cue_and_actual_apex(self):
        spec, beat, rows = trace('cast', 'stroke')
        gesture.check(spec, beat, rows, 1, 30)
        for override in (dict(cue=4), dict(cue=38), dict(cue=True), dict(cue=39, peak=39)):
            with self.subTest(override=override), self.assertRaises(ValueError):
                gesture.check(spec, {**beat, **override}, rows, 1, 30)
        for row in rows:
            if row['index'] != beat['peak']:
                row['wrist'] = rows[0]['wrist']
        with self.assertRaisesRegex(ValueError, 'stroke'):
            gesture.check(spec, beat, rows, 1, 30)

    def test_rigid_spin_cannot_supply_a_stroke(self):
        _, beat, rows = trace()
        spec = trace('chant', 'stroke')[0]
        for i,row in enumerate(rows):
            a = .3*min(i,8-i)
            for joint in ('hip','shoulder','elbow','wrist'):
                for point in row[joint]:
                    x, y, z = point
                    point[:] = [x*math.cos(a)-z*math.sin(a)+i, y, x*math.sin(a)+z*math.cos(a)]
        with self.assertRaisesRegex(ValueError, 'stroke'):
            gesture.check(spec, beat, rows, 1, 30)
