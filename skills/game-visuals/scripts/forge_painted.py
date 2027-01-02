"""Replay pinned Forge painted drawings and compare the actual runtime pixels."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def project_root(name, path):
    rel = Path(name)
    require(not rel.is_absolute() and '..' not in rel.parts, 'invalid project path')
    root = path
    for _ in rel.parts:
        root = root.parent
    require((root / rel).resolve() == path.resolve(), 'inconsistent project binding')
    return root


def local(root, base, name, bind):
    require(isinstance(name, str) and name and not Path(name).is_absolute(), 'invalid Forge input path')
    path = (base / name).resolve(strict=True)
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        raise ValueError('Forge input outside project: ' + name) from None
    require(bind(relative).resolve() == path and path.is_file(), 'unbound Forge input: ' + name)
    return path


def inputs(job, bind):
    plan = bind(job['plan']).resolve()
    root = project_root(job['plan'], plan)
    data = read(plan)
    sprite = local(root, plan.parent, data['sprite'], bind)
    sheets = {}
    for name, spec in data['sheets'].items():
        require(isinstance(name, str) and re.fullmatch('[a-z]+', name), 'invalid sheet name')
        directory = plan.parent / (spec.get('drawings') or name)
        record_path = local(root, directory, 'drawings.json', bind)
        record = read(record_path)
        require(record.get('schema') == 'generate2dsprite.painted_drawings.v1'
                and record.get('sheet') == name, 'invalid painted drawings record')
        painting_ref = record['painting']
        painting = local(root, record_path.parent.parent, painting_ref['path'], bind)
        require(sha(painting) == painting_ref['sha256'] and painting.stat().st_size == painting_ref['bytes'],
                'painting changed: ' + name)
        for drawing, info in record['drawings'].items():
            require(re.fullmatch(re.escape(name) + r'[1-9][0-9]*', drawing)
                    and info.get('file') == drawing + '.png', 'invalid drawing name')
            local(root, record_path.parent, info['file'], bind)
        sheets[name] = (record_path, painting)
    return plan, root, data, sprite, sheets


def source_paths(job, bind):
    plan, root, data, sprite, sheets = inputs(job, bind)
    return sorted({painting.relative_to(root).as_posix() for _, painting in sheets.values()})


def check(job, bind, home, imports, references):
    require(job.get('kind') == 'painted', 'expected painted job')
    require(type(job.get('legs')) is int and job['legs'] in (2, 4), 'declare two or four legs')
    plan, root, data, sprite, sheets = inputs(job, bind)
    require(isinstance(data.get('limbs'), str) and data['limbs'].strip(),
            'painted plan must describe the limbs')
    master = bind(job['master']).resolve()
    require(sha(master) in references, 'master is not approved')
    names = job.get('frames')
    require(isinstance(names, list) and len(names) >= 3 and len(set(names)) == len(names),
            'runtime needs distinct ordered frames')
    frames = [bind(name).resolve() for name in names]
    require({sha(p) for p in frames} == set(imports), 'runtime import hashes changed')
    require(all(p.suffix.lower() == '.png' for p in frames), 'runtime frames must be PNG')
    asks = job.get('asks')
    require(isinstance(asks, dict) and set(asks) == set(sheets), 'provide an ask.json for each sheet')
    scripts = Path(home) / 'skills/generate2dsprite/scripts'
    move = job['move']
    require(isinstance(move, str) and move in data['moves'], 'unknown painted move')

    def run(tool, *args):
        try:
            result = subprocess.run([sys.executable, '-B', str(scripts / (tool + '.py')), *map(str, args)],
                                    capture_output=True, text=True, timeout=600, check=True,
                                    env=dict(os.environ, PYTHONPATH='', PYTHONDONTWRITEBYTECODE='1'))
            return json.loads(result.stdout)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            raise ValueError(tool + ' failed: ' + str(getattr(exc, 'stderr', '') or exc)[-1200:]) from exc

    def same_pixels(a, b):
        from PIL import Image
        with Image.open(a) as first, Image.open(b) as second:
            return first.convert('RGBA').size == second.convert('RGBA').size and (
                first.convert('RGBA').tobytes() == second.convert('RGBA').tobytes())

    warnings = []
    with tempfile.TemporaryDirectory(prefix='playloom-painted-') as tmp:
        tmp = Path(tmp)
        for name, (record_path, painting) in sheets.items():
            ask = bind(asks[name]).resolve()
            ask_doc = read(ask)
            require(ask.name == 'ask.json' and ask_doc.get('sheet') == name
                    and ask_doc.get('kind') != 'hands', 'ask sheet mismatch')
            size = ask_doc['size']
            require(isinstance(size, list) and len(size) == 2
                    and all(type(v) is int and 0 < v <= 8192 for v in size), 'invalid ask size')
            fresh_ask = tmp / ('ask-' + name)
            asked = run('painted_motion', 'ask', '--plan', plan, '--sheet', name,
                        '--size', f'{size[0]}x{size[1]}', '--output-dir', fresh_ask)
            warnings.extend(asked.get('warnings', []))
            require(read(fresh_ask/'ask.json') == ask_doc, 'painted ask differs from replay: ' + name)
            replay = tmp / ('read-' + name)
            result = run('painted_motion', 'read', '--plan', plan, '--ask', fresh_ask,
                         '--painting', painting, '--output-dir', replay)
            original, rebuilt = read(record_path), read(replay / 'drawings.json')
            # The source path is relative to the output folder, so it changes in replay.
            def normalized(record):
                result = dict(record)
                result.pop('painting', None)
                return result
            require(normalized(original) == normalized(rebuilt), 'painted drawing metadata differs: ' + name)
            for item in original['drawings'].values():
                require(same_pixels(record_path.parent / item['file'], replay / item['file']),
                        'painted drawing pixels differ: ' + item['file'])
            warnings.extend(result.get('warnings', []))
        checked = run('painted_motion', 'check', '--plan', plan, '--move', move, '--output-dir', tmp/'check')
        joined = run('painted_motion', 'join', '--plan', plan, '--move', move, '--output-dir', tmp/'move')
        warnings.extend(checked.get('warnings', []))
        warnings.extend(joined.get('warnings', []))
        output = tmp/'move'
        if job.get('idle'):
            idle_path = bind(job['idle']).resolve()
            require(project_root(job['idle'], idle_path) == root, 'inconsistent idle binding')
            idle = read(idle_path)
            idle_master = local(root, idle_path.parent, idle['sprite'], bind)
            require(idle_master == master, 'idle sprite must be the approved master')
            require(isinstance(idle.get('sets'), dict) and len(idle['sets']) == 1,
                    'idle must use the single replayed move')
            for folder in idle['sets'].values():
                rec = local(root, idle_path.parent / folder, 'motion.json', bind)
                old = read(rec)
                new = read(output / 'motion.json')
                require(old == new, 'idle source motion differs from replay')
                for index in range(len(new['drawings'])):
                    old_frame = local(root, rec.parent, f'clean/frame_{index:03d}.png', bind)
                    require(same_pixels(old_frame, output / f'clean/frame_{index:03d}.png'),
                            'idle source pixels differ from replay')
            parts = run('living_idle', 'parts', '--parts', idle_path, '--output-dir', tmp/'parts')
            require(same_pixels(sprite, tmp/'parts/base.png'), 'painted sprite differs from idle base')
            rewritten = dict(idle, sprite=str(master), sets={name: str(output) for name in idle['sets']})
            new_idle = tmp/'idle.json'
            new_idle.write_text(json.dumps(rewritten), encoding='utf-8')
            living = run('living_idle', 'join', '--parts', new_idle, '--output-dir', tmp/'living')
            warnings.extend(parts.get('warnings', []))
            warnings.extend(living.get('warnings', []))
            output = tmp/'living'
        else:
            require(sprite == master, 'painted sprite must be the approved master')
        motion = read(output / 'motion.json')
        expected = sorted((output / 'clean').glob('frame_*.png'))
        require(len(expected) == len(frames), 'runtime frame count differs from replay')
        require(job.get('ticks') == motion['ticks'], 'runtime timing differs from replay')
        require(all(same_pixels(a, b) for a, b in zip(frames, expected)), 'runtime pose differs from replay')
        require(len({sha(p) for p in expected}) >= 3, 'painted move lacks distinct poses')
    return list(dict.fromkeys(str(w) for w in warnings))
