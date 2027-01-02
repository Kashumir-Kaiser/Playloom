"""Bind a declared view, runtime, art sources and independent inspection to one revision."""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

import assembly
import grounding
import performance
import motion_review
import memory_gate
import backdrop
import board
import hd2d
import hybrid
import character
import scene
from forge_bridge import LOCK, digest, read

VIEWS = ('side', 'front', 'top-down', 'oblique', 'isometric', 'first-person',
         'third-person', 'screen', 'xr')
LAYOUT = {'2d': ('sprite', 'layers'), '2.5d': ('sprite', 'mesh'),
          hd2d.PROFILE: ('sprite', 'layers'), '3d': ('mesh', 'mesh')}
CHECKS = ('silhouette', 'style', 'perspective', 'occlusion', 'contact', 'motion',
          'readability', 'finish')
ERRORS = (IndexError, ArithmeticError, KeyError, ValueError, TypeError, AttributeError, OSError, RuntimeError, subprocess.SubprocessError)


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def text(s, n=1):
    return isinstance(s, str) and len(s.strip()) >= n and s.strip().lower() not in (
        'placeholder', 'tbd', 'todo', 'pending', 'unknown', 'none', 'n/a')


def number(n):
    return type(n) in (int, float) and math.isfinite(n)


def intent(spec):
    fmt, view, proj = spec['format'], spec['view'], spec['projection']
    need(text(spec['kind']) and text(spec['style']), 'missing option kind or art style')
    need(fmt in LAYOUT and view in VIEWS, 'unknown geometry or view')
    if hd2d.PROFILE in (hd2d.direction(spec['style']), hd2d.direction(spec['kind'])):
        need(fmt == hd2d.PROFILE, 'HD-2D requires its own rendering profile')
    need(proj in ('orthographic', 'perspective'), 'unknown projection')
    if fmt in ('2d', hd2d.PROFILE) or view in ('isometric', 'screen'):
        need(proj == 'orthographic', 'flat or isometric work requires orthographic projection')
    if view in ('first-person', 'third-person', 'xr'):
        need(LAYOUT[fmt][1] == 'mesh' and proj == 'perspective', 'immersive view requires a perspective world')
    if fmt == hd2d.PROFILE:
        need(hd2d.direction(spec['style']) != hd2d.PROFILE, 'name the underlying pixel style separately')
    if view == 'screen':
        need(fmt == '2d', 'screen comparisons use layers')
    if view == 'xr':
        need(fmt == '3d', 'XR needs a spatial scene')


def briefs(axis, ids, table):
    need(isinstance(table, dict) and set(table) == set(ids), 'register a brief for every ID')
    seen = set()
    for spec in table.values():
        intent(spec)
        kind = hd2d.direction(spec['kind'])
        if axis == 'visual_dimension':
            need(kind == spec['format'], 'kind contradicts geometry')
        if axis == 'camera':
            need(kind == spec['view'], 'camera kind must name its view')
        if axis == 'art_direction':
            need(kind == hd2d.direction(spec['style']), 'kind contradicts art style')
        need(kind not in seen, 'duplicate visual direction')
        seen.add(kind)
    if axis == 'art_direction':
        need(len({s['style_sha256'] for s in table.values()}) == len(table), 'reuse of an art direction')
        fixed = ('format','view','projection')
    else:
        fixed = ('style', 'style_sha256')
        if axis == 'camera':
            fixed += ('format',)
    need(len({s.get('take') for s in table.values()})==1,'compare the same motion take')
    for name in fixed:
        need(len({s[name] for s in table.values()}) == 1, 'keep the same ' + name)


def register(root, axis, ids, table):
    designs=set()
    for spec in table.values():
        book=scene.lock(spec, lambda name: local(root,name), register=True)
        take=book.get('spatial',{}).get('takes',{}).get(spec.get('take'))
        designs.add((book['design'],json.dumps(take,sort_keys=True)))
    need(len(designs)==1,'compare the same scene, actors and actions')
    briefs(axis, ids, table)


def camera(spec, data, *, articulated=False):
    intent(spec)
    fmt, view, proj = spec['format'], spec['view'], spec['projection']
    need((data['format'], data['projection']) == (fmt, proj), 'wrong runtime projection or format')
    actor, world = LAYOUT[fmt]
    if fmt == '2d' and data['actor'] in ('vector','ui'):
        actor = data['actor']
    need((data['actor'], data['world']) == (actor, world), 'wrong actor or world geometry')
    if world == 'mesh':
        faces = data.get('mesh_faces', data.get('geometry', {}).get('staticTriangles'))
        need(type(faces) is int and faces > 0 and text(data['occlusion'], 15), 'need mesh and depth evidence')
        if actor == 'mesh':
            count = data['geometry']['dynamicTriangles']
            need(type(count) is int and count > 0, 'missing modeled actor')
    if proj == 'perspective':
        fov = data.get('vertical_fov_deg', data.get('vertical_fov_degrees'))
        need(number(fov) and 0 < fov < 180, 'invalid vertical FOV')
    if view == 'xr':
        need(data['stereo'] is True and number(data['ipd_m']) and 0 < data['ipd_m'] < .15,
             'missing stereo evidence')
    rows = data['samples']
    need(isinstance(rows, list) and len(rows) >= 3, 'capture start, action and outcome')
    if fmt == hd2d.PROFILE:
        geometry = data.get('geometry', {})
        need(not any((data.get('mesh_faces'),geometry.get('staticTriangles'),
                      geometry.get('dynamicTriangles'))), 'HD-2D requires a layered 2D world')
        hd2d.validate(data.get('hd2d'), rows)
    last = -1
    for row in rows:
        need(type(row['frame']) is int and row['frame'] > last, 'unordered frame samples')
        last = row['frame']
        for key in ('hero','camera'):
            vec = row[key]
            need(isinstance(vec, list) and len(vec) == 3 and all(map(number,vec)), 'invalid ' + key)
        a, b = row['near_px'], row['far_px']
        need(number(a) and number(b) and min(a,b) > 0, 'invalid scale probes')
        need(a > b * 1.02 if proj == 'perspective' else abs(a/b - 1) <= .01,
             'scale at depth contradicts projection')
        pitch = row.get('pitch_deg', data.get('pitch_degrees'))
        if world == 'mesh' or view in ('top-down','isometric','oblique'):
            need(number(pitch) and abs(pitch) <= 90, 'missing or invalid camera pitch')
            pitch = abs(pitch)
            if view == 'top-down':
                need(pitch >= 75, 'not overhead')
            if view in ('side', 'front'):
                need(pitch <= 10, 'not level')
            if view == 'oblique':
                need(10 < pitch < 75, 'not oblique')
            if view == 'isometric':
                yaw = row.get('yaw_deg', data.get('yaw_degrees'))
                need(number(yaw) and abs(abs(yaw) % 90 - 45) <= 2 and abs(pitch-35.264) <= 2,
                     'not true isometric, use oblique for dimetric')
        if view == 'first-person':
            need(math.dist(row['camera'], row['hero']) <= .05, 'use the eye socket as first-person origin')
        if view == 'third-person':
            need(math.dist(row['camera'], row['hero']) > 0, 'third-person camera coincides with actor')
    if view != 'screen' and not articulated:
        need(any(len({tuple(row[key]) for row in rows}) > 1 for key in ('hero','camera')),
             'missing movement probe')


def local(root, name):
    need(text(name) and not Path(name).is_absolute(), 'need a relative evidence path')
    path = (root / name).resolve(strict=True)
    path.relative_to(root.resolve())
    need(path.is_file() and path.stat().st_size, 'empty or missing evidence ' + name)
    return path


def forge(path, assets, refs, sprite):
    meta = read(path)
    need(meta['commit'] == LOCK['commit'] and meta['route'] in ('host_image','existing','api')
         and text(meta['credit']), 'unverified Forge revision, route or credit')
    outputs = meta['outputs']
    for name, sha in outputs.items():
        need(digest(local(path.parent, name)) == sha, 'changed Forge output ' + name)
    def report(name):
        need(name in outputs, 'missing Forge output ' + name)
        return read(local(path.parent, name))
    doctor = report('doctor.json')
    need(doctor['overall'] in ('OK','WARN'), 'Forge preflight failed')
    if meta['route'] == 'host_image':
        need('image_gen' in doctor['host']['tools'], 'missing image route declaration')
    warnings = []
    if sprite:
        master = report('master/master.json')
        pipeline = report('sprite/pipeline-meta.json')
        qc = report('qc/sheet-qc.json')
        need(master['route'] == meta['route'] and master['identity_recap']
             and meta['master_source'] in refs and master['provenance']['source_sha256'] == meta['master_source']
             and meta['master_source'] in outputs.values(),
             'missing approved sprite master')
        frames = meta['frames']
        need(frames and len(set(frames)) == len(frames) == pipeline['qc_summary']['valid_frame_count']
             and all(outputs[f] in assets for f in frames), 'runtime frames differ from Forge export')
        need([outputs[f] for f in frames] == [item['sha256'] for item in qc['inputs']]
             and pipeline['provenance']['input_sha256'] == meta['sheet_source'],
             'sprite QC covers a different sheet or frame order')
        need(pipeline['schema'] == 'generate2dsprite.pipeline_meta.v2'
             and qc['schema'] == 'generate2dsprite.sheet_qc.v1' and qc['check'] == 'frames'
             and pipeline['anchor_mode'] == 'feet' and not any(c['status'] == 'fail' for c in qc['checks']),
             'invalid Forge QA')
        need(pipeline['qa']['status'] in ('pass','warn') and qc['status'] in ('pass','warn')
             and not any(pipeline[k] for k in ('empty_frames','output_edge_touch_frames','paste_clamped_frames')),
             'sprite QA failed or clipped')
        warnings.extend(master['warnings'])
        warnings.extend(c['id'] for c in qc['checks'] if c['status'] == 'warn')
        if pipeline['qa']['status'] == 'warn':
            warnings.append('pipeline')
    if 'map_source' in meta:
        d = report('map/conform.json')
        need(d['schema'] == 'generate2dmap.conform.v1'
             and d['source']['sha256'] == meta['map_source'] and d['qa']['status'] == 'pass'
             and d['output']['sha256'] == outputs['map/background.png']
             and outputs['map/background.png'] in assets, 'map QA failed or wrong background')
        warnings.extend(d['warnings'])
    else:
        need(sprite, 'missing Forge map')
    return warnings


def inspect(root, name, production=False, prepare=False):
    path = local(root, name)
    art = read(path)
    spec = art['intent']
    need(text(art['author']) and art['author'] == art['author'].strip(), 'missing creator ID')
    need(art['stage'] == ('production' if production else 'demo'), 'wrong approval stage')
    need(art['placeholders'] is False, 'placeholder art')
    approval = art['approval']
    need(approval['status'] == 'approved' and text(approval['source'], 8), 'master approval missing')
    if production:
        need(approval['source'].startswith(('message:', 'project:')) and text(approval['source'].split(':',1)[1]),
             'require user-approved master or approved project record')
    files = {name: digest(path)}
    def bind(key):
        p = local(root, key)
        files[key] = digest(p)
        return p
    for key in ('clip','build','camera','replay'):
        bind(art[key])
    if not production:
        profile = read(bind(art['profile']))
        bind(art['driver'])
    for key in ('assets','references'):
        need(isinstance(art[key], list) and art[key], 'missing ' + key)
        for item in art[key]:
            bind(item)
    refs = {files[x] for x in art['references']}
    need(set(approval['sha256']) == refs, 'master changed since approval')
    assets = {files[x] for x in art['assets']}
    data = read(local(root, art['camera']))
    actors = {k for k,g in art['inventory'].items() if g['role']=='actor'}
    camera(spec, data, articulated=bool(actors))
    sprite = data['actor'] == 'sprite'
    if data['actor'] in ('vector','ui'):
        need(text(art['source_credit'], 8), 'missing vector/UI provenance')
    if data['world'] == 'mesh':
        bind(art['geometry_source'])
        if art.get('raster') is False:
            need(text(art['source_credit'], 8), 'missing model provenance')
    if spec['format'] == hd2d.PROFILE:
        need('geometry_source' not in art, 'a modeled environment belongs in 2.5D')
    if spec['view'] == 'xr':
        bind(art['stereo_capture'])
    warnings = []
    if sprite or art.get('forge') or art.get('raster') is not False:
        warnings = forge(bind(art['forge']), assets, refs, sprite)
    landmarks = backdrop.validate(spec, data) if data['world'] == 'mesh' else set()
    book = scene.lock(spec, bind)
    need(book['key'] in art['references'], 'scene reference outside approved set')
    weightless=False
    if actors:
        rigs=book['spatial']['takes'][spec['take']]['actors']
        weightless=all((performance.carrier(s) or s)['kind']=='zero_g'
                       for rig in rigs.values() for s in rig['actions'])
    visible = scene.inventory(art,data,landmarks,weightless=weightless)
    count, viewport = scene.media(local(root, art['clip']), files[art['clip']])
    need(data['samples'][0]['frame'] == 0 and data['samples'][-1]['frame'] < count,
         'camera samples must start at zero and exist in the clip')
    if data['world']=='layers' and spec['view']!='screen':
        warnings.extend(grounding.maps(art, spec, assets, viewport, bind))
    if landmarks:
        need(viewport == data['backdrop']['viewport_px'], 'camera viewport differs from video')
    criteria = CHECKS + (('background',) if landmarks else ())
    if spec['format'] == hd2d.PROFILE:
        criteria += hd2d.CRITERIA
        on, off = bind(art['effects_on']), bind(art['effects_off'])
        need(files[art['effects_on']] != files[art['effects_off']], 'identical HD-2D frames')
        hd2d.compare(local(root,art['clip']), on, off, data['hd2d'])
    evidence = {}
    if spec['format'] in ('2.5d','3d'):
        quality = read(bind(art['quality']))
        clip = local(root,art['clip'])
        try:
            if spec['format']=='2.5d':
                criteria += ('sprite_shading','prop_volume')
                evidence = hybrid.inspect(quality,art,book['spatial'],bind,visible,clip,weightless=weightless)
            else:
                criteria += ('character_scale','animation','foliage_stability','render_treatment')
                evidence = character.inspect(quality,art,book['spatial'],bind,data,visible,clip,count,viewport)
        except subprocess.SubprocessError as exc:
            raise ValueError('cannot decode spatial evidence') from exc
    if actors:
        plan = book['spatial']
        take = plan['takes'][spec['take']]
        need(set(art['traces'])==actors,'cover every registered actor')
        if any(rig['motion']=='biped' for rig in take['actors'].values()):
            criteria += ('anatomy',)
        if spec['format']=='3d':
            need(quality['actor']==take['hero'],'quality and primary rig differ')
            if plan['motion']=='other':
                need(art['traces'][take['hero']]==art['quality'],'use the inspected 3D rig trace')
        evidence['actions']=performance.inspect(plan,art,data,files,bind,count,viewport)
        evidence['assemblies'] = assembly.inspect(take,art,files,bind,count,viewport)
        mounts = {s['mount'] for rig in take['actors'].values() for action in rig['actions']
                  if (s := performance.carrier(action)) and 'mount' in s}
        evidence['joins'] = grounding.inspect(art,plan,mounts,bind(art['clip']),viewport,visible,bind)
        if evidence['joins'] or spec['format'] in ('2d','hd-2d'):
            criteria += ('layer_order','prop_footing')
    if not production:
        memory = memory_gate.inspect(profile, local(root,art['clip']), files[art['clip']],
                                     memory_gate.revision(art,files), count, viewport)
    snapshot = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    result = dict(snapshot=snapshot, warnings=warnings, criteria=criteria, author=art['author'],
                  intent=spec, build=art['build'], clip=art['clip'])
    if not production:
        result['memory'] = memory
    if evidence:
        result['quality'] = evidence
    if prepare:
        return dict(result, reference=book['key'], visible=visible)
    review_path = local(root, art['review'])
    review = read(review_path)
    rid = review['reviewer']
    need(text(rid) and rid.strip() == rid and rid != art['author'], 'need independent reviewer')
    need(review['model'] == 'gpt-6-luna' and review['fork_turns'] == 'none', 'need fresh Luna review')
    need(review['snapshot'] == snapshot, 'art review is stale')
    need(review['status'] == 'pass' and review['blockers'] == [], 'unresolved art blockers')
    first = review['first_read']
    need(text(first['light_and_scale'], 20) and text(first['weakest_join'], 20)
         and first['light_and_scale'] != first['weakest_join'] and first['mismatches'] == [],
         'need independent clip observations without unresolved mismatches')
    for key in ('format','projection','view'):
        need(review['observed'][key] == spec[key], 'observed ' + key + ' contradicts brief')
    notes = [review['notes'].get(key) for key in criteria]
    need(all(text(n, 16) for n in notes) and len(set(notes)) == len(notes), 'incomplete visual inspection')
    need(not warnings or text(review.get('warning_resolution'), 24), 'unresolved Forge warnings')
    sampled = {row['frame'] for row in data['samples']}
    seen = set(review['frames'])
    need(all(type(i) is int for i in seen) and seen <= sampled and len(seen) >= 3 and max(seen) == max(sampled)
         and min(seen) == min(sampled), 'review first, action and outcome samples')
    need(review.get('motion_frames')==[0,count-1] and all(type(i) is int for i in review['motion_frames']), 'review the full animation, including stop and recovery')
    if actors:
        for stats in evidence['joins'].values():
            need(all(s['frame'] in seen for s in stats), 'review all layer crossings')
        if any(a.get('support')=='horse' for a in evidence['actions'].values()):
            motion_review.support_notes(first['weakest_join'],review['notes']['contact'],
                                        review['notes']['motion'])
        performance.review(evidence['actions'],review)
        assembly.review(evidence['assemblies'], review)
        director_path = local(root, art['motion_review'])
        blind_path = local(root, art['blind_motion'])
        observer = motion_review.check(read(director_path), read(blind_path), evidence['actions'],
                                       snapshot, files[art['clip']], count, [art['author'], rid])
        result.update(blind_motion_reviewer=observer, motion_sha256=digest(director_path),
                      blind_sha256=digest(blind_path))
        need(review['observed'].get('motion')==book['spatial']['motion'],
             'independent observer must identify the same rig')
    if spec['format']=='2.5d':
        need(set(evidence['frames']) <= seen, 'inspect both lighting poses')
    if spec['format']=='3d':
        observed = review['observed'].get('low_poly')
        need(type(observed) is bool and (not observed or scene.explicit_low_poly_source(spec.get('low_poly_request'))),
             'review visible faceting against explicit low-poly authorization')
    scene.review(review['assets'], visible, seen)
    if spec['format'] == hd2d.PROFILE:
        need(data['hd2d']['frame'] in seen, 'review the matched lighting frames')
    result.update(reviewer=rid, review_sha256=digest(review_path), frames=sorted(seen))
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=('prepare','check'))
    p.add_argument('root', type=Path)
    p.add_argument('art')
    p.add_argument('--production', action='store_true')
    p.add_argument('--board', type=Path, help='create a new offline HTML inspection board during prepare')
    args = p.parse_args()
    try:
        result = inspect(args.root, args.art, args.production, args.command == 'prepare')
        if args.board:
            need(args.command == 'prepare', 'use --board with prepare')
            board.write(args.board, args.root, result)
        print(json.dumps(result, indent=2))
    except ERRORS as exc:
        p.error(f'art blocked: {exc}')
