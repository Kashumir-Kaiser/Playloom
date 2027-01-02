"""Measure one persistent, single-process Linux renderer from outside its runtime."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import platform
import os
import subprocess
import time
import signal


def memory(pid):
    # Refuse a launcher-only RSS figure, including helpers started by worker threads.
    for task in Path('/proc').glob('[0-9]*/stat'):
        try:
            fields = task.read_text().rsplit(')',1)[1].split()
        except (FileNotFoundError, ProcessLookupError):
            continue
        if int(fields[1])==pid or (int(fields[3])==pid and int(task.parent.name)!=pid):
            raise ValueError('single-process benchmark spawned another process')
    status = Path('/proc', str(pid), 'status').read_text()
    values = {line.split(':')[0]: int(line.split()[1]) for line in status.splitlines()
              if line.startswith(('VmRSS:', 'VmHWM:'))}
    return values['VmRSS'], values['VmHWM']


def grid(raw, width, height):
    # Sparse RGB reference for comparison against decoded footage after capture.
    pixels = memoryview(raw)
    return b''.join(pixels[i:i+3] for y in range(9) for x in range(16)
                    for i in [4*((height*(2*y+1)//18)*width + width*(2*x+1)//32)])


def collect(command, width, height, fps, seconds=4):
    if (width<=0 or height<=0 or fps not in (24,30,60)
        or type(seconds) is not int or seconds<4 or (seconds==4 and fps==24)):
        raise ValueError('invalid presentation mode')
    count = fps * seconds
    rows, samples = [], []
    start = time.time_ns()
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True) as child:
        try:
            for index in range(count * 4):
                before = time.monotonic_ns()
                child.stdin.write(b'+')
                child.stdin.flush()
                frame = child.stdout.read(width*height*4)
                elapsed = time.monotonic_ns() - before
                if len(frame) != width*height*4:
                    raise ValueError(f'missing RGBA frame {index}')
                rss, peak = memory(child.pid)
                rows.append([index, rss, peak, elapsed, hashlib.sha256(frame).hexdigest()])
                if index < count:
                    samples.append(base64.b64encode(grid(frame, width, height)).decode())
                if (index+1) % fps == 0:
                    print(index+1, rss, peak, flush=True)
            child.stdin.write(b'!')
            child.stdin.close()
            if child.wait(timeout=20) or child.stdout.read(1):
                raise ValueError('renderer failed or produced extra output')
        finally:
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGKILL)
    result = dict(protocol='rgba-rss-v1', pid=child.pid, viewport=[width, height], fps=fps,
                host=platform.platform(), boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
                command=command, start_ns=start, end_ns=time.time_ns(), rows=rows, samples=samples)
    if seconds!=4:
        result.update(protocol='rgba-rss-v2',seconds=seconds)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds',type=int,default=4,help='one replay loop duration in seconds')
    parser.add_argument('root', type=Path)
    parser.add_argument('art')
    parser.add_argument('renderer')
    parser.add_argument('internal_width',type=int)
    parser.add_argument('internal_height',type=int)
    parser.add_argument('width', type=int)
    parser.add_argument('height', type=int)
    parser.add_argument('fps', choices=[24,30,60], type=int)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    import art_gate
    import memory_gate
    from forge_bridge import digest, read
    def fingerprint():
        art = read(art_gate.local(args.root,args.art))
        paths = memory_gate.inputs(art)
        return memory_gate.revision(art,{k:digest(art_gate.local(args.root,k)) for k in paths})
    def expired(signum, frame):
        raise TimeoutError('renderer did not complete the benchmark')
    before = fingerprint()
    profile = (args.root / read(art_gate.local(args.root,args.art))['profile']).resolve()
    profile.relative_to(args.root.resolve())
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(max(3600,args.seconds*120))
    data = collect(args.command, args.width, args.height, args.fps,args.seconds)
    signal.alarm(0)
    if before != fingerprint():
        raise ValueError('build, assets or replay changed while profiling')
    data.update(revision=before, internal=[args.internal_width,args.internal_height],renderer=args.renderer)
    with profile.open('x') as output:
        json.dump(data,output)
