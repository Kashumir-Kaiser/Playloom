"""Real Forge map integration tests. Set PLAYLOOM_FORGE_HOME to the verified cache."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from PIL import Image
import forge_map


class ForgeMapTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.addCleanup(self.tmp.cleanup)
        self.png = self.root/'ground.png'
        Image.new('RGB', (120, 80), '#78944d').save(self.png)
        self.bundle = self.root/'map.json'
        self.doc = {
            'schema':'generate2dmap.map_bundle.v2', 'name':'Courtyard',
            'world':{'width':120,'height':80,'unit':'px'},
            'layers':[{'name':'ground','kind':'image','image':'ground.png',
                       'sha256':forge_map.sha(self.png)}],
            'collision':{'actorRadius':2,'walkRegions':[{'polygon':[[0,0],[120,0],[120,80],[0,80]]}]},
            'spawns':[{'id':'west','x':12,'y':40}],
            'interactions':[{'id':'well','x':95,'y':40}],
        }
        self.bundle.write_text(json.dumps(self.doc))
        self.home = Path(os.environ['PLAYLOOM_FORGE_HOME'])
        self.job = {'kind':'map','bundle':'map.json','imports':['map.json','ground.png']}

    def bind(self, name):
        p = (self.root/name).resolve(strict=True)
        p.relative_to(self.root)
        return p

    def check(self):
        hashes = {forge_map.sha(self.bind(p)) for p in self.job['imports']}
        return forge_map.check(self.job,self.bind,self.home,hashes,set())

    def test_real_scene(self):
        self.assertEqual(self.check(), [])

    def test_changed_import(self):
        hashes = {forge_map.sha(self.bind(p)) for p in self.job['imports']}
        Image.new('RGB',(120,80),'red').save(self.png)
        with self.assertRaisesRegex(ValueError,'import hashes changed'):
            forge_map.check(self.job,self.bind,self.home,hashes,set())

    def test_missing_import(self):
        self.job['imports'].remove('ground.png')
        with self.assertRaisesRegex(ValueError,'outside imports'):
            self.check()

    def test_unrelated_import(self):
        (self.root/'extra.png').write_bytes(self.png.read_bytes())
        self.job['imports'].append('extra.png')
        with self.assertRaisesRegex(ValueError,'unrelated map imports'):
            self.check()

    def test_blocked_target(self):
        self.doc['collision']['solids']=[{'shape':'rect','x':85,'y':25,'w':25,'h':30}]
        self.bundle.write_text(json.dumps(self.doc))
        with self.assertRaisesRegex(ValueError,'map_nav failed'):
            self.check()


if __name__ == '__main__':
    unittest.main()
