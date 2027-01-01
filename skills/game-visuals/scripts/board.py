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
</style><h1>Scene inspection</h1><p>Compare the same object across frames. Focus or hover on its name to see the reported bounds.</p>""")
        page.write('<p>Revision '+escape(result['snapshot'])+'</p><main><figure><h2>Scene reference</h2>')
        page.write(still(root/result['reference'])+'</figure>')
        for index, draws in sorted(rows.items()):
            page.write(f'<figure><h2>Frame {index}</h2>')
            for j,(name,_) in enumerate(draws):
                key=f'asset-{index}-{j}'
                page.write(f'<style>#{key}:is(:hover,:focus)~section .{key}{{display:block}}</style>')
                page.write(f'<button id="{key}">{escape(name)}</button>')
            page.write('<section>'+still(root/result['clip'], index))
            for j,(_,rect) in enumerate(draws):
                x,y,w,h = [v*100 for v in rect]
                page.write(f'<i class="asset-{index}-{j}" style="left:{x}%;top:{y}%;width:{w}%;height:{h}%"></i>')
            page.write('</section></figure>')
        page.write('</main>')
