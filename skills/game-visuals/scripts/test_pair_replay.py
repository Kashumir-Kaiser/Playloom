"""Render two independent rigs and replay a shared event, including a false hit."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import anatomy
import art_gate
import performance
import scene
from test_combat import link, receive, swing

W, H, SCALE, FLOOR = 320, 288, 250, 270
COLORS = {'receiver':140, 'sender':245}


def project(p):
    x,y,z = p
    return [round(48+SCALE*(.96*x-.28*z)), round(FLOOR-SCALE*y)]


def draw(pixels, row, color):
    def line(a, b, radius):
        x,y = project(a)
        u,v = project(b)
        steps = max(abs(u-x),abs(v-y),1)
        brush = bytes([color])*(2*radius+1)
        for i in range(steps+1):
            left = round(x+(u-x)*i/steps)-radius
            cy = round(y+(v-y)*i/steps)
            for j in range(cy-radius,min(FLOOR,cy+radius)+1):
                k = j*W+left
                pixels[k:k+len(brush)] = brush
    for side in (0,1):
        for a,b in anatomy.SEGMENTS+(('ankle','foot'),('hip','shoulder')):
            line(row[a][side],row[b][side],8 if a=='hip' and b=='shoulder' else 4)
        line(row['shoulder'][side],row['head'],5)
    line(row['head'],row['head'],18)


def replay(root, gap=0):
    pair = {'sender':swing('strike'), 'receiver':receive()}
    actors = {k:dict(motion='biped',actions=[s]) for k,(s,_,_) in pair.items()}
    plan = dict(motion='biped',takes=dict(spar=dict(hero='sender',actors=actors)))
    performance.lock(plan)
    intent = dict(format='2d',kind='2d',style='ink',view='side',projection='orthographic',take='spar')
    art = dict(intent=intent,inventory={k:dict(role='actor') for k in pair},
               traces={k:k+'.json' for k in pair},clip='spar.mkv',build='renderer.py',replay='spar.json')
    camera = dict(format='2d',projection='orthographic',actor='vector',world='layers',samples=[])
    logs = {}
    for name,(_,beat,rows) in pair.items():
        for key in ('start','load','contact','peak','end'):
            if key in beat:
                beat[key] -= 10
        logs[name] = dict(actor=name,height=1,units_per_world=1,frames=rows,beats=[beat],contacts=[])
        for i,r in enumerate(rows):
            r.update(index=i,knee_forward=[[1,0,0],[1,0,0]])
            if name == 'receiver':
                # Face the sender. Preserve the measured shoulder response with a resting guard.
                x = .34+gap
                r.update(root=[x,0,0],knee_forward=[[-1,0,0],[-1,0,0]])
                for side in (0,1):
                    for key in ('hip','knee','ankle','foot'):
                        r[key][side][0] = x-r[key][side][0]
                    r['shoulder'][side][0] += x
                    r['elbow'][side] = link(r['shoulder'][side],.17,-1.1)
                    r['wrist'][side] = link(r['elbow'][side],.15,-2.3)
            r['head'] = [r['shoulder'][0][0],.92,0]

    frames = []
    for i in range(len(logs['sender']['frames'])):
        pixels = bytearray(W*H)
        poses = {k:logs[k]['frames'][i] for k in pair}
        for name,color in COLORS.items():
            draw(pixels,poses[name],color)
        frames.append(pixels)
        if i in (0,2,6,8,10):
            sample = dict(frame=i,hero=poses['sender']['root'],roots=dict(receiver=poses['receiver']['root']),
                          camera=[.28,.5,.96],near_px=SCALE,far_px=SCALE,draws={})
            camera['samples'].append(sample)
            for name,color in COLORS.items():
                # Derive visible masks after occlusion, from the actual frame sent to FFmpeg.
                mask = pixels.translate(bytes(int(p==color) for p in range(256)))
                path = f'{name}-{i}.bin'
                (root/path).write_bytes(mask)
                soles = list(map(project,poses[name]['foot']))
                logs[name]['contacts'].append(dict(index=i,mask=path,soles=soles))
                xs = [j%W for j,on in enumerate(mask) if on]
                top,bottom = mask.find(1)//W,mask.rfind(1)//W
                sample['draws'][name] = [min(xs)/W,top/H,(max(xs)-min(xs)+1)/W,(bottom-top+1)/H]

    (root/art['build']).write_bytes(Path(__file__).read_bytes())
    (root/art['replay']).write_text(json.dumps(dict(take='spar',gap=gap)))
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{H}',
                    '-r','30','-i','-','-c:v','ffv1','-pix_fmt','yuv444p',str(root/art['clip'])],
                   input=b''.join(frames),check=True,timeout=30)
    files = {}
    def bind(name):
        path = art_gate.local(root,name)
        files[name] = art_gate.digest(path)
        return path
    for name,log in logs.items():
        for key in ('build','clip','replay'):
            bind(art[key])
            log[key+'_sha256'] = files[art[key]]
        (root/art['traces'][name]).write_text(json.dumps(log))
    art_gate.camera(intent,camera,articulated=True)
    count,viewport = scene.media(bind(art['clip']),files[art['clip']])
    return performance.inspect(plan,art,camera,files,bind,count,viewport)


class PairReplay(unittest.TestCase):
    def test_shared_event_requires_spatial_contact(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(replay(Path(tmp)),dict(
                swing=dict(actor='sender',kind='strike',frames=[0,2,6,10]),
                response=dict(actor='receiver',kind='hit',frames=[0,6,8,10])))
            with self.assertRaisesRegex(ValueError,'contact misses the receiving actor'):
                replay(Path(tmp),gap=.4)
