"""Small rigid links with an absolute frame offset, then one fault per case."""
import math
import unittest

import combat


def link(base, length, angle):
    return [base[0]+length*math.cos(angle), base[1]+length*math.sin(angle), base[2]]


def swing(kind='sword', outcome='hit', limb='hand'):
    spec = dict(id='swing',kind=kind,outcome=outcome,side=0,limb=limb,
                reference='Practice reel, weight shift at frame 12')
    beat = dict(id='swing',start=10,load=12,peak=16,end=20)
    rows = []
    for i,q in enumerate((0,-.12,-.30,-.17,.06,.38,.80,.97,.72,.37,.19),10):
        row = dict(index=i,root=[0,0,0],planted=[limb!='foot',True],
                   hip=[],knee=[],ankle=[],foot=[],shoulder=[],elbow=[],wrist=[])
        for side,z in enumerate((.05,-.05)):
            a = q if side == 0 and limb=='hand' else 0
            k = q if side == 0 and limb=='foot' else 0
            hip, shoulder = [0,.50,z],[0,.75,z]
            knee = link(hip,.23,-1.45+.85*k)
            ankle = link(knee,.23,-1.81+1.35*k)
            elbow = link(shoulder,.17,-1.1+a)
            wrist = link(elbow,.15,1-a)
            for key,p in zip(('hip','knee','ankle','foot','shoulder','elbow','wrist'),
                             (hip,knee,ankle,link(ankle,.046,-math.pi/2),shoulder,elbow,wrist)):
                row[key].append(p)
        if kind == 'sword':
            row['grip'] = row['wrist'][0][:]
            row['tip'] = link(row['grip'],.44,1.2-1.6*q)
        rows.append(row)
    if outcome != 'miss':
        spec['event'] = 'spar-7'
        row = rows[6]
        row['events'] = ['spar-7']
        point = ([(x+y)/2 for x,y in zip(row['grip'],row['tip'])] if kind == 'sword'
                 else row['foot' if limb=='foot' else 'wrist'][0][:])
        beat.update(contact=16,point=point)
    return spec,beat,rows


def receive(outcome='hit'):
    _,_,rows = swing('strike')
    spec = dict(id='response',kind='hit',outcome=outcome,direction=[1,0,0],event='spar-7',
                reference='Practice reel, shoulder recoil at frame 18')
    beat = dict(id='response',start=10,contact=16,peak=18,end=20)
    for row,offset in zip(rows[7:],(.035,.075,.050,.012)):
        for key in ('shoulder','elbow','wrist'):
            for point in row[key]:
                point[0] += offset
    return spec,beat,rows


class Combat(unittest.TestCase):
    def test_connected_swing_strike_kick_and_recoil(self):
        for case in (swing(),swing('strike'),swing('strike',limb='foot'),swing(outcome='block'),
                     swing(outcome='miss'),receive(),receive('block')):
            combat.check(*case,1,30)

    def test_rigid_weapon_and_real_sweep(self):
        spec,beat,rows = swing()
        rows[2]['grip'][0] += .2
        with self.assertRaisesRegex(ValueError,'leaves the hand'):
            combat.check(spec,beat,rows,1,60)
        rows[2]['grip'] = rows[2]['wrist'][0][:]
        rows[2]['tip'][1] += .2
        with self.assertRaisesRegex(ValueError,'sword length'):
            combat.check(spec,beat,rows,1,60)
        for r in rows:
            r['tip'] = link(r['grip'],.44,0)
        with self.assertRaisesRegex(ValueError,'blade rotation'):
            combat.check(spec,beat,rows,1,60)

    def test_root_only_motion_and_no_braking(self):
        spec,beat,rows = swing('strike')
        for r in rows:
            r['elbow'] = rows[0]['elbow']
        with self.assertRaisesRegex(ValueError,'linked load'):
            combat.check(spec,beat,rows,1,30)
        spec,beat,rows = swing()
        rows[-1].update(grip=rows[6]['grip'],tip=rows[6]['tip'],wrist=rows[6]['wrist'])
        with self.assertRaisesRegex(ValueError,'braking'):
            combat.check(spec,beat,rows,1,30)

    def test_contact_point_and_active_frame(self):
        for kind in ('strike','sword'):
            spec,beat,rows = swing(kind)
            beat['point'] = [3,0,0]
            with self.assertRaisesRegex(ValueError,'contact misses'):
                combat.check(spec,beat,rows,1,30)
            beat['peak'] -= 1
            with self.assertRaisesRegex(ValueError,'strike peak'):
                combat.check(spec,beat,rows,1,30)
        spec,beat,rows = swing('strike',limb='foot')
        rows[6]['planted'][0] = True
        with self.assertRaisesRegex(ValueError,'still planted'):
            combat.check(spec,beat,rows,1,30)

    def test_spurious_missing_or_repeated_events(self):
        spec,beat,rows = swing(outcome='miss')
        rows[6]['events'] = ['spar-7']
        with self.assertRaisesRegex(ValueError,'false contact'):
            combat.check(spec,beat,rows,1,30)
        spec,beat,rows = receive()
        for ids in ([],['spar-8'],['spar-7','spar-7'],['spar-7','spar-8']):
            rows[6]['events'] = ids
            with self.assertRaisesRegex(ValueError,'exactly once'):
                combat.check(spec,beat,rows,1,30)

    def test_response_direction_and_recovery(self):
        spec,beat,rows = receive()
        with self.assertRaisesRegex(ValueError,'directional recoil'):
            combat.check(dict(spec,direction=[-1,0,0]),beat,rows,1,30)
        rows[-1]['shoulder'] = rows[8]['shoulder']
        with self.assertRaisesRegex(ValueError,'recovery'):
            combat.check(spec,beat,rows,1,30)
        beat['contact'] = beat['peak']
        rows[8]['events'] = rows[6].pop('events')
        with self.assertRaisesRegex(ValueError,'baseline'):
            combat.check(spec,beat,rows,1,30)

    def test_invalid_lock_and_load(self):
        spec,beat,rows = swing()
        for bad in (dict(side=True),dict(outcome='miss'),dict(event=' '),dict(limb='foot')):
            with self.assertRaises(ValueError):
                combat.lock({**spec,**bad})
        beat['load'] = beat['peak']
        with self.assertRaisesRegex(ValueError,'loaded pose'):
            combat.check(spec,beat,rows,1,30)
