"""Real FFV1 captures exercise the same compositing checks as the release gate."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
from forge_bridge import digest
import interface_gate as gate


class Interface(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name).__truediv__
        self.spec = dict(view='side')
        self.art = dict(intent=self.spec, clip='96.mkv',interface='proof.json',
                        inventory=dict(dial=dict(role='ui')),references=['wing.png'])
        self.views = []
        for width in [96,72]:
            frames = []
            samples = []
            for i, state in enumerate(['folded','soaring']):
                bg = Image.new('RGB',(width,54),(20,40+i*20,38))
                ui = Image.new('RGBA',bg.size)
                d = ImageDraw.Draw(ui)
                d.polygon([(3,4),(18,9),(10,9),(4,15)],fill='#ffeedd')
                d.line((3,4,12,9),fill='#992244',width=2)
                ui.crop((3,4,19,16)).save(self.path('wing.png'))
                d.rectangle((22,5,48,10),fill='#992244')
                d.rectangle((22,5,25+i*15,10),fill='#ffeedd')
                name = str(width)+'-'+str(i)
                bg.save(self.path(name+'bg.png'))
                ui.save(self.path(name+'.png'))
                frames.append(Image.alpha_composite(bg.convert('RGBA'),ui).convert('RGB').tobytes())
                samples.append(dict(layer=name+'.png',under=name+'bg.png',frame=i,state=state,
                                    input=['hold','release'][i],feedback='lift',detail=[3,4,16,12],
                                    action=[28,21,12,29],content=dict(wing=[3,4,16,12],lift=[22,5,27,6])))
            clip = str(width)+'.mkv'
            subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-s',str(width)+'x54','-pix_fmt','rgb24',
                            '-i','-','-c:v','ffv1',str(self.path(clip))],input=b''.join(frames),check=True)
            self.views.append(dict(clip=clip,samples=samples))
        self.hud = dict(kind='hud',group='dial',detail='wing.png',sha256=digest(self.path('wing.png')),
                        states=['folded','soaring'],purpose='Show remaining lift on the wing.',
                        response='Releasing the gust fills the feathers.')
        plan = dict(world_motif='The riding bird has a forked wing.',materials='Brass edging and red enamel.',
                    typography='Narrow brass strokes match the ferry signs.',hierarchy='Lift at top clears the landing.',
                    inset=2,swatches=['gold','red'],surfaces=dict(wind=self.hud))
        self.camera = dict(samples=[dict(frame=i,draws=dict(dial=[0,0,1,1])) for i in (0,1)])
        self.book = dict(key='sky.png',key_sha256='a'*64,palette=dict(gold='#ffeedd',red='#992244'),interface=plan)

    def check(self):
        self.path('proof.json').write_text(json.dumps(dict(wind=self.views)))
        return gate.inspect(self.art,self.book,self.path,[96,54],self.camera)

    def test_real_capture_and_blind_review(self):
        proof = self.check()
        first = dict(theme='Ferryman riding a gilded bird.',purpose='Watch lift before landing.',
                     readout='The lower feather is empty.',feedback='Gold fills when the gust is released.',
                     interchangeable=False)
        notes = dict(world_link='Wing repeats the folded feathers.',type_and_edges='Thin strokes match dock signage.',
                     hierarchy='Feather reads ahead of the score.',legibility='The brass stands out against the red.',
                     interaction='Release charges the top feather.',states=['folded','soaring'],sizes=[[96,54],[72,54]],
                     defects=[])
        report = dict(first_read=dict(interface=dict(wind=first)),interface=dict(wind=notes))
        gate.review(proof,report)
        first['interchangeable'] = True
        with self.assertRaisesRegex(ValueError,'generic'):
            gate.review(proof,report)
        first['interchangeable'] = False
        notes['sizes'].pop()
        with self.assertRaisesRegex(ValueError,'every state'):
            gate.review(proof,report)

    def test_omission_is_not_absence(self):
        del self.book['interface']
        with self.assertRaisesRegex(ValueError,'decide'):
            self.check()
        self.book['interface'] = dict(none='A clear view with no instrument panel.')
        with self.assertRaisesRegex(ValueError,'inventory'):
            self.check()
        with self.assertRaisesRegex(ValueError,'blind'):
            gate.review({},dict(first_read=dict(interface=dict(wind={}))))
        with self.assertRaisesRegex(ValueError,'UI-free'):
            gate.lock(self.book,dict(view='screen'),self.path)

    def test_generic_panel_cannot_replace_approved_motif(self):
        self.views[0]['samples'][0]['detail'] = [20,2,16,12]
        with self.assertRaisesRegex(ValueError,'detail'):
            self.check()
        Image.new('RGB',(16,12),'gray').save(self.path('wing.png'))
        with self.assertRaisesRegex(ValueError,'lock'):
            self.check()
        self.hud['sha256'] = digest(self.path('wing.png'))
        with self.assertRaisesRegex(ValueError,'flat'):
            self.check()

    def test_cropped_overlapping_or_obscuring(self):
        row = self.views[0]['samples'][0]
        for rect,reason in [([0,1,10,15],'unsafe'),([9,5,10,4],'overlap'),([28,21,12,29],'obscures')]:
            row['content']['lift'] = rect
            if reason=='obscures':
                row['content']['lift'] = [22,5,27,6]
                row['action'] = [19,3,12,29]
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):
                self.check()

    def test_background_motion_is_not_feedback(self):
        for row in self.views[0]['samples']:
            row['feedback'] = 'wing'
        with self.assertRaisesRegex(ValueError,'visibly respond'):
            self.check()

    def test_omitted_state_or_view(self):
        self.views.pop()
        with self.assertRaisesRegex(ValueError,'4:3'):
            self.check()
        self.views[0]['samples'].pop()
        with self.assertRaisesRegex(ValueError,'states'):
            self.check()

    def test_mismatched_capture_and_palette(self):
        self.views[0]['samples'][0]['under'] = '96-1bg.png'
        self.path('96-1bg.png').write_bytes(self.path('96-0bg.png').read_bytes())
        with self.assertRaisesRegex(ValueError,'composite'):
            self.check()
        self.book['palette']['red'] = '#0000ee'
        with self.assertRaisesRegex(ValueError,'palette'):
            self.check()

    def test_cannot_slide_a_box_or_hide_the_actor(self):
        rect = self.views[0]['samples'][1]['content']['lift']
        rect[0] += 1
        with self.assertRaisesRegex(ValueError,'stable feedback'):
            self.check()
        rect[0] -= 1
        self.art['inventory']['bird'] = dict(role='actor')
        self.camera['samples'][0]['draws']['bird'] = [.23,.05,.2,.15]
        with self.assertRaisesRegex(ValueError,'visible actor'):
            self.check()

    def test_missing_matching_runtime_draw(self):
        self.camera['samples'][0]['draws'].clear()
        with self.assertRaisesRegex(ValueError,'runtime draws'):
            self.check()

    def test_small_wrong_readout_inside_a_large_control(self):
        row = self.views[0]['samples'][0]
        with Image.open(self.path(row['layer'])) as original:
            ui = original.copy()
        # Nine pixels of a 162-pixel gauge. Its average error is below 14.
        ImageDraw.Draw(ui).rectangle((46,8,48,10),fill='#ffeedd')
        ui.save(self.path(row['layer']))
        with self.assertRaisesRegex(ValueError,'mismatched control detail'):
            self.check()

    def test_equal_brightness_does_not_hide_a_recolored_indicator(self):
        import numpy as np
        expected = np.zeros((12,60,3),dtype=np.uint8)
        expected[:,:] = [255,0,0]
        actual = expected.copy()
        actual[:6,:6] = [0,130,0]
        with self.assertRaisesRegex(ValueError,'mismatched control detail'):
            gate.check_control(expected,actual)

    def test_low_contrast_feedback_in_actual_clip(self):
        # The foreground and background move, but the feedback area is flat.
        self.views[0]['samples'][0]['content']['lift'] = [29,5,18,6]
        with self.assertRaisesRegex(ValueError,'contrast'):
            self.check()

    def test_misplaced_ui_art_job_cannot_disappear(self):
        import forge_gate
        street = dict(kind='plate',groups=['street'],route='existing')
        plan = dict(world='stage',jobs=dict(street=street))
        book = dict(forge={'2d':plan})
        spec = dict(format='2d',view='side')
        plan['portrait'] = dict(kind='plate',groups=['ui'],route='host_image')
        with self.assertRaisesRegex(ValueError,'jobs table'):
            forge_gate.plan_for(book,spec)
        plan['jobs']['portrait'] = plan.pop('portrait')
        self.assertEqual(len(forge_gate.plan_for(book,spec)['jobs']),2)
