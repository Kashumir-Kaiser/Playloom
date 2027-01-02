"""Replay a stationary singer through the camera, codec, contact and gesture checks."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import art_gate
import performance
import scene
from test_gesture import trace

W, H, SCALE = 192, 448, 400
FLOOR = (H + SCALE)//2


def project(point):
    x,y,z = point
    return [round(W/2 + SCALE*(.8*x-.6*z)), round(FLOOR-SCALE*y)]


def render(row):
    pixels = bytearray(W*H)

    def line(a, b, radius, gray):
        x,y = project(a)
        u,v = project(b)
        steps = max(abs(u-x), abs(v-y), 1)
        brush = bytes([gray])*(2*radius+1)
        for i in range(steps+1):
            left = round(x+(u-x)*i/steps)-radius
            center = round(y+(v-y)*i/steps)
            for j in range(center-radius, min(FLOOR,center+radius)+1):
                start = j*W+left
                pixels[start:start+len(brush)] = brush

    line([0,.48,0], [0,.75,0], 25, 134)
    line([0,.75,0], row['head'], 10, 210)
    line(row['head'], row['head'], 32, 248)
    for side in (0,1):
        for a,b in [('hip','knee'),('knee','ankle'),('ankle','foot'),
                    ('shoulder','elbow'),('elbow','wrist'),('wrist','palm')]:
            line(row[a][side], row[b][side], 8, 175+50*side)
    # Only the aperture changes. Even the smallest opening remains inside the actor mask.
    (x,top), (_,bottom) = map(project, row['mouth'])
    for y in range(top,bottom):
        pixels[y*W+x-8:y*W+x+8] = bytes([8])*16
    mask = pixels.translate(b'\x00'+b'\x01'*255)
    pixels[(FLOOR+1)*W:] = bytes([48])*((H-FLOOR-1)*W)
    return pixels, mask


def encode(path, frames):
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray',
                    '-s',f'{W}x{H}','-r','30','-i','-','-c:v','ffv1','-pix_fmt','yuv444p',str(path)],
                   input=b''.join(frames), check=True, timeout=30)


class PoseReplay(unittest.TestCase):
    def test_fixed_camera_chant(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        spec, beat, rows = trace('chant', channel='mouth', steps=8)
        beat.update(start=0, peak=8, cue=8, end=16)
        spec['cue'] = 'The lips narrow on the middle consonant'
        rig = dict(motion='biped', actions=[spec])
        plan = dict(motion='biped', takes=dict(verse=dict(hero='singer', actors=dict(singer=rig))))
        performance.lock(plan)
        intent = dict(format='2d', kind='2d', style='ink', view='side', projection='orthographic', take='verse')
        art = dict(intent=intent, inventory=dict(singer=dict(role='actor')), traces=dict(singer='trace.json'),
                   clip='verse.mkv', camera='camera.json', build='renderer.py', replay='verse.json')
        data = dict(format='2d', projection='orthographic', actor='vector', world='layers', samples=[])
        log = dict(actor='singer', height=1, units_per_world=1, frames=rows, beats=[beat], contacts=[])
        frames = []
        for i,row in enumerate(rows):
            row.update(index=i, root=[0,0,0], head=[0,.92,0], planted=[True,True],
                       knee_forward=[[1,0,0],[1,0,0]], knee=[[.03,.26,z] for z in (.08,-.08)],
                       ankle=[[0,.045,z] for z in (.09,-.09)], foot=[[.03,0,z] for z in (.09,-.09)])
            pixels, mask = render(row)
            frames.append(pixels)
            if i in (0,8,16):
                name = f'soles-{i}.bin'
                (root/name).write_bytes(mask)
                log['contacts'].append(dict(index=i, mask=name, soles=list(map(project,row['foot']))))
                xs = [k%W for k,on in enumerate(mask) if on]
                top, bottom = mask.find(1)//W, mask.rfind(1)//W
                bounds = [min(xs)/W, top/H, (max(xs)-min(xs)+1)/W, (bottom-top+1)/H]
                data['samples'].append(dict(frame=i, hero=row['root'], camera=[.6,.5,.8],
                                            near_px=SCALE, far_px=SCALE, draws=dict(singer=bounds)))
        (root/art['build']).write_bytes(Path(__file__).read_bytes())
        (root/art['replay']).write_text(json.dumps(dict(take='verse', beats=[beat])))
        (root/art['camera']).write_text(json.dumps(data))
        encode(root/art['clip'], frames)
        files = {}

        def bind(name):
            path = art_gate.local(root,name)
            files[name] = art_gate.digest(path)
            return path

        def inspect():
            (root/art['traces']['singer']).write_text(json.dumps(log))
            camera = scene.read(bind(art['camera']))
            art_gate.camera(intent, camera, articulated=True)
            count, viewport = scene.media(bind(art['clip']), files[art['clip']])
            return performance.inspect(plan, art, camera, files, bind, count, viewport)

        for key in ('build','clip','replay'):
            bind(art[key])
            log[key+'_sha256'] = files[art[key]]
        self.assertEqual(inspect(), dict(bell=dict(actor='singer', kind='chant', frames=[0,8,16])))
        del beat['cue']
        with self.assertRaisesRegex(ValueError, 'absent action marker'):
            inspect()
        beat['cue'] = 8
        log['clip_sha256'] = files[art['replay']]
        with self.assertRaisesRegex(ValueError, 'footage'):
            inspect()
        encode(root/art['clip'], [frames[0]]*len(rows))
        log['clip_sha256'] = art_gate.digest(root/art['clip'])
        with self.assertRaisesRegex(ValueError, 'frozen'):
            inspect()
