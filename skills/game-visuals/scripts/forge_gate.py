"""Join the frozen art direction, source receipts and every 2D runtime import."""
from argparse import Namespace
import json
from pathlib import Path
import tempfile

import forge_bridge as bridge
from forge_bridge import LOCK, digest, read
import forge_code
import forge_media
from forge_media import require
from forge_textures import required, visual


def resolutions(warnings, response):
    require(isinstance(response, list) and len(warnings)==len(response), 'unresolved Forge warnings')
    notes = set()
    for warning, row in zip(warnings, response):
        note = row['resolution'].strip()
        require(row['warning']==warning and len(note)>=24 and note not in notes,
                'resolve each exact warning separately')
        notes.add(note)


def forge(path, assets, refs, sprite):
    """Check one bridge export. Release also requires replay() below."""
    meta = read(path)
    require(meta['commit']==LOCK['commit'] and meta['route'] in ('host_image','existing','api','cli')
            and meta['credit'].strip(), 'unverified Forge revision, route or credit')
    outputs = meta['outputs']
    for name, sha in outputs.items():
        file = (path.parent / name).resolve()
        file.relative_to(path.parent.resolve())
        require(file.is_file() and digest(file)==sha, 'changed Forge output ' + name)

    def report(name):
        require(name in outputs, 'missing Forge output ' + name)
        return read(path.parent / name)

    doc = forge_media.doctor(path.parent/'doctor.json')
    require('doctor.json' in outputs and (meta['route']!='host_image' or 'image_gen' in doc['host']['tools']),
            'missing Forge preflight')
    warnings, exported = [], []
    if sprite:
        master = report('master/master.json')
        raw = report('spill/sheet-qc.json')
        pipeline = report('sprite/pipeline-meta.json')
        options, frames = meta['options'], meta['frames']
        require(master['schema']=='generate2dsprite.master.v1' and master['route']==meta['route']
                and master['identity_recap'] and meta['master_source'] in refs
                and master['provenance']['source_sha256']==meta['master_source'],
                'missing approved sprite master')
        require(raw['schema']=='generate2dsprite.sheet_qc.v1' and raw['check']=='spill'
                and raw['inputs'][0]['sha256']==meta['sheet_source'], 'wrong pre-slice inspection')
        require(pipeline['schema']=='generate2dsprite.pipeline_meta.v2'
                and pipeline['provenance']['input_sha256']==meta['sheet_source']
                and pipeline['anchor_mode']==options['anchor'] and pipeline['scale_strategy']=='preserve'
                and not any(pipeline[k] for k in ('empty_frames','output_edge_touch_frames','paste_clamped_frames')),
                'changed, clipped or empty sprite')
        require(frames and len(set(frames))==len(frames)==pipeline['qc_summary']['valid_frame_count']
                ==options['rows']*options['cols'], 'runtime frame count differs from grid')
        exported.extend(outputs[f] for f in frames)
        warnings.extend(master['warnings'])
        warnings.extend(forge_code.qa(raw))
        warnings.extend(forge_code.qa(pipeline['qa']))
        if len(frames)>1:
            qc = report('qc/sheet-qc.json')
            require(qc['schema']=='generate2dsprite.sheet_qc.v1' and qc['check']=='frames'
                    and [i['sha256'] for i in qc['inputs']]==exported, 'wrong frame order')
            # Forge reports limb phases as inapplicable on non-gaits only.
            checks = [c for c in qc['checks'] if not (options['cycle']=='none'
                      and c['id'] in ('leg_alternation','phase_coverage') and c['status']=='skipped')]
            warnings.extend(forge_code.qa(dict(qc, checks=checks)))
    if 'map_source' in meta:
        conform = report('map/conform.json')
        require(conform['schema']=='generate2dmap.conform.v1'
                and conform['source']['sha256']==meta['map_source'] and conform['qa']['status']=='pass'
                and conform['output']['sha256']==outputs['map/background.png'], 'wrong plate')
        warnings.extend(conform['warnings'])
        exported.append(outputs['map/background.png'])
    require(exported and set(exported)==assets, 'runtime imports differ from Forge export')
    return warnings


def replay(job, bind, home, imports, references):
    path = bind(job['receipt'])
    meta = read(path)
    sheet = job['kind']=='sheet'
    require(sheet == ('sheet_source' in meta) and sheet != ('map_source' in meta),
            'one explicit sheet or plate per job')
    warnings = forge(path, imports, references, sheet)
    params = {k:meta['options'][k] for k in bridge.OPTIONS}
    for k in ('map','master','sheet'):
        params[k] = bind(job[k]) if k+'_source' in meta else None
        if params[k]:
            require(digest(params[k])==meta[k+'_source'], 'Forge input changed')
    if sheet:
        require([digest(bind(i)) for i in job['imports']]==[meta['outputs'][f] for f in meta['frames']],
                'wrong runtime frame order')
    with tempfile.TemporaryDirectory() as tmp:
        fresh = bridge.build(Namespace(**params, home=home, out=Path(tmp)/'fresh',
                                       credit=meta['credit'], route=meta['route']))
        expected = read(fresh)
        require(expected['outputs'].keys()==meta['outputs'].keys(), 'Forge export inventory changed')
        for name, sha in expected['outputs'].items():
            if name.endswith('.png'):
                require(meta['outputs'][name]==sha, 'Forge replay changed ' + name)
            elif name.endswith('.json') and name!='doctor.json':
                a,b = read(fresh.parent/name), read(path.parent/name)
                for row in (a,b):
                    row.pop('created',None)
                    if name=='map/conform.json':
                        row['source'].pop('path')
                    for item in row.get('inputs',[]) + row.get('qa',{}).get('inputs',[]):
                        item.pop('path',None)
                require(a==b, 'Forge replay report differs ' + name)
        require(forge(fresh, imports, references, sheet)==warnings, 'Forge warnings changed')
    return warnings


def plan_for(book, spec):
    fmt = spec['format']
    plan = book.get('forge',{}).get(fmt)
    if fmt=='3d' and plan is None:
        return None
    require(plan and plan.get('jobs'), 'register Forge jobs before making art')
    world = plan['world']
    require(world in ('stage','level','interface','mesh') and
            (world=='interface')==(spec['view']=='screen') and (world=='mesh')==(fmt in ('2.5d','3d')),
            'wrong world classification')
    jobs = plan['jobs']
    require(isinstance(jobs,dict) and not any(isinstance(item,dict) and
            ('kind' in item or 'groups' in item) for key,item in plan.items() if key!='jobs'),
            'register each art source inside the jobs table')
    require((world=='level')==any(j['kind']=='map' for j in jobs.values()),
            'playable level requires validated map')
    for job in jobs.values():
        kind = job['kind']
        require(kind in {'map','plate','sheet','video','painted','skin',*forge_code.RECIPES}
                and isinstance(job['groups'],list) and job['groups']
                and len(set(job['groups']))==len(job['groups']), 'unsupported job or invalid groups')
        if kind in ('plate','sheet','video','painted','skin','ambient'):
            require(job['route'] in ('api','cli','existing','host_image'), 'missing media route')
        if kind=='skin':
            actions=job['actions']
            require(job['route']=='host_image' and job['actor'] in job['groups']
                    and isinstance(actions,list) and actions and len(set(actions))==len(actions)
                    and all(isinstance(a,str) and a.strip() for a in actions), 'invalid skin plan')
        if kind in ('painted','video','rig','fx'):
            require(job.get('action'), 'register action identity')
    return plan


def check(root, manifest, art, book, data, bind, references):
    home = bridge.location(root)
    bridge.verify(home)
    fmt = art['intent']['format']
    plan = plan_for(book, art['intent'])
    require(plan is not None, 'missing Forge plan for textured world')
    jobs, inventory = manifest['jobs'], art['inventory']
    require(manifest['commit']==LOCK['commit'] and jobs and jobs.keys()==plan['jobs'].keys(),
            'missing, added or stale Forge jobs')
    doctor = forge_media.doctor(bind(manifest['doctor']))
    runtime = set(art['assets'])
    pictures = {p for p in runtime if visual(bind(p))}
    used, covered, actors, warnings = set(), set(), set(), []
    map_jobs, masters = [], {}
    for key, job in jobs.items():
        fixed, kind = plan['jobs'][key], job['kind']
        paths = job['imports']
        require(kind==fixed['kind'] and isinstance(paths,list) and paths and len(paths)==len(set(paths))
                and set(paths)<=runtime, 'unregistered route or import for ' + key)
        groups = {k for k,g in inventory.items() if set(paths).intersection(g['sources'])}
        require(groups and groups==set(fixed['groups']), 'Forge job belongs to different objects')
        if kind=='painted':
            require(job['move']==fixed['action'] and job['frames']==paths, 'painted move or frame order differs from plan')
        if kind=='video':
            require(read(bind(job['package'])).get('name')==fixed['action'], 'video differs from plan')
        cast = {i for i in groups if inventory[i]['role']=='actor'}
        if kind=='map':
            import forge_map
            map_jobs.append(job)
            checker = forge_map.check
        else:
            require(not used.intersection(paths), 'duplicate import in ' + key)
            used.update(paths)
            if cast:
                require(kind in ('video','painted','pixels','rig','sheet','skin'), 'wrong route for actor')
                actors.update(cast)
                if kind in ('video','painted','sheet'):
                    master = digest(bind(job['master']))
                    for actor in cast:
                        require(masters.setdefault(actor,master)==master, 'different masters for ' + actor)
            if kind in forge_code.RECIPES:
                require(not (fmt=='hd-2d' and kind in ('layout','parallax','ambient')),
                        'code art cannot replace HD-2D plates')
                if kind in ('rig','fx') or (kind=='pixels' and (cast or 'action' in fixed or 'action' in job)):
                    require(job.get('action') and job['action']==fixed['action'], 'missing or changed clip')
                forge_media.code_allowed(fixed, doctor, home, root, bind)
                checker = forge_code.check
            elif kind=='skin':
                import forge_skin
                require(fixed['actor']==job['actor'] and (cast=={job['actor']} or
                        not cast and inventory[job['actor']]['role']=='surface'), 'skin actor mismatch')
                if cast:
                    rig=book['spatial']['takes'][art['intent']['take']]['actors'][job['actor']]
                    require(fixed['actions']==[a['id'] for a in rig['actions']], 'uncovered skin actions')
            elif kind in ('sheet','plate'):
                meta = read(bind(job['receipt']))
                if kind=='sheet' and cast:
                    require(meta['route']=='existing' and fixed['supplied'] is True and len(paths)>1
                            and fixed['cycle']==meta['options']['cycle'], 'character needs supplied frames or poses')
                require(meta['route']==fixed['route'], 'wrong source route')
                checker = replay
            elif kind=='video':
                import forge_video
                checker = forge_video.check
            elif kind=='painted':
                import forge_painted
                checker = forge_painted.check
            else:
                raise ValueError('unknown Forge route ' + kind)
        inputs = {'sheet': ['master','sheet'], 'plate':['map'], 'video':['video'],
                  'ambient':['plate']}.get(kind, [])
        sources = [job[field] for field in inputs]
        if 'region' in fixed:
            import forge_cell
            require(kind=='sheet' and not cast and fixed['route']=='host_image' and
                    all(inventory[k]['role'] in ('prop','scenery') for k in groups),
                    'only static props can use atlas regions')
            forge_cell.check(bind(job['master']),bind(job['sheet']),fixed['region'],meta['options'])
            sources=[job['master']]
        if kind=='skin':
            sources=job['originals']
            require(isinstance(sources,list) and sources and len(set(sources))==len(sources)
                    and set(sources)==job['media'].keys(), 'unregistered skin sources')
        if kind=='painted':
            sources = forge_painted.source_paths(job, bind)
        for src in sources:
            record = job['media'][src]
            require(record['route']==fixed['route'], 'source route changed')
            forge_media.source(src, record, doctor, bind, 'video' if kind=='video' else 'image')
        imports = {digest(bind(p)) for p in paths}
        if kind=='skin':
            notes = forge_skin.check(job, bind, home, imports, references, art, data, fixed)
        else:
            notes = checker(job, bind, home, imports, references)
        for warning in notes:
            warnings.append({'job':key, 'warning':warning})
        covered.update(paths)
    for job in map_jobs:
        # A passing map route cannot launder an unverified source image.
        for name in pictures.intersection(job['imports']) - used:
            forge_media.source(name, job['media'][name], doctor, bind)
    require(pictures<=covered, 'unverified pictures ' + str(sorted(pictures-covered)))
    if data['actor']=='sprite':
        require(actors=={k for k,g in inventory.items() if g['role']=='actor'}, 'missing character job')
    if 'map_bundle' in art:
        require(any(j['bundle']==art['map_bundle'] for j in map_jobs), 'wrong map bundle')
    return warnings
