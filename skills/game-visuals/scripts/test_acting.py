import math
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import acting


class ActingTests(unittest.TestCase):
    def test_held_pose_cannot_cut_straight_to_travel(self):
        def action(i,kind,**extra):
            return dict(id=str(i),kind=kind,start=i*8,peak=i*8+4,end=i*8+7,
                        reference='Footage of a meditation exit',**extra)
        seq=[action(0,'hold',channel='neck'),action(1,'reach'),action(2,'travel')]
        rig=dict(rig='biped',links=[['hip','neck'],['neck','nose']],
                 front='nose',back='neck',actions=seq)
        plan=dict(actors={'hero':rig},props={})
        with self.assertRaisesRegex(ValueError,'orient'):
            acting.lock(plan)
        seq[1]=action(1,'turn',cue='trail',cue_frame=5)
        acting.lock(plan)

    def test_fx_cannot_create_actor_pose_change(self):
        a=np.zeros((20,20,3),dtype=np.uint8)
        b=a.copy()
        a[5:15,5:15]=[240,80,30]
        b[5:15,5:15]=[240,80,30]
        b[0:3,0:3]=[0,255,255]
        pal=acting.colors(['#F0501E'])
        bounds=[0,0,1,1]
        sa=acting.silhouette(a,[10,10],10,pal,bounds)
        sb=acting.silhouette(b,[10,10],10,pal,bounds)
        self.assertEqual(acting.pose_difference(sa,sb),0)
        b[5:15,12:18]=[240,80,30]
        self.assertGreater(acting.pose_difference(sa,acting.silhouette(b,[10,10],10,pal,bounds)),.012)

    def test_quad_persistent_foot_ownership(self):
        feet=['lf','rf','lh','rh']
        rows=[]
        for i in range(8):
            root=[i*.1,0,0]
            joints={f:[0 if i<3 else (i-2)*.1,j*.1,0] for j,f in enumerate(feet)}
            rows.append(dict(world_root=root,world_joints=joints,planted={f:i<3 for f in feet}))
        acting.quad_contacts(rows,feet)
        rows[2]['world_joints']['lf'][0]+=.3
        with self.assertRaisesRegex(ValueError,'sliding'):
            acting.quad_contacts(rows,feet)

    def test_lock_requires_world_cue_and_named_hold_channel(self):
        rig=dict(rig='other',links=[['back','front'],['front','tip']],front='front',back='back',
                 actions=[dict(id='turn',kind='turn',start=0,peak=3,end=6,
                               reference='A rehearsal of the head turn')])
        plan=dict(actors={'beast':rig},props={})
        with self.assertRaisesRegex(ValueError,'world cue'):
            acting.lock(plan)
        rig['actions'][0].update(cue='bell',cue_frame=0)
        acting.lock(plan)
        rig['actions'][0].update(kind='hold')
        with self.assertRaisesRegex(ValueError,'hold landmark'):
            acting.lock(plan)

    def test_articulated_take_and_frozen_control(self):
        import json
        import subprocess
        from scene import digest
        self.assertTrue(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def write_clip(frozen):
                frames=[]
                for i in range(9):
                    t=(1-math.cos(math.pi*i/4))/2
                    x,y=round(23-5*t),round(39-13*t)
                    img=Image.new('RGB',(80,80))
                    draw=ImageDraw.Draw(img)
                    if frozen: x,y=23,39
                    draw.line([(40,40),(40,29),(x,y)],fill=(240,80,30),width=5)
                    draw.ellipse((36,24,44,32),fill=(240,80,30))
                    frames.append(img.tobytes())
                subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24',
                                '-video_size','80x80','-framerate','12','-i','-','-c:v','ffv1',str(root/'clip.mkv')],
                               input=b''.join(frames),check=True)
            write_clip(False)
            (root/'build').write_text('build')
            (root/'replay').write_text('replay')
            art=dict(build='build',clip='clip.mkv',replay='replay',acting='acting.json',
                     intent={'take':'take'},inventory={'beast':{'role':'actor'}})
            plan=dict(actors={'beast':dict(rig='other',links=[['back','front'],['front','tip']],
                front='front',back='back',actions=[dict(id='wave',kind='gesture',start=0,peak=4,end=8,
                reference='A rehearsal of the raised forelimb')])},props={})
            rows=[]
            for i in range(9):
                t=(1-math.cos(math.pi*i/4))/2
                angle=math.pi*(.8+.4*t)
                rows.append(dict(frame=i,root=[40,40],world_root=[0,0,0],
                    joints={'back':[40,40],'front':[40,29],'tip':[round(23-5*t),round(39-13*t)]},
                    world_joints={'back':[0,0,0],'front':[0,1,0],
                                  'tip':[math.cos(angle),1+math.sin(angle),0]}))
            def save():
                ev={k+'_sha256':digest(root/art[k]) for k in ('build','clip','replay')}
                ev.update(actors={'beast':dict(palette=['#F0501E'],frames=rows)},props={},cues={})
                (root/'acting.json').write_text(json.dumps(ev))
            book={'acting':plan,'spatial':{'takes':{'take':{'hero':'beast'}}}}
            data={'samples':[dict(frame=i,hero=[0,0,0],draws={'beast':[.1,.1,.8,.8]}) for i in range(9)]}
            save()
            self.assertEqual(acting.check(art,data,book,9,lambda p:root/p)['wave']['kind'],'gesture')
            write_clip(True)
            save()
            with self.assertRaises(ValueError):
                acting.check(art,data,book,9,lambda p:root/p)


if __name__=='__main__':
    unittest.main()
