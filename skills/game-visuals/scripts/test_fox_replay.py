"""Render a biped sword contact against the native fox rig and inspect the shared event."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import performance
import fox_motion as fox
import anatomy
import scene
from test_combat import swing,receive
from test_fox_motion import hit,paw_strike

W,H=640,320


def project(p):
    x,y,z=p
    return [round(90+190*(.96*x-.28*z)),round(294-190*y)]


def line(pixels,a,b,color,radius):
    x,y=project(a)
    u,v=project(b)
    steps=max(abs(u-x),abs(v-y),1)
    for t in range(steps+1):
        cx=round(x+(u-x)*t/steps)
        cy=round(y+(v-y)*t/steps)
        for yy in range(max(0,cy-radius),min(H,cy+radius+1)):
            for xx in range(max(0,cx-radius),min(W,cx+radius+1)):
                pixels[yy*W+xx]=color


def draw(pixels,r):
    for side in (0,1):
        for a,b in anatomy.SEGMENTS+(('ankle','foot'),('hip','shoulder')):
            line(pixels,r[a][side],r[b][side],245,5)
        line(pixels,r['shoulder'][side],r['head'],245,5)
    line(pixels,r['head'],r['head'],245,13)
    if 'tip' in r:
        line(pixels,r['grip'],r['tip'],245,3)


def replay(root, gap=0, fox_attacks=False):
    if fox_attacks:
        hero,sb,srows=receive()
        animal,rb,rrows=paw_strike()
        hero['direction']=[1,0,0]
        animal['event']=hero['event']
        rrows[6]['events']=[hero['event']]
        # Place the contacted shin at the forepaw's actual point.
        target=rrows[6]['joints']['paw'][0]
        ankle,knee=srows[6]['ankle'][0],srows[6]['knee'][0]
        t=(target[1]-ankle[1])/(knee[1]-ankle[1])
        shin=[a+t*(b-a) for a,b in zip(ankle,knee)]
        shift=[target[0]-shin[0]+gap,0,target[2]-shin[2]]
        def move(p):
            return [x+y for x,y in zip(p,shift)]
        for r in srows:
            r['root']=move(r['root'])
            for k in anatomy.JOINTS:
                r[k]=[move(v) for v in r[k]]
    else:
        hero,sb,srows=swing('sword')
        animal,rb,rrows=hit()
        animal['direction']=[1,0,0]
        animal['event']=hero['event']
        rrows[6]['events']=[hero['event']]
        shift=[sb['point'][0]+rrows[6]['joints']['head'][0]+gap,0,
               sb['point'][2]+rrows[6]['joints']['head'][2]]
        def transform(p):
            return [-p[0]+shift[0],p[1],-p[2]+shift[2]]
        for r in rrows:
            r['root']=transform(r['root'])
            r['com']=transform(r['com'])
            for k in fox.PAIRS+('paw',):
                r['joints'][k]=[transform(v) for v in r['joints'][k]]
            for k in fox.CENTER:
                r['joints'][k]=transform(r['joints'][k])
    actors=dict(hero=dict(motion='biped',actions=[hero]),
                fox=dict(motion='other',rig='Articulated quadruped fox',
                         rig_profile='fox_quadruped',actions=[animal]))
    plan=dict(motion='biped',takes=dict(duel=dict(hero='hero',actors=actors)))
    performance.lock(plan)
    logs={}
    for name,beat,rows in (('hero',sb,srows),('fox',rb,rrows)):
        for k in ('start','load','peak','contact','end'):
            if k in beat:
                beat[k]-=10
        for i,r in enumerate(rows):
            r['index']=i
        logs[name]=dict(actor=name,height=1,units_per_world=1,frames=rows,beats=[beat],contacts=[])
    for r in srows:
        r['knee_forward']=[[1,0,0],[1,0,0]]
        r['head']=[r['shoulder'][0][0],.92,0]
    camera=dict(samples=[])
    frames=[]
    for i in range(len(srows)):
        pixels=bytearray(W*H)
        draw(pixels,srows[i])
        r=rrows[i]
        j=r['joints']
        for a,b in fox.LINKS:
            for s in (0,1):
                line(pixels,fox.link_point(r,a,s),fox.link_point(r,b,s,a),140,4)
        for a,b in fox.SPINE:
            line(pixels,j[a],j[b],140,4)
        line(pixels,fox.center(r,'shoulder'),j['neck'],140,4)
        frames.append(pixels)
        if i in (0,2,6,8,10):
            camera['samples'].append(dict(frame=i,hero=srows[i]['root'],
                roots=dict(fox=r['root']),draws=dict(hero=[0,0,1,1],fox=[0,0,1,1])))
            for name,color in (('hero',245),('fox',140)):
                mask=pixels.translate(bytes(int(p==color) for p in range(256)))
                path=f'{name}-{i}.bin'
                (root/path).write_bytes(mask)
                if name=='fox':
                    pts=list(map(project,fox.paws(r)))
                    logs[name]['contacts'].append(dict(index=i,mask=path,paws=pts))
                else:
                    logs[name]['contacts'].append(dict(index=i,mask=path,
                        soles=list(map(project,srows[i]['foot']))))
    art=dict(intent=dict(take='duel'),inventory={k:dict(role='actor') for k in actors},
             traces={k:k+'.json' for k in actors},clip='duel.mkv',build='renderer.py',replay='replay.json')
    (root/'renderer.py').write_bytes(Path(__file__).read_bytes())
    (root/'replay.json').write_text(json.dumps(dict(gap=gap)))
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{H}',
                    '-r','30','-i','-','-c:v','ffv1','-pix_fmt','yuv444p',str(root/art['clip'])],
                   input=b''.join(frames),check=True,timeout=30)
    files={}
    def bind(name):
        path=root/name
        files[name]=scene.digest(path)
        return path
    for name,log in logs.items():
        for k in ('build','clip','replay'):
            bind(art[k])
            log[k+'_sha256']=files[art[k]]
        (root/art['traces'][name]).write_text(json.dumps(log))
    count,viewport=scene.media(bind(art['clip']),files[art['clip']])
    return performance.inspect(plan,art,camera,files,bind,count,viewport)


class FoxReplay(unittest.TestCase):
    def test_rendered_biped_fox_contact(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(set(replay(Path(tmp))),{'swing','recoil'})
            with self.assertRaisesRegex(ValueError,'receiving fox'):
                replay(Path(tmp),gap=.5)

    def test_rendered_fox_attack_on_biped(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(set(replay(Path(tmp),fox_attacks=True)),{'swipe','response'})
            with self.assertRaisesRegex(ValueError,'receiving actor'):
                replay(Path(tmp),gap=.5,fox_attacks=True)


if __name__=='__main__':
    unittest.main()
