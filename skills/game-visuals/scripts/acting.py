"""Check visible acting, world cues and attached props across a complete take."""
import math
import re
import statistics
import subprocess

from backdrop import vec
from scene import contains, need, read, specific

KINDS = ('idle','hold','gesture','turn','travel','reach','strike','hop','articulation')


def point(p):
    return isinstance(p,list) and len(p)==2 and all(type(x) in (int,float) and math.isfinite(x) for x in p)


def colors(palette):
    need(isinstance(palette,list) and 1<=len(palette)<=24 and all(
        isinstance(c,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',c) for c in palette),
        'give the visible art colors')
    return [tuple(bytes.fromhex(c[1:])) for c in palette]


def sub(a,b):
    return [x-y for x,y in zip(a,b)]


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def unit(v):
    n=math.hypot(*v)
    need(n>1e-9,'degenerate facing direction')
    return [x/n for x in v]


def interval(pair):
    need(isinstance(pair,list) and len(pair)==2 and all(type(i) is int for i in pair)
         and 0<=pair[0]<=pair[1], 'invalid actor lifetime')
    return pair


def lock(plan):
    actors=plan['actors']
    need(isinstance(actors,dict) and actors,'register every acting rig')
    ids=set()
    for actor,rig in actors.items():
        links=rig['links']
        need(rig['rig'] in ('biped','quadruped','other') and isinstance(links,list) and len(links)>=2
             and all(isinstance(l,list) and len(l)==2 and all(isinstance(n,str) and n for n in l)
                     and l[0]!=l[1] for l in links), 'name connected rig landmarks')
        names={n for l in links for n in l}
        connected={links[0][0]}
        for _ in links:
            for a,b in links:
                if a in connected or b in connected:
                    connected.update((a,b))
        need(connected==names and len({frozenset(l) for l in links})==len(links)
             and rig['front'] in names and rig['back'] in names and rig['front']!=rig['back'],
             'connect the landmarks and identify forward landmarks')
        if rig['rig']=='quadruped':
            feet=rig['feet']
            need(isinstance(feet,list) and len(set(feet))==len(feet)==4 and set(feet)<=names
                 and not set(feet)&{rig['front'],rig['back']}, 'name four distinct feet')
        actions=rig['actions']
        need(isinstance(actions,list) and actions,'lock ordered actions')
        first,last=interval(rig['active_frames']) if 'active_frames' in rig else (0,None)
        cursor=first
        awaiting_cue=False
        for a in actions:
            key,kind=a['id'],a['kind']
            s,p,e=(a[k] for k in ('start','peak','end'))
            need(isinstance(key,str) and key not in ids and kind in KINDS and specific(a['reference'])
                 and all(type(x) is int for x in (s,p,e)) and s==cursor and s+2<=p<=e-2,
                 'lock unique actions and contiguous frame ranges')
            ids.add(key)
            cursor=e+1
            if rig['rig']=='biped':
                # A sustained pose that gives way to directed action needs a
                # motivated change of attention. A look can be head-only.
                if kind=='hold':
                    awaiting_cue=True
                elif kind=='turn':
                    awaiting_cue=False
                elif kind in ('travel','strike','hop'):
                    need(not awaiting_cue,'orient to a visible cue before leaving a sustained hold')
            if kind=='turn':
                need(isinstance(a.get('cue'),str) and type(a.get('cue_frame')) is int
                     and first<=a['cue_frame']<=s, 'show the world cue before the turn')
            if kind in ('hold','idle'):
                need(isinstance(a.get('channel'),str) and a['channel'] in names,
                     'name the breathing or other visible hold landmark')
            if 'prop' in a:
                need(a['prop'] in plan['props'],'action names an unregistered prop')
        need(last is None or cursor==last+1,'actions must cover the registered lifetime')
        for prop,entry in plan['props'].items():
            owners=entry['owners']
            need(isinstance(owners,list) and owners,'register prop ownership intervals')
            for o in owners:
                need(o['actor'] in actors and o['joint'] in {
                    n for l in actors[o['actor']]['links'] for n in l}
                    and type(o['start']) is int and type(o['end']) is int and 0<=o['start']<=o['end'],
                    'name the prop owner and attachment joint')
    need(isinstance(plan['props'],dict),'register props, even when empty')


def decode(clip, frames, size):
    """Read selected actual video frames as RGB arrays."""
    import numpy as np
    w,h=size
    frames=sorted(set(frames))
    need(frames and w*h*len(frames)<=160_000_000, 'too many acting frames to decode')
    expr='+'.join(f'eq(n\\,{f})' for f in frames)
    p=subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(clip),
                      '-vf','select='+expr,'-fps_mode','passthrough','-pix_fmt','rgb24',
                      '-f','rawvideo','-'],capture_output=True,check=True,timeout=45)
    need(not p.stderr and len(p.stdout)==len(frames)*w*h*3,'cannot decode acting frames')
    arr=np.frombuffer(p.stdout,dtype=np.uint8).reshape(len(frames),h,w,3)
    return dict(zip(frames,arr))


def pixel(image,p,palette,radius=3):
    import numpy as np
    need(point(p),'invalid projected landmark')
    x,y=map(round,p)
    h,w=image.shape[:2]
    need(0<=x<w and 0<=y<h,'landmark outside the video')
    patch=image[max(0,y-radius):min(h,y+radius+1),max(0,x-radius):min(w,x+radius+1)].astype(float)
    distance=((patch[:,:,None,:]-np.asarray(palette)[None,None,:,:])**2).sum(axis=3)
    need(float(distance.min())<=45**2,'landmark misses the visible art')


def silhouette(image, root, scale, palette, bounds):
    """A root-aligned crop of the visible actor, excluding other draw groups."""
    import numpy as np
    h,w=image.shape[:2]
    x,y=map(round,root)
    radius=max(5,math.ceil(scale*.8))
    out=np.zeros((radius*2,radius*2,4),dtype=float)
    l,t,r,b=max(0,x-radius),max(0,y-radius),min(w,x+radius),min(h,y+radius)
    bx,by,bw,bh=bounds
    l,t=max(l,round(bx*w)),max(t,round(by*h))
    r,b=min(r,round((bx+bw)*w)),min(b,round((by+bh)*h))
    need(l<r and t<b,'actor crop outside visible bounds')
    patch=image[t:b,l:r].astype(float)
    dist=((patch[:,:,None,:]-np.asarray(palette)[None,None,:,:])**2).sum(axis=3)
    mask=dist.min(axis=2)<=45**2
    need(mask.sum()>=10,'no visible actor silhouette')
    dest=out[t-y+radius:b-y+radius,l-x+radius:r-x+radius]
    dest[:,:,:3]=patch*mask[:,:,None]
    dest[:,:,3]=mask
    return out


def pose_difference(a,b):
    import numpy as np
    union=(a[:,:,3]>0)|(b[:,:,3]>0)
    need(union.any(),'empty actor pose')
    return float(np.abs(a[:,:,:3]-b[:,:,:3])[union].mean()/255)


def living_hold(poses):
    # Pose is the actor-only deformation/frame key. No particles, root motion or tint.
    need(poses and all(isinstance(p,(str,int)) and str(p).strip() for p in poses), 'missing pose key')
    for i in range(len(poses)-8):
        need(len(set(poses[i:i+9]))>1,'frozen hold at offset '+str(i))


def active_ranges(actors,hero,data,count,lifetimes):
    """Bind absolute frame intervals to the externally verified replay."""
    if lifetimes is None:
        lifetimes={}
    need(isinstance(lifetimes,dict) and lifetimes.keys()<=actors.keys(),'unknown actor lifetime')
    full=[0,count-1]
    ranges={}
    for actor,rig in actors.items():
        span=interval(lifetimes.get(actor,full))
        need(span==rig.get('active_frames',full) and span[1]<count and
             (actor!=hero or span==full),'actor lifetime differs from replay or clips the hero')
        if span!=full:
            track=data.get('camera_track')
            need(isinstance(track,list) and len(track)==count,'need complete actor camera track')
            for i,row in enumerate(track):
                active=span[0]<=i<=span[1]
                need(row['frame']==i and (actor in row['world_pose'])==active and
                     (data.get('actor')!='sprite' or (actor in row['pose_ids'])==active),
                     'actor lifetime differs from camera track')
            for sample in data['samples']:
                if not span[0]<=sample['frame']<=span[1]:
                    need(actor not in sample['draws'] and actor not in sample.get('roots',{}),
                         'actor observed outside lifetime')
        ranges[actor]=span
    return ranges


def check(art,data,book,count,bind,lifetimes=None):
    from scene import media, digest
    plan=book['acting']
    lock(plan)
    evidence=read(bind(art['acting']))
    clip=bind(art['clip'])
    size=media(clip,digest(clip))[1]
    w,h=size
    need(all(evidence[k+'_sha256']==digest(bind(art[k])) for k in ('build','clip','replay')),
         'acting evidence is from another build or clip')
    actors=plan['actors']
    registered={k for k,v in art['inventory'].items() if v['role']=='actor'}
    need(registered==set(actors)==set(evidence['actors']),'cover every visible actor')
    hero=book['spatial']['takes'][art['intent']['take']]['hero']
    ranges=active_ranges(actors,hero,data,count,lifetimes)
    timelines={}
    samples={s['frame']:s for s in data['samples']}
    # Check poses at every frame. Decode the key phases and short hold windows for pixel evidence.
    selected=set()
    for rig in actors.values():
        for a in rig['actions']:
            s,p,e=(a[k] for k in ('start','peak','end'))
            selected.update((s,p,e,(s+p)//2,(p+e)//2))
            if a['kind']=='turn':
                selected.add(a['cue_frame'])
            if a['kind'] in ('hold','idle'):
                selected.update(range(s,e+1,8))
    images=decode(clip,selected,size)
    result={}
    for actor,rig in actors.items():
        trace=evidence['actors'][actor]
        palette=colors(trace['palette'])
        frames=trace['frames']
        first,last=ranges[actor]
        names={n for l in rig['links'] for n in l}
        need(len(frames)==last-first+1 and rig['actions'][-1]['end']==last,'cover the whole actor take')
        rows=timelines[actor]=dict(enumerate(frames,first))
        scales=[]
        lengths={}
        for i,r in rows.items():
            need(type(r['frame']) is int and r['frame']==i and point(r['root']) and vec(r['world_root'])
                 and set(r['joints'])==set(r['world_joints'])==names
                 and all(point(p) for p in r['joints'].values())
                 and all(vec(p) for p in r['world_joints'].values()), 'invalid actor landmarks')
            if 'camera_track' in data:
                pose=data['camera_track'][i]['world_pose']
                need(actor in pose and pose[actor]['root']==r['world_root']
                     and pose[actor]['joints']==r['world_joints'],
                     'camera and acting traces must use the same world pose')
            pts=list(r['joints'].values())
            scale=max(math.dist(a,b) for a in pts for b in pts)
            need(scale>=8,'actor too small to inspect')
            scales.append(scale)
            if i in samples:
                sample=samples[i]
                root=sample['hero'] if actor==hero else sample['roots'][actor]
                need(math.dist(root,r['world_root'])<=.02*max(1,math.hypot(*root)),
                     'actor world root differs from camera')
            if i in images:
                need(actor in samples.get(i,{}).get('draws',{}),'sample actor at acting phases')
                rect=samples[i]['draws'][actor]
                for p in pts:
                    need(contains([max(0,rect[0]-.01),max(0,rect[1]-.01),rect[2]+.02,rect[3]+.02],
                                  p[0]/w,p[1]/h),'actor landmark outside draw bounds')
                    pixel(images[i],p,palette)
            for a,b in rig['links']:
                need(math.dist(r['joints'][a],r['joints'][b])>=1,'collapsed visible limb')
                length=math.dist(r['world_joints'][a],r['world_joints'][b])
                if i==first:
                    need(length>1e-6,'collapsed world limb')
                    lengths[(a,b)]=length
                need(abs(length-lengths[(a,b)])<=.12*lengths[(a,b)],'changing world limb length')
        scale=statistics.median(scales)
        facing={i:unit(sub(r['world_joints'][rig['front']],r['world_joints'][rig['back']])) for i,r in rows.items()}
        local={i:{n:sub(p,r['root']) for n,p in r['joints'].items()} for i,r in rows.items()}
        phase_frames={a[k] for a in rig['actions'] for k in ('start','peak','end')}
        poses={i:silhouette(images[i],rows[i]['root'],scale,palette,samples[i]['draws'][actor])
               for i in phase_frames}
        for i in range(first+1,last+1):
            need(max(math.dist(local[i][n],local[i-1][n]) for n in names)<=.25*scale,
                 f'{actor} pose jumps at frame {i}')
            need(dot(facing[i],facing[i-1])>=.5, f'{actor} facing jumps at frame {i}')
        for a in rig['actions']:
            s,p,e=(a[k] for k in ('start','peak','end'))
            kind=a['kind']
            if kind!='turn' and rig['rig']=='biped' and kind in ('hold','idle','reach','gesture'):
                need(dot(facing[s],facing[e])>=.5,'register a cue for a change of facing')
            if kind=='turn':
                cue=evidence['cues'][a['cue']]
                need(vec(cue['world']),'invalid world cue')
                cf=a['cue_frame']
                cp=next((v['point'] for v in cue['points'] if v['frame']==cf),None)
                need(a['cue'] in samples.get(cf,{}).get('draws',{}),'cue is not visible before turn')
                rect=samples[cf]['draws'][a['cue']]
                need(point(cp) and contains(rect,cp[0]/w,cp[1]/h),'cue misses its world object')
                pixel(images[cf],cp,colors(cue['palette']))
                def aim(i):
                    return dot(facing[i],unit(sub(cue['world'],rows[i]['world_root'])))
                need(aim(e)>=.8 and aim(e)-aim(s)>=.25 and aim(p)>aim(s),
                     'turn does not settle towards its world cue')
            if kind in ('hold','idle'):
                living_hold([rows[i]['pose'] for i in range(s,e+1)])
                if data.get('actor')=='sprite':
                    keys=[data['camera_track'][i]['pose_ids'][actor] for i in range(s,e+1)]
                    living_hold([str((k['atlas'],k['index'])) for k in keys])
                n=a['channel']
                for j in range(s,e-3,8):
                    end=min(e,j+8)
                    vals=[local[i][n] for i in range(j,end+1)]
                    need(max(math.dist(vals[0],v) for v in vals)>=.002*scale,
                         f'frozen {kind} at frame {j}')
            else:
                for seq in (range(s,p+1),range(p,e+1)):
                    seq=list(seq)
                    need(any(math.dist(local[seq[0]][n],local[seq[-1]][n])>=.025*scale
                             and sum(math.dist(local[i][n],local[j][n])>.001*scale
                                     for i,j in zip(seq,seq[1:]))>=2 for n in names),
                         f'{actor} {kind} lacks articulated preparation or recovery')
                need(pose_difference(poses[s],poses[p])>=.012 and
                     pose_difference(poses[p],poses[e])>=.012,
                     f'{actor} {kind} has no visible root-relative pose change')
            if kind=='travel' and rig['rig']=='quadruped':
                quad_contacts([rows[i] for i in range(s,e+1)],rig['feet'])
            result[a['id']]=dict(actor=actor,kind=kind,frames=[s,p,e])
    props=plan['props']
    need(set(props)==set(evidence['props']),'cover every attached prop')
    for actor,rig in actors.items():
        for action in rig['actions']:
            if 'prop' in action:
                owners=props[action['prop']]['owners']
                need(all(any(o['actor']==actor and o['start']<=i<=o['end'] for o in owners)
                         for i in range(action['start'],action['end']+1)),
                     'action has an unexplained prop transition')
    for prop,entry in props.items():
        need(prop in art['inventory'] and art['inventory'][prop]['role']=='prop','unknown attached prop')
        track=evidence['props'][prop]
        palette=colors(track['palette'])
        points={r['frame']:r['point'] for r in track['points']}
        need(len(points)==len(track['points']),'duplicate prop frames')
        occupied={}
        for owner in entry['owners']:
            need(owner['end']<count,'prop ownership outside clip')
            for i in range(owner['start'],owner['end']+1):
                occupied.setdefault(i,[]).append(owner)
        need(occupied and set(points)==set(occupied),'track prop through its ownership and transition')
        need(set(occupied)==set(range(min(occupied),max(occupied)+1)),'unexplained prop transition')
        for i,owners in occupied.items():
            need(len(owners)<=2 and (len(owners)==1 or owners[0]['actor']!=owners[1]['actor']),
                 'ambiguous prop ownership')
            for o in owners:
                rows=timelines[o['actor']]
                need(i in rows,'prop owner absent from frame')
                scale=max(math.dist(a,b) for a in rows[i]['joints'].values() for b in rows[i]['joints'].values())
                need(point(points[i]) and math.dist(points[i],rows[i]['joints'][o['joint']])<=.10*scale,
                     'prop detached from its owner')
        # Include transition frames in the footage check even when not in the key phases.
        probes=sorted(set(occupied)&selected | {min(occupied),max(occupied)} |
                      {i for i,v in occupied.items() if len(v)==2})
        extra=decode(clip,set(probes)-set(images),size) if set(probes)-set(images) else {}
        for i in probes:
            need(prop in samples.get(i,{}).get('draws',{}),'sample prop at ownership changes')
            pixel((images|extra)[i],points[i],palette)
    return result


def quad_contacts(rows,feet):
    """Persistent foot names retain their contact intervals across the whole gait."""
    body=max(math.dist(rows[0]['world_joints'][a],rows[0]['world_joints'][b])
             for a in rows[0]['world_joints'] for b in rows[0]['world_joints'])
    need(body>0,'invalid quadruped scale')
    for foot in feet:
        start=None
        stance=False
        swing=False
        for i,row in enumerate(rows):
            planted=row.get('planted')
            need(isinstance(planted,dict) and set(planted)==set(feet)
                 and all(type(v) is bool for v in planted.values())
                 and vec(row.get('support',[0,0,0])), 'track all four feet and their support')
            if planted[foot]:
                if start is None:
                    start=i
                a,b=rows[start],row
                pa=sub(a['world_joints'][foot],a.get('support',[0,0,0]))
                pb=sub(b['world_joints'][foot],b.get('support',[0,0,0]))
                need(math.dist(pa,pb)<=.055*body,'sliding quadruped foot')
                stance |= i-start>=2 and math.dist(a['world_root'],b['world_root'])>.02*body
            else:
                start=None
                swing |= math.dist(sub(row['world_joints'][foot],row['world_root']),
                                   sub(rows[0]['world_joints'][foot],rows[0]['world_root']))>.035*body
        need(stance and swing,'each quadruped foot needs a moving stance and swing')
