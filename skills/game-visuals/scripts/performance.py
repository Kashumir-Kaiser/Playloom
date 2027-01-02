"""One action timeline per actor, from scene lock to independent review."""
from fractions import Fraction
from functools import lru_cache
import json
import math
import subprocess

import anatomy
import motion_review
from backdrop import dot, number, vec
import character
import combat
import fox_motion
import gesture
import flight
import ride
import equestrian
import grounding
from scene import need, read, specific

COMBAT = ('sword','strike','hit')
GESTURES = ('chant','prayer','cast')
BIPED = ('idle','walk','run','jump','reach') + COMBAT + GESTURES + anatomy.CARRIERS


def identifier(value):
    return isinstance(value,str) and value.strip()==value and bool(value)


def carrier(spec):
    if spec['kind'] in anatomy.CARRIERS:
        return spec
    if 'carrier' in spec:
        need(spec['kind'] in COMBAT+GESTURES+('reach',),'incompatible action on carrier')
        return dict(spec['carrier'],id=spec['id'])
    return None


def model(kind):
    need(kind in anatomy.CARRIERS,'unknown support model')
    return dict(horse=equestrian,car=ride,plane=ride,sword_ride=flight,zero_g=flight)[kind]


def lock(plan):
    takes=plan.get('takes')
    need(isinstance(takes,dict) and takes,'lock action sequences before rendering')
    ids=set()
    for name,take in takes.items():
        actors=take['actors']
        need(identifier(name) and isinstance(actors,dict) and take['hero'] in actors
             and actors[take['hero']]['motion']==plan['motion'],'identify the primary rig')
        for actor,rig in actors.items():
            specs=rig['actions']
            biped=rig['motion']=='biped'
            fox=rig.get('rig_profile')=='fox_quadruped'
            need(not fox or rig['motion']=='other','fox profile requires a non-biped rig')
            need(rig.get('rig_profile') in (None,'fox_quadruped'),'unknown rig profile')
            need(identifier(actor) and isinstance(specs,list) and specs and
                 (biped or (rig['motion']=='other' and specific(rig['rig']) and (fox or len(specs)==1))),
                 'lock each actor and body plan')
            for i,spec in enumerate(specs):
                key,kind=spec['id'],spec['kind']
                need(identifier(key) and key not in ids and specific(spec['reference']),
                     'unique action ID and movement reference required')
                ids.add(key)
                need(kind in (BIPED if biped else fox_motion.KINDS if fox else ('articulation',)),
                     'unsupported action needs a dedicated check')
                if fox:
                    need('carrier' not in spec,'fox combat cannot use a biped carrier')
                    fox_motion.lock(spec)
                    if kind=='recover':
                        need(i>0 and specs[i-1]['kind'] in ('hit','strike'),
                             'fox recovery must follow combat')
                    if kind=='defeat':
                        need(i>0 and i==len(specs)-1 and specs[i-1]['kind']=='hit'
                             and specs[i-1]['outcome']=='hit'
                             and dot(fox_motion.unit(spec['direction']),
                                     fox_motion.unit(specs[i-1]['direction']))>.8,
                             'fox defeat must follow the final directed hit')
                need(kind not in anatomy.CARRIERS or 'carrier' not in spec,'nested carrier')
                support=carrier(spec)
                if support:
                    need(specific(support['reference']) and (support['kind']=='zero_g' or
                         identifier(support['mount']) and support['mount'] not in actors),
                         'lock carrier reference and distinct mount')
                    model(support['kind']).lock(support)
                if biped and kind in COMBAT:
                    combat.lock(spec)
                if kind in GESTURES:
                    gesture.lock(spec)
                if kind=='jump':
                    need(number(spec['gravity']) and spec['gravity']>0,'lock downward gravity in trace units')
                if kind=='reach':
                    need(type(spec['side']) is int and spec['side'] in (0,1)
                         and identifier(spec['target']),'lock hand and target')


@lru_cache(maxsize=32)
def timing(path, digest, count):
    """Use decoded time, including containers with rounded millisecond timestamps."""
    src=['-v','error','-protocol_whitelist','file','-i',str(path)]
    try:
        result=subprocess.run(['ffprobe',*src,'-select_streams','v:0','-show_entries',
            'stream=avg_frame_rate,time_base:frame=best_effort_timestamp','-of','json'],
            capture_output=True,check=True,timeout=45)
        info=json.loads(result.stdout)
        stream=info['streams'][0]
        rate=Fraction(stream['avg_frame_rate'])
        tick=Fraction(stream['time_base'])
        times=[int(f['best_effort_timestamp'])*tick for f in info['frames']]
        need(not result.stderr and len(times)==count and rate>0 and tick>0
             and all(b>a for a,b in zip(times,times[1:]))
             and all(abs(t-times[0]-i/rate)<=tick for i,t in enumerate(times)),
             'use a constant simulation cadence and one pose per presented frame')
        visible=subprocess.run(['ffmpeg',*src,'-map','0:v:0','-vf','mpdecimate',
            '-fps_mode','passthrough','-frames:v','3','-f','framemd5','-'],
            capture_output=True,check=True,timeout=45)
        need(not visible.stderr and sum(line.startswith(b'0,') for line in visible.stdout.splitlines())==3,
             'frozen character footage')
        return float(rate)
    except (subprocess.SubprocessError,ZeroDivisionError,IndexError) as exc:
        raise ValueError('cannot verify animation clock') from exc


def timeline(specs,beats,count):
    need(isinstance(beats,list) and len(beats)==len(specs),'missing or extra action')
    spans=[]
    cursor=0
    for spec,b in zip(specs,beats):
        a,p,z=b['start'],b['peak'],b['end']
        need(spec['id']==b['id'] and all(type(i) is int for i in (a,p,z))
             and a==cursor and a+2<=p<=z-2 and z<count,'action order, gap, overlap or missing phases')
        markers={'id','start','peak','end'}
        kind=spec['kind']
        if kind in ('sword','strike'):
            markers.add('load')
            if spec['outcome']!='miss':
                markers.update(('contact','point'))
        if kind=='hit':
            markers.add('contact')
        if kind in GESTURES:
            markers.add('cue')
        if 'carrier' in spec:
            markers.add('carrier_peak')
            need(type(b.get('carrier_peak')) is int and a+2<=b['carrier_peak']<=z-2,
                 'mark the carrier response separately')
        need(set(b)==markers,'unexpected or absent action marker')
        spans.append((kind,a,z))
        cursor=z+1
    need(cursor==count,'unreviewed trailing frames')
    return spans


def jump(spec,b,rows,h,fps):
    # A single unpowered flight. Track mass center, not pelvis or sprite pivot.
    air=[i for i,r in enumerate(rows) if not any(r['planted'])]
    need(len(air)>=5 and air==list(range(air[0],air[-1]+1))
         and air[0]>=2 and air[-1]+2<len(rows),'show push-off, free flight and landing')
    pts=[r['com'] for r in rows]
    need(all(vec(p) and math.dist(p,r['hip'][0])<.55*h for p,r in zip(pts,rows)),
         'export the mass center of the articulated body')
    a,z=air[0],air[-1]
    p=b['peak']-b['start']
    need(a<p<z and pts[p][1]>=max(v[1] for v in pts)-.005*h
         and pts[p][1]>max(pts[a][1],pts[z][1])+.015*h,'missing jump apex')
    hips=[sum(pt[1] for pt in r['hip'])/2 for r in rows]
    need(all(min(rows[i]['foot'][j][1] for j in (0,1))-rows[i].get('support',[0,0,0])[1]>.01*h
             for i in range(p-1,p+2)) and hips[p]>max(hips[a-1],hips[z+1])+.015*h
         and min(hips[z+2:])<hips[z+1], 'feet, hips and landing must follow the jump')
    for i in air:
        t=(i-a)/(z-a)
        predicted=[x+(y-x)*t for x,y in zip(pts[a],pts[z])]
        predicted[1]+=spec['gravity']*(i-a)*(z-i)/(2*fps**2)
        need(math.dist(pts[i],predicted)<.012*h,'non-ballistic mass center')
    need(pts[a][1]>pts[a-1][1] and pts[z+1][1]<pts[z][1]
         and min(pts[i][1] for i in range(z+2,len(rows)))<pts[z+1][1],
         'show upward launch and landing absorption')


def reach(spec,b,rows,h):
    p=b['peak']-b['start']
    j=spec['side']
    need(all(vec(r['target']) for r in rows),'track the object socket')
    gaps=[math.dist(r['target'],r['wrist'][j])/h for r in rows]
    hand=[anatomy.delta(r['wrist'][j],r['shoulder'][j]) for r in rows]
    need(gaps[p]<.075 and min(gaps[0],gaps[-1])>.10
         and all(math.dist(hand[p],hand[i])>.04*h for i in (0,-1))
         and all(sum(math.dist(x,y)>.001*h for x,y in zip(q,q[1:]))>=2
                 for q in (hand[:p+1],hand[p:])),'reach needs approach, contact and release')


def actor_camera(data,actor,hero):
    if actor==hero:
        return data
    samples=[dict(frame=r['frame'],hero=r['roots'][actor]) for r in data['samples']]
    need(all(vec(s['hero']) for s in samples),'log each actor in the camera sample')
    return dict(samples=samples)


def paired(event,pair):
    need(len(pair)==2 and sum(p[0]=='hit' for p in pair)==1 and pair[0][1]!=pair[1][1]
         and pair[0][2:5]==pair[1][2:5], 'unpaired or mistimed combat event '+event)
    attack,target=sorted(pair,key=lambda e:e[0]=='hit')
    p,r,h=attack[5],target[5],target[6]
    if isinstance(r.get('joints'),dict):
        segments=[(fox_motion.link_point(r,a,s),fox_motion.link_point(r,b,s,a))
                  for a,b in fox_motion.LINKS for s in (0,1)]
        segments += [(fox_motion.point(r,a),fox_motion.point(r,b)) for a,b in fox_motion.SPINE]
        for a,b in segments:
            axis=anatomy.delta(b,a)
            along=dot(anatomy.delta(p,a),axis)/max(dot(axis,axis),1e-15)
            if math.dist(p,[x+min(1,max(0,along))*d for x,d in zip(a,axis)])<=.12*h:
                return
        need(False,'contact misses the receiving fox '+event)
    # Compare to the receiver's actual segments in the common world basis.
    bones=anatomy.SEGMENTS+(('hip','shoulder'),('ankle','foot'))
    for j in (0,1):
        for first,last in bones:
            a,b=r[first][j],r[last][j]
            axis=anatomy.delta(b,a)
            along=dot(anatomy.delta(p,a),axis)/max(dot(axis,axis),1e-15)
            if math.dist(p,[x+min(1,max(0,along))*d for x,d in zip(a,axis)])<=.15*h:
                return
        if 'head' in r and vec(r['head']) and math.dist(r['head'],r['shoulder'][j])<=.3*h:
            if math.dist(p,r['head'])<=.12*h:
                return
    need(False,'contact misses the receiving actor '+event)


def inspect(plan,art,data,files,bind,count,viewport,lifetimes=None):
    actors={k for k,g in art['inventory'].items() if g['role']=='actor'}
    take=plan['takes'][art['intent']['take']]
    need(actors==set(take['actors'])==set(art['traces']),'cover every registered actor')
    fps=timing(bind(art['clip']),files[art['clip']],count)
    actions,events,positions,combat_directions={},{},{},{}
    for actor,rig in take['actors'].items():
        trace=read(bind(art['traces'][actor]))
        need(trace['actor']==actor and all(trace[k+'_sha256']==files[art[k]]
             for k in ('build','clip','replay')),'wrong actor, build, footage or replay')
        fox=rig.get('rig_profile')=='fox_quadruped'
        first,last=(lifetimes or {}).get(actor,[0,count-1])
        local=data
        if (first,last)!=(0,count-1):
            need(fox and actor!=take['hero'] and trace['first_source_frame']==first and
                 rig['active_frames']==[first,last] and 0<=first<=last<count,
                 'unverified actor timeline')
            local=dict(samples=[dict(r,frame=r['frame']-first) for r in data['samples']
                                if first<=r['frame']<=last])
            need(len(local['samples'])>=3,'sample spawned actor across its whole performance')
        camera=actor_camera(local,actor,take['hero'])
        specs,beats=rig['actions'],trace['beats']
        spans=timeline(specs,beats,last-first+1)
        if rig['motion']=='biped':
            supports=[((carrier(s) or s)['kind'],a,z) for s,(_,a,z) in zip(specs,spans)]
            anatomy.check(trace,count,camera,supports,fps)
            anatomy.joint_planes(trace['frames'])
            anatomy.visible_contacts(trace,viewport,bind,supports)
        elif fox:
            fox_motion.validate(trace,last-first+1,camera,fps,spans)
            fox_motion.contacts(trace,viewport,bind,spans)
        else:
            b=beats[0]
            need(character.motion(trace,rig,camera,count)==[b[k] for k in ('start','peak','end')],
                 'rig and action phases differ')
        previous=None
        for index,(spec,b,(kind,a,z)) in enumerate(zip(specs,beats,spans)):
            need(any(r['frame']==b['peak'] and actor in r['draws'] for r in local['samples']),
                 'sample each actor at its action peak')
            if fox:
                rows=trace['frames'][a:z+1]
                h=trace['height']
                into_defeat=index+1<len(specs) and specs[index+1]['kind']=='defeat'
                fox_motion.check(spec,b,rows,h,fps,into_defeat)
            if kind!='articulation' and not fox:
                rows=trace['frames'][a:z+1]
                h=trace['height']
                support=carrier(spec)
                if support:
                    peak=b.get('carrier_peak',b['peak'])
                    visible={key for r in data['samples'] if r['frame']==peak for key in r['draws']}
                    need(actor in visible and (support['kind']=='zero_g' or
                         support['mount'] in visible and art['inventory'][support['mount']]['role'] in ('surface','prop')),
                         'show actor and mount at support peak')
                    model(support['kind']).check(support,dict(b,peak=peak),rows,h,fps)
                    motion_review.response(support["kind"],rows,h)
                    if previous and previous['kind']==support['kind']=='zero_g':
                        flight.interval(trace['frames'][a-1],rows[0],h,fps)
                    if previous and previous['kind']==support['kind']=='sword_ride' and previous['mount']==support['mount']:
                        previous_deck=flight.deck(trace['frames'][a-1],previous,h)
                        current_deck=flight.deck(rows[0],support,h)
                        need(all(math.dist(x,y)<=.01*h for x,y in zip(previous_deck,current_deck)),
                             'deck slip across beats')
                previous=support

                if kind in COMBAT:
                    combat.check(spec,b,rows,h,fps)
                else:
                    need(not any(r.get('events') for r in rows),'unmatched combat event')
                if kind in GESTURES:
                    gesture.check(spec,b,rows,h,fps)
                if kind=='jump':
                    jump(spec,b,rows,h,fps)
                if kind=='reach':
                    need(spec['target'] in art['inventory'],'unknown reach target')
                    reach(spec,b,rows,h)
            if kind in COMBAT and 'event' in spec:
                contact=b['contact']
                world=next((r['hero'] for r in camera['samples'] if r['frame']==contact),None)
                need(world is not None,'sample every combat contact in the camera log')
                positions[(actor,contact+first)]=(world,trace['frames'][contact]['root'])
                point=trace['frames'][contact] if kind=='hit' else b['point']
                event=spec['event']
                events.setdefault(event,[]).append((
                    kind,actor,contact+first,spec['outcome'],trace['units_per_world'],point,h))
                if fox:
                    combat_directions.setdefault(event,{})['fox']=True
                if kind=='hit':
                    combat_directions.setdefault(event,{})['response']=fox_motion.unit(spec['direction'])
                else:
                    combat_directions.setdefault(event,{})['attack']=(fox,spec,b,rows)
            actions[spec['id']]=dict(actor=actor,kind=kind,frames=sorted(
                {first+b[k] for k in ('start','load','contact','peak','cue','carrier_peak','end') if k in b}))
            if carrier(spec):
                action=actions[spec['id']]
                action['support']=carrier(spec)['kind']
                if action['support']=='horse':
                    action['stances']=grounding.contacts(bind(art['clip']),bind(trace['ground_plate']),
                                                         viewport,a,rows,h)
    for event,pair in events.items():
        paired(event,pair)
        direction=combat_directions[event]
        if direction.get('fox'):
            need('attack' in direction and 'response' in direction,'missing fox combat direction')
            fox,spec,beat,rows=direction['attack']
            incoming=(fox_motion if fox else combat).incoming(spec,beat,rows)
            need(dot(incoming,direction['response'])>.15,
                 'fox contact response opposes the incoming strike')
        first,second=pair
        (wa,ra),(wb,rb)=(positions[(e[1],e[2])] for e in pair)
        need(abs(math.dist(wa,wb)*first[4]-math.dist(ra,rb))<=.025*min(first[6],second[6]),
             'combat spacing differs from rendered scene')
    return actions


def review(actions, report):
    reads=report['first_read']['actions']
    notes=report['actions']
    need(set(actions)==set(notes) and isinstance(reads,list) and len(reads)==len(actions),
         'review every action from the unlabeled clip')
    used=set()
    for key,action in actions.items():
        note=notes[key]
        index=note['read']
        need(type(index) is int and 0<=index<len(reads) and index not in used
             and all(type(i) is int for i in note['frames']) and note['frames']==action['frames'],
             'review actual action phases and link a unique first impression')
        used.add(index)
        need(reads[index]['kind']==action['kind'] and note['fit']=='pass',
             'blind action mismatch or unresolved movement issue')
        if 'support' in action:
            need(reads[index].get('support')==action['support'],'wrong riding or free-flight read')
        if action.get('support')=='horse':
            motion_review.horse_read(note)
            motion_review.support_notes(reads[index]['observation'])
        for msg in (reads[index]['observation'],note['weight'],note['continuity']):
            need(specific(msg) and msg.strip().casefold() not in used,'missing or repeated movement observations')
            used.add(msg.strip().casefold())
