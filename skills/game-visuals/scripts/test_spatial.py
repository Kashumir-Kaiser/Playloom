"""Regression cases for the spatial art checks. No fixtures from a previous game."""
import unittest
from unittest.mock import patch

import character
import hybrid
import scene


class Shading(unittest.TestCase):
    def setUp(self):
        self.off = bytes(v for i in range(100) for v in [60 + i % 24]*3)
        self.on = bytes(v + i//3 % 15 for i,v in enumerate(self.off))
        self.pixels = list(range(100))

    def response(self, on, **kw):
        return hybrid.response(on, self.off, kw.pop('actual',on), self.pixels, 'courier', **kw)

    def test_sprite_and_control(self):
        self.assertGreater(self.response(self.on)[0],4)
        self.response(self.off, control=True)
        with self.assertRaisesRegex(ValueError,'control'):
            self.response(self.on,control=True)
        with self.assertRaisesRegex(ValueError,'differs locally'):
            self.response(self.on,actual=bytes(len(self.on)))

    def test_flat_tint_or_missing_sprite(self):
        for shift in [0,16]:
            with self.assertRaisesRegex(ValueError,'flat'):
                self.response(bytes(x+shift for x in self.off))
        with self.assertRaisesRegex(ValueError,'uniform tint'):
            self.response(bytes(round(x*1.4) for x in self.off))
        self.pixels=[]
        with self.assertRaisesRegex(ValueError,'visible pixels'):
            self.response(self.on)

    def depth(self, surface, **kw):
        prop = dict(kind='mesh',triangles=1024,base_y=0,ground_y=0,height=1,
                    contact='The pedestal sits on the cobbles.')
        prop.update(kw)
        depth = bytearray(hybrid.W * hybrid.H)
        mask = []
        for x in range(16):
            for y in range(16):
                i = hybrid.W*y+x
                mask.append(i)
                depth[i] = surface(x,y)
        return hybrid.depth_check(prop,depth,mask,'shrine')

    def test_billboard_and_tilted_impostor(self):
        for surface in [lambda x,y:70, lambda x,y:8*x+2*y+32]:
            with self.assertRaisesRegex(ValueError,'flat prop depth'):
                self.depth(surface)
        with self.assertRaisesRegex(ValueError,'model close solid'):
            self.depth(lambda x,y:90,kind='sprite')

    def test_contact(self):
        rounded=lambda x,y: 10+(x-7)**2+(y-8)**2
        self.assertGreater(self.depth(rounded),3)
        with self.assertRaisesRegex(ValueError,'separated'):
            self.depth(rounded,base_y=.09)


class Animation(unittest.TestCase):
    def setUp(self):
        self.rows=[]
        for i in range(10):
            x=.05*i
            swing=[0,.11,0,-.1,0,.12,.07,0,0,0][i]
            self.rows.append(dict(frame=i,root=[x,0,0],ground=[0,0],
                hands=[[x+swing,.7,0],[x-swing,.7,0]],
                feet=[[.1,0 if i<4 else .1,0],[.3,.1 if i<4 else 0,0]],
                plant=[i<4,i>=4]))

    def motion(self):
        q=dict(height=1,motion=self.rows,action=dict(start=3,peak=5,end=7))
        return character.motion(q,dict(motion='biped'),
                                dict(samples=[dict(frame=0,hero=[0,0,0])]),10)

    def test_both_feet_lock_and_release(self):
        self.assertEqual(self.motion(),[3,5,7])
        self.rows[3]['feet'][0][0]+=.09
        with self.assertRaisesRegex(ValueError,'sliding'):
            self.motion()

    def test_missing_or_floating_stance(self):
        self.rows[7]['feet'][1][1]=.13
        with self.assertRaisesRegex(ValueError,'floating'):
            self.motion()
        for r in self.rows:
            r['plant'][1]=False
        with self.assertRaisesRegex(ValueError,'stance'):
            self.motion()

    def test_cut_or_missing_recovery(self):
        for r in self.rows[5:]:
            r['hands']=[[r['root'][0]+offset,.7,0] for offset in (.12,-.12)]
        with self.assertRaisesRegex(ValueError,'recovery'):
            self.motion()
        self.rows.pop()
        with self.assertRaisesRegex(ValueError,'every decoded frame'):
            self.motion()

    def test_rigid_arms_and_popping(self):
        for r in self.rows[:3]:
            r['hands']=[r['root'][:],r['root'][:]]
            for hand in r['hands']:
                hand[1]=.7
        with self.assertRaisesRegex(ValueError,'arm motion'):
            self.motion()
        self.rows[0]['hands'][0][2]=.8
        with self.assertRaisesRegex(ValueError,'pops'):
            self.motion()

    def test_reference_proportions(self):
        ref={'head':.35,'hip':.39,'shoulders':.26}
        character.proportions(ref,dict(ref,head=.33))
        for key in ref:
            with self.assertRaisesRegex(ValueError,'proportion'):
                character.proportions(ref,dict(ref,**{key:.12}))
        with self.assertRaisesRegex(ValueError,'every approved dimension'):
            character.proportions(ref,{'head':.35})


class Foliage(unittest.TestCase):
    def test_flicker_silhouette_and_detail(self):
        self.assertEqual(character.stability([(90+i,10) for i in range(14)]),0)
        for samples in [[(80+(i%2)*35,10) for i in range(14)],
                        [(80,6+28*(i%2)) for i in range(14)],[(80,0)]*14]:
            with self.assertRaises(ValueError):
                character.stability(samples)

    def test_distinct_moving_tracks(self):
        def track(x,dx=1):
            return dict(id='maples',method='Filtered cutout mip chain',
                        points=[[i,x+dx*i,22] for i in range(14)])
        def verify(tracks):
            with patch.object(character,'patch_stats',return_value=[(80,8)]*14):
                return character.foliage(dict(foliage=tracks),dict(foliage=['maples']),
                      {'maples':'scenery'},{'maples':{0:[0,0,1,1]}},14,None,[128,72])
        self.assertEqual(verify([track(10),track(40)]),[0,0])
        for tracks in ([],[track(10)],[track(10),track(11)],[track(10),track(40,0)]):
            with self.assertRaises(ValueError):
                verify(tracks)


class Style(unittest.TestCase):
    def test_opt_in(self):
        for request in ['message:low poly','message:Please include low-poly as an option',
                        'project:Use low polygon rendering','message:low‑poly please']:
            self.assertTrue(scene.explicit_low_poly_source(request))
        for source in ['director:low-poly','message:I hate low poly','message:low-poly? No!',
                       'message:3D', 'message:low-poly if requested','message:maybe low_poly']:
            self.assertFalse(scene.explicit_low_poly_source(source))


if __name__ == '__main__':
    unittest.main()
