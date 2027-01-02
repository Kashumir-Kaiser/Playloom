"""Install and run a pinned subset of 0x0funky/agent-sprite-forge (MIT)."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

LOCK = json.loads(Path(__file__).with_name('forge-lock.json').read_text(encoding='utf8'))
DEFAULT = Path.home() / '.cache' / 'playloom' / LOCK['commit'] / 'layers-v1'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
    return h.hexdigest()


def verify(directory):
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
        for name, expected in LOCK['files'].items():
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if source:
                shutil.copyfile(source / name, dest)
            else:
                url = f"https://raw.githubusercontent.com/{LOCK['repo']}/{LOCK['commit']}/{name}"
                with urllib.request.urlopen(url, timeout=45) as response:
                    dest.write_bytes(response.read(2000000))
            if digest(dest) != expected:
                raise ValueError('Forge checksum mismatch: ' + name)
        verify(stage)
        stage.rename(directory)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def build(args):
    verify(args.home)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    scripts = args.home.resolve() / 'skills'
    def run(group, tool, *flags):
        path = scripts / ('generate2d' + group) / 'scripts' / (tool + '.py')
        subprocess.run([sys.executable, '-B', str(path), *map(str, flags)],
                       cwd=out, check=True, timeout=180, stdout=subprocess.DEVNULL)

    run('media', 'forge_doctor', '--no-exec', '--host-tools',
        'image_gen' if args.route == 'host_image' else 'none', '--save', 'doctor.json')
    doctor = read(out/'doctor.json')
    if doctor['overall'] not in ('OK','WARN'):
        raise ValueError('Forge preflight failed, inspect doctor.json')
    if args.route == 'host_image' and 'image_gen' not in doctor['host']['tools']:
        raise ValueError('image host capability not declared')
    meta = dict(commit=LOCK['commit'], route=args.route, credit=args.credit, outputs={})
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
        run('sprite','master_still','approve','--still',args.master.resolve(),
            '--route',args.route,'--name',args.name,'--subject',args.subject,
            '--identity',args.identity,'--pose',args.pose,'--class',args.role,
            '--finish',args.finish,'--facing',args.facing,'--key',args.key,'--output-dir','master')
        run('sprite','generate2dsprite','process','--target','asset','--mode','sheet',
            '--input',args.sheet.resolve(),'--rows',args.rows,'--cols',args.cols,
            '--key',args.key,'--background-mode',args.background,
            '--output-dir','sprite','--align','feet','--anchor-mode','feet',
            '--cell-size',args.cell,'--scale-strategy','preserve','--strict-qc')
        frames = sorted((out/'sprite').glob('sheet-[0-9]*.png'), key=lambda p:int(p.stem.split('-')[-1]))
        if len(frames) != args.rows * args.cols:
            raise ValueError('frame count mismatch')
        run('sprite','sheet_qc','frames','--frames',*frames,'--output-dir','qc','--strict')
        meta.update(sheet_source=digest(args.sheet), master_source=digest(args.master),
                    frames=[str(f.relative_to(out).as_posix()) for f in frames])
    for path in sorted(out.rglob('*')):
        if path.is_file() and path.suffix in ('.png','.json'):
            meta['outputs'][path.relative_to(out).as_posix()] = digest(path)
    receipt = out/'forge.json'
    receipt.write_text(json.dumps(meta, indent=2)+'\n', encoding='utf8')
    print(receipt)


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
            report = out/(name+'.json')
            subprocess.run([sys.executable,'-B',str(scripts/(tool+'.py')),*flags,
                            str(src.resolve()),'--report',str(report)], cwd=out, check=True,
                           timeout=180, stdout=subprocess.DEVNULL)
            print(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=Path, default=DEFAULT)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('install').add_argument('--from-checkout', type=Path)
    commands.add_parser('verify')
    scene = commands.add_parser('layers')
    scene.add_argument('--out', required=True, type=Path)
    scene.add_argument('--parallax', type=Path)
    scene.add_argument('--bundle', type=Path)
    b = commands.add_parser('build')
    b.add_argument('--out', required=True, type=Path)
    b.add_argument('--route', choices=('host_image','existing','api'), required=True)
    b.add_argument('--credit', required=True)
    for field in ('map','sheet','master'):
        b.add_argument('--'+field, type=Path)
    for name, default in [('name','Hero'), ('subject',None), ('identity',None), ('pose','standing'),
                          ('facing','right'), ('role','hero'), ('finish','pixel'), ('size','1280x720'),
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
        build(args)
    else:
        verify(args.home)
        print('Verified', LOCK['commit'], args.home)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        raise SystemExit(f'Forge blocked: {e}')
