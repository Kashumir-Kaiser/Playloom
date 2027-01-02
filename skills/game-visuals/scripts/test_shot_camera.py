import copy
import unittest

import shot_camera as camera


def fixture():
    rows = []
    for i in range(6):
        rows.append(dict(frame=i, position=[i*.1, 2, 8], yaw_deg=0, pitch_deg=0, zoom=1,
                         world_pose={'hero':dict(root=[i*.1,0,0],
                             joints={'hand':[i*.1,1,0], 'foot':[i*.1,0,0]})}))
    data = dict(shots=[dict(id='a',start=0,end=3,camera_mode='locked'),
                       dict(id='b',start=3,end=6,camera_mode='locked')],
                camera_lock=dict(yaw_deg=0,pitch_deg=0,zoom=1), camera_track=rows,
                samples=[dict(frame=i,camera=rows[i]['position'],yaw_deg=0,pitch_deg=0)
                         for i in (0,2,3,5)])
    return {}, data


class Camera(unittest.TestCase):
    def test_locked_and_world_comparison(self):
        art, a = fixture()
        camera.check(art,a,6)
        b=copy.deepcopy(a)
        for row in b['camera_track']:
            row['position'][2] += 4
        for row in b['samples']:
            row['camera'][2] += 4
        camera.check(art,b,6)
        self.assertTrue(camera.compare(a,b))
        b['camera_track'][4]['world_pose']['hero']['joints']['hand'][0] += .01
        with self.assertRaisesRegex(ValueError,'world pose changed'):
            camera.compare(a,b)

    def test_frame_only_yaw_zoom_and_pose_errors(self):
        for key, value in [('yaw_deg',.3),('zoom',1.02),('pitch_deg',1)]:
            art,d=fixture()
            d['camera_track'][1][key]=value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,'unauthorized'):
                camera.check(art,d)
        art,d=fixture()
        d['camera_track'].pop()
        with self.assertRaises(ValueError):
            camera.check(art,d,6)
        art,d=fixture()
        d['samples'][0]['camera'][0] += 1
        d['samples'][0]['camera'] = [99,0,0]
        with self.assertRaisesRegex(ValueError,'position differs'):
            camera.check(art,d)

    def test_actor_ids_and_cut_timing(self):
        art,d=fixture()
        d['actor']='sprite'
        for row in d['camera_track']:
            row['pose_ids']={'hero':dict(atlas='charge',index=row['frame'])}
        camera.check(art,d)
        b=copy.deepcopy(d)
        b['shots'][0]['end']=b['shots'][1]['start']=4
        with self.assertRaisesRegex(ValueError,'shot boundaries'):
            camera.compare(d,b)
        d['camera_track'][3]['pose_ids']={}
        with self.assertRaisesRegex(ValueError,'visible sprite'):
            camera.check(art,d)

    def test_authorized_cue_and_cut(self):
        art,d=fixture()
        d['shots'][1]['camera_mode']='cue'
        art['camera_cues']={'b':dict(source='message:approved turn in shot b',
                                     yaw_deg=[0,15],pitch_deg=[0,0],zoom=[1,1.1])}
        for row in d['camera_track'][3:]:
            row['yaw_deg']=10
            row['zoom']=1.05
        for row in d['samples'][2:]:
            row['yaw_deg']=10
        camera.check(art,d)
        d['camera_track'][4]['yaw_deg']=16
        with self.assertRaisesRegex(ValueError,'unauthorized'):
            camera.check(art,d)
        art['camera_cues']['b']['source']='todo'
        with self.assertRaisesRegex(ValueError,'authorization'):
            camera.check(art,d)
        art,d=fixture()
        d['shots'][1]['start']=2
        with self.assertRaisesRegex(ValueError,'partition'):
            camera.check(art,d)

    def test_mesh_basis(self):
        art,d=fixture()
        d['world']='mesh'
        for s in d['samples']:
            s['basis']=dict(zip(('right','up','forward'),camera.axes(0,0)))
        camera.check(art,d)
        d['samples'][0]['basis']=dict(zip(('right','up','forward'),camera.axes(20,0)))
        with self.assertRaisesRegex(ValueError,'basis differs'):
            camera.check(art,d)


if __name__ == '__main__':
    unittest.main()
