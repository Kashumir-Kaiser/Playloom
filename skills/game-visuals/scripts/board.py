"""Build an offline contact sheet from the presentation clip and renderer bounds."""
from base64 import b64encode
from html import escape
import subprocess


def still(path, frame=0):
    try:
        data = subprocess.run([
            'ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(path),
            '-map','0:v:0','-vf',f'select=eq(n\\,{frame})','-frames:v','1',
            '-c:v','png','-f','image2pipe','-'], timeout=30, capture_output=True, check=True)
    except subprocess.SubprocessError as exc:
        raise ValueError('cannot extract inspection frame') from exc
    if data.stderr or not data.stdout.startswith(b'\x89PNG'):
        raise ValueError(f'no frame {frame} in {path.name}')
    return '<img alt="Inspection frame" src="data:image/png;base64,'+b64encode(data.stdout).decode()+'">'


def write(output, root, result):
    if output.suffix.lower() != '.html':
        raise ValueError('use a new .html file for the inspection board')
    rows = {}
    for name, frames in result['visible'].items():
        for i, rect in frames.items():
            rows.setdefault(i, []).append((name,rect))
    with output.open('x',encoding='utf8') as page:
        page.write("""<!doctype html><meta charset="utf-8"><title>Scene inspection</title>
<style>
body{background:#11171c;color:#ecf2f7;margin:3vw;font:16px system-ui}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(500px,100%),1fr));gap:24px}
figure{margin:0}img{display:block;width:100%}section{position:relative}
button{font:inherit;background:#263643;color:white;border:0;margin:0 4px 8px 0;padding:6px 10px}
button:is(:hover,:focus){outline:2px solid #fadb65}i{display:none;position:absolute;outline:2px solid #fadb65}
</style><h1>Scene inspection</h1><p>Compare the same object across frames. Focus or hover on its name to see its bounds or attachment landmarks. Check each against the footage.</p>""")
        page.write('<p>Revision '+escape(result['snapshot'])+'</p><main><figure><h2>Scene reference</h2>')
        page.write(still(root/result['reference'])+'</figure>')
        for actor, info in result.get('quality', {}).get('assemblies', {}).items():
            page.write('<figure><h2>'+escape(actor)+' · assembly</h2>')
            page.write(still(root/info['sheet'])+'</figure>')
            for part, probe in info['parts'].items():
                index = probe['extreme']
                label = f"{actor} · {part} on {probe['owner']}"
                rows.setdefault(index, []).append((label, probe['landmarks']))
        for prop, probes in result.get('quality',{}).get('joins',{}).items():
            for probe in probes:
                i = probe['frame']
                for label, path in [('game',result['clip']),*probe['passes'].items()]:
                    page.write(f'<figure><h2>{escape(prop)} · {i} · {escape(label)}</h2>')
                    page.write(still(root/path,i if label=='game' else 0)+'</figure>')
        for action, data in result.get('quality',{}).get('actions',{}).items():
            shown = set()
            for hoof,hit,low,end in data.get('stances',[]):
                if hoof in shown:
                    continue
                shown.add(hoof)
                for i,stage in ((hit,'landing'),(low,'load'),(end,'release')):
                    rows.setdefault(i,[]).append((f'{action} · hoof {hoof} · {stage}',None))
        for index, draws in sorted(rows.items()):
            page.write(f'<figure><h2>Frame {index}</h2>')
            for j,(name,_) in enumerate(draws):
                key=f'asset-{index}-{j}'
                page.write(f'<style>#{key}:is(:hover,:focus)~section .{key}{{display:block}}</style>')
                page.write(f'<button id="{key}">{escape(name)}</button>')
            page.write('<section>'+still(root/result['clip'], index))
            for j,(_,rect) in enumerate(draws):
                if rect is None:
                    continue
                if isinstance(rect[0],list):
                    for x,y in rect:
                        page.write(f'<i class="{key}" style="left:{x*100}%;top:{y*100}%;'
                                   'transform:translate(-50%,-50%);width:5px;height:5px;'
                                   'border-radius:50%;border:1px solid #080910"></i>')
                    continue
                x,y,w,h = [v*100 for v in rect]
                page.write(f'<i class="asset-{index}-{j}" style="left:{x}%;top:{y}%;width:{w}%;height:{h}%"></i>')
            page.write('</section></figure>')
        page.write('</main>')
