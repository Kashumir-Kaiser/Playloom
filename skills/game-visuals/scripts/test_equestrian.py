"""Level, steady strides with stationary stance hooves and two-link rider legs."""
import math
import unittest

import anatomy
import equestrian


def ride(gait='trot', seat='posting', lead='right', rise='LH+RF', rigid=False):
    spec = dict(kind='horse', id='ride', mount='mare', gait=gait, seat=seat, seat_height=.06,
                reference='Side view of the arena circuit')
    if gait in ('canter','gallop'):
        spec['lead'] = lead
    if seat == 'posting':
        spec['rise_on'] = rise
    period, stance, length, offsets = {
        'walk':(30,18,1,[0,15,7,22]), 'trot':(24,9,1.6,[0,12,12,0]),
        'canter':(18,7,2,[0,5,5,10]), 'gallop':(12,4,2.6,[0,2,4,6])}[gait]
    if lead=='left':
        offsets = [offsets[j^1] for j in range(4)]
    rows = []
    for t in range(-1, 2*period+2):
        x = length*t/period
        wave = math.cos(math.tau*(t+1)/period*(2 if gait in ('walk','trot') else 1))
        y = .88 + (.003 if gait=='walk' else .015)*wave
        gap = 0 if rigid else (.05 if seat=='two-point' else 0)-.005*wave
        if seat=='posting':
            gap = .035*(1+math.cos(math.tau*(t-4-(12 if rise=='RH+LF' else 0))/period))
        m = dict(id='mare', saddle=[x,y,0], stirrup=[], hoof=[], planted=[])
        for j,offset in enumerate(offsets):
            phase = (t-offset)%period
            swing = max(0,phase-stance+1)/(period-stance+1)
            advance = (t-phase+(stance-1)/2)/period+swing
            m['hoof'].append([advance*length+(-.35 if j<2 else .35),
                              .08*math.sin(math.pi*swing), .07*(-1)**j])
            m['planted'].append(phase<stance)
        r = {k:[] for k in anatomy.JOINTS}
        r.update(mount=m, root=[x,y,0], index=len(rows), planted=[False,False],
                 knee_forward=[[1,0,0],[1,0,0]])
        for side in (1,-1):
            hip = [x,y+.06+gap,.06*side]
            ankle = [x-.02,y-.28,.14*side]
            dx,dy,_ = anatomy.delta(ankle,hip)
            bend = math.sqrt(.24**2-math.dist(ankle,hip)**2/4)/math.hypot(dx,dy)
            knee = [x+dx/2-dy*bend,hip[1]+dy/2+dx*bend,.10*side]
            foot = [x+.03,y-.32,.14*side]
            m['stirrup'].append(foot[:])
            arm = [[x+u,hip[1]+v,.09*side] for u,v in ((.04,.28),(.03,.12),(.18,.08))]
            for k,p in zip(anatomy.JOINTS,[hip,knee,ankle,foot,*arm]):
                r[k].append(p)
        rows.append(r)
    peak = (5 if rise=='LH+RF' else 17) if seat=='posting' else period+1
    return spec, dict(id='ride', start=0, peak=peak, end=len(rows)-1), rows


class Equestrian(unittest.TestCase):
    def test_gaits_seats_and_leads(self):
        for args in [('walk','seated'),('trot','seated'),('trot','posting'),
                     ('trot','posting','right','RH+LF'),('canter','seated','left'),
                     ('canter','seated','right'),('gallop','two-point','left')]:
            with self.subTest(args=args):
                spec,beat,rows = ride(*args)
                camera = dict(samples=[dict(frame=r['index'],hero=r['root']) for r in rows])
                anatomy.check(dict(height=1, units_per_world=1, frames=rows), len(rows), camera,
                              [('horse',0,beat['end'])],30)
                anatomy.joint_planes(rows)
                equestrian.check(spec,beat,rows,1,30)

    def test_contacts_and_seat(self):
        for key, error in [('boot','stirrup'), ('ground','ground'), ('slide','sliding'),
                           ('seat','saddle'), ('mount','saddle')]:
            spec,beat,rows = ride()
            r = rows[3]
            if key=='boot':
                r['foot'][0][0]+=.06
            elif key=='ground':
                r['planted'][1]=True
            elif key=='slide':
                r['mount']['hoof'][0][0]+=.06
            elif key=='seat':
                r['hip'][0][1]+=.36
            else:
                r['mount']['id']='other'
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,error):
                equestrian.check(spec,beat,rows,1,30)

    def test_wrong_diagonal_and_rigid_rider(self):
        spec,beat,rows = ride()
        with self.assertRaisesRegex(ValueError,'diagonal'):
            equestrian.check(dict(spec,rise_on='RH+LF'),beat,rows,1,30)
        with self.assertRaisesRegex(ValueError,'diagonal'):
            equestrian.check(spec,dict(beat,peak=17),rows,1,30)
        with self.assertRaisesRegex(ValueError,'rigid'):
            equestrian.check(*ride('walk','seated',rigid=True),1,30)

    def test_wrong_footfall_pattern_or_tempo(self):
        spec,beat,rows = ride('canter','seated')
        for override in [dict(lead='left'),dict(gait='gallop'),dict(lead=None),dict(seat='posting')]:
            with self.subTest(override=override), self.assertRaises(ValueError):
                equestrian.check({**spec,**override},beat,rows,1,30)
        with self.assertRaisesRegex(ValueError,'duration'):
            equestrian.check(spec,beat,rows,1,90)
