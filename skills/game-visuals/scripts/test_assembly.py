"""Regression coverage for rigid attachment drift under a moving camera."""
import math
import unittest

import assembly


def capture():
    local = [[-13,-10,0],[13,-10,0],[13,10,0]]
    frames = []
    for i, radians in enumerate((0, 1.137, .62, 0)):
        c,s = math.cos(radians), math.sin(radians)
        # The center moves and the camera pulls back during the turn.
        w = 1+i/10
        m = [[c,-s,0,100+i],[s,c,0,90],[0,0,1,w]]
        pixels = [[(100+i+x*c-y*s)/w,(90+x*s+y*c)/w] for x,y,z in local]
        frames.append(dict(matrix=m,pixels=pixels))
    return dict(parts=dict(panel=dict(owner='chest',local=local,frames=frames)))


def check(data):
    return assembly.check(data,4,[200,180],dict(panel='chest'))


class Assembly(unittest.TestCase):
    def test_late_attachment_reports_absolute_extreme_and_rejects_missing_draw(self):
        data=capture()
        def inspect():
            return assembly.check(data,20,[200,180],dict(panel='chest'),{'panel':[7,10]})
        self.assertEqual(inspect()['panel']['extreme'],8)
        data['parts']['panel']['frames'].pop()
        with self.assertRaisesRegex(ValueError,'incomplete draw'):
            inspect()

    def test_extreme_is_between_beats(self):
        result=check(capture())['panel']
        self.assertEqual(result['extreme'],1)
        self.assertLess(result['max_error_px'],1e-12)

    def test_center_tracks_but_panel_stays_upright(self):
        data=capture()
        part=data['parts']['panel']
        part['frames'][1]['pixels']=[[(101+x)/1.1,(90+y)/1.1] for x,y,z in part['local']]
        with self.assertRaisesRegex(ValueError,'panel frame 1 detached'):
            check(data)

    def test_reflection_and_lag(self):
        for lag in (False,True):
            data=capture()
            frames=data['parts']['panel']['frames']
            if lag:
                frames[2]['pixels']=frames[1]['pixels']
            else:
                frames[2]['pixels'].reverse()
            with self.subTest(lag=lag), self.assertRaisesRegex(ValueError,'frame 2 detached'):
                check(data)

    def test_invalid_or_invisible_evidence(self):
        for change in ('point','line','owner','missing','depth','nan','offscreen','short'):
            data=capture()
            part=data['parts']['panel']
            frames=part['frames']
            if change=='point':
                part['local']=part['local'][:1]
            elif change=='line':
                part['local'][2]=part['local'][1]
                for row in frames:
                    row['pixels'][2]=row['pixels'][1]
            elif change=='owner':
                part['owner']='hand'
            elif change=='missing':
                data['parts'].clear()
            elif change=='depth':
                frames[2]['matrix'][2][3]=0
            elif change=='nan':
                frames[2]['pixels'][1][0]=math.nan
            elif change=='offscreen':
                for row in frames:
                    row['matrix'][0][3]+=500
                    for p in row['pixels']:
                        p[0]+=500/row['matrix'][2][3]
            else:
                frames.pop()
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(data)

    def test_inconsistent_owner_transform(self):
        data=capture()
        other=capture()['parts']['panel']
        other['frames'][1]=other['frames'][0]
        data['parts']['light']=other
        with self.assertRaisesRegex(ValueError,'split transforms'):
            assembly.check(data,4,[200,180],dict(panel='chest',light='chest'))

    def test_design_precedes_capture(self):
        rig=dict(motion='biped',assembly=dict(contour='The tall outlined hat reads above the shoulders',
            layers='The sash covers the robe closure',joints='Tapered wraps overlap the cuff',
            parts=dict(hat='head',clasp='torso',bridle='horse/skull')))
        assembly.lock(rig,{'horse'})
        for change in (dict(parts=dict(hat='head',band='head',bridle='horse/skull')),
                       dict(contour='TBD'),dict(parts=dict(boot='foot',clasp='torso'))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                assembly.lock(dict(rig,assembly=dict(rig['assembly'],**change)),{'horse'})
