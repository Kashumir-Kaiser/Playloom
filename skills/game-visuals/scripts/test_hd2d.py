"""The HD-2D rendering contract is independent of the plain hybrid option."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import art_gate
import hd2d


def settings(**updates):
    return dict(dict(frame=60,pixel_sampling='nearest',focus_depth=12,subject_blur_px=0,
                     near_blur_px=4,far_blur_px=2,bloom_radius_px=3,light_before=.1,light_after=1),
                **updates)


class HD2D(unittest.TestCase):
    def setUp(self):
        self.plain = dict(kind='2.5d',format='2.5d',view='oblique',
                          projection='perspective',style='pixel')
        self.hd = dict(self.plain,kind='HD-2D',format='hd-2d',style='HD-2D')
        self.samples = [dict(frame=i,hero=[i,0,0],camera=[i,4,6],near_px=20,far_px=10,pitch_deg=30,
                             focus_depth=12,bloom_radius_px=3,light=.1 if i==0 else 1)
                        for i in (0,60,119)]
        self.camera = dict(format='2.5d',projection='perspective',actor='sprite',world='mesh',
                           mesh_faces=1500,occlusion='Rail passes in front of hero.',
                           vertical_fov_deg=45,samples=self.samples)

    def test_hybrid_and_hd_are_distinct(self):
        art_gate.briefs('visual_dimension',['a','b'],dict(a=self.plain,b=self.hd))
        with self.assertRaises(ValueError):
            art_gate.briefs('visual_dimension',['a','b'],dict(a=self.plain,b=dict(self.hd,style='ink')))
        art_gate.camera(self.plain,self.camera)
        with self.assertRaises(ValueError):
            art_gate.camera(self.hd,self.camera)
        with self.assertRaises(ValueError):
            art_gate.camera(self.hd,dict(self.camera,format='hd-2d'))
        art_gate.camera(self.hd,dict(self.camera,format='hd-2d',hd2d=settings()))

    def test_label_alone_never_promotes_plain_hybrid(self):
        for spelling in ('HD2D','HD 2D','hd-2d','HD‑2D'):
            for key in ('kind','style'):
                with self.subTest(key=key,spelling=spelling), self.assertRaises(ValueError):
                    art_gate.intent(dict(self.plain,**{key:spelling}))

    def test_invalid_measurements(self):
        for key,value in [('frame',61),('focus_depth',0),('far_blur_px',0),('near_blur_px',0),
                          ('subject_blur_px',1),('bloom_radius_px',0),('light_after',.1),
                          ('light_before',float('nan')),('pixel_sampling','linear')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                hd2d.validate(settings(**{key:value}),self.samples)

    def test_effects_follow_recorded_input_and_focus(self):
        for key, value in [('focus_depth', 8), ('bloom_radius_px', 5), ('light_before', .6),
                           ('light_after', 1.5), ('frame', 0)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                hd2d.validate(settings(**{key:value}), self.samples)

    @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg required')
    def test_actual_video_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip,on,off,blank = [Path(tmp)/name for name in ('clip.mp4','on.png','off.png','blank.png')]
            def run(source,out,count,op='null'):
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',source+':size=320x180:rate=30',
                                '-vf',op,'-frames:v',str(count),str(out)],check=True)
            run('testsrc2=duration=1',clip,30)
            run('testsrc2=duration=1',on,1)
            run('testsrc2=duration=1',off,1,'gblur=sigma=4')
            run('color=black',blank,1)
            hd2d.compare(clip,on,off,0)
            for a,b,i in [(on,on,0),(off,on,0),(on,blank,0),(on,off,20),(on,off,99)]:
                with self.subTest(frame=i), self.assertRaises(ValueError):
                    hd2d.compare(clip,a,b,i)


if __name__ == '__main__':
    unittest.main()
