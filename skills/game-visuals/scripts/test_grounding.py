"""Decode real lossless clips to exercise visual gates independently of rig tests."""
from pathlib import Path
import subprocess
import tempfile
import unittest

import grounding
import motion_review

SIZE = [96,64]
LEGS = [12,35,58,81]


def paint(frame,x,y,w,h,c):
    for j in range(y,y+h):
        frame[96*j+x:96*j+x+w] = bytes([c])*w


def movie(path,images):
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','gray',
                    '-s','96x64','-r','30','-i','-','-c:v','ffv1',str(path)],
                   input=b''.join(images),check=True)


class Grounding(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.clip,self.plate = (self.root/name for name in ('game.mkv','plate.mkv'))

    def gait(self,gap=0,flex=4,drift=0,pixel_slip=0,landing=0):
        clean,game,rows = [],[],[]
        for i in range(7):
            planted = 0<i<6
            floor = bytearray([172]*6144)
            for x in LEGS:
                paint(floor,x-6,45,12,2,58)
            clean.append(floor)
            frame = floor.copy()
            screen,feet = [],[]
            for x in LEGS:
                y = 45-gap if planted else 35
                paint(frame,x-4+(pixel_slip if i==3 else 0),y-14,9,14,21)
                screen.append(dict(sole=[x,45 if planted else 35],ground=[x,45],
                                   fetlock=[x,25+(flex if i==3 else 0)]))
                feet.append([x+drift*i+(landing if i==0 else 0),0,0])
            game.append(frame)
            rows.append(dict(mount=dict(screen=screen,hoof=feet,planted=[planted]*4,
                                        saddle=[0,40 if planted else 44,0])))
        movie(self.clip,game)
        movie(self.plate,clean)
        return grounding.contacts(self.clip,self.plate,SIZE,0,rows,50)

    def test_contact_load_and_release(self):
        self.assertEqual(self.gait(),[[i,1,3,5] for i in range(4)])

    def test_acceleration_cannot_snap_the_hoof_into_stance(self):
        with self.assertRaisesRegex(ValueError,'snaps into contact'):
            self.gait(landing=10)

    def test_no_relabeling_a_background_as_the_prop(self):
        from test_aspect import Aspect
        sample = Aspect()
        self.addCleanup(sample.doCleanups)
        sample.setUp()
        sample.plan_data['layers'][1].update(id='lamp',role='prop')
        sample.art['inventory']['lamp'] = sample.art['inventory'].pop('verge')
        sample.generate()
        self.assertIsInstance(sample.check(),list)
        sample.art['inventory']['lamp']['sources'] = ['sky.png']
        with self.assertRaisesRegex(ValueError,'differs from runtime layer'):
            sample.check()

    def test_shadow_under_floating_hoof(self):
        with self.assertRaisesRegex(ValueError,'no readable sole'):
            self.gait(gap=5)

    def test_rigid_pastern(self):
        with self.assertRaisesRegex(ValueError,'compression'):
            self.gait(flex=0)

    def test_visible_but_sliding(self):
        with self.assertRaisesRegex(ValueError,'slides'):
            self.gait(drift=.1)

    def test_stationary_bones_moving_pixels(self):
        with self.assertRaisesRegex(ValueError,'visible shoe slides'):
            self.gait(pixel_slip=3)

    def lamp(self,overlap=True):
        frames,proof = [],[]
        for i,x in enumerate([30,22]):
            empty = bytearray([185]*6144)
            bare = empty.copy()
            paint(bare,x,14,12,35,55)
            final,behind = bare.copy(),empty.copy()
            for image in (final,behind):
                paint(image,0,44 if overlap else 49,96,8,116)
            sample = dict(frame=i,bounds=[x,14,12,35])
            for k,image in [('without_prop',behind),('without_front',bare),('without_both',empty)]:
                sample[k] = str(i)+k+'.pgm'
                (self.root/sample[k]).write_bytes(b'P5\n96 64\n255\n'+image)
            proof.append(sample)
            frames.append(final)
        movie(self.clip,frames)
        return grounding.layers(self.clip,SIZE,proof,self.root.joinpath)

    def test_occluding_verge(self):
        self.assertEqual([s['covered'] for s in self.lamp()],[60,60])

    def test_pasted_lamp(self):
        with self.assertRaisesRegex(ValueError,'never crosses'):
            self.lamp(False)

    def test_viewer_veto(self):
        record = dict(grounding=dict.fromkeys(['placement','load','release','occlusion'],'clear'),
                      grounding_defects=[],weight='The fetlocks sink without visible skating.')
        motion_review.horse_read(record)
        with self.assertRaisesRegex(ValueError,'overrides'):
            motion_review.horse_read(dict(record,weakest='Hoof placement has slight apparent sliding '
                                          'during some contacts, but support remains readable.'))
        with self.assertRaisesRegex(ValueError,'defect'):
            motion_review.horse_read(dict(record,grounding_defects=['rear hoof misses']))
        record['grounding']['load']='uncertain'
        with self.assertRaisesRegex(ValueError,'uncertain'):
            motion_review.horse_read(record)

    def test_inventory_must_match_the_occluding_planes(self):
        self.lamp()
        art = dict(intent={'format':'2d'},inventory={
            'fields':dict(role='scenery',layer=0), 'lamp':dict(role='prop',layer=1),
            'grass':dict(role='scenery',layer=2)})
        plan = dict(joins={'lamp':dict(rear='fields',front='grass',
                    footing='Stone base on the near grass shoulder')})
        visible = {k:{i:[x/96,14/64,12/96,35/64] for i,x in enumerate([30,22])}
                   for k in art['inventory']}
        def check():
            return grounding.inspect(art,plan,set(),self.clip,SIZE,visible,self.root.joinpath)
        with self.assertRaisesRegex(ValueError,'cover every'):
            check()
        art['layer_probes']={'lamp':[dict(frame=i,bounds=[x,14,12,35],
                **{k:str(i)+k+'.pgm' for k in ('without_prop','without_front','without_both')})
                for i,x in enumerate([30,22])]}
        self.assertEqual(check()['lamp'][1]['covered'],60)
        art['inventory']['grass']['layer']=0
        with self.assertRaisesRegex(ValueError,'wrong layer order'):
            check()

    def test_parallax_requires_source_plan(self):
        art = dict(parallax='parallax.json')
        with self.assertRaisesRegex(ValueError,'plan and report'):
            grounding.maps(art,{'view':'side'},set(),SIZE,self.root.joinpath)
