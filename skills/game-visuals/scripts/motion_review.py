"""Independent, clip-bound motion decisions. No score averaging or overrides."""
import math
import re
from urllib.parse import urlsplit

from scene import need, specific


def response(kind, rows, height):
    """Reject rigid transfers. Distances are invariant to translation and rotation."""
    if kind == 'zero_g':
        pairs = [('hip', 'wrist'), ('hip', 'ankle')]
    elif kind in ('car', 'plane'):
        pairs = [('shoulder', 'wrist')]
    elif kind == 'horse':
        pairs = [('shoulder', 'knee'), ('shoulder', 'wrist'), ('hip','ankle')]
    else:
        pairs = [('hip','foot'), ('shoulder','foot'), ('wrist','hip')]
    for a,b in pairs:
        if not all(a in r and b in r for r in rows):
            continue
        for i in (0,1):
            path = [math.dist(r[a][i],r[b][i]) for r in rows]
            lo, hi = min(path), max(path)
            if hi-lo > .008*height and sum(lo+.1*(hi-lo)<d<hi-.1*(hi-lo) for d in path)>=2:
                return
    need(False, 'rigid carrier pose or snapped articulation')


def support_notes(*notes):
    """Reject an explicit defect even when the structured answer says clear."""
    defect = (r'\b(?:floaty|weightless|skating|sliding|hovering|slipping|'
              r'(?:hooves|hoof|feet|foot|shoes?)\s+(?:(?:still|slightly|seem to|appears? to)\s+)*'
              r'(?:float|slide|hover|skate|slip)s?)\b')
    for note in notes:
        for clause in re.split(r'[.,;!?]|\b(?:but|yet|though)\b',note.lower()):
            for match in re.finditer(defect,clause):
                need(re.search(r'\b(?:no|never|without|not|zero) (?:\w+ ){0,3}$',clause[:match.start()]),
                     'reported floating or sliding overrides approval')


def horse_read(report):
    """A general approval cannot waive an uncertain support or load read."""
    checks = report.get('grounding')
    need(isinstance(checks,dict) and set(checks)=={'placement','load','release','occlusion'}
         and all(x=='clear' for x in checks.values()), 'uncertain foot contact, weight or layers')
    support_notes(*(report[k] for k in ('weight','contact','continuity','weakest','outcome')
                    if k in report))
    # Explicit veto even if the overall score was manually marked pass.
    need(report.get('grounding_defects')==[], 'visible ground contact defect')


def verdict(report):
    need(report['status']=='pass' and report['blockers']==[], 'unresolved motion rejection')


def check(director, blind, actions, snapshot, clip_sha, count, participants):
    """Caller must first run physical validation on the complete action timeline."""
    verdict(director)
    verdict(blind)
    need(director['snapshot']==snapshot and blind['snapshot']==snapshot
         and blind['clip_sha256']==clip_sha, 'motion evidence is stale')
    need(blind['model']=='gpt-6-luna' and blind['fork_turns']=='none'
         and blind['clip_only'] is True, 'need an unbriefed Luna viewer')
    people = [*participants, director['director'], blind['reviewer']]
    need(all(isinstance(x,str) and x and x==x.strip() for x in people)
         and len({x.casefold() for x in people})==len(people), 'motion reviewer conflict')
    for report in (director,blind):
        need(report['span']==[0,count-1] and all(type(x) is int for x in report['span']),
             'inspect the full clip')
    used=set()
    def note(s):
        need(specific(s) and not re.search(r'\b(?:placeholder|todo|tbd|pending|n/a)\b',s,re.I),
             'missing motion observation')
        key=' '.join(s.casefold().split())
        need(key not in used, 'recycled motion observation')
        used.add(key)
    for field in ('outcome','weakest'):
        note(blind[field])
    reads=blind['actions']
    findings=director['actions']
    need(actions and set(findings)==set(actions) and isinstance(reads,list)
         and len(reads)==len(actions), 'incomplete motion decisions')
    seen=set()
    for key,action in actions.items():
        item=findings[key]
        verdict(item)
        i=item['read']
        need(type(i) is int and 0<=i<len(reads) and i not in seen, 'missing blind action')
        seen.add(i)
        obs=reads[i]
        frames=action['frames']
        need(obs['kind']==action['kind'] and obs.get('support')==action.get('support'),
             'unrecognized action or support')
        need(type(obs['frame']) is int and frames[0]<=obs['frame']<=frames[-1],
             'blind observation outside action')
        if action.get('support')=='horse':
            support_notes(blind['weakest'],blind['outcome'])
            horse_read(obs)
            horse_read(item)
            station = item.get('stance')
            need(isinstance(station,list) and all(type(v) is int for v in station)
                 and station in action['stances'], 'review a measured landing, load and release')
        for field in ('weight','continuity'):
            note(obs[field])
        url=urlsplit(item['reference'])
        need(url.scheme=='https' and url.hostname and url.path.strip('/'),
             'cite a specific movement reference')
        for field in ('landmark','silhouette','secondary','contact','outcome_fit'):
            note(item[field])
        phases=item['phases']
        need([p['frame'] for p in phases]==frames and all(type(p['frame']) is int for p in phases),
             'compare every marked phase against the reference')
        for p in phases:
            note(p['comparison'])
    return blind['reviewer']
