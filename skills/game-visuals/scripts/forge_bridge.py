"""Install and run a pinned checkout of 0x0funky/agent-sprite-forge (MIT)."""
import argparse
import hashlib
import json
import os
import tarfile
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

LOCK = json.loads(Path(__file__).with_name('forge-lock.json').read_text(encoding='utf8'))
DEFAULT = Path.home() / '.cache' / 'playloom' / LOCK['commit']


def location(root=None):
    if os.environ.get('PLAYLOOM_FORGE_HOME'):
        return Path(os.environ['PLAYLOOM_FORGE_HOME']).resolve()
    if root and (root / '.playloom/forge').is_dir():
        return root / '.playloom/forge'
    return DEFAULT


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
    return h.hexdigest()


def verify(directory):
    if directory.is_symlink():
        raise ValueError('linked Forge install')
    for item in directory.rglob('*'):
        if item.is_symlink() or (not item.is_dir() and item.relative_to(directory).as_posix() not in LOCK['files']):
            raise ValueError(f'unpinned Forge file: {item}')
    for name, expected in LOCK['files'].items():
        path = directory / name
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f'incomplete or modified Forge install: {name}')


def install(directory, source=None):
    if directory.exists():
        verify(directory)
        return
    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory.parent) as tmp:
        stage = Path(tmp) / 'stage'
        if source:
            for name in LOCK['files']:
                dest = stage / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / name, dest)
        else:
            url = f"https://codeload.github.com/{LOCK['repo']}/tar.gz/{LOCK['commit']}"
            with urllib.request.urlopen(url, timeout=90) as response, tarfile.open(
                    fileobj=response, mode='r|gz') as archive:
                for entry in archive:
                    if entry.isdir():
                        continue
                    name = entry.name.partition('/')[2]
                    if not entry.isfile() or name not in LOCK['files'] or entry.size > 32 << 20:
                        raise ValueError('unexpected Forge archive entry: ' + name)
                    dest = stage / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with archive.extractfile(entry) as data, dest.open('xb') as output:
                        shutil.copyfileobj(data, output)
        verify(stage)
        stage.rename(directory)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


OPTIONS = ('name','subject','identity','pose','role','finish','facing','key','background',
           'rows','cols','cell','anchor','cycle','size')


def build(args):
    verify(args.home)
    if args.anchor not in ('feet','center') or args.cycle not in ('walk','run','none'):
        raise ValueError('invalid anchor or cycle')
    if args.anchor != 'feet' and args.cycle != 'none':
        raise ValueError('a gait requires foot contact')
    if args.route not in ('existing','api','host_image','cli'):
        raise ValueError('invalid route')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    scripts = args.home.resolve() / 'skills'
    def run(group, tool, *flags):
        path = scripts / ('generate2d' + group) / 'scripts' / (tool + '.py')
        subprocess.run([sys.executable, '-B', str(path), *map(str, flags)],
                       cwd=out, check=True, timeout=180, stdout=subprocess.DEVNULL,
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=''))

    run('media', 'forge_doctor', '--no-exec', '--host-tools',
        'image_gen' if args.route == 'host_image' else 'none', '--save', 'doctor.json')
    doctor = read(out/'doctor.json')
    if doctor['overall'] not in ('OK','WARN'):
        raise ValueError('Forge preflight failed, inspect doctor.json')
    if args.route == 'host_image' and 'image_gen' not in doctor['host']['tools']:
        raise ValueError('image host capability not declared')
    meta = dict(commit=LOCK['commit'], route=args.route, credit=args.credit, outputs={},
                options={k: getattr(args,k) for k in OPTIONS})
    if not args.credit.strip() or not (args.sheet or args.map):
        raise ValueError('require art credit and a sprite sheet or map')
    if args.map:
        run('map','conform_background','conform','--input',args.map.resolve(),
            '--size',args.size,'--output-dir','map','--strict')
        meta['map_source'] = digest(args.map)
    if args.sheet:
        if not args.master or not args.subject or not args.identity:
            raise ValueError('approved master, subject and identity required')
        if min(args.rows, args.cols, args.cell) < 1:
            raise ValueError('positive sheet grid and cell size required')
        run('sprite','sheet_qc','spill','--input',args.sheet.resolve(),'--rows',args.rows,
            '--cols',args.cols,'--key',args.key if args.background=='chroma_key' else 'none',
            '--expect',args.rows*args.cols,'--output-dir','spill','--strict')
        run('sprite','master_still','approve','--still',args.master.resolve(),
            '--route',args.route,'--name',args.name,'--subject',args.subject,
            '--identity',args.identity,'--pose',args.pose,'--class',args.role,
            '--finish',args.finish,'--facing',args.facing,'--key',args.key,'--output-dir','master')
        run('sprite','generate2dsprite','process','--target','asset','--mode','sheet',
            '--input',args.sheet.resolve(),'--rows',args.rows,'--cols',args.cols,
            '--key',args.key,'--background-mode',args.background,
            '--output-dir','sprite','--align','feet' if args.anchor=='feet' else 'center',
            '--anchor-mode',args.anchor,
            '--max-body-scale-cv','0.12','--max-anchor-y-std','1','--cell-size',args.cell,'--scale-strategy','preserve','--strict-qc')
        frames = sorted((out/'sprite').glob('sheet-[0-9]*.png'), key=lambda p:int(p.stem.split('-')[-1]))
        if len(frames) != args.rows * args.cols:
            raise ValueError('frame count mismatch')
        if args.cycle != 'none' and (len(frames) < 4 or len(frames)%2):
            raise ValueError('gait requires at least four frames in two halves')
        if len(frames)>1:
            run('sprite','sheet_qc','frames','--frames',*frames,'--cycle',args.cycle,'--output-dir','qc','--strict')
        meta.update(sheet_source=digest(args.sheet), master_source=digest(args.master),
                    frames=[str(f.relative_to(out).as_posix()) for f in frames])
    for path in sorted(out.rglob('*')):
        if path.is_file() and path.suffix in ('.png','.json'):
            meta['outputs'][path.relative_to(out).as_posix()] = digest(path)
    receipt = out/'forge.json'
    receipt.write_text(json.dumps(meta, indent=2)+'\n', encoding='utf8')
    return receipt


def expansion(tool, src):
    # Upstream may exit zero for an optional sweep with holes.
    proc = subprocess.run([sys.executable,'-B',str(tool),'--strict-seams','--spec',str(src),
                           '--aspects','4:3','--aspect-policy','expand'], timeout=180,
                          capture_output=True, text=True)
    if proc.returncode:
        raise ValueError('Forge parallax coverage failed: '+proc.stderr[-400:])
    sweep = json.loads(proc.stdout)
    entries = sweep['aspect_sweep']['aspects']
    declared = {str(a) for a in read(src).get('aspects',[])} | {'4:3'}
    if not (sweep['passed'] is True and sweep['issues']==[]
            and sweep['aspect_sweep']['policy']=='expand' and isinstance(entries,list)
            and len(entries)==len(declared) and {e['aspect'] for e in entries}==declared
            and all(e['passed'] is True and e['failing_layers']==[] for e in entries)):
        raise ValueError('declared or expanded aspect coverage failed')


def layers(args):
    verify(args.home)
    if not (args.parallax or args.bundle):
        raise ValueError('supply a parallax plan or map bundle')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    scripts = args.home.resolve()/'skills'/'generate2dmap'/'scripts'
    for name, tool, flags in (
            ('parallax','validate_parallax',['--strict-seams','--spec']),
            ('bundle','map_bundle',['validate','--require-sha256','--bundle'])):
        src = getattr(args,name)
        if src:
            if name=='parallax':
                expansion(scripts/'validate_parallax.py',src.resolve())
            report = out/(name+'.json')
            subprocess.run([sys.executable,'-B',str(scripts/(tool+'.py')),*flags,
                            str(src.resolve()),'--report',str(report)], cwd=out, check=True,
                           timeout=180, stdout=subprocess.DEVNULL)
            result = read(report)
            result.update(source_plan=os.path.relpath(src.resolve(), report.parent),
                          source_plan_sha256=digest(src))
            report.write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
            print(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=Path, default=location())
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('install').add_argument('--from-checkout', type=Path)
    commands.add_parser('verify')
    scene = commands.add_parser('layers')
    scene.add_argument('--out', required=True, type=Path)
    scene.add_argument('--parallax', type=Path)
    scene.add_argument('--bundle', type=Path)
    b = commands.add_parser('build')
    b.add_argument('--out', required=True, type=Path)
    b.add_argument('--route', choices=('host_image','existing','api','cli'), required=True)
    b.add_argument('--anchor', choices=('feet','center'), default='feet')
    b.add_argument('--cycle', choices=('walk','run','none'), default='none')
    b.add_argument('--credit', required=True)
    for field in ('map','sheet','master'):
        b.add_argument('--'+field, type=Path)
    for name, default in [('name','Hero'), ('subject',None), ('identity',None), ('pose','standing'),
                          ('facing','right'), ('role','hero'), ('finish','hd'), ('size','1280x720'),
                          ('background','chroma_key'), ('key','green')]:
        b.add_argument('--'+name, default=default)
    for name, count in [('rows',2), ('cols',2), ('cell',160)]:
        b.add_argument('--'+name, type=int, default=count)
    args = parser.parse_args()
    if args.command == 'install':
        install(args.home, args.from_checkout)
    if args.command == 'layers':
        layers(args)
    elif args.command == 'build':
        print(build(args))
    else:
        verify(args.home)
        print('Verified', LOCK['commit'], args.home)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        raise SystemExit(f'Forge blocked: {e}')
