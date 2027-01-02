import unittest
import motion_review


class CarrierResponse(unittest.TestCase):
    def test_translation_or_rotation_is_not_articulation(self):
        import math
        for kind in ('horse','sword_ride','car','plane','zero_g'):
            rows=[]
            for i in range(20):
                origin=[[i,0,0]]*2
                end=[[i+math.cos(i),math.sin(i),0]]*2
                rows.append(dict(hip=origin,shoulder=origin,foot=end,ankle=end,wrist=end))
            with self.assertRaisesRegex(ValueError,'rigid'):
                motion_review.response(kind,rows,1)
            for i,r in enumerate(rows):
                r['wrist']=r['ankle']=r['foot']=[[i+1,i*.03,0]]*2
            motion_review.response(kind,rows,1)
