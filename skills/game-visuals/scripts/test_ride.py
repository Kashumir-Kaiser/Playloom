"""Seat-frame fixtures in trace units, with an absolute timeline offset."""
import math
import unittest

import ride


def trip(kind='car', operator=False, load=True):
    spec = dict(id='curve', kind=kind, mount='vehicle', gravity=9.81, restraint='harness',
                reference='Cabin recording at the start of the maneuver', role='passenger')
    if operator:
        spec.update(role='driver' if kind == 'car' else 'pilot', side=0)
    beat = dict(id='curve',start=20,peak=26,end=32)
    rows = []
    x,z,heading,speed = 0,0,0,12
    for i in range(13):
        phase = math.sin(math.pi*max(0,min(10,i-1))/10)**2
        if kind == 'plane':
            # Constant speed. Midpoint heading and bank resolve centripetal
            # acceleration into the seat normal, exactly for the sampled path.
            bank = .65*phase if load else 0
            turn = 2*math.asin(9.81*math.tan(bank)/(2*speed*30))
        else:
            bank = turn = 0
            if load:
                speed -= 3*phase/30
        angle = heading+turn/2
        f = [math.cos(angle),0,math.sin(angle)]
        up = [-f[2]*math.sin(bank),math.cos(bank),f[0]*math.sin(bank)]
        side = ride.cross(f,up)
        seat = [x,1,z]
        def point(a,b,c):
            return [u+a*v+b*w+c*t for u,v,w,t in zip(seat,f,up,side)]
        lean = 0 if operator else .008*phase
        dx,dy = (lean,0) if kind == 'car' else (0,-lean)
        row = dict(index=20+i,root=seat[:],seat=seat,forward=f,up=up,planted=[False,False],
                   hip=[point(0,0,s) for s in (.05,-.05)],
                   knee=[point(.22,-.02,s) for s in (.05,-.05)],
                   shoulder=[point(dx,.27+dy,s) for s in (.10,-.10)],
                   belt=point(.05,.01,0),strap=point(dx+.04,.23+dy,0))
        if operator:
            row['control'] = point(.24,.20+.04*phase,.1)
            row['wrist'] = [row['control'][:],point(.24,.20,-.1)]
        rows.append(row)
        heading += turn
        x += speed*math.cos(heading)/30
        z += speed*math.sin(heading)/30
    return spec,beat,rows


class Ride(unittest.TestCase):
    def test_braking_and_coordinated_bank(self):
        for kind in ('car','plane'):
            spec,beat,rows = trip(kind)
            ride.check(spec,beat,rows,1,30)
            for r in rows:
                r['shoulder'] = [[x-2*(x-y-.27*u) for x,y,u in zip(pt,r['seat'],r['up'])]
                                 for pt in r['shoulder']]
            with self.assertRaisesRegex(ValueError,'load-aligned'):
                ride.check(spec,beat,rows,1,30)
        spec,beat,rows = trip('plane')
        for pt in rows[6]['shoulder']:
            for k,d in enumerate(ride.cross(rows[6]['forward'],rows[6]['up'])):
                pt[k] += .03*d
        with self.assertRaisesRegex(ValueError,'false lateral'):
            ride.check(spec,beat,rows,1,30)

    def test_speed_alone_or_unrestrained_free_fall(self):
        for kind in ('car','plane'):
            with self.assertRaisesRegex(ValueError,'apparent load'):
                ride.check(*trip(kind,load=False),1,30)
        spec,beat,rows = trip('plane',operator=True,load=False)
        spec['restraint']='seat'
        for i,r in enumerate(rows):
            for key in ('seat','root','control','hip','knee','wrist','shoulder'):
                for point in ([r[key]] if key in ('seat','root','control') else r[key]):
                    point[1] -= 9.81*(i/30)**2/2
        with self.assertRaisesRegex(ValueError,'unloaded'):
            ride.check(spec,beat,rows,1,30)

    def test_pilot_and_driver_use_the_control(self):
        for kind in ('car','plane'):
            spec,beat,rows = trip(kind,operator=True,load=False)
            ride.check(spec,beat,rows,1,30)
            for r in rows:
                r['wrist'][0][1] = 1.2
            with self.assertRaisesRegex(ValueError,'articulate'):
                ride.check(spec,beat,rows,1,30)
            rows[6]['control'][1] += .1
            with self.assertRaisesRegex(ValueError,'leaves'):
                ride.check(spec,beat,rows,1,30)

    def test_restraint_mount_and_basis(self):
        spec,beat,rows = trip()
        for bad in (dict(gravity=True),dict(role='pilot',side=0),dict(mount=''),dict(side=False)):
            with self.assertRaises(ValueError):
                ride.lock(dict(spec,**bad))
        for key,value in (('seat',[0,1,0]),('belt',[0,2,0]),('strap',None),
                          ('up',[1,0,0]),('planted',[True,False])):
            altered=rows[:]
            altered[4]=dict(rows[4],**{key:value})
            with self.subTest(key=key), self.assertRaises(ValueError):
                ride.check(spec,beat,altered,1,30)
