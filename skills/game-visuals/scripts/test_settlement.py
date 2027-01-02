import unittest

from PIL import Image, ImageDraw
import numpy as np

import settlement


def town():
    return dict(kind='town',scope='whole',reference='A survey of the river market town',
        nodes={'square':[0,0],'lane':[1,0],'homes':[2,1]},
        edges=[['square','lane'],['lane','homes']],route=['square','lane','homes'],
        districts={'trade':dict(function='commercial',purpose='Shops along the trading square',nodes=['square']),
                   'living':dict(function='residential',purpose='Homes along the quiet lane',nodes=['lane','homes']),
                   'public':dict(function='civic',purpose='Meeting place beside the square',nodes=['square'])},
        sites={'shop':dict(use='shop',district='trade',node='square'),
               'home':dict(use='home',district='living',node='homes'),
               'person':dict(use='resident',district='living',node='lane'),
               'hall':dict(use='civic',district='public',node='square'),
               'marker':dict(use='landmark',district='public',node='square')})


class SettlementTests(unittest.TestCase):
    def test_public_well_needs_all_three_visible_features(self):
        import json
        import tempfile
        from pathlib import Path
        from scene import digest
        plan=town()
        plan['sites']['hall']['use']='well'
        settlement.lock(plan)
        self.assertEqual(settlement.FEATURES['civic'],{'door','public_feature'})
        plan.update(scope='route',districts={'public':plan['districts']['public']},
                    sites={'well':plan['sites']['hall']})
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in ('build','replay'):
                (root/name).write_text(name)
            raw=Image.new('RGB',(64,64),'white')
            draw=ImageDraw.Draw(raw)
            draw.ellipse((5,44,58,61),fill='#332722')
            draw.line((6,11,52,11,52,22),fill='#8b6244',width=5)
            draw.line((32,11,32,34),fill='#995533',width=2)
            draw.rectangle((25,30,39,42),fill='#eea035')
            raw.save(root/'well.png')
            clip=Image.new('RGB',(128,128),'#339966')
            clip.paste(raw,(32,32))
            clip.save(root/'frame.png')
            art=dict(clip='frame.png',build='build',replay='replay',settlement='proof.json',
                     inventory={'slab':dict(role='surface'),'wall':dict(role='prop',sources=['well.png'])})
            data=dict(samples=[dict(frame=0,draws={'slab':[0,0,1,1],'wall':[.25,.25,.5,.5]})])
            features=dict(opening=[.5,.82],crank=[.82,.19],bucket=[.5,.55])
            row=dict(frame=0,box=[.25,.25,.5,.5],features=features)
            proof={k+'_sha256':digest(root/art[k]) for k in ('build','clip','replay')}
            proof.update(route={n:dict(frame=0,point=[10+i*15,110],palette=['#339966'],surface='slab')
                                for i,n in enumerate(plan['route'])},
                         sites={'well':dict(group='wall',source='well.png',raw='well.png',
                                            raw_box=[0,0,1,1],views=[row])})
            def inspect():
                (root/'proof.json').write_text(json.dumps(proof))
                return settlement.check(art,data,dict(settlement=plan),1,lambda name:root/name)
            self.assertEqual(inspect()['sites']['well']['use'],'well')
            for key in list(features):
                old=features.pop(key)
                with self.assertRaisesRegex(ValueError,'functional features'):
                    inspect()
                features[key]=old
            features['bucket']=features['crank']
            with self.assertRaisesRegex(ValueError,'distinct parts'):
                inspect()

    def test_token_house_and_false_district(self):
        for use in ('gate','shop'):
            plan=town()
            for i in range(20):
                plan['sites'][str(i)]=dict(use=use,district='trade',node='square')
            with self.assertRaisesRegex(ValueError,'ordinary homes'):
                settlement.lock(plan)
        with self.assertRaisesRegex(ValueError,'settlement scope'):
            settlement.review(dict(kind='town',scope='district'),
                              dict(first_read=dict(place='town',scope='whole')))

    def test_classification_cannot_hide_an_inhabited_place(self):
        with self.assertRaisesRegex(ValueError,'blind place'):
            settlement.review(dict(kind='none'),dict(first_read=dict(place='town')))

    def test_town_and_missing_homes(self):
        p=town()
        settlement.lock(p)
        p['sites']['home']['use']='shop'
        with self.assertRaises(ValueError):
            settlement.lock(p)

    def test_disconnected_route_and_purposeless_district(self):
        p=town()
        p['edges']=[['square','lane']]
        with self.assertRaisesRegex(ValueError,'disconnected'):
            settlement.lock(p)
        p=town()
        p['districts']['living']['function']='work'
        with self.assertRaisesRegex(ValueError,'function'):
            settlement.lock(p)

    def test_market_and_wilderness(self):
        p=town()
        p.update(kind='market',scope='whole')
        p['districts']={'trade':dict(function='market',purpose='Covered trading stalls',nodes=['square','lane','homes'])}
        p['sites']={'stall':dict(use='stall',district='trade',node='square')}
        settlement.lock(p)
        settlement.lock({'kind':'none'})

    def test_same_art_even_when_recolored(self):
        a=Image.new('RGBA',(48,48),(200,150,100,255))
        d=ImageDraw.Draw(a)
        d.rectangle((5,12,40,20),fill=(80,40,10,255))
        d.rectangle((18,22,29,47),fill=(30,20,10,255))
        b=a.copy()
        c=Image.new('RGBA',(48,48),(0,30,200,255))
        ImageDraw.Draw(c).ellipse((4,4,44,44),fill=(240,240,220,255))
        self.assertTrue(settlement.same_art(a,b))
        self.assertFalse(settlement.same_art(a,c))

    def test_view_must_match_actual_source_art(self):
        raw=Image.new('RGBA',(48,48),(200,70,20,255))
        image=np.zeros((100,100,3),dtype=np.uint8)
        image[20:68,20:68]=[200,70,20]
        settlement.matches_view(raw,image,[.2,.2,.48,.48])
        image[:]=[0,0,200]
        with self.assertRaisesRegex(ValueError,'does not match'):
            settlement.matches_view(raw,image,[.2,.2,.48,.48])


if __name__=='__main__':
    unittest.main()
