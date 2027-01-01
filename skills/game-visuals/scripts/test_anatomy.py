"""A two-link gait with world-locked support. Corrupt one property at a time."""
import math
import tempfile
from pathlib import Path
import unittest

import anatomy
import scene


def gait():
    frames=[]
    for i in range(48):
        travel = min(i,40)
        x = .035*travel
        row = {key:[] for key in (*anatomy.JOINTS,'planted')}
        row.update(index=i,root=[x,0,0])
        for side in (0,1):
            z=.05*(-1)**side
            phase = (travel+8*side)%16
            swing = max(0,phase-8)/8
            dx = (.14-.035*phase)+.56*swing
            lift = .10*math.sin(math.pi*swing)
            hip = [x,.48,z]
            ankle = [x+dx,.05+lift,z]
            dist = math.dist(hip,ankle)
            bend = math.sqrt(.24**2-(dist/2)**2)/dist
            knee = [x+dx/2+(.43-lift)*bend,.265+lift/2+dx*bend,z]
            arm = -dx*.8
            elbow = [x+arm,.75-math.sqrt(.17**2-arm**2),z]
            wrist = [elbow[0]+.12,elbow[1]-.09,z]
            for key,value in zip(anatomy.JOINTS,[hip,knee,ankle,[x+dx,lift,z],[x,.75,z],elbow,wrist]):
                row[key].append(value)
            row['planted'].append(phase<=8)
        frames.append(row)
    return dict(height=1,units_per_world=1,frames=frames)


class Anatomy(unittest.TestCase):
    def setUp(self):
        self.trace=gait()
        self.rows=self.trace['frames']
        self.camera=dict(samples=[dict(frame=i,hero=r['root'][:]) for i,r in enumerate(self.rows)])

    def check(self):
        return anatomy.check(self.trace,48,self.camera)

    def test_valid_walk_and_stop(self):
        self.assertEqual(self.check(),dict(pose_frames=48,moving_frames=40))

    def test_stretch_and_missing_joints(self):
        self.rows[7]['ankle'][0][1]-=.12
        with self.assertRaisesRegex(ValueError,'changes length'):
            self.check()
        self.rows[7]['ankle'][0]=None
        with self.assertRaisesRegex(ValueError,'ankle missing'):
            self.check()

    def test_same_side_march(self):
        for row in self.rows:
            for k in ('shoulder','elbow','wrist'):
                row[k].reverse()
        with self.assertRaisesRegex(ValueError,'counter-swing'):
            self.check()

    def test_braking_without_support(self):
        self.rows[44]['planted']=[False,False]
        with self.assertRaisesRegex(ValueError,'unsupported stop'):
            self.check()

    def test_world_slide_and_penetration(self):
        self.rows[4]['foot'][0][0]+=.045
        with self.assertRaisesRegex(ValueError,'sliding'):
            self.check()
        self.rows[4]['foot'][0][1]=-.05
        with self.assertRaisesRegex(ValueError,'penetrates'):
            self.check()

    def test_camera_and_trace_continuity(self):
        self.camera['samples'][20]['hero'][0]+=.2
        with self.assertRaisesRegex(ValueError,'camera log'):
            self.check()
        self.rows.pop()
        with self.assertRaisesRegex(ValueError,'decoded frame'):
            self.check()

    def test_no_format_can_omit_the_rig(self):
        for fmt in ('2d','hd-2d','2.5d','3d'):
            with self.subTest(fmt=fmt), self.assertRaisesRegex(ValueError,'lock the motion'):
                scene.spatial_lock(dict(format=fmt),{},None)

    def test_duplicated_side(self):
        for r in self.rows:
            for k in (*anatomy.JOINTS,'planted'):
                r[k][1]=r[k][0]
        with self.assertRaisesRegex(ValueError,'alternating'):
            self.check()

    def test_slow_slide_and_truncated_stop(self):
        for i,r in enumerate(self.rows):
            dx=.009*i-r['root'][0]
            for k in anatomy.JOINTS:
                for p in r[k]:
                    p[0]+=dx
            r['root'][0]+=dx
            r['planted']=[False,False]
            self.camera['samples'][i]['hero'][0]+=dx
        with self.assertRaisesRegex(ValueError,'grounded stop'):
            self.check()
        clipped=gait()
        clipped['frames']=clipped['frames'][:38]
        samples=[dict(frame=i,hero=r['root']) for i,r in enumerate(clipped['frames'])]
        with self.assertRaisesRegex(ValueError,'grounded stop'):
            anatomy.check(clipped,38,dict(samples=samples))

    def test_floor_clips_trailing_boot(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'actor.bin'
            mask=bytearray(80*60)
            for y in range(5,51):
                mask[y*80+20:y*80+46]=bytes([1])*26
            path.write_bytes(mask)
            self.trace['contacts']=[dict(index=i,mask=path.name,soles=[[23,50],[43,50]])
                                    for i in (4,12,47)]
            def visible():
                return anatomy.visible_contacts(self.trace,[80,60],lambda name:Path(d)/name)
            self.assertEqual(visible(),[4,12,47])
            for y in range(40,51):
                mask[y*80+20:y*80+34]=bytes(14)
            path.write_bytes(mask)
            with self.assertRaisesRegex(ValueError,'visible sole missing'):
                visible()
