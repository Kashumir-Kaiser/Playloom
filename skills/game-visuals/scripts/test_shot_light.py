import copy
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zlib

import shot_light as light

W,H=light.W,light.H


def png(path, raw, gray=False):
    channels=1 if gray else 3
    def chunk(tag, data):
        return struct.pack('!I',len(data))+tag+data+struct.pack('!I',zlib.crc32(tag+data))
    stride=W*channels
    data=b''.join(b'\0'+raw[y*stride:(y+1)*stride] for y in range(H))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',W,H,8,0 if gray else 2,0,0,0))
                     +chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b''))


def render(center, mode='local'):
    on,off,ids=bytearray(),bytearray(),bytearray()
    for y in range(H):
        for x in range(W):
            u,v=(x+.5)/W,(y+.5)/H
            code=1 if .20<u<.34 and .30<v<.65 else 2 if .36<u<.53 and .30<v<.65 else 3 if .82<u<.92 and .30<v<.65 else 0
            ids.append(code)
            base=45+(x//6*17+y//6*23)%80
            dist=light.distance(y*W+x,center)
            gain=max(0,1-dist/.4)**1.4*.85
            if mode=='global':
                gain=.35
            if mode=='hero_only' and code!=1:
                gain=0
            for c in (base,base+6,base+12):
                off.append(c)
                on.append(min(255,round(c+80*gain if mode=='overlay' else c*(1+gain))))
    return bytes(on),bytes(off),bytes(ids)


class Lights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.tmp.name)
        cls.data=dict(shots=[dict(id='a',start=0,end=2,camera_mode='locked'),
                             dict(id='b',start=2,end=4,camera_mode='locked')],samples=[])
        cls.art=dict(inventory={'hero':dict(role='actor'),'floor':dict(role='surface')},shot_lights=[])
        cls.data['light_track']=[]
        frames=[]
        for i,center in enumerate(([.25,.48],[.42,.48],[.27,.48],[.44,.48])):
            on,off,ids=render(center)
            png(cls.root/f'on{i}.png',on)
            png(cls.root/f'off{i}.png',off)
            png(cls.root/f'mask{i}.png',ids,True)
            frames.append(on)
            cls.data['light_track'].append(dict(frame=i,center=center,radius=.4,power=1))
            cls.data['samples'].append(dict(frame=i,draws={'hero':[.19,.29,.16,.37],
                                                           'floor':[.35,.29,.19,.37]}))
        for key,fs in [('a',[0,1]),('b',[2,3])]:
            probes=[dict(frame=i,on=f'on{i}.png',off=f'off{i}.png',mask=f'mask{i}.png',
                         light=dict(center=c,radius=.4,power=1))
                    for i,c in ((i,([.25,.48],[.42,.48],[.27,.48],[.44,.48])[i]) for i in fs)]
            cls.art['shot_lights'].append(dict(shot=key,hero='hero',receiver='floor',probes=probes))
        subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24',
                        '-video_size',f'{W}x{H}','-framerate','30','-i','-','-c:v','ffv1',
                        '-pix_fmt','bgr0',str(cls.root/'clip.mkv')],input=b''.join(frames),
                       check=True,capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_dark_intervening_frame_and_substituted_probe(self):
        for val,reason in [(0,'missing local'),(.5,'differs from light')]:
            data=copy.deepcopy(self.data)
            data['light_track'][1]['power']=val
            with self.assertRaisesRegex(ValueError,reason):
                light.check(self.art,data,lambda p:self.root/p,4,self.root/'clip.mkv')

    def test_real_video_each_shot(self):
        result=light.check(self.art,self.data,lambda p:self.root/p,4,self.root/'clip.mkv')
        self.assertEqual(set(result),{'a','b'})

    def test_missing_shot_single_frame_and_reused_probe(self):
        for mode in ('missing','single','reused'):
            art=copy.deepcopy(self.art)
            if mode=='missing':
                art['shot_lights'].pop()
            elif mode=='single':
                art['shot_lights'][1]['probes'].pop()
            else:
                art['shot_lights'][1]['probes'][0]['frame']=0
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                light.check(art,self.data,lambda p:self.root/p,4,self.root/'clip.mkv')

    def test_overlay_missing_receiver_and_wrong_mask(self):
        center=[.25,.48]
        _,off,ids=render(center)
        for mode in ('global','hero_only','overlay'):
            on,_,_=render(center,mode)
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                light.measure(on,off,on,ids,dict(center=center,radius=.4,power=1),
                              self.data['samples'][0]['draws'],'hero','floor')
        on,off,ids=render(center)
        with self.assertRaisesRegex(ValueError,'differs from clip'):
            light.measure(on,off,off,ids,dict(center=center,radius=.4,power=1),
                          self.data['samples'][0]['draws'],'hero','floor')
        draws=dict(hero=[.7,.2,.1,.1],floor=[.35,.29,.19,.37])
        with self.assertRaises(ValueError):
            light.measure(on,off,on,ids,dict(center=center,radius=.4,power=1),draws,'hero','floor')

    def test_stationary_spot_with_moving_surfaces(self):
        center=[.25,.48]
        on,off,ids=render(center)
        settings=dict(center=center,radius=.4,power=1)
        draws=self.data['samples'][0]['draws']
        a=light.measure(on,off,on,ids,settings,draws,'hero','floor')
        moved=bytearray(ids)
        dx=round(W*.08)
        for y in range(H):
            row=ids[y*W:(y+1)*W]
            for x,v in enumerate(row):
                if v in (1,2):
                    moved[y*W+x]=0
            for x,v in enumerate(row):
                if v in (1,2):
                    moved[y*W+x+dx]=v
        shifted={k:[r[0]+dx/W,*r[1:]] for k,r in draws.items()}
        b=light.measure(on,off,on,moved,settings,shifted,'hero','floor')
        self.assertGreater(abs(a['gain']-b['gain']),.015)


if __name__ == '__main__':
    unittest.main()
