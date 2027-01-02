"""Adopt a ChatGPT image_gen result from the coordinator's external workspace."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from forge_bridge import LOCK, digest, location, read, verify
from forge_media import require

METHOD = 'chatgpt-workspace'
NAME = re.compile(r'exec-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\.png')


def original(workspace, name):
    require(workspace.is_absolute() and workspace == workspace.resolve(strict=True)
            and NAME.fullmatch(name), 'invalid host output location')
    path = workspace/'generated_images'/name
    require(path == path.resolve(strict=True) and path.is_file() and path.stat().st_nlink == 1,
            'linked or missing host image')
    return path


def capture(workspace, requests, output):
    """Run only on the trusted side. Inputs come from the tool call and its result."""
    home = location()
    verify(home)
    media = home/'skills/generate2dmedia/scripts'
    sys.path.insert(0, str(media))
    try:
        import cli_media as cli
        require(Path(cli.__file__).resolve() == media/'cli_media.py', 'incorrect Forge module')
    finally:
        sys.path.pop(0)
    require(requests and isinstance(requests, dict), 'empty host session')
    output.mkdir(exist_ok=False)
    entries = {}
    for name, request in requests.items():
        source = original(workspace, name)
        prompt = request['prompt'].strip()
        data, meta = cli.read_artifact(source, workspace/'generated_images', 'image', None)
        sha = meta['sha256']
        require(meta['format']=='PNG' and sha==request['sha256'] and sha not in entries and prompt,
                'wrong or duplicate host result, or missing prompt')
        prompt_sha = hashlib.sha256(prompt.encode()).hexdigest()
        identity = dict(provider='openai', kind='image', route=METHOD, requestedModel='image_gen',
                        options=dict(tool='image_gen', adopted=METHOD, source=name, promptSha256=prompt_sha))
        now = cli.utc_timestamp()
        job = dict(schemaVersion=2, artSource='host_image', promptSha256=prompt_sha, **identity,
                   fingerprint=cli.media_ledger.fingerprint(identity, [sha]),
                   estimate=dict(usd=0, currency='USD', basis='adoption only, no generation call'),
                   receipt=dict(startedAt=now, completedAt=now, outcomeCode='adopted',
                                toolVersion='playloom/forge_host + '+cli.TOOL),
                   adoption=dict(method=METHOD, workspaceId=workspace.name, source=name,
                                 sourceSha256=sha, sourceMtime=meta['mtime']))
        folder = output/source.stem
        cli.publish(folder, prompt, data, meta, job, output)
        entries[sha] = dict(source=name, job=digest(folder/'job.json'), prompt=prompt_sha,
                            mtime_ns=source.stat().st_mtime_ns)
    index = output/'index.json'
    with index.open('x',encoding='utf8') as f:
        json.dump(dict(commit=LOCK['commit'], workspace=str(workspace), entries=entries), f, sort_keys=True)
    return digest(index)


def check(job, job_path, sha, prompt_sha, candidate):
    index = Path(os.environ.get('PLAYLOOM_HOST_INDEX',''))
    pin = os.environ.get('PLAYLOOM_HOST_INDEX_SHA256','')
    require(index.is_absolute() and index == index.resolve(strict=True) and index.is_file()
            and index.stat().st_nlink==1 and not index.is_relative_to(candidate),
            'require an independent host index')
    raw = index.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==pin, 'untrusted host index')
    state = json.loads(raw)
    workspace = Path(state['workspace'])
    entry = state['entries'].get(sha)
    require(state['commit']==LOCK['commit'] and entry and digest(job_path)==entry['job']
            and prompt_sha==entry['prompt']==job.get('promptSha256'), 'unregistered host receipt or prompt')
    source = original(workspace, entry['source'])
    adoption = job['adoption']
    require(not source.is_relative_to(candidate) and digest(source)==sha
            and source.stat().st_mtime_ns==entry['mtime_ns'] and job['route']==METHOD
            and adoption['method']==METHOD and adoption['workspaceId']==workspace.name
            and adoption['source']==source.name and job['provider']=='openai'
            and job['requestedModel']=='image_gen', 'wrong workspace or changed host output')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('workspace', type=Path)
    p.add_argument('requests', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    print(capture(args.workspace, read(args.requests), args.output))
