"""Check visual comparison receipts. Humans verify the actual render and model provenance."""
import hashlib
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'game-visuals' / 'scripts'))
import art_gate
import hd2d


def _inspect(path, inspected=None):
    source = ['-v', 'error', '-protocol_whitelist', 'file', '-i', str(path)]
    try:
        probe = subprocess.run(
            ['ffprobe', *source, '-select_streams', 'v:0', '-count_frames',
             '-show_entries', 'stream=duration_ts,time_base,nb_read_frames,avg_frame_rate,r_frame_rate', '-of', 'json'],
            capture_output=True, timeout=30, check=True)
        stream = json.loads(probe.stdout)['streams'][0]
        if probe.stderr or int(stream['nb_read_frames']) < 2:
            return 'expected multiple decodable frames'
        if int(stream['duration_ts']) * Fraction(stream['time_base']) != 4:
            return 'video duration must be exactly 4.0 seconds'

        fps = Fraction(stream['avg_frame_rate'])
        if (fps not in (30,60) or int(stream['nb_read_frames']) != 4*fps
                or Fraction(stream['r_frame_rate']) != fps):
            return 'expected 120 or 240 frames at 30 or 60 fps'
        if inspected is not None:
            if (min(inspected) != 0 or not 3*fps <= max(inspected) < 4*fps
                    or not any(fps <= index < 3*fps for index in inspected)):
                return 'inspect actual opening, action and outcome frames within the clip'
        # Counting frames alone would accept an image repeated for four seconds.
        motion = subprocess.run(
            ['ffmpeg', *source, '-map', '0:v:0', '-vf', 'mpdecimate', '-frames:v', '12',
             '-fps_mode', 'passthrough', '-f', 'framemd5', '-'],
            capture_output=True, timeout=30, check=True)
        if motion.stderr or sum(line.startswith(b'0,') for line in motion.stdout.splitlines()) < 12:
            return 'insufficient visible motion'
        # Decode small luminance samples from all four seconds. Reject empty leaders,
        # blank outcomes and isolated changes confined to one instant.
        preview = subprocess.run(
            ['ffmpeg', *source, '-map','0:v:0','-vf','fps=4,scale=64:36','-pix_fmt','gray',
             '-frames:v','16','-f','rawvideo','-'], capture_output=True, timeout=30, check=True)
        size = 64 * 36
        frames = [preview.stdout[i:i+size] for i in range(0,len(preview.stdout),size)]
        if (preview.stderr or len(preview.stdout) != 16*size
                or any(max(f)-min(f) < 8 for f in frames)):
            return 'missing or blank gameplay sample'
        changes = [sum(abs(a-b) > 8 for a,b in zip(x,y)) for x,y in zip(frames,frames[1:])]
        if sum(n >= 4 for n in changes) < 3:
            return 'missing sustained visible motion'
    except FileNotFoundError as exc:
        return f'{exc.filename} is required to verify clips'
    except (subprocess.SubprocessError, OSError, IndexError, KeyError, ValueError,
            TypeError, ZeroDivisionError):
        return 'cannot decode or verify video'


def validate_media(manifest, root, decode=True):
    """Return all blocking issues for a single axis under the planning directory."""
    if not isinstance(manifest, dict):
        return ['comparison must be an object']
    axis = manifest.get('axis')
    if not isinstance(axis, str) or not axis.strip():
        return ['missing comparison axis']
    options = manifest.get('options')
    if not isinstance(options, list) or len(options) < 2:
        return ['at least two visual options required']
    root = Path(root).resolve()
    issues = []
    seen = {key: set() for key in ('id', 'run_id', 'kind', 'footage')}
    for index, option in enumerate(options, 1):
        label = f'{axis} option {index}'
        if not isinstance(option, dict):
            issues.append(f'{label}: expected an object')
            continue
        if option.get('model') != 'gpt-6-luna':
            issues.append(f'{label}: requires gpt-6-luna')
        for key in ('id', 'run_id', 'kind'):
            value = option.get(key)
            if not isinstance(value, str) or not value.strip():
                issues.append(f'{label}: missing {key}')
                continue
            value = value.strip()
            if key == 'kind':
                value = hd2d.direction(value)
                if axis.strip() == 'visual_dimension':
                    if value not in art_gate.LAYOUT:
                        issues.append(f'{label}: kind must specify 2D, 2.5D, HD-2D or 3D')
            if value in seen[key]:
                issues.append(f'{label}: duplicate {key}')
            seen[key].add(value)

        clip = option.get('clip')
        try:
            if not isinstance(clip, str) or Path(clip).is_absolute():
                raise ValueError
            path = (root / clip).resolve(strict=True)
            path.relative_to(root)
            if not path.is_file():
                raise ValueError
            digest = hashlib.sha256()
            with path.open('rb') as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b''):
                    digest.update(chunk)
        except (OSError, ValueError, RuntimeError):
            issues.append(f'{label}: expected a readable clip inside the planning directory')
            continue
        if digest.digest() in seen['footage']:
            issues.append(f'{label}: duplicate footage')
            continue
        seen['footage'].add(digest.digest())
        if decode:
            error = _inspect(path)
            if error:
                issues.append(f'{label}: {error}')
    return issues


def art_receipt(option, root, brief):
    receipt = art_gate.inspect(root, option['art'])
    if receipt['intent'] != brief or hd2d.direction(option['kind']) != hd2d.direction(brief['kind']):
        raise ValueError('changed proposed direction')
    if receipt['author'] != option['run_id'].strip() or receipt['clip'] != option['clip']:
        raise ValueError('wrong creator or footage')
    if brief['view'] != 'screen':
        art = art_gate.read(art_gate.local(root,option['art']))
        option['_world'] = art_gate.read(art_gate.local(root,art['camera']))
    return {k: receipt[k] for k in ('snapshot','reviewer','review_sha256','frames','memory',
        'blind_motion_reviewer','motion_sha256','blind_sha256') if k in receipt}


def validate(manifest, root, briefs=None):
    issues = validate_media(manifest, root, decode=False)
    if issues:
        return issues
    options = manifest['options']
    try:
        art_gate.briefs(manifest['axis'], [o['id'].strip() for o in options], briefs)
    except art_gate.ERRORS as e:
        return [f'invalid registered visual directions: {e}']
    people = {o['run_id'].strip() for o in options}
    for option in options:
        key = option['id'].strip()
        try:
            result = art_receipt(option, Path(root), briefs[key])
            ids={result['reviewer']}
            if 'blind_motion_reviewer' in result:
                ids.add(result['blind_motion_reviewer'])
            if ids & people:
                raise ValueError('reviewer reused or authored an option')
            error = _inspect(Path(root)/option['clip'], result['frames'])
            if error:
                raise ValueError(error)
            people.update(ids)
            option['inspection'] = result
        except art_gate.ERRORS as e:
            issues.append(f'{key}: art blocked: {e}')
    tracks = [o.pop('_world',None) for o in options]
    if not issues:
        try:
            worlds = [w for w in tracks if w is not None]
            for other in worlds[1:]:
                art_gate.shot_camera.compare(worlds[0],other)
            art_gate.memory_gate.compare([o['inspection']['memory'] for o in options])
        except art_gate.ERRORS as e:
            issues.append(f'incompatible camera or memory runs: {e}')
    return issues
