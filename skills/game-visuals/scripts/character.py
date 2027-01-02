"""Compare the approved silhouette, world-space motion and tracked foliage to gameplay."""
import json
import math
import re
import statistics as stats
import subprocess

from backdrop import number, vec
from scene import check_image, contains, digest, need, specific


def proportions(target, measured):
    need(isinstance(measured,dict) and measured.keys()==target.keys(), 'measure every approved dimension')
    for name,ratio in target.items():
        value=measured[name]
        need(number(value) and 0 < value <= 1 and abs(value-ratio) <= min(.05,ratio*.20),
             'character proportion changed: '+name)


def measure_neutral(path, q):
    info = subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file','-i',str(path),
        '-select_streams','v:0','-show_entries','stream=width,height','-of','json'],
        timeout=15,check=True,capture_output=True)
    streams=json.loads(info.stdout)['streams']
    need(len(streams)==1, 'one front-view model image required')
    p=q['neutral_px']
    need(all(number(p[k]) for k in ('crown','chin','hip','sole','left','right'))
         and 0<=p['crown']<p['chin']<p['hip']<p['sole']<=streams[0]['height']
         and 0<=p['left']<p['right']<=streams[0]['width'], 'bad neutral-pose landmarks')
    h=p['sole']-p['crown']
    measured=dict(head=(p['chin']-p['crown'])/h,hip=(p['sole']-p['hip'])/h,
                  shoulders=(p['right']-p['left'])/h)
    need(h>=48 and all(abs(q['ratios'][k]-v)<=.025 for k,v in measured.items()),
         'reported dimensions differ from neutral render landmarks')
    return measured


def relative(point, root):
    return tuple(x-y for x,y in zip(point,root))


def span(values):
    return math.sqrt(sum((max(axis)-min(axis))**2 for axis in zip(*values)))


def gait(rows, height):
    """A contact is a continuous interval. Check the entire plant, including its last frame."""
    for r in rows:
        need(all(isinstance(r[k],list) and len(r[k])==2 for k in ('feet','hands','ground','plant'))
             and all(vec(x) for x in r['feet']+r['hands']) and all(map(number,r['ground']))
             and all(type(b) is bool for b in r['plant']), 'record both limbs and support heights')
    for side in (0,1):
        planted=False
        lifts=[]
        start=None
        for j,row in enumerate(rows):
            sole=row['feet'][side]
            lift=(sole[1]-row['ground'][side])/height
            need(lift >= -.025, 'foot penetrates support')
            lifts.append(lift)
            if row['plant'][side]:
                if start is None:
                    start=j
                need(lift <= .025, 'floating foot during contact')
                # Compare the stance in world space relative to the moving support, if supplied.
                def contact(r):
                    return relative(r['feet'][side],r.get('support',[0,0,0]))
                need(math.dist(contact(rows[start]),contact(row))<=.055*height, 'sliding planted foot')
                if j-start>=2 and math.dist(row['root'],rows[start]['root'])>.025*height:
                    planted=True
            else:
                start=None
            if j:
                for key in ('feet','hands'):
                    a=relative(row[key][side],row['root'])
                    prev=rows[j-1]
                    b=relative(prev[key][side],prev['root'])
                    need(math.dist(a,b)<.40*height, 'limb pops between frames')
        need(planted and max(lifts)>.045, 'show a moving stance and swing on both feet')


def motion(q, plan, data, count):
    rows=q['motion']
    h=q['height']
    need(number(h) and h>0 and isinstance(rows,list) and len(rows)==count,
         'motion trace must cover every decoded frame')
    for i,r in enumerate(rows):
        need(type(r['frame']) is int and r['frame']==i and vec(r['root']) and vec(r.get('support',[0,0,0])),
             'invalid frame, root or support')
    for sample in data['samples']:
        need(math.dist(rows[sample['frame']]['root'],sample['hero'])<=h*.02, 'motion and camera roots disagree')
    action=q['action']
    start,peak,end=(action[k] for k in ('start','peak','end'))
    need(all(type(i) is int for i in (start,peak,end)) and 0<=start<peak<end<count
         and min(peak-start,end-peak)>=2, 'capture anticipation, action and recovery')
    biped=plan['motion']=='biped'
    if biped:
        gait(rows,h)
        points=[r['hands'] for r in rows]
    else:
        points=[r['joints'] for r in rows]
        need(all(isinstance(p,list) and len(p)==len(points[0])>=2 and all(map(vec,p)) for p in points),
             'track at least two moving rig landmarks')
    paths=[[relative(p,r['root']) for p,r in zip(joint,rows)] for joint in zip(*points)]
    need(any(math.dist(p[start],p[peak])>.06*h and math.dist(p[peak],p[end])>.045*h
             for p in paths), 'missing articulated action or recovery')
    if biped:
        need(all(span(p[:start])>.08*h for p in paths), 'missing arm motion during approach')
    else:
        need(any(math.dist(a,b)>.01*h for a,b in zip(paths[0],paths[1])),
             'duplicate rig landmarks')
        need(any(all(sum(math.dist(a,b)>.001*h for a,b in zip(q,q[1:]))>=2
                     for q in (p[start:peak+1],p[peak:end+1]))
                 and math.dist(p[start],p[peak])>.06*h and math.dist(p[peak],p[end])>.045*h
                 for p in paths), 'one-frame articulation')
        need(all(math.dist(a,b)<.4*h for p in paths for a,b in zip(p,p[1:])), 'rig discontinuity')
    return [start,peak,end]


def patch_stats(clip, points, size):
    # Decode only the requested interval. Track the same surface instead of sampling fixed pixels.
    w,h=size
    start=points[0][0]
    count=len(points)
    need(w*h*count<=160_000_000, 'shorten the tracking window or use a smaller review capture')
    p=subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(clip),
                      '-vf',f'select=between(n\\,{start}\\,{start+count-1})','-frames:v',str(count),
                      '-pix_fmt','gray','-f','rawvideo','-'],check=True,timeout=35,capture_output=True)
    need(not p.stderr and len(p.stdout)==w*h*count, 'cannot decode tracking window')
    out=[]
    for j,(_,x,y) in enumerate(points):
        x,y=round(x),round(y)
        need(4<=x<w-4 and 4<=y<h-4, 'foliage patch outside viewport')
        origin=j*w*h+y*w+x
        samples=[p.stdout[origin+dy*w+dx] for dy in range(-4,5) for dx in range(-4,5)]
        out.append([stats.fmean(samples),stats.pstdev(samples)])
    return out


def stability(series):
    means,contrast=zip(*series)
    need(stats.median(contrast)>=2, 'track actual textured foliage')
    def residual(v):
        return [abs(b-(a+c)/2) for a,b,c in zip(v,v[1:],v[2:])]
    flicker=residual(means)
    noise=residual(contrast)
    need(stats.fmean(flicker)<=6 and max(flicker)<=22 and stats.fmean(noise)<=6 and max(noise)<=22,
         'foliage flashes or loses edge coverage')
    return round(stats.fmean(flicker),2)


def foliage(q, plan, roles, visible, count, clip, size):
    expected=set(plan['foliage'])
    tracks=q['foliage']
    plants={k for k in roles if re.search(r'foliage|leaves|canop|fronds?|maple|grass|crowns?|ferns?|pine|conifer|understory',k,re.I)
            and roles[k] in ('prop','scenery')}
    need(isinstance(tracks,list) and (not plants or expected)
         and {t['id'] for t in tracks}==expected, 'track locked foliage or declare a foliage-free scene')
    if not expected:
        return []
    need(len(tracks)>=2, 'track two distinct foliage patches')
    results=[]
    anchors=[]
    for track in tracks:
        key=track['id']
        pts=track['points']
        need(roles[key] in ('scenery','prop') and specific(track['method']), 'identify foliage and filtering method')
        need(isinstance(pts,list) and 14<=len(pts)<=60 and all(vec(p) for p in pts),
             'record 14 to 60 projected foliage positions')
        for j,(f,x,y) in enumerate(pts):
            need(type(f) is int and 0<=f<count and f==pts[0][0]+j, 'use consecutive frames')
            if f in visible[key]:
                need(contains(visible[key][f],x/size[0],y/size[1]), 'track outside foliage bounds')
        need(any(f in visible[key] for f,_,_ in pts), 'include a visible camera sample in each track')
        need(span([p[1:] for p in pts])>=6, 'exercise moving foliage projection')
        anchor=pts[len(pts)//2][1:]
        need(all(math.dist(anchor,v)>9 for v in anchors), 'duplicate foliage patch')
        anchors.append(anchor)
        results.append(stability(patch_stats(clip,pts,size)))
    return results


def inspect(q, art, plan, bind, data, visible, clip, count, size):
    roles={k:v['role'] for k,v in art['inventory'].items()}
    need(roles[q['actor']]=='actor' and plan['reference'] in art['references'],
         'use the approved model reference and visible actor')
    proportions(plan['ratios'],q['ratios'])
    neutral=bind(q['neutral'])
    need(digest(neutral)!=plan['sha256'], 'submit the neutral render of the actual model')
    check_image(neutral,digest(neutral))
    if plan['motion']=='biped':
        observed=measure_neutral(neutral,q)
        proportions({k:plan['ratios'][k] for k in observed},observed)
    # All formats consume the same per-actor trace in performance.inspect.
    scores=foliage(q,plan,roles,visible,count,clip,size)
    return dict(foliage_luma_error=scores)
