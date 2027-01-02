"""Native quadruped fixtures with fixed-length links and explicit failure controls."""
import copy
import math
import unittest

import fox_motion as f
import performance as p


def rotate(v,origin,q):
    x,y,z=f.sub(v,origin)
    return [origin[0]+x*math.cos(q)-y*math.sin(q),
            origin[1]+x*math.sin(q)+y*math.cos(q),origin[2]+z]


def base(i):
    j={k:[] for k in f.PAIRS}
    for z in (.13,-.13):
        for k,x,y in (('shoulder',.23,.53),('elbow',.18,.33),('wrist',.23,.10),
                      ('hip',-.24,.51),('knee',-.15,.30),('hock',-.26,.11)):
            j[k].append([x,y,z])
    j['paw']=[[x,0,z] for x in (.23,-.26) for z in (.13,-.13)]
    j.update(neck=[.33,.65,0],head=[.47,.70,0],muzzle=[.64,.66,0],
             tail_base=[-.24,.51,0],tail_mid=[-.52,.39,0],tail_tip=[-.72,.24,0])
    return dict(index=i,root=[-.24,.51,0],com=[0,.52,0],joints=j,planted=[True]*4)


def paw_strike():
    spec=dict(id='swipe',kind='strike',limb='paw',side=0,outcome='hit',event='e',
              reference='Fox rehearsal at frame 16, forepaw sweeps forward')
    beat=dict(id='swipe',start=10,load=12,peak=16,contact=16,end=20)
    rows=[]
    for i,q in enumerate((0,-.13,-.4,-.18,.08,.38,.75,.90,.58,.29,.10),10):
        r=base(i)
        j=r['joints']
        origin=j['shoulder'][0]
        for k in ('elbow','wrist'):
            j[k][0]=rotate(j[k][0],origin,q)
        j['paw'][0]=rotate(j['paw'][0],origin,q)
        r['planted'][0]=q==0
        rows.append(r)
    support=[v for n,v in enumerate(f.paws(rows[6])) if rows[6]['planted'][n]]
    basepoint=[sum(v[k] for v in support)/len(support) for k in range(3)]
    lateral=f.sub(basepoint,f.paws(rows[6])[0])
    lateral[1]=0
    d=f.unit(lateral)
    for r,q in zip(rows,(0,0,0,.005,.01,.02,.03,.03,.02,.01,0)):
        r['com']=[q*d[0],.52,q*d[2]]
    rows[6]['events']=['e']
    beat['point']=f.paws(rows[6])[0][:]
    return spec,beat,rows


def hit():
    spec=dict(id='recoil',kind='hit',outcome='hit',event='e',direction=[-1,0,0],
              reference='Fox rehearsal at frame 16, shoulders yield backward')
    beat=dict(id='recoil',start=10,contact=16,peak=18,end=20)
    rows=[]
    for i,q in enumerate((0,0,0,0,0,0,0,.22,.45,.28,.06),10):
        r=base(i)
        j=r['joints']
        origin=j['tail_base']
        for k in ('shoulder','elbow','wrist'):
            j[k]=[rotate(v,origin,q) for v in j[k]]
        for n in (0,1):
            j['paw'][n]=rotate(j['paw'][n],origin,q)
            r['planted'][n]=q==0
        for k in ('neck','head','muzzle'):
            j[k]=rotate(j[k],origin,q)
        r['com']=rotate(r['com'],origin,q)
        rows.append(r)
    rows[6]['events']=['e']
    return spec,beat,rows


def bite():
    spec=dict(id='bite',kind='strike',limb='bite',outcome='hit',event='bite-event',
              reference='Fox rehearsal, jaw extends at frame 16')
    beat=dict(id='bite',start=10,load=12,peak=16,contact=16,end=20)
    rows=[]
    for i,q in enumerate((0,.1,.25,.1,-.05,-.2,-.4,-.45,-.28,-.13,-.05),10):
        r=base(i)
        j=r['joints']
        for k in ('neck','head','muzzle'):
            j[k]=rotate(j[k],j['tail_base'],q)
        r['com'][0]+=-q*.08
        rows.append(r)
    rows[6]['events']=['bite-event']
    beat['point']=rows[6]['joints']['muzzle'][:]
    return spec,beat,rows


def full_trace(rows):
    frames=copy.deepcopy(rows)
    for i,r in enumerate(frames):
        r['index']=i
    return dict(height=1,units_per_world=1,frames=frames)


def defeat():
    spec=dict(id='fall',kind='defeat',direction=[0,0,1],
              reference='Fox collapse rehearsal at frame 18, rolls onto its flank')
    beat=dict(id='fall',start=10,peak=18,end=20)
    rows=[]
    for i,q in enumerate((0,.12,.30,.50,.72,.94,1.15,1.38,math.pi/2,math.pi/2,math.pi/2),10):
        r=base(i)
        j=r['joints']
        # Bend the free foreleg and hind leg before rolling the whole body.
        for pivot,keys,paw in (('elbow',('wrist',),1),('knee',('hock',),3)):
            origin=j[pivot][1]
            for k in keys:
                j[k][1]=rotate(j[k][1],origin,q*.35)
            j['paw'][paw]=rotate(j['paw'][paw],origin,q*.35)
        def roll(v):
            x,y,z=v
            return [x,y*math.cos(q)-z*math.sin(q)+.13*math.sin(q),
                    y*math.sin(q)+z*math.cos(q)+.13*(1-math.cos(q))]
        for k in f.PAIRS+('paw',):
            j[k]=[roll(v) for v in j[k]]
        for k in f.CENTER:
            j[k]=roll(j[k])
        r['root']=roll(r['root'])
        r['com']=roll(r['com'])
        r['planted']=[True,False,True,False]
        if i>=18:
            x,y,z=j['hip'][0]
            r['body_contact']=dict(joint='hip',point=[x,0,z])
        rows.append(r)
    return spec,beat,rows


def recovery():
    _,_,rows=hit()
    rows[-2:]=[base(19),base(20)]
    spec=dict(id='recover',kind='recover',reference='Fox rehearsal, settles after recoil')
    beat=dict(id='recover',start=10,peak=18,end=20)
    return spec,beat,rows


class FoxMotion(unittest.TestCase):
    def test_native_paw_strike_and_hit(self):
        for spec,b,rows in (paw_strike(),bite(),hit()):
            f.check(spec,b,rows,1,30)
            trace=full_trace(rows)
            f.validate(trace,len(rows),dict(samples=[]),30,[(spec['kind'],0,len(rows)-1)])

    def test_strike_rejects_rigid_motion_contact_and_balance(self):
        spec,b,rows=paw_strike()
        bad=copy.deepcopy(rows)
        for r in bad:
            r['joints']=copy.deepcopy(rows[0]['joints'])
        with self.assertRaisesRegex(ValueError,'linked articulation'):
            f.check(spec,b,bad,1,30)
        bad=copy.deepcopy(rows)
        bad[6]['planted'][0]=True
        with self.assertRaisesRegex(ValueError,'planted'):
            f.check(spec,b,bad,1,30)
        bad=copy.deepcopy(rows)
        for r in bad:
            r['com']=[0,.52,0]
        with self.assertRaisesRegex(ValueError,'weight transfer'):
            f.check(spec,b,bad,1,30)
        with self.assertRaisesRegex(ValueError,'striking surface'):
            f.check(spec,dict(b,point=[5,0,0]),rows,1,30)
        rows[6]['events']=['e','e']
        with self.assertRaisesRegex(ValueError,'exactly once'):
            f.check(spec,b,rows,1,30)

    def test_hit_rejects_wrong_impulse_and_fake_recovery(self):
        spec,b,rows=hit()
        with self.assertRaisesRegex(ValueError,'directional recoil'):
            f.check(dict(spec,direction=[1,0,0]),b,rows,1,30)
        rows[-1]['joints']=copy.deepcopy(rows[8]['joints'])
        with self.assertRaisesRegex(ValueError,'directional recoil'):
            f.check(spec,b,rows,1,30)

    def test_final_hit_can_hold_into_collapse(self):
        spec,b,rows=hit()
        for i in (9,10):
            rows[i]=copy.deepcopy(rows[8])
            rows[i]['index']=10+i
        f.check(spec,b,rows,1,30,into_defeat=True)
        with self.assertRaisesRegex(ValueError,'directional recoil'):
            f.check(spec,b,rows,1,30)

    def test_skeleton_and_plants_are_not_optional(self):
        _,_,rows=paw_strike()
        trace=full_trace(rows)
        spans=[('strike',0,len(rows)-1)]
        trace['frames'][3]['joints']['knee'][0][1]+=.2
        with self.assertRaisesRegex(ValueError,'link changes'):
            f.validate(trace,len(rows),dict(samples=[]),30,spans)
        _,_,rows=paw_strike()
        trace=full_trace(rows)
        trace['frames'][3]['joints']['paw'][3][0]+=.03
        with self.assertRaisesRegex(ValueError,'paw slides'):
            f.validate(trace,len(rows),dict(samples=[]),30,spans)

    def test_lock_multiple_actions_and_terminal_defeat(self):
        strike,_,_=paw_strike()
        response,_,_=hit()
        rig=dict(motion='other',rig='Fox quadruped with articulated forepaws',
                 rig_profile='fox_quadruped',actions=[strike,response,
                 dict(id='fall',kind='defeat',direction=[-1,0,0],
                      reference='Fox collapse rehearsal at frame 25')])
        plan=dict(motion='other',takes=dict(duel=dict(hero='fox',actors=dict(fox=rig))))
        p.lock(plan)
        rig['actions'][-1]['direction']=[1,0,0]
        with self.assertRaisesRegex(ValueError,'final directed hit'):
            p.lock(plan)
        rig['actions'][-1]['direction']=[-1,0,0]
        del rig['rig_profile']
        with self.assertRaisesRegex(ValueError,'body plan'):
            p.lock(plan)

    def test_fox_receiver_contact_uses_its_actual_segments(self):
        _,_,rows=hit()
        receiver=rows[6]
        pt=f.point(receiver,'head')
        attack=('sword','hero',16,'hit',1,pt,1)
        target=('hit','fox',16,'hit',1,receiver,1)
        p.paired('e',[attack,target])
        with self.assertRaisesRegex(ValueError,'receiving fox'):
            p.paired('e',[('sword','hero',16,'hit',1,[8,8,8],1),target])

    def test_defeat_roll_and_recovery(self):
        spec,b,rows=defeat()
        f.check(spec,b,rows,1,30)
        trace=full_trace(rows)
        f.validate(trace,len(rows),dict(samples=[]),30,[('defeat',0,len(rows)-1)])
        rows[-1].pop('body_contact')
        with self.assertRaisesRegex(ValueError,'sustained body contact'):
            f.check(spec,b,rows,1,30)
        spec,b,rows=defeat()
        with self.assertRaisesRegex(ValueError,'directed loss'):
            f.check(dict(spec,direction=[0,0,-1]),b,rows,1,30)
        spec,b,rows=recovery()
        rows[6].pop('events')
        f.check(spec,b,rows,1,30)
        for r in rows:
            r['planted']=[True]*4
            r['joints']=base(0)['joints']
        with self.assertRaisesRegex(ValueError,'measured settle'):
            f.check(spec,b,rows,1,30)


if __name__=='__main__':
    unittest.main()
