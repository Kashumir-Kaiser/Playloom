"""Replay independent R7 failures from archived measurements, without publishing the film."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

TOOLS = Path(__file__).resolve().parent
sys.path[:0]=[str(TOOLS),str(TOOLS.parent/'skills/game-visuals/scripts')]
import acting
import art_gate
import release
import settlement
import shot_camera
import shot_light

SOURCE = TOOLS/'fixtures/cloudwillow-r7.json'


def expand(rows):
    return [value for value,n in rows for _ in range(n)]


class CloudwillowR7(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(SOURCE.read_bytes())
        cls.options=cls.data['options']

    def test_original_media_and_local_override_blocked(self):
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                         '06863308308b7dec101da7e143d2e02c05e7239a94a943cca63a514e547918e1')
        self.assertEqual(len(self.data['native']),4)
        self.assertTrue(all('art blocked' in line for line in self.data['native']))
        with self.assertRaisesRegex(ValueError,'override'):
            release.payload(self.data['overrides'])
        for option in self.options.values():
            with self.assertRaisesRegex(ValueError,'withdrawn'):
                art_gate.eligible(option['clip'])

    def test_lift_does_not_animate_a_frozen_actor(self):
        for item in self.options.values():
            poses=expand(item['gather'])
            self.assertEqual(poses[210-168:281-168],[3]*71)
            with self.assertRaisesRegex(ValueError,'frozen hold'):
                acting.living_hold(poses)

    def test_missing_stance_and_no_dwellings(self):
        for item in self.options.values():
            feet=set(expand(item['contact']))
            self.assertNotIn('front_b',feet)
        street=self.data['street']
        self.assertEqual(len(street['frontages']),19)
        with self.assertRaisesRegex(ValueError,'homes'):
            settlement.inhabited('town',street['frontages']+['landmark','resident'])

    def test_repeating_skyline_is_not_a_new_site(self):
        marks=self.data['street']['landmarks']
        self.assertEqual(len(marks),24)
        with self.assertRaisesRegex(ValueError,'duplicate landmark'):
            settlement.unique_landmarks(marks)

    def test_one_witness_cannot_cover_four_shots(self):
        self.assertEqual(self.options['A']['witness'],[280])
        for item in self.options.values():
            power=expand(item['lit'])
            self.assertEqual(len(power),720)
            with self.assertRaisesRegex(ValueError,'missing local lighting'):
                shot_light.continuous(power,720)

    def test_measured_orbit_in_every_shot(self):
        yaw=self.options['B']['yaw']
        for name,start,end in self.data['shots']:
            with self.subTest(shot=name),self.assertRaisesRegex(ValueError,'unauthorized yaw'):
                for i in range(start,end):
                    shot_camera.within('yaw_deg',yaw[i],0,0,i)

    def test_flight_pose_depended_on_view(self):
        a,b=(expand(self.options[key]['flight']) for key in 'AB')
        self.assertEqual(sum(x!=y for x,y in zip(a,b)),30)
        self.assertEqual((a[12],b[12]),(7,6))
        # Use an identical control transform to isolate the recorded sprite mismatch.
        def take(ids):
            rig=dict(root=[0,0,0],joints=dict(hip=[0,1,0],hand=[1,1,0]))
            return dict(camera_track=[dict(frame=i,world_pose={'hero':rig},pose_ids={'hero':key})
                                     for i,key in enumerate(ids)])
        with self.assertRaisesRegex(ValueError,'world pose changed'):
            shot_camera.compare(take(a),take(b))
