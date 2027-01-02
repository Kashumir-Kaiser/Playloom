"""Shot-local projection evidence with independent worlds and shared output."""
import copy
import unittest

import backdrop
import scene
from test_backdrop import fixture


def shots():
    spec,a=fixture()
    _,b=fixture()
    b['backdrop']['sky']={'mode':'none'}
    rename={'gate':'arch','castle':'ridge'}
    for item in b['backdrop']['landmarks']:
        item['id']=rename[item['id']]
    for row in b['samples']+b['backdrop']['diagnostic']:
        row['landmark_px']={rename[k]:v for k,v in row['landmark_px'].items()}
        row.pop('sky_px',None)
    rows=[]
    for name,data in (('arrival',a),('exit',b)):
        for row in data['samples']:
            row.update(frame=len(rows),shot=name)
            rows.append(row)
    return spec,dict(vertical_fov_deg=90,samples=rows,
                     backdrops={'arrival':a['backdrop'],'exit':b['backdrop']})


class ShotBackdrops(unittest.TestCase):
    def test_independent_worlds_and_inventory(self):
        spec,data=shots()
        landmarks=backdrop.validate(spec,data)
        self.assertEqual(landmarks,{'gate','castle','arch','ridge'})
        self.assertEqual(backdrop.viewport(data),[800,400])
        roles={'hero':'actor','floor':'surface','gate':'scenery','castle':'scenery',
               'arch':'scenery','ridge':'scenery','sky':'sky'}
        art=dict(intent=dict(view='third-person'),build='build',assets=[],geometry_source='geo',
                 inventory={k:dict(role=v,sources=['build','geo']) for k,v in roles.items()})
        data.update(format='3d',world='mesh')
        for row in data['samples']:
            row['draws']={k:[0,0,1,1] for k in roles}
        visible=scene.inventory(art,data,landmarks)
        self.assertEqual(set(visible),set(roles))
        del art['inventory']['sky']
        with self.assertRaisesRegex(ValueError,'sky inventory'):
            scene.inventory(art,data,landmarks)

    def test_each_shot_requires_its_own_projection_and_probes(self):
        spec,data=shots()
        data['samples'][4]['landmark_px']['arch'][0]+=40
        with self.assertRaisesRegex(ValueError,'projection mismatch'):
            backdrop.validate(spec,data)
        spec,data=shots()
        data['backdrops']['exit']['diagnostic']=[]
        for i in (4,5):
            for k in ('camera','basis','landmark_px'):
                data['samples'][i][k]=copy.deepcopy(data['samples'][3][k])
        with self.assertRaisesRegex(ValueError,'translation'):
            backdrop.validate(spec,data)
        spec,data=shots()
        data['backdrops']['exit']['viewport_px']=[640,400]
        with self.assertRaisesRegex(ValueError,'viewport'):
            backdrop.validate(spec,data)

    def test_missing_and_interleaved_shots_are_rejected(self):
        for mutate in (
            lambda d:d['samples'][1].pop('shot'),
            lambda d:d['samples'][4].update(shot='arrival'),
            lambda d:d['backdrops'].update(unseen=copy.deepcopy(d['backdrops']['exit'])),
            lambda d:d.update(backdrop=copy.deepcopy(d['backdrops']['arrival'])),
        ):
            spec,data=shots()
            mutate(data)
            with self.assertRaises(ValueError):
                backdrop.validate(spec,data)


if __name__=='__main__':
    unittest.main()
