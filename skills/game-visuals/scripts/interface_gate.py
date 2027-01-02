"""Bind art direction, an approved visual detail and live UI transitions to the capture."""
import subprocess

from forge_bridge import read, digest
from scene import specific, media


def need(ok, message):
    if not ok:
        raise ValueError('interface: ' + message)


def prose(row, keys):
    notes = [row.get(k) for k in keys]
    need(all(map(specific, notes)) and len({s.strip().casefold() for s in notes}) == len(notes),
         'give distinct concrete observations for ' + ', '.join(keys))


def lock(book, spec, bind):
    plan = book.get('interface')
    need(isinstance(plan, dict), 'decide which interfaces the player sees before building')
    if 'none' in plan:
        need(set(plan)=={'none'} and specific(plan['none']) and spec['view']!='screen',
             'explain a deliberately UI-free scene')
        return {}
    surfaces = plan['surfaces']
    need(isinstance(surfaces, dict) and surfaces, 'register all HUD, menu and screen surfaces')
    prose(plan, ('world_motif','materials','typography','hierarchy'))
    need(len(set(plan['swatches'])) >= 2 and set(plan['swatches']) <= book['palette'].keys(),
         'link the ink and foreground to the scene palette')
    need(type(plan['inset']) is int and plan['inset'] > 0, 'set a safe inset in output pixels')
    for name, s in surfaces.items():
        need(name.strip() and s['kind'] in ('hud','menu','screen') and s['group'].strip(),
             'identify the surface and its runtime art group')
        need(s['detail'] != book['key'] and digest(bind(s['detail'])) == s['sha256'],
             'lock a characteristic motif crop from the approved UI study')
        need(isinstance(s['states'], list) and len(s['states']) >= 2
             and len(set(s['states'])) == len(s['states']) and all(x.strip() for x in s['states']),
             'lock distinct interaction states in replay order')
        prose(s, ('purpose','response'))
    need(spec['view']!='screen' or any(s['kind']=='screen' for s in surfaces.values()),
         'screen-only work needs its primary interface in the presentation')
    return surfaces


def rectangle(box, size, pad):
    need(isinstance(box,list) and len(box)==4 and all(type(i) is int for i in box),
         'use pixel x, y, width, height')
    x,y,w,h = box
    need(min(w,h)>0 and min(x,y)>=pad and x+w<=size[0]-pad and y+h<=size[1]-pad,
         'clipped or unsafe content')
    return x,y,x+w,y+h


def frame(path, index, size):
    import numpy as np
    out = subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(path),
                          '-map','0:v:0','-vf',f'select=eq(n\\,{index})','-frames:v','1',
                          '-pix_fmt','rgb24','-f','rawvideo','-'], timeout=90, check=True, capture_output=True)
    need(not out.stderr and len(out.stdout)==size[0]*size[1]*3, 'absent UI frame')
    return np.frombuffer(out.stdout,dtype=np.uint8).reshape(size[1],size[0],3)


def check_control(expected, actual):
    """A changed digit can disappear in a large panel average."""
    import numpy as np
    delta = expected.astype(np.float32) - actual
    h,w = (min(n,6) for n in delta.shape[:2])

    def peak(error):
        # Sliding windows include the last row and column. Keep thin controls.
        sums = np.pad(error,((1,0),(1,0))).cumsum(0,dtype=np.float64).cumsum(1)
        return (sums[h:,w:] + sums[:-h,:-w] - sums[h:,:-w] - sums[:-h,w:]).max() / (h*w)

    # Chroma subsampling blurs colored edges more than luma edges.
    luma = np.abs(delta @ np.array([.299,.587,.114],dtype=np.float32))
    need(peak(luma)<=18 and peak(np.abs(delta).mean(axis=2))<=36,
         'mismatched control detail in recorded UI')


def contrast(pixels, visible):
    """Screen out flat feedback regions. Blind readers still check individual glyphs."""
    import numpy as np
    rgb = pixels / 255.
    light = np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4) @ [.2126,.7152,.0722] + .05
    pairs = 0
    for v, mask in ((light, visible), (light.T, visible.T)):
        left, right = v[:, :-2], v[:, 2:]
        edges = np.maximum(left,right) >= 4.5*np.minimum(left,right)
        pairs += int((edges & (mask[:, :-2] | mask[:, 2:])).sum())
    need(pairs >= 8, 'feedback lacks readable local contrast in the recording')


def sample(row, clip, size, detail, colors, inset, hud, bind, draws, group, actors):
    from PIL import Image
    import numpy as np
    with Image.open(bind(row['layer'])) as ui, Image.open(bind(row['under'])) as bg:
        need(ui.mode=='RGBA' and ui.size==bg.size==tuple(size), 'export full-size straight-alpha UI and scene')
        rendered = np.asarray(Image.alpha_composite(bg.convert('RGBA'),ui).convert('RGB'),dtype=np.int16)
        overlay = np.asarray(ui,dtype=np.int16)
    actual = frame(clip,row['frame'],size)
    difference = np.abs(actual-rendered)
    error = difference.mean(axis=2)
    opaque = overlay[:,:,3]>=224
    need(error.mean() <= 7 and difference.mean(axis=(0,1)).max() <= 10
         and opaque.sum()>=32 and error[opaque].mean()<=14,
         'composite differs from the gameplay recording')
    for color in colors:
        need((np.max(np.abs(overlay[opaque,:3]-color),axis=1)<=8).sum()>=8, 'missing locked palette ink')
    x,y,r,b = rectangle(row['detail'],size,0)
    crop = overlay[y:b,x:r]
    need(crop.shape==detail.shape and np.mean(np.max(np.abs(crop-detail),axis=2)<=8)>=.97,
         'approved art detail missing or replaced')
    need(error[y:b,x:r].mean()<=12, 'detail differs from the capture')
    boxes = row['content']
    need(boxes and row['feedback'] in boxes, 'identify the control or readout that changes')
    used = np.zeros(opaque.shape,dtype=bool)
    if draws is not None:
        need(group in draws, 'UI missing from the sampled runtime draws')
        ux,uy,uw,uh = draws[group]
    for key, rect in boxes.items():
        x,y,r,b = rectangle(rect,size,inset)
        if draws is not None:
            need(ux*size[0]<=x+.5 and uy*size[1]<=y+.5 and (ux+uw)*size[0]>=r-.5
                 and (uy+uh)*size[1]>=b-.5, 'control outside its sampled draw')
        zone = used[y:b,x:r]
        need(not zone.any(), 'readouts or controls overlap')
        zone[:] = True
        need(opaque[y:b,x:r].sum()>=8 and error[y:b,x:r].mean()<=14, 'missing or mismatched control')
        check_control(rendered[y:b,x:r],actual[y:b,x:r])
        if key==row['feedback']:
            patch = overlay[y:b,x:r].copy()
            patch[patch[:,:,3]<128]=0
            displayed = actual[y:b,x:r].astype(np.int16)
            contrast(displayed,opaque[y:b,x:r])
    if hud:
        x,y,r,b = rectangle(row['action'],size,0)
        need(not used[y:b,x:r].any() and not opaque[y:b,x:r].any(), 'HUD obscures play')
        if draws is not None:
            for actor in actors.intersection(draws):
                x,y,w,h = draws[actor]
                region = opaque[round(y*size[1]):round((y+h)*size[1]), round(x*size[0]):round((x+w)*size[0])]
                need(region.size and not region.any(), 'HUD covers a visible actor')
    return boxes[row['feedback']],patch,displayed


def inspect(art,book,bind,viewport,camera):
    from PIL import Image, ImageColor
    import numpy as np
    surfaces = lock(book,art['intent'],bind)
    actors = {k for k,v in art['inventory'].items() if v['role']=='actor'}
    samples = {row['frame']:row['draws'] for row in camera['samples']}
    groups = {k for k,v in art['inventory'].items() if v['role']=='ui'}
    need(groups=={s['group'] for s in surfaces.values()}, 'declared interface and runtime inventory disagree')
    if not surfaces:
        need('interface' not in art, 'UI evidence on a UI-free scene')
        return {}
    plan = book['interface']
    colors = [ImageColor.getrgb(book['palette'][k]) for k in plan['swatches']]
    proof = read(bind(art['interface']))
    need(proof.keys()==surfaces.keys(), 'missing or undeclared interface')
    result = {}
    for name,s in surfaces.items():
        need(s['detail'] in art['references'], 'unapproved interface detail')
        with Image.open(bind(s['detail'])) as image:
            detail = np.asarray(image.convert('RGBA'),dtype=np.int16)
        solid = detail[detail[:,:,3]>=224,:3]
        need(len(solid)>=max(32,.2*detail.shape[0]*detail.shape[1]) and np.ptp(solid,axis=0).max()>=32,
             'empty or flat detail')
        views = proof[name]
        sizes = []
        result[name] = dict(kind=s['kind'],group=s['group'],views=[],world_sha256=book['key_sha256'])
        for view in views:
            clip = bind(view['clip'])
            count,size = media(clip,digest(clip))
            need(size not in sizes, 'duplicate viewport')
            sizes.append(size)
            if size==viewport and s['kind']!='menu':
                need(view['clip']==art['clip'], 'show this surface in the presentation itself')
            rows = view['samples']
            need([row['state'] for row in rows]==s['states'], 'missing or reordered states')
            previous = None
            last = -1
            for row in rows:
                index = row['frame']
                need(type(index) is int and last < index < count and row['input'].strip(),
                     'ordered interaction frames with their triggering inputs required')
                draws = samples.get(index) if view['clip']==art['clip'] else None
                need(draws is not None or view['clip']!=art['clip'], 'UI needs a matching camera sample')
                bounds,patch,actual = sample(row,clip,size,detail,colors,plan['inset'],s['kind']=='hud',
                                             bind,draws,s['group'],actors)
                if previous is not None:
                    need((row['feedback'],bounds)==previous[:2], 'keep a stable feedback region for the transition')
                    changed = np.max(np.abs(patch-previous[2]),axis=2)>24
                    displayed = np.max(np.abs(actual-previous[3]),axis=2)>16
                    need((changed & displayed).sum()>=8, 'the control itself must visibly respond')
                previous = row['feedback'],bounds,patch,actual
                last = index
            result[name]['views'].append(dict(size=size, clip=view['clip'], states=s['states']))
        need(viewport in sizes and any(3*w==4*h for w,h in sizes), 'check native and 4:3 UI')
    return result


def review(proof, report):
    observed = report['first_read'].get('interface')
    need(isinstance(observed,dict) and observed.keys()==proof.keys(), 'blind surface inventory disagrees')
    for name,surface in proof.items():
        views = surface['views']
        row = observed[name]
        prose(row, ('theme','purpose','readout','feedback'))
        need(row['interchangeable'] is False, 'generic or reskinned interface')
        checks = report['interface'][name]
        prose(checks, ('world_link','type_and_edges','hierarchy','legibility','interaction'))
        need(checks['states']==views[0]['states'] and checks['sizes']==[v['size'] for v in views]
             and checks['defects']==[], 'check every state and viewport with no open UI defects')
