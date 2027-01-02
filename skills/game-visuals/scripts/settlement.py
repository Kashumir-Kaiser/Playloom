"""Verify a planned inhabited place against its visible instances and source art."""
import math
from pathlib import Path
import statistics

from acting import colors, decode, pixel, point
from scene import contains, digest, need, read, specific

KINDS=('none','town','village','city','market','camp','ruin','interior')
USES=('home','shop','stall','gate','civic','well','work','landmark','shelter','ruin','resident','detail')
FEATURES={
    'home':{'door','roof','window'}, 'shop':{'door','sign','counter'},
    'stall':{'canopy','counter','goods'}, 'gate':{'opening','flank'},
    'civic':{'door','public_feature'}, 'work':{'entrance','work_feature'},
    'well':{'opening','crank','bucket'},
    'landmark':{'silhouette','base'}, 'shelter':{'entrance','cover'},
    'ruin':{'damage','base'}, 'resident':{'head','body'}, 'detail':{'surface','accent'},
}
BUILDINGS={'home','shop','gate','civic','well','work','landmark','shelter','ruin'}


def inhabited(kind,uses):
    need('home' in uses and set(uses) & {'work','shop','stall','civic','well'}
         and 'landmark' in uses and 'resident' in uses,
         'an inhabited '+kind+' needs homes, daily uses, a landmark and residents')


def unique_landmarks(keys):
    need(len(keys)==len(set(keys)), 'duplicate landmark artwork on the route')


def lock(plan):
    kind=plan['kind']
    need(kind in KINDS,'classify the setting')
    if kind=='none':
        need(set(plan)=={'kind'},'none cannot hide a planned place')
        return
    need(plan['scope'] in ('whole','district','route') and specific(plan['reference']),
         'lock the scope and place reference before art')
    nodes=plan['nodes']
    need(isinstance(nodes,dict) and len(nodes)>=2 and all(
        point(p) for p in nodes.values()), 'map route nodes in a common plan coordinate system')
    edges=plan['edges']
    need(isinstance(edges,list) and edges and all(isinstance(e,list) and len(e)==2
         and e[0] in nodes and e[1] in nodes and e[0]!=e[1] for e in edges), 'connect the route network')
    reached={next(iter(nodes))}
    for _ in nodes:
        for a,b in edges:
            if a in reached or b in reached:
                reached.update((a,b))
    need(reached==set(nodes),'disconnected route network')
    route=plan['route']
    pairs={frozenset(e) for e in edges}
    need(isinstance(route,list) and len(route)>=2 and all(n in nodes for n in route)
         and all(frozenset((a,b)) in pairs for a,b in zip(route,route[1:])),
         'lock a traversable route through the place')
    districts=plan['districts']
    functions={'residential':{'home'},'commercial':{'shop','stall'},'civic':{'civic','well'},
               'work':{'work'},'transit':{'gate'},'market':{'stall','shop'},
               'camp':{'shelter'},'ruins':{'ruin'},'interior':{'home','work','shop','civic','shelter'},
               'mixed':set(USES)}
    need(isinstance(districts,dict) and districts and all(
        specific(d['purpose']) and isinstance(d['nodes'],list) and d['nodes']
        and set(d['nodes'])<=set(nodes) and d['function'] in functions for d in districts.values()),
        'map district functions to route nodes')
    sites=plan['sites']
    need(isinstance(sites,dict) and sites,'place the needed uses on the route')
    for key,s in sites.items():
        need(s['use'] in USES and s['district'] in districts and s['node'] in districts[s['district']]['nodes'],
             'site must belong to its district and route node')
        if s['use']=='detail':
            need(s['on'] in sites and sites[s['on']]['use'] in BUILDINGS|{'stall'}
                 and sites[s['on']]['node']==s['node'],'attach details to their actual façade')
    uses={s['use'] for s in sites.values()}
    for key,d in districts.items():
        local={s['use'] for s in sites.values() if s['district']==key}
        need(local & functions[d['function']],'district lacks its stated function')
    if plan['scope']=='whole' and kind in ('town','city','village'):
        inhabited(kind,uses)
        use_list=[site['use'] for site in sites.values()]
        need(use_list.count('home') >= max(use_list.count('shop'),use_list.count('gate')),
             'whole settlements need ordinary homes in proportion to shops and gates')
        if kind in ('town','city'):
            need('shop' in uses and uses & {'civic','well','work'} and len(districts)>=2,
                 'give the town distinct residential and commercial or civic functions')
            need(any(d['function']=='residential' for d in districts.values())
                 and any(d['function'] in ('commercial','civic','work','mixed')
                         for d in districts.values()),'separate residential and daily-use districts')
    if kind=='market':
        need(uses & {'stall','shop'},'a market needs trading places')
    if kind=='camp':
        need(uses & {'shelter'},'a camp needs shelter')
    if kind=='ruin':
        need(uses & {'ruin'},'a ruin needs visible damage')
    if kind=='interior':
        need(uses & {'work','shop','civic','shelter','home','landmark'},'identify the interior use')


def art_crop(path,box):
    from PIL import Image
    with Image.open(path) as image:
        image=image.convert('RGBA')
        need(isinstance(box,list) and len(box)==4 and all(type(x) in (int,float) for x in box)
             and 0<=box[0]<box[2]<=1 and 0<=box[1]<box[3]<=1, 'invalid source art crop')
        w,h=image.size
        x,y,r,b=box
        crop=image.crop((round(x*w),round(y*h),round(r*w),round(b*h)))
        need(crop.width>=8 and crop.height>=8,'source art is too small')
        return crop


def small(image):
    from PIL import Image
    return image.resize((48,48),Image.Resampling.BILINEAR)


def same_art(a,b):
    """Compare normalized opaque source art, independent of source file names."""
    import numpy as np
    a,b=[np.asarray(small(i)).astype(float) for i in (a,b)]
    mask=(a[:,:,3]>180)&(b[:,:,3]>180)
    if mask.mean()<.12:
        return False
    diff=np.abs(a[:,:,:3]-b[:,:,:3])[mask].mean()
    # Grayscale edge differences also catch recolored copies of the same façade.
    ga=a[:,:,:3].mean(axis=2); gb=b[:,:,:3].mean(axis=2)
    ea=np.hypot(*np.gradient(ga)); eb=np.hypot(*np.gradient(gb))
    x,y=ea[mask],eb[mask]
    corr=0 if min(x.std(),y.std())<2 else float(np.corrcoef(x,y)[0,1])
    return diff<19 or corr>.94


def matches_view(source,image,box):
    import numpy as np
    from PIL import Image
    h,w=image.shape[:2]
    need(isinstance(box,list) and len(box)==4 and all(type(v) in (int,float) for v in box)
         and 0<=box[0]<box[0]+box[2]<=1 and 0<=box[1]<box[1]+box[3]<=1,'invalid instance bounds')
    x,y,bw,bh=box
    left,top,right,bottom=round(x*w),round(y*h),round((x+bw)*w),round((y+bh)*h)
    need(right-left>=8 and bottom-top>=8,'instance too small to inspect')
    view=np.asarray(small(Image.fromarray(image[top:bottom,left:right]).convert('RGBA'))).astype(float)
    raw=np.asarray(small(source)).astype(float)
    mask=raw[:,:,3]>180
    need(mask.mean()>=.12,'source has no visible artwork')
    error=np.abs(view[:,:,:3]-raw[:,:,:3])[mask].mean()
    need(error<=65,'source art does not match the visible instance')


def check(art,data,book,count,bind):
    from scene import media
    plan=book['settlement']
    lock(plan)
    if plan['kind']=='none':
        return {'kind':'none','sites':{}}
    evidence=read(bind(art['settlement']))
    need(all(evidence[k+'_sha256']==digest(bind(art[k])) for k in ('build','clip','replay')),
         'settlement evidence belongs to another build or clip')
    clip=bind(art['clip'])
    size=media(clip,digest(clip))[1]
    samples={s['frame']:s for s in data['samples']}
    sites=evidence['sites']
    need(set(sites)==set(plan['sites']),'cover the planned visible site inventory')
    need(set(evidence['route'])==set(plan['route']),'show each route node')
    selected=set()
    for obj in sites.values():
        need(isinstance(obj['views'],list) and obj['views'],'show each site in the footage')
        selected.update(v['frame'] for v in obj['views'])
    for probe in evidence['route'].values():
        selected.add(probe['frame'])
    need(all(type(i) is int and 0<=i<count for i in selected),'invalid settlement frame')
    images=decode(clip,selected,size)
    w,h=size
    surface={k for k,v in art['inventory'].items() if v['role'] in ('surface','scenery')}
    for node,probe in evidence['route'].items():
        f,p=probe['frame'],probe['point']
        need(point(p) and probe['surface'] in surface and probe['surface'] in samples.get(f,{}).get('draws',{})
             and contains(samples[f]['draws'][probe['surface']],p[0]/w,p[1]/h),
             'route misses its visible surface')
        pixel(images[f],p,colors(probe['palette']))
    crops={}
    result={}
    for key,obj in sites.items():
        site=plan['sites'][key]
        group=obj['group']
        need(group in art['inventory'],'unregistered site group')
        role=art['inventory'][group]['role']
        need(role in (('actor',) if site['use']=='resident' else ('scenery','prop','surface')),
             'wrong visible group for site')
        source=obj['source']
        need(source in art['inventory'][group]['sources'],'source is outside the visible group')
        rawpath=bind(obj['raw'])
        # Raster imports must use their real source. Geometry and code may use an isolated render.
        if Path(source).suffix.lower() in ('.png','.jpg','.jpeg','.webp'):
            need(obj['raw']==source,'use the actual raster source art')
        else:
            need(obj.get('render_source')==source and specific(obj.get('render_method')),
                 'identify the isolated render of the actual source')
        crop=art_crop(rawpath,obj['raw_box'])
        crops[key]=crop
        visible={}
        for v in obj['views']:
            f=v['frame']
            need(f not in visible and group in samples.get(f,{}).get('draws',{}),'sample each visible site')
            box=v['box']
            x,y,bw,bh=box
            bounds=samples[f]['draws'][group]
            need(contains(bounds,x,y) and contains(bounds,x+bw,y+bh),'site misses its drawn group')
            matches_view(crop,images[f],box)
            visible[f]=box
            features=v['features']
            need(FEATURES[site['use']]<=features.keys(),'show the actual functional features of '+key)
            used=[]
            for feature in FEATURES[site['use']]:
                pos=features[feature]
                need(point(pos) and all(0<=v<=1 for v in pos),'invalid source feature')
                u,v=pos
                rx=min(crop.width-1,round(u*(crop.width-1)))
                ry=min(crop.height-1,round(v*(crop.height-1)))
                red,green,blue,alpha=crop.getpixel((rx,ry))
                need(alpha>180,'feature misses source artwork')
                pixel(images[f],[x*w+u*bw*w,y*h+v*bh*h],[(red,green,blue)])
                used.append(pos)
            need(all(math.dist(a,b)>=.08 for i,a in enumerate(used) for b in used[i+1:]),
                 'features must occupy distinct parts of the source')
        result[key]=dict(use=site['use'],group=group,frames=sorted(visible))
    # Reused structures need distinct, visibly attached dressing. Compare actual artwork,
    # including recolored copies and assets with different names.
    buildings=[k for k,s in plan['sites'].items() if s['use'] in BUILDINGS]
    details={k:[d for d,s in plan['sites'].items() if s['use']=='detail' and s['on']==k]
             for k in buildings}
    landmarks=[k for k in buildings if plan['sites'][k]['use']=='landmark']
    unique_landmarks([crops[k].tobytes() for k in landmarks])
    for i,a in enumerate(landmarks):
        for b in landmarks[i+1:]:
            need(not same_art(crops[a],crops[b]),'recolored landmark repeated')
    for i,a in enumerate(buildings):
        for b in buildings[i+1:]:
            if not same_art(crops[a],crops[b]):
                continue
            need(len(details[a])>=2 and len(details[b])>=2,'reused façades need visible distinct dressing')
            # Compare detail art and placement in the corresponding façade.
            def normalized(k):
                base=sites[k]['views'][0]['box']
                out=[]
                for d in details[k]:
                    v=sites[d]['views'][0]
                    need(v['frame']==sites[k]['views'][0]['frame'],'show dressing on the same façade frame')
                    x,y,wid,hei=v['box']
                    bx,by,bw,bh=base
                    need(contains(base,x,y) and contains(base,x+wid,y+hei),'dressing misses its façade')
                    out.append((d,[(x-bx)/bw,(y-by)/bh,wid/bw,hei/bh]))
                return out
            da,db=normalized(a),normalized(b)
            matches=sum(any(same_art(crops[x],crops[y]) and math.dist(pa,pb)<.12
                            for y,pb in db) for x,pa in da)
            need(matches<min(len(da),len(db)),'identical façade and dressing repeated')
    residents=[k for k,s in plan['sites'].items() if s['use']=='resident']
    if len(residents)>=3:
        need(any(not same_art(crops[residents[0]],crops[k]) for k in residents[1:]),
             'residents need visible variation in art or pose')
    return dict(kind=plan['kind'],scope=plan['scope'],sites=result)


def review(evidence,report):
    """Independent semantic reading of the actual visible features."""
    need(report['first_read']['place']==evidence['kind'],
         'blind place reading contradicts the locked setting')
    if evidence['kind']=='none':
        return
    need(report['first_read'].get('scope')==evidence['scope'],
         'blind reading contradicts the declared settlement scope')
    review=report['settlement']
    need(review['kind']==evidence['kind'] and specific(review['route']),
         'review the place and its route from the footage')
    notes=review['sites']
    need(notes.keys()==evidence['sites'].keys(),'review every visible site')
    seen=set()
    for key,site in evidence['sites'].items():
        note=notes[key]
        need(note['use']==site['use'] and note['frame'] in site['frames'] and note['fit']=='pass'
             and specific(note['observation']) and note['observation'].casefold() not in seen,
             'verify the visible function and façade of '+key)
        seen.add(note['observation'].casefold())
