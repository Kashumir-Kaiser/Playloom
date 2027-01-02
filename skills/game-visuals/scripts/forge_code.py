"""Rebuild code art with the pinned generator. Never execute a supplied command or module."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from forge_bridge import digest, read

# All paths go through the project's evidence binder. No arbitrary tool or flag passthrough.
RECIPES = {
    'pixels': ('render_pixelspec', ('spec',), ('--build-clips',)),
    'svg': ('svg_render', ('svg', 'palette'), ('--crisp', '--zoom', '4')),
    'rig': ('rig_animate', ('rig', 'anim'), ('--build-clips',)),
    'fx': ('fx_build', ('spec',), ('--build-clips', '--export-runtime')),
    'tiles': ('autotile_build', ('material-spec',), ()),
    'layout': ('layout_build', ('spec',), ('--preview',)),
    'parallax': ('parallax_build', ('spec',), ('--validate', '--sweep-frames', '49')),
    'ambient': ('ambient_bake', ('plate', 'spec'), ('--preview',)),
}


def qa(report):
    checks = report['checks']
    if not checks or report['status'] not in ('pass', 'warn') or any(
            c['status'] not in ('pass', 'warn') for c in checks):
        raise ValueError('Forge QA failed, missing checks or unknown verdict')
    warnings = [json.dumps(c, sort_keys=True) for c in checks if c['status'] == 'warn']
    if report['status'] == 'warn' and not warnings:
        raise ValueError('unspecified Forge warning')
    return warnings


def render(job, bind, home, out):
    tool, fields, flags = RECIPES[job['kind']]
    script = home.resolve() / 'skills/codeart2d/scripts' / (tool + '.py')
    args = ['render'] if tool == 'svg_render' else []
    if job['kind'] == 'layout':
        material = out.parent / 'materials'
        rows, warnings = render({'kind':'tiles', 'material-spec':job['material-spec']}, bind, home, material)
        tiles = [material / row['path'] for row in rows if row['path'].endswith('.tileset.json')]
        selected = [p for p in tiles if p.name == job['tileset']]
        if len(selected) != 1:
            raise ValueError('select one verified tileset')
        args.extend(['--tiles', str(selected[0])])
    else:
        warnings = []
    for name in fields:
        args.extend(['--' + name, str(bind(job[name]).resolve())])
    subprocess.run([sys.executable, '-B', str(script), *args, *flags, '--output-dir',
                    str(out), '--strict-qc'], cwd=out.parent, check=True, timeout=240,
                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=''),
                   stdout=subprocess.DEVNULL)
    if tool == 'ambient_bake':
        return read(out / 'ambient-loop.json')['frames'], qa(read(out / 'ambient-qa.json'))
    meta = read(out / 'codeart-meta.json')
    if (meta['schema'] != 'codeart2d.codeart_meta.v1' or meta['placeholder'] is not False
            or meta['art_source'] != 'code' or Path(meta['generator']).stem != tool):
        raise ValueError('wrong generator or placeholder output')
    report = meta['qa']
    if tool=='autotile_build':
        # Flat, fixed-margin materials have no periodic noise to perturb.
        # The exhaustive adjacency and random-map seam comparisons still run.
        report = dict(report, checks=[c for c in report['checks'] if not (
            c['id'].endswith('/nonperiodic_control') and c['status']=='skipped' and c['value'] is None
            and c.get('note')=='the set has no periodic noise to detune (flat fills, fixed margins)')])
    warnings.extend(qa(report))
    if tool == 'fx_build':
        # This module was just generated in a fresh directory from a declarative spec.
        warnings.extend(qa(read(out / 'fx-verify.json')))
    return meta['outputs'], warnings


def check(job, bind, home, imports, references):
    if job['disclosure'] != 'code-drawn, no image model':
        raise ValueError('disclose code art')
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'build'
        rows, warnings = render(job, bind, home, out)
        if job['kind'] in ('rig','fx','ambient') or (job['kind']=='pixels' and
                any(Path(r['path']).name=='clips.json' for r in rows)):
            playback(job,bind,rows,out)
        artifacts = set()
        for row in rows:
            path = (out / row['path']).resolve()
            path.relative_to(out.resolve())
            if digest(path) != row['sha256']:
                raise ValueError('code art digest mismatch')
            if (path.suffix in ('.png', '.svg', '.mjs', '.json')
                    and not path.name.startswith(('preview', 'review', 'debug', 'sweep', 'validate-'))
                    and not path.name.endswith('-qa.json')):
                artifacts.add(row['sha256'])
        if not imports or not imports <= artifacts:
            raise ValueError('code art imports differ from strict rebuild')
    return warnings


def playback(job, bind, rows, out):
    """A subset of a clip or the wrong action must not count as animation."""
    if job['kind'] == 'ambient':
        expected = [r['sha256'] for r in rows]
        loop = read(out/'ambient-loop.json')
        durations = loop['durations_ms']
    else:
        manifest = job.get('clips','clips.json')
        if manifest not in [row['path'] for row in rows if Path(row['path']).name=='clips.json']:
            raise ValueError('select one exported clip manifest')
        path = out / manifest
        doc = read(path)
        if job.get('action') not in doc['clips']:
            raise ValueError('select an exported action')
        sequence = doc['clips'][job['action']]
        frames = doc['frames']
        by_name = {r['name']:r for r in frames}
        expected = []
        for index in sequence['frames']:
            frame = frames[index] if type(index) is int else by_name[index]
            expected.append(digest(path.parent / frame['file']))
        durations = sequence['duration_ms']
        if type(durations) is int:
            durations = [durations]*len(expected)
    actual = job['playback']
    if (not expected or len(actual)!=len(expected) or set(job['imports'])!={r['file'] for r in actual}
            or [digest(bind(r['file'])) for r in actual]!=expected
            or [r['duration_ms'] for r in actual]!=durations):
        raise ValueError('wrong clip, frame order or duration')
