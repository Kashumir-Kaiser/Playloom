"""Recheck a playable map with the pinned Forge tools, using only trusted programs."""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def check(job, bind, home, imports, references):
    """Return upstream warnings. A failed or skipped browser check blocks the gate."""
    require(job.get('kind') == 'map', 'expected map job')
    require(job.get('mode', 'scene') in ('scene', 'page'), 'unknown map mode')
    declared = job.get('imports')
    require(isinstance(declared, list) and declared and len(set(declared)) == len(declared),
            'map imports must be distinct project paths')
    paths = [bind(p) for p in declared]
    require({sha(p) for p in paths} == set(imports), 'map import hashes changed')
    bundle = bind(job['bundle'])
    require(bundle in paths, 'bundle must be an imported file')
    scripts = Path(home) / 'skills/generate2dmap/scripts'
    def run(tool, *args):
        try:
            result = subprocess.run([sys.executable, '-B', str(scripts / (tool + '.py')), *map(str, args)],
                                    capture_output=True, text=True, timeout=600, check=True)
        except (OSError, subprocess.SubprocessError) as exc:
            detail = getattr(exc, 'stderr', '') or str(exc)
            raise ValueError(f'{tool} failed: {detail[-1200:]}') from exc
        return result
    page_data = []
    if job.get('mode', 'scene') == 'page':
        page = job['page']
        require(page.get('tool') in ('top_down','side_view'), 'unsupported page tool')
        data = page.get('data')
        require(isinstance(data, list) and data and len(set(data)) == len(data), 'page needs distinct packed data files')
        page_data = [bind(p) for p in data]
    warnings = []
    with tempfile.TemporaryDirectory(prefix='playloom-map-') as tmp:
        root = Path(tmp)
        run('map_bundle', 'validate', '--bundle', bundle, '--require-sha256', '--report', root/'bundle.json')
        report = read(root/'bundle.json')
        require(report['status'] == 'pass' and all(c['status'] == 'pass' for c in report['checks']),
                'map bundle failed')
        # The report paths are relative to its own location. Resolve them and
        # require each input to be an actual imported file in the project.
        bundle_inputs = set()
        for item in report['inputs']:
            path = (root / item['path']).resolve()
            require(path in paths and sha(path) == item['sha256'], 'map input outside imports or changed: ' + item['path'])
            bundle_inputs.add(path)
        require(set(paths) == bundle_inputs | set(page_data), 'unrelated map imports')
        doc = read(bundle)
        require(doc.get('spawns') and any(doc.get(k) for k in ('interactions','anchors','portals')),
                'map needs a spawn and a route target')
        run('map_nav', 'check', '--bundle', bundle, '--output-dir', root/'nav')
        nav = read(root/'nav/nav-report.json')
        require(nav['status'] in ('pass','warn'), 'navigation failed')
        if nav['status'] == 'warn':
            warnings.extend('map navigation: ' + c['id'] + ' ' + json.dumps(c.get('value'),sort_keys=True)
                            for c in nav['checks'] if c['status'] == 'warn')
        run('build_scene_preview', '--bundle', bundle, '--output-dir', root/'scene', '--strict', '--verify')
        preview = read(root/'scene/preview-qa.json')
        require(preview['status'] == 'pass' and preview['verify']['status'] == 'pass'
                and preview['verify']['routesOk'] and preview['verify']['routes'] > 0,
                'scene browser verification failed or skipped')
        # Run the upstream runtime's own route traversal on the scene data.
        # Parse the JSON literal only. Never execute the generated HTML or project code.
        runtime = Path(home)/'skills/generate2dmap/references/runtime/map-runtime.mjs'
        js = """
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const {createMapRuntime,traverseRoutes}=await import(pathToFileURL(process.argv[1]));
const html=fs.readFileSync(process.argv[2],'utf8');
const match=html.match(/^const SCENE = (.*);$/m);
if (!match) throw Error('missing scene data');
const scene=JSON.parse(match[1]);
const world=createMapRuntime(scene.bundle,{materialGrid:scene.materialGrid});
const routes=traverseRoutes(world,{speed:scene.speed});
console.log(JSON.stringify({ok:routes.ok,count:routes.results.length}));
"""
        try:
            result = subprocess.run(['node','--input-type=module','-e',js,str(runtime),str(root/'scene/preview.html')],
                                    capture_output=True,text=True,check=True,timeout=600)
            routes = json.loads(result.stdout)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            raise ValueError('cannot verify scene runtime routes: ' + str(getattr(exc,'stderr','') or exc)[-1200:]) from exc
        require(routes['ok'] and routes['count'] > 0, 'scene runtime routes failed')
        if job.get('mode') == 'page':
            page = job['page']
            tool = page['tool']
            require(tool in ('top_down', 'side_view'), 'unsupported page tool')
            data = page['data']
            require(isinstance(data, list) and data, 'page needs packed data files')
            stage = root/'data'
            stage.mkdir()
            for name in data:
                path = bind(name)
                require(path in paths and not (stage/path.name).exists()
                        and path.suffix.lower() in ('.json','.png','.webp','.avif','.z','.mp3'),
                        'page data must be distinct imported assets')
                shutil.copyfile(path, stage/path.name)
            # Default game script is always the verified upstream script.
            run(tool, 'build', '--data', stage, '--output', root/'page.html')
            timing = []
            if tool == 'side_view':
                # The default 60 s renders thousands of unnecessary frames after
                # the runner finishes. Retain the upstream full-course checks.
                town = read(stage/'town.json')
                timing = ['--seconds', max(30, math.ceil(town['end']/7.5)+5), '--timeout', 540]
            run(tool, 'play', '--page', root/'page.html', '--output-dir', root/'play', *timing)
            played = read(root/'play/play.json')
            require(played['qa']['status'] in ('pass','warn') and not played['qa']['problems'],
                    'page play failed')
            if played['qa']['status'] == 'warn':
                warnings.extend('page play: ' + str(w) for w in played['qa']['warnings'])
    return warnings
