"""Regression tests for the shared action contract, not gameplay approval receipts."""
import copy
import unittest

import anatomy
import character
import performance as p
from test_anatomy import gait
from test_combat import receive, swing


class Actions(unittest.TestCase):
    def setUp(self):
        self.spec=dict(id='stand',kind='idle',reference='Standing reference from the character sheet')
        self.actor=dict(motion='biped',actions=[self.spec])
        self.take=dict(hero='hero',actors=dict(hero=self.actor))
        self.plan=dict(motion='biped',takes=dict(rest=self.take))

    def test_locked_before_animation(self):
        p.lock(self.plan)
        for change in [dict(reference=''),dict(kind='generic'),dict(id='')]:
            self.actor['actions']=[dict(self.spec,**change)]
            with self.assertRaises(ValueError):
                p.lock(self.plan)
        self.actor['actions']=[self.spec,self.spec]
        with self.assertRaisesRegex(ValueError,'unique'):
            p.lock(self.plan)

    def test_no_unreviewed_frames(self):
        beats=[dict(id='stand',start=0,peak=4,end=8),dict(id='turn',start=9,peak=12,end=14)]
        specs=[self.spec,dict(self.spec,id='turn')]
        self.assertEqual(p.timeline(specs,beats,15),[('idle',0,8),('idle',9,14)])
        for key,value in (('start',8),('start',10),('end',13),('peak',True),('id','stand')):
            with self.assertRaises(ValueError):
                p.timeline(specs,[beats[0],dict(beats[1],**{key:value})],15)

    def test_idle_and_intentional_kneel_are_distinct(self):
        r=gait()['frames'][-1]
        with self.assertRaisesRegex(ValueError,'crouched'):
            anatomy.idle([r],1)
        r.update(hip=[[0,.5,.04],[0,.5,-.04]],knee=[[.02,.29,.04],[.02,.29,-.04]],
                 ankle=[[0,.05,.04],[0,.05,-.04]])
        anatomy.idle([r],1)
        r['planted']=[False,False]
        r['knee'][0]=[0,.04,0]
        with self.assertRaisesRegex(ValueError,'load-bearing'):
            anatomy.anchors([r],1)
        r['anchor']=dict(joint='knee',side=0,point=[0,0,0])
        anatomy.anchors([r],1)
        other=copy.deepcopy(r)
        other['anchor']['point'][0]=.035
        with self.assertRaisesRegex(ValueError,'slides'):
            anatomy.anchors([r,other],1)

    def test_limp_despite_good_average_and_wrong_clock(self):
        def steps(hits):
            return [dict(planted=[i in hits[::2],i in hits[1::2]]) for i in range(52)]
        anatomy.cadence(steps([4,12,21,29,38]),30,'run')
        with self.assertRaisesRegex(ValueError,'uneven'):
            anatomy.cadence(steps([4,8,21,25,38]),30,'run')
        with self.assertRaisesRegex(ValueError,'step rate'):
            anatomy.cadence(steps([4,12,21,29,38]),60,'run')

    def test_knee_plane_and_joint_reversal(self):
        rows=gait()['frames']
        for r in rows:
            r['knee_forward']=[[1,0,0],[1,0,0]]
        anatomy.joint_planes(rows)
        rows[0]['knee_forward'][0]=[-1,0,0]
        with self.assertRaisesRegex(ValueError,'backward knee'):
            anatomy.joint_planes(rows)

    def test_gait_rotated_in_world(self):
        t=gait()
        for row in t['frames']:
            for point in [row['root']]+[p for k in anatomy.JOINTS for p in row[k]]:
                point[0],point[2]=-point[2],point[0]
        self.assertEqual(anatomy.check(t,48,dict(samples=[]))['moving_frames'],40)

    def test_no_platform_only_animation_or_one_frame_spike(self):
        q=dict(height=1,action=dict(start=0,peak=4,end=8),
               motion=[dict(frame=i,root=[i,0,0],joints=[[i,.3,0],[i,.5,0]]) for i in range(9)])
        for spike in (0,.08):
            q['motion'][4]['joints'][0][1]=.3+spike
            with self.assertRaises(ValueError):
                character.motion(q,dict(motion='other'),dict(samples=[]),9)

    def test_impact_shared_across_actors(self):
        _,beat,_=swing()
        target=receive()[2][6]
        point=beat['point']
        offset=anatomy.delta(point,target['shoulder'][0])
        for k in anatomy.JOINTS:
            target[k]=[[x+y for x,y in zip(pt,offset)] for pt in target[k]]
        attack=('sword','player',16,'hit',1,point,1)
        victim=('hit','guard',16,'hit',1,target,1)
        p.paired('contact',[victim,attack])
        for j,value in enumerate(('strike','player',17,'block',.1)):
            wrong=list(victim)
            wrong[j]=value
            with self.assertRaisesRegex(ValueError,'unpaired'):
                p.paired('contact',[attack,tuple(wrong)])
        point[0]+=2
        with self.assertRaisesRegex(ValueError,'receiving'):
            p.paired('contact',[victim,attack])

    def test_ballistic_path_and_landing(self):
        rows=[dict(planted=[i<2 or i>10]*2,com=[i*.01,.45+.003*(25-(i-6)**2),0],
                   hip=[[0,.45,0]]*2) for i in range(13)]
        for i,r in enumerate(rows):
            r['hip']=[[0,r['com'][1],z] for z in (.05,-.05)]
            r['foot']=[[0,max(0,r['com'][1]-.45),z] for z in (.05,-.05)]
        spec=dict(gravity=5.4)
        beat=dict(start=0,peak=6)
        p.jump(spec,beat,rows,1,30)
        fake=copy.deepcopy(rows)
        for r in fake:
            r['foot']=rows[0]['foot']
            r['hip']=rows[0]['hip']
        with self.assertRaisesRegex(ValueError,'feet, hips'):
            p.jump(spec,beat,fake,1,30)
        rows[4]['com'][0]+=.05
        with self.assertRaisesRegex(ValueError,'non-ballistic'):
            p.jump(spec,beat,rows,1,30)

    def test_object_reach_and_release(self):
        rows=[dict(wrist=[[x,.5,0]],shoulder=[[0,.6,0]],target=[.35,.5,0])
              for x in [.16,.25,.35,.25,.15]]
        p.reach(dict(side=0),dict(start=0,peak=2),rows,1)
        rows[2]['target'][0]+=.2
        with self.assertRaisesRegex(ValueError,'contact'):
            p.reach(dict(side=0),dict(start=0,peak=2),rows,1)
