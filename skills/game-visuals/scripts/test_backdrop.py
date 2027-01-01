"""Offline projection and motion regression tests."""
import copy
import math
import unittest

import backdrop


def fixture(projection='perspective'):
    spec = dict(format='3d', projection=projection)
    perspective = projection == 'perspective'
    rows = []
    for i in range(3):
        near_x = 360 - 20*i
        far_x = (440 - (200/30)*i) if perspective else (520 - 20*i)
        rows.append(dict(frame=i, camera=[i,0,0], pitch_deg=0,
                         basis=dict(right=[1,0,0], up=[0,1,0], forward=[0,0,-1]),
                         landmark_px=dict(gate=[near_x,200,20],
                                          castle=[far_x,200,200/30 if perspective else 20]),
                         sky_px=[400,200]))
    data = dict(vertical_fov_deg=90, samples=rows,
                backdrop=dict(viewport_px=[800,400], ortho_height=20,
                              sky=dict(mode='directional', direction=[0,0,-1], vertical_fov_deg=90),
                              landmarks=[dict(id='gate',position=[-2,0,-10],radius=.5),
                                         dict(id='castle',position=[6,0,-30],radius=.5)]))
    t = .1
    c, s = math.cos(t), math.sin(t)
    turn = copy.deepcopy(rows[0])
    turn['basis'] = dict(right=[c,0,s], up=[0,1,0], forward=[s,0,-c])
    for key, x, z in [('gate',-2,-10),('castle',6,-30)]:
        depth = x*s-z*c
        scale = 200/depth if perspective else 20
        turn['landmark_px'][key] = [400 + (x*c+z*s)*scale, 200, scale]
    turn['sky_px'] = [400-200*math.tan(t),200]
    data['backdrop']['diagnostic'] = [turn]
    # Translation and rotation can both be shown in the diagnostic.
    return spec, data


class Backdrop(unittest.TestCase):
    def test_perspective_and_orthographic(self):
        for projection in ('perspective','orthographic'):
            with self.subTest(projection=projection):
                spec, data = fixture(projection)
                self.assertEqual(backdrop.validate(spec,data), {'gate','castle'})

    def test_screen_pasted_landscape(self):
        for projection in ('perspective','orthographic'):
            spec, data = fixture(projection)
            for row in data['samples']:
                row['landmark_px'] = copy.deepcopy(data['samples'][0]['landmark_px'])
            with self.subTest(projection=projection), self.assertRaisesRegex(ValueError, 'projection mismatch'):
                backdrop.validate(spec,data)

    def test_landmark_scale_and_depth(self):
        spec, data = fixture()
        data['samples'][1]['landmark_px']['castle'][2] = 20
        with self.assertRaisesRegex(ValueError, 'projection mismatch'):
            backdrop.validate(spec,data)
        spec, data = fixture()
        data['backdrop']['landmarks'][1]['position'][2] = -10
        with self.assertRaises(ValueError):
            backdrop.validate(spec,data)

    def test_occluded_and_offscreen(self):
        spec,data = fixture()
        data['backdrop']['diagnostic'].extend(copy.deepcopy(data['samples']))
        row = data['samples'][1]
        row['landmark_px'].pop('gate')
        row['hidden_landmarks'] = {'gate':'occluded'}
        backdrop.validate(spec,data)
        row['hidden_landmarks']['gate']='offscreen'
        with self.assertRaisesRegex(ValueError,'incorrect hidden'):
            backdrop.validate(spec,data)
        row.update(camera=[0,0,-15], landmark_px={'castle':[480,200,200/15]})
        backdrop.validate(spec,data)

    def test_fixed_camera_needs_diagnostic(self):
        spec, data = fixture()
        diagnostic = copy.deepcopy(data['samples'] + data['backdrop']['diagnostic'])
        data['backdrop']['diagnostic'] = []
        data['samples'] = [copy.deepcopy(diagnostic[0]) for _ in range(3)]
        for i, row in enumerate(data['samples']):
            row['frame'] = i
        with self.assertRaisesRegex(ValueError, 'translation probe'):
            backdrop.validate(spec,data)
        data['backdrop']['diagnostic'] = diagnostic
        self.assertEqual(backdrop.validate(spec,data), {'gate','castle'})

    def test_sky_translation_and_rotation(self):
        spec, data = fixture()
        data['samples'][1]['sky_px'][0] -= 20
        with self.assertRaisesRegex(ValueError, 'sky must follow rotation only'):
            backdrop.validate(spec,data)
        spec, data = fixture()
        row = data['backdrop']['diagnostic'][0]
        backdrop.validate(spec,data)
        row['sky_px'] = [400,200]
        with self.assertRaisesRegex(ValueError, 'sky must follow rotation only'):
            backdrop.validate(spec,data)

    def test_missing_and_invalid_evidence(self):
        for mutate in (
            lambda d: d['backdrop']['landmarks'].pop(),
            lambda d: d['samples'][0]['basis'].update(forward=[0,0,1]),
            lambda d: d['samples'][0]['landmark_px'].pop('gate'),
            lambda d: d['backdrop'].update(viewport_px=[0,400]),
            lambda d: d['backdrop']['landmarks'][0].update(radius=float('nan')),
            lambda d: d['backdrop']['landmarks'][1].update(id='gate'),
            lambda d: d['samples'][0].update(pitch_deg=45),
            lambda d: d['backdrop'].update(diagnostic=[]),
        ):
            spec, data = fixture()
            mutate(data)
            with self.subTest(mutate=mutate), self.assertRaises((ValueError,KeyError)):
                backdrop.validate(spec,data)

    def test_solid_and_absent_sky(self):
        for mode in ('solid','none'):
            spec, data = fixture()
            data['backdrop']['sky'] = dict(mode=mode)
            for row in data['samples']:
                del row['sky_px']
            backdrop.validate(spec,data)

    def test_sprite_mesh_world_and_flat(self):
        spec, data = fixture()
        spec['format'] = '2.5d'
        self.assertEqual(backdrop.validate(spec,data), {'gate','castle'})
        self.assertEqual(backdrop.validate(dict(format='2d'), {}), set())
        self.assertEqual(backdrop.validate(dict(format='hd-2d'), {}), set())


if __name__ == '__main__':
    unittest.main()
