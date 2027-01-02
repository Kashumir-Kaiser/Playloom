"""Validate a video-derived sprite package against its bound evidence and pinned Forge."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from forge_bridge import digest, read
from scene import need, specific


def check(job, bind, home, imports, references):
    """Replay package verification and rebuild the lossless atlas from its declared inputs."""
    need(job.get('kind')=='video', 'expected a video job')
    named = ('package','video','master','pipeline','review','visual_review')
    paths = {k:bind(job[k]).resolve() for k in named}
    files = job.get('files')
    need(isinstance(files,list) and files and len(set(files))==len(files), 'bind all video evidence files')
    allowed = set(paths.values()) | {bind(p).resolve() for p in files}
    allowed |= {bind(p).resolve() for p in job['imports']}
    for k in ('selection','registration','finish','registration_job'):
        if k in job:
            paths[k] = bind(job[k]).resolve()
            allowed.add(paths[k])

    def ref(base, name):
        need(isinstance(name,str) and name and not Path(name).is_absolute(), 'invalid evidence reference')
        p = (base/name).resolve()
        need(p in allowed and p.is_file(), 'unbound video evidence ' + name)
        return p

    def checked(base, record, key='path'):
        p = ref(base,record[key])
        need(digest(p)==record['sha256'], 'changed video evidence ' + record[key])
        return p

    master, video, package, pipeline = (paths[k] for k in ('master','video','package','pipeline'))
    need(digest(master) in references, 'video master is not approved')
    meta = read(pipeline)
    need(meta.get('skill')=='video2dsprite' and meta.get('tool',{}).get('name')=='video2dsprite.py process'
         and checked(pipeline.parent,meta['video'])==video, 'wrong video processing record')
    matte_path = ref(pipeline.parent,meta['outputs']['matte_report'])
    matte = read(matte_path)
    need(matte.get('schema')=='video2dsprite.matte_report.v1' and matte.get('status') in
         ('needs-visual-review','warn','pass') and not any(c['status']=='fail' for c in matte['checks']),
         'failed video matte')
    raw = [checked(matte_path.parent,r) for r in matte['inputs']]
    clean = [checked(matte_path.parent,r) for r in matte['outputs']]
    need(raw and len(raw)==len(clean)==meta['raw_frames'] and len(set(clean))==len(clean),
         'incomplete video frames')
    need(all(p.parent==raw[0].parent for p in raw) and all(p.parent==clean[0].parent for p in clean),
         'split video frame directories')
    manifest = read(package)
    provenance_path = ref(package.parent,'provenance.json')
    provenance = read(provenance_path)
    need(manifest.get('schemaVersion')=='3.0' and manifest.get('artSource')=='video' and
         manifest.get('placeholder') is False and manifest.get('reviewStatus')=='accepted' and
         provenance.get('schema')=='video2dsprite.provenance.v1' and
         provenance['params'].get('allowKeyResidue') is False, 'unapproved video package')
    inputs = provenance['inputs']
    review = read(paths['review'])
    need(review.get('schema')=='video2dsprite.review_verdict.v1' and review.get('status')=='accepted' and
         provenance.get('review',{}).get('sha256')==digest(paths['review']) and
         review.get('reviewedSha256') in (provenance['inputDigest'],
             provenance.get('selection',{}).get('sha256')), 'stale package review')
    need(any(r.get('role')=='review' and r['sha256']==digest(paths['review']) for r in inputs),
         'unbound package review')
    visual = read(paths['visual_review'])
    need(visual.get('schema')=='playloom.video_review.v1' and visual.get('status')=='accepted' and
         visual.get('sha256')=={k:digest(paths[k]) for k in ('master','video','package')} and
         all(specific(visual.get(k)) for k in ('identity','motion','contact','edges')),
         'missing or stale visual video review')

    frames = clean
    registration = paths.get('registration')
    if registration:
        reg = read(registration)
        need(reg.get('schema')=='video2dsprite.registration.v1' and reg.get('mode')=='construction' and
             reg.get('profile')=='actor' and not reg.get('characterProfile') and
             digest(checked(registration.parent,reg['master']))==digest(master) and
             checked(registration.parent,reg['job'])==paths.get('registration_job'),
             'wrong registration master or job')
        job_doc = read(paths['registration_job'])
        need(digest(checked(paths['registration_job'].parent,job_doc['master']))==digest(master),
             'registration job uses a different master')
        records = reg['frames']
        frames = [ref(registration.parent,r['file']) for r in records]
        for p,r in zip(frames,records):
            i = r['sourceIndex']
            need(type(i) is int and 0<=i<len(clean) and clean[i].name==r['sourceFile'] and
                 digest(clean[i])==r['sourceSha256'] and digest(p)==r['sha256'],
                 'changed registered frame')
        need(not any(c['status']=='fail' for c in reg['qa']['checks']), 'failed registration')
    finish = paths.get('finish')
    if finish:
        doc = read(finish)
        need(doc.get('schema')=='video2dsprite.finish.v1' and doc.get('mode')=='hd' and
             doc.get('scaleRef') is None and doc.get('colourLock') is None and
             len(doc['displaySizes'])==1 and
             not any(c['status']=='fail' for c in doc['qa']['checks']), 'invalid HD finish')
        records = doc['frames']
        need(len(records)==len(frames), 'incomplete finished frames')
        result = []
        for p,r in zip(frames,records):
            need(r['sourceSha256']==digest(p), 'wrong finish source')
            out = ref(finish.parent,r['file'])
            need(digest(out)==r['sha256'], 'changed finished frame')
            result.append(out)
        frames = result
    frame_refs = [r for r in inputs if r.get('role')=='frame']
    frame_map = {p.name:p for p in frames}
    need(len(frame_map)==len(frames) and frame_refs and all(r['path'] in frame_map and
         digest(frame_map[r['path']])==r['sha256'] for r in frame_refs), 'wrong packaged frame inputs')
    need([(r['file'],r['sha256']) for r in manifest['inputFrames']]==
         [(r['path'],r['sha256']) for r in frame_refs], 'manifest frame inputs differ')
    if registration and not finish:
        need(any(r.get('role')=='registration' and r['sha256']==digest(registration) for r in inputs),
             'package lacks registration binding')
    selection = paths.get('selection')
    if selection:
        need(any(r.get('role')=='selection' and r['sha256']==digest(selection) for r in inputs),
             'package lacks selection binding')
    else:
        need(not any(r.get('role')=='selection' for r in inputs), 'unbound selection')

    media = [manifest['poster'],*manifest['fallback']['pages']]
    media += [manifest[k] for k in ('webm','packedAlpha') if k in manifest]
    media += manifest.get('mobilePackedAlpha',[])
    need(any(k in manifest for k in ('webm','packedAlpha')) or manifest.get('mobilePackedAlpha'),
         'encoded transport required for verification')
    media_paths = []
    for r in media:
        name = r['file']
        need(isinstance(name,str) and Path(name).name==name and name not in ('.','..'),
             'invalid package media path')
        p = ref(package.parent,name)
        need(digest(p)==r['sha256'], 'changed package media')
        media_paths.append(p)
    need(set(media_paths)=={bind(p).resolve() for p in job['imports']} and
         {digest(p) for p in media_paths}==imports, 'runtime imports differ from video package')
    fixed = [package,provenance_path,ref(package.parent,'animation-qa.json'),
             ref(package.parent,'verify-qa.json')]
    scripts = Path(home)/'skills/video2dsprite/scripts'

    def run(tool,*args):
        p = subprocess.run([sys.executable,'-B',str(scripts/tool),*map(str,args)],
                           capture_output=True,text=True,timeout=300)
        need(p.returncode==0, 'Forge '+tool+' failed: '+p.stderr[-1000:]+p.stdout[-500:])
        return p

    with tempfile.TemporaryDirectory(prefix='playloom-video-') as tmp:
        temp = Path(tmp)
        copy = temp/'package'
        copy.mkdir()
        for p in set(fixed+media_paths):
            shutil.copyfile(p,copy/p.name)
        run('validate_animation.py',copy,'--require-verify','--require-review')
        (copy/'verify-qa.json').unlink()
        run('engine_export.py','verify','--package',copy)
        run('validate_animation.py',copy,'--require-verify','--require-review')
        # Decode the source again and compare pixels, independent of PNG encoder metadata.
        extract = meta['extract']
        args = ['extract','--video',video,'--output-dir',temp/'raw','--fps',
                '0' if extract['fps']=='passthrough' else extract['fps'],
                '--start',extract['start'],'--alpha',extract['alpha']]
        if extract.get('duration') is not None:
            args += ['--duration',extract['duration']]
        run('video2dsprite.py',*args)
        from PIL import Image, ImageChops
        decoded = sorted((temp/'raw').glob('frame_*.png'))
        need(len(decoded)==len(raw), 'source video frame count differs')
        for a,b in zip(decoded,raw):
            with Image.open(a) as x, Image.open(b) as y:
                need(x.size==y.size and ImageChops.difference(x.convert('RGBA'),y.convert('RGBA'))
                     .getbbox(alpha_only=False) is None, 'raw frame differs from source video')
        # Replay the matte. Process may have used the approved master for its
        # automatic despill decision, which the upstream report does not record.
        mode = matte['mode']
        args = ['clean','--raw-dir',temp/'raw','--matte','soft' if mode=='none' else mode,
                '--key',matte['key_request'],'--key-mode',matte['key_mode'],
                '--despill-mode',matte['despill_mode'],'--pockets',matte['pockets'],
                '--erode',matte['erode'],'--temporal-stability',matte['temporal']['requested'],
                '--unmix' if matte['unmix'] else '--no-unmix']
        if matte.get('local_background'):
            args += ['--local-background',matte['local_background']]
        if matte.get('despill_radius') is not None:
            args += ['--despill-radius',matte['despill_radius']]
        if matte.get('legacy'):
            args += ['--dist',matte['legacy']['dist'],'--despill',matte['legacy']['despill']]
        if matte.get('protect'):
            for color in matte['protect']['colors']:
                args += ['--protect-color',color]
            args += ['--protect-tol',matte['protect']['tol']]
        if matte.get('profile'):
            args += ['--matte-profile',checked(matte_path.parent,matte['profile']['file'])]
        matched = False
        for i,extra in enumerate(([],['--reference',master])):
            out = temp/f'matte-{i}'
            run('video2dsprite.py',*args,'--output-dir',out,*extra)
            generated = sorted(out.glob('clean_*.png'))
            if len(generated)==len(clean) and all(digest(a)==digest(b) for a,b in zip(generated,clean)):
                matched = True
                break
        need(matched, 'matte replay differs from bound clean frames')
        clean_copy = temp/'clean'
        clean_copy.mkdir()
        for p in clean:
            shutil.copyfile(p,clean_copy/p.name)
        source_dir = clean_copy
        if registration:
            reg_out = temp/'registered'
            fit = reg['transform']
            lock = reg['lock']
            start,end = reg['video']['range']
            args = ['apply','--job',paths['registration_job'],'--frames',clean_copy,
                    '--output-dir',reg_out,'--range',f'{start}:{end}',
                    '--action-padding',','.join(map(str,reg['padding'])),
                    '--fit',fit['fit'],'--resampler',fit['resampler'],
                    '--ground-min-run',lock['groundMinRun'],'--clip',reg['clip']]
            if lock.get('modes'):
                args += ['--lock',','.join(lock['modes'])]
            if lock.get('maxShift') is not None:
                args += ['--lock-max',lock['maxShift']]
            rest = reg.get('rest')
            args += ['--rest-frames',','.join(map(str,rest['frames'])) if rest else 'none']
            checks = {c['id']:c for c in reg['qa']['checks']}
            for flag,key in (('--max-anchor-error','rest-anchor-error'),('--max-scale-error','rest-scale-error')):
                if checks.get(key,{}).get('threshold') is not None:
                    args += [flag,checks[key]['threshold']]
            run('register_clip.py',*args)
            for p in frames if not finish else [ref(registration.parent,r['file']) for r in reg['frames']]:
                need(digest(reg_out/'frames'/p.name)==digest(p), 'registration replay differs')
            source_dir = reg_out
        if finish:
            finished = temp/'finished'
            args = ['hd','--frames',source_dir,'--output-dir',finished,
                    '--target-height',doc['targetHeight'],'--rest-frame',doc['rest']['frame'],
                    '--anchor',doc['anchorMode'],'--loop-policy',doc['loopPolicy']]
            if doc.get('canvas'):
                args += ['--canvas','x'.join(map(str,doc['canvas']['size']))]
                anchor = doc['canvas'].get('requestedAnchor')
                if anchor is not None:
                    args += ['--canvas-anchor',','.join(map(str,anchor))]
            run('finish_frames.py',*args)
            for p,r in zip(frames,doc['frames']):
                need(digest(finished/r['file'])==digest(p), 'HD finish replay differs')
        # Rebuild the PNG atlas with Forge from the verified frame files.
        source = temp/'frames'
        source.mkdir()
        for p in frames:
            shutil.copyfile(p,source/p.name)
        params = provenance['params']
        args = ['package','--clean-dir',source,'--output-dir',temp/'rebuild','--name',params['name'],
                '--formats','png','--max-side',params['maxSide'],'--review',paths['review'],
                '--source-size',','.join(map(str,manifest['sourceSize'])),
                '--source-anchor',','.join(map(str,manifest['sourceAnchor'])),
                '--resampler',params['resampler'],'--art-source','video']
        if selection:
            args += ['--selection',selection]
        else:
            args += ['--fps',manifest['fpsRational'],'--loop-policy',manifest['loopPolicy']]
        if registration and not finish:
            args += ['--registration',registration]
        if params.get('cropUnion'):
            args += ['--crop-union']
        if params.get('pixelArt'):
            args += ['--pixel-art']
        key = params.get('key')
        args += ['--key','none' if key is None else '#'+''.join(f'{n:02x}' for n in key)]
        run('engine_export.py',*args)
        rebuilt = read(temp/'rebuild/animation.json')
        fields = ('sourceSize','sourceAnchor','sourceRect','sourceIndices','durationsMs','loopPolicy','poster','fallback')
        need(all(rebuilt.get(k)==manifest.get(k) for k in fields), 'package differs from rebuilt source frames')
    return [f"video package QA: {manifest['qa']['status']}"] if manifest['qa']['status']=='warn' else []
