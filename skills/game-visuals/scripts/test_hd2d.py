"""Regression tests for layered pixel art and localized light evidence."""
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib

import hd2d
import board
import scene


def settings(**updates):
    value = dict(frame=1, pixel_sampling='nearest', light_before=.1, light_after=1,
                 regions=dict(hero=[.05,.2,.25,.5], receiver=[.4,.2,.25,.5],
                              control=[.75,.2,.2,.5]))
    value.update(updates)
    return value


def write_png(path, pixels):
    def chunk(kind, data):
        return struct.pack('!I', len(data)) + kind + data + struct.pack('!I', zlib.crc32(kind+data))
    rows = b''.join(b'\0' + pixels[y*960:(y+1)*960] for y in range(180))
    path.write_bytes(b'\x89PNG\r\n\x1a\n' +
                     chunk(b'IHDR', struct.pack('!2I5B', 320,180,8,2,0,0,0)) +
                     chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def image(mode):
    data = bytearray()
    for y in range(180):
        for x in range(320):
            # Pixel blocks give both surfaces visible texture.
            v = 45 + ((x//4*17 + y//4*23) % 85)
            lit = 16 <= x < 96 or 128 <= x < 208
            if mode == 'hero_only':
                lit = 16 <= x < 96
            if mode == 'global':
                lit = True
            for c in (v, v+8, v+16):
                d = (20 if mode == 'overlay' else round(c*.3)) if lit and 36 <= y < 126 else 0
                if mode == 'global':
                    d = round(c*.3)
                if mode == 'off':
                    d = 0
                data.append(c+d)
    return bytes(data)


def video(path, frames):
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24',
                    '-video_size','320x180','-framerate','30','-i','-',
                    '-c:v','ffv1','-pix_fmt','bgr0',str(path)],
                   input=b''.join(frames), check=True, capture_output=True)


class HD2D(unittest.TestCase):
    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_board_from_real_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            write_png(root/'key.png',image('on'))
            video(root/'demo.mkv',[image('off'),image('on')])
            result=dict(visible={'hero<1>':{1:[.1,.2,.3,.4]}},snapshot='review-fixture',
                        reference='key.png',clip='demo.mkv')
            out=root/'compare.html'
            board.write(out,root,result)
            self.assertEqual(out.read_text().count('data:image/png'),2)
            self.assertIn('hero&lt;1&gt;',out.read_text())
            with self.assertRaises(FileExistsError):
                board.write(out,root,result)

    def test_direction(self):
        for spelling in ('HD2D','HD 2D','hd-2d','HD‑2D'):
            self.assertEqual(hd2d.direction(spelling), hd2d.PROFILE)
        self.assertEqual(hd2d.direction('2.5D'), '2.5d')

    def test_lit_regions_must_belong_to_different_scene_layers(self):
        art = dict(build='game',intent=dict(view='side'),assets=['sprite','tiles'],
                   inventory=dict(hero=dict(role='actor',layer=2,sources=['game','sprite']),
                                  floor=dict(role='surface',layer=1,sources=['tiles']),
                                  hill=dict(role='scenery',layer=0,sources=['tiles'])))
        row=dict(frame=1,draws=dict(hero=[.05,.2,.25,.5],floor=[.4,.2,.25,.5],hill=[0,0,1,.2]))
        data=dict(format='hd-2d',hd2d=settings(),world='layers',samples=[row])
        scene.inventory(art,data,set())
        art['inventory']['hill']['layer']=1
        with self.assertRaisesRegex(ValueError,'separate distant scenery'):
            scene.inventory(art,data,set())
        art['inventory']['hill']['layer']=0
        row['draws']['hero']=[.3,.1,.1,.3]
        with self.assertRaisesRegex(ValueError,'misses hero'):
            scene.inventory(art,data,set())

    def test_validation(self):
        samples = [dict(frame=0,light=.1),dict(frame=1,light=1),dict(frame=2,light=1)]
        hd2d.validate(settings(), samples)
        for updates in (dict(frame=True),dict(frame=3),dict(pixel_sampling='linear'),
                        dict(light_before=float('nan')),dict(light_after=.1),
                        dict(light_after=2),dict(regions={}),
                        dict(regions=dict(hero=[0,0,1,1],receiver=[0,0,.2,.2],control=[.8,.8,.2,.2])),
                        dict(regions=dict(hero=[0,0,.01,.01],receiver=[.4,.2,.25,.5],control=[.75,.2,.2,.5]))):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                hd2d.validate(settings(**updates), samples)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_decoded_local_light(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for mode in ('on','off','global','overlay','hero_only'):
                write_png(root/(mode+'.png'), image(mode))
            clip = root/'clip.mkv'
            video(clip, [image('off'),image('on'),image('on')])
            hd2d.compare(clip, root/'on.png', root/'off.png', settings())
            for on, off, frame in [('on','on',1),('off','on',1),('on','off',0),
                                   ('on','off',99),('global','off',1),
                                   ('overlay','off',1),('hero_only','off',1)]:
                # For negative cases use a matching video when testing the effect itself.
                with self.subTest(on=on,off=off,frame=frame), self.assertRaises(ValueError):
                    candidate = clip
                    if on in ('global','overlay','hero_only'):
                        candidate = root/(on+'.mkv')
                        video(candidate, [image('off'),image(on)])
                    hd2d.compare(candidate, root/(on+'.png'), root/(off+'.png'), settings(frame=frame))

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_local_video_mismatch_and_blank(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            on, off, blank = [root/(n+'.png') for n in ('on','off','blank')]
            write_png(on, image('on'))
            write_png(off, image('off'))
            write_png(blank, bytes(320*180*3))
            # Corrupt only the hero area in the presented video.
            corrupted = bytearray(image('on'))
            original = image('off')
            for y in range(36,126):
                start, end = (y*320+16)*3, (y*320+96)*3
                corrupted[start:end] = original[start:end]
            clip = root/'clip.mkv'
            video(clip, [image('off'), bytes(corrupted)])
            for a,b in ((on,off),(on,blank),(blank,off)):
                with self.subTest(a=a,b=b), self.assertRaises(ValueError):
                    hd2d.compare(clip,a,b,settings())


if __name__ == '__main__':
    unittest.main()
