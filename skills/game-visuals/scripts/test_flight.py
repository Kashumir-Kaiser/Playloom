"""Physical controls for banked blade contact and unsupported translation."""
import json
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

import anatomy
import flight
import performance
import scene
from test_combat import swing
from test_pair_replay import W, H, FLOOR, draw, project


def deck():
    spec=dict(kind='sword_ride',mode='traction',length=1.4,width=.11,gravity=9.8,friction=.55,
              mount='sword',reference='Measured bank about the longitudinal axis')
    rows=[]
    for i in range(11):
        x=i*.04
        angle=.25*math.sin(math.pi*i/10)
        rows.append(dict(deck=[x,-1,0],forward=[1,0,0],up=[0,math.cos(angle),math.sin(angle)],
                         foot=[[x-.2,-1,0],[x+.2,-1,0]],hip=[[x,-.5,z] for z in (-.05,.05)],
                         com=[x,-.5,0],planted=[True,True]))
    return spec,rows


def launch(mode):
    spec=dict(kind='zero_g',mode=mode,side=0,limb='wrist')
    rows=[]
    x=0
    for i in range(10):
        v=1 if i>=3 or mode=='coast' else 0
        r=dict(com=[x,0,0],hip=[[x,-.05,0]]*2,wrist=[[x,.3,0]]*2,
               planted=[False,False],velocity=[v,0,0],angular_momentum=[0,0,-.3*v])
        if mode!='coast' and i==3:
            r['impulse']=dict(dv=[1,0,0],point=[x,.3,0])
        rows.append(r)
        x+=v/30
    return spec,rows


class Flight(unittest.TestCase):
    def test_support_and_action_have_distinct_cues(self):
        spec=dict(id='cast',kind='cast',mode='stroke',carrier=deck()[0],
                  reference='Gliding cast study from the side',cue='A flash leaves the hand')
        take=dict(hero='hero',actors=dict(hero=dict(motion='biped',actions=[spec])))
        performance.lock(dict(motion='biped',takes=dict(launch=take)))
        beat=dict(id='cast',start=0,peak=6,cue=6,carrier_peak=4,end=10)
        self.assertEqual(performance.timeline([spec],[beat],11),[('cast',0,10)])
        del beat['carrier_peak']
        with self.assertRaisesRegex(ValueError,'carrier'):
            performance.timeline([spec],[beat],11)

    def test_deck_contact_and_bank(self):
        spec,rows=deck()
        flight.check(spec,{},rows,1,30)
        rows[4]['foot'][0][0]+=.03
        with self.assertRaisesRegex(ValueError,'sliding'):
            flight.check(spec,{},rows,1,30)
        rows[4]['foot'][0][0]-=.03
        rows[4]['foot'][0][2]+=.1
        with self.assertRaisesRegex(ValueError,'leave'):
            flight.check(spec,{},rows,1,30)

    def test_consecutive_sword_rides_keep_source_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            spec=deck()[0]
            actions=[dict(spec,id=k) for k in ('out','back')]
            rig=dict(motion='biped',actions=actions)
            plan=dict(motion='biped',takes=dict(ride=dict(hero='rider',actors=dict(rider=rig))))
            performance.lock(plan)
            art=dict(intent=dict(take='ride'),inventory=dict(rider=dict(role='actor'),sword=dict(role='surface')),
                     traces=dict(rider='ride.json'),clip='ride.mkv',build='renderer.py',replay='input.json')
            beats=[dict(id=a['id'],start=i,peak=i+6,end=i+10) for a,i in zip(actions,(0,11))]
            rows=swing('strike','miss')[2]+swing('strike','miss')[2]
            trace=dict(actor='rider',height=1,units_per_world=1,frames=rows,beats=beats,contacts=[])
            camera=dict(samples=[])
            frames=[]
            for i,row in enumerate(rows):
                x=i*.02
                for joint in anatomy.JOINTS:
                    for point in row[joint]:
                        point[0]+=x
                row.update(index=i,root=[x,0,0],head=[x,.92,0],knee_forward=[[1,0,0]]*2,
                           deck=[x,0,0],forward=[1,0,0],up=[0,1,0],com=[x,.5,0])
                pixels=bytearray(W*H)
                draw(pixels,row,245)
                mask=pixels.translate(bytes(int(v==245) for v in range(256)))
                pixels[(FLOOR+1)*W:(FLOOR+4)*W]=bytes([128])*3*W
                frames.append(pixels)
                if i in (0,6,10,17,21):
                    name=f'soles-{i}.bin'
                    (root/name).write_bytes(mask)
                    trace['contacts'].append(dict(index=i,mask=name,soles=list(map(project,row['foot']))))
                    camera['samples'].append(dict(frame=i,hero=row['root'],draws=['rider','sword']))
            (root/art['build']).write_bytes(Path(__file__).read_bytes())
            (root/art['replay']).write_text(json.dumps(beats))
            subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{H}',
                            '-r','30','-i','-','-c:v','ffv1',str(root/art['clip'])],
                           input=b''.join(frames),check=True,timeout=30)
            files={}
            for key in ('build','clip','replay'):
                files[art[key]]=trace[key+'_sha256']=scene.digest(root/art[key])
            count,viewport=scene.media(root/art['clip'],files[art['clip']])
            def inspect():
                (root/art['traces']['rider']).write_text(json.dumps(trace))
                return performance.inspect(plan,art,camera,files,root.joinpath,count,viewport)
            result=inspect()
            self.assertEqual(result['out']['frames'],[0,6,10])
            self.assertEqual(result['back']['frames'],[11,17,21])
            for row in rows[11:]:
                row['deck'][0]+=.02
            with self.assertRaisesRegex(ValueError,'deck slip across beats'):
                inspect()

    def test_thrust_needs_traction_or_binding(self):
        spec,rows=deck()
        for i,r in enumerate(rows):
            for point in (r['deck'],r['com'],*r['foot'],*r['hip']):
                point[0]+=5*(i/30)**2
        with self.assertRaisesRegex(ValueError,'traction'):
            flight.check(spec,{},rows,1,30)
        spec['mode']='bound'
        for r in rows:
            r['field']=[10,0,0]
        flight.check(spec,{},rows,1,30)

    def test_coast_across_actions(self):
        _,rows=launch('coast')
        flight.interval(rows[4],rows[5],1,30)
        rows[5]['velocity'][0]=-1
        with self.assertRaisesRegex(ValueError,'momentum'):
            flight.interval(rows[4],rows[5],1,30)

    def test_no_phantom_braking_or_floor(self):
        spec,rows=launch('coast')
        flight.check(spec,{},rows,1,30)
        rows[3]['planted'][1]=True
        with self.assertRaisesRegex(ValueError,'ungrounded'):
            flight.check(spec,{},rows,1,30)
        rows[3]['planted'][1]=False
        rows[6]['com'][1]-=.01
        with self.assertRaisesRegex(ValueError,'trajectory'):
            flight.check(spec,{},rows,1,30)

    def test_off_center_push_and_rotational_impulse(self):
        spec,rows=launch('push')
        flight.check(spec,{},rows,1,30)
        rows[3]['angular_momentum'][2]=.3
        with self.assertRaisesRegex(ValueError,'angular momentum'):
            flight.check(spec,{},rows,1,30)
        rows[3]['angular_momentum'][2]=-.3
        rows[3]['impulse']['point'][1]=0
        with self.assertRaisesRegex(ValueError,'away from contact'):
            flight.check(spec,{},rows,1,30)
