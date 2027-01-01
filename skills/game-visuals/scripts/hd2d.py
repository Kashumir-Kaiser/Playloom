"""Evidence for layered 2D pixel art with localized lighting."""
import math
import subprocess

PROFILE = 'hd-2d'
CRITERIA = ('pixel_detail', 'lighting', 'layered_scene')
SIZE = (640, 360)
REGIONS = ('hero', 'receiver', 'control')


def direction(value):
    """Normalize spelling only. HD-2D and 2.5D stay distinct."""
    label = value.strip().casefold()
    for dash in '‐‑‒–—':
        label = label.replace(dash, '-')
    return PROFILE if label in ('hd2d', 'hd 2d', PROFILE) else label


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def regions(settings):
    boxes = settings.get('regions')
    if not isinstance(boxes, dict) or set(boxes) != set(REGIONS):
        raise ValueError('HD-2D needs hero, scene receiver and control regions')
    result = {}
    for name in REGIONS:
        box = boxes[name]
        if not isinstance(box, list) or len(box) != 4 or not all(map(number, box)):
            raise ValueError('invalid HD-2D region')
        x, y, w, h = box
        if min(x, y) < 0 or min(w, h) <= 0 or x+w > 1 or y+h > 1:
            raise ValueError('HD-2D regions must be visible and inside the frame')
        # Round inward so touching normalized boxes never share decoded pixels.
        result[name] = (math.ceil(x*SIZE[0]), math.ceil(y*SIZE[1]),
                        math.floor((x+w)*SIZE[0]), math.floor((y+h)*SIZE[1]))
    for i, name in enumerate(REGIONS):
        a, b, c, d = result[name]
        if c-a < 8 or d-b < 8:
            raise ValueError('HD-2D region is too small')
        for other in REGIONS[i+1:]:
            e, f, g, h = result[other]
            if max(a,e) < min(c,g) and max(b,f) < min(d,h):
                raise ValueError('HD-2D regions must be disjoint')
    return result


def validate(settings, samples):
    if not isinstance(settings, dict) or settings.get('pixel_sampling') != 'nearest':
        raise ValueError('HD-2D requires nearest pixel sampling')
    frame = settings.get('frame')
    if type(frame) is not int or frame < 0 or frame not in {s['frame'] for s in samples}:
        raise ValueError('HD-2D capture must coincide with a camera sample')
    before, after = settings.get('light_before'), settings.get('light_after')
    if not all(map(number, (before, after))) or not 0 <= before < after:
        raise ValueError('HD-2D needs increasing shared light energy')
    def matches(row, value):
        return number(row.get('light')) and math.isclose(row['light'], value, abs_tol=1e-6)
    probe = next(s for s in samples if s['frame'] == frame)
    if not matches(probe, after) or not any(s['frame'] < frame and matches(s, before) for s in samples):
        raise ValueError('HD-2D light energy disagrees with camera samples')
    regions(settings)


def thumbnail(path, frame=0):
    # Decode the same frame in the same RGB space. Nearest sampling avoids
    # introducing artificial blur into the pixel-art evidence.
    result = subprocess.run([
        'ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(path),
        '-map','0:v:0','-vf',f"select=eq(n\\,{frame}),scale={SIZE[0]}:{SIZE[1]}:flags=neighbor",
        '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'],
        timeout=25, check=True, capture_output=True)
    if result.stderr or len(result.stdout) != SIZE[0]*SIZE[1]*3:
        raise ValueError('missing HD-2D comparison frame')
    return result.stdout


def compare(clip, effects_on, effects_off, settings):
    boxes = regions(settings)
    try:
        on, off = thumbnail(effects_on), thumbnail(effects_off)
        actual = thumbnail(clip, settings['frame'])
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError('cannot decode HD-2D evidence') from exc

    def error(a, b):
        return sum(abs(x-y) for x,y in zip(a,b))/len(a)

    if min(max(v)-min(v) for v in (on, off)) < 24:
        raise ValueError('blank HD-2D comparison')
    if error(actual, on) > 7:
        raise ValueError('effects-on frame does not match the submitted video')

    def pixels(data, box):
        x, y, right, bottom = box
        return [tuple(data[(row*SIZE[0]+col)*3:(row*SIZE[0]+col)*3+3])
                for row in range(y,bottom) for col in range(x,right)]

    def luminance(pixel):
        return .2126*pixel[0] + .7152*pixel[1] + .0722*pixel[2]

    def mean(values):
        return sum(values)/len(values)

    def deviation(values, average):
        return math.sqrt(mean([(v-average)**2 for v in values]))

    responses = []
    for name, box in boxes.items():
        a, b, video = (pixels(data, box) for data in (on, off, actual))
        # 4:2:0 video softens chroma along hard sprite edges. Check luminance
        # detail and the local color cast separately at gameplay resolution.
        if (mean([abs(luminance(p)-luminance(q)) for p,q in zip(a,video)]) > 8
                or max(abs(mean([p[k]-q[k] for p,q in zip(a,video)])) for k in range(3)) > 9):
            raise ValueError('effects-on frame differs locally from the video: ' + name)
        delta = [luminance(p)-luminance(q) for p,q in zip(a,b)]
        change = mean(delta)
        if name == 'control':
            if mean([abs(d) for d in delta]) > 3.5 or mean([
                    error(p,q) for p,q in zip(a,b)]) > 4:
                raise ValueError('control changed; possible global tint')
            continue
        if change < 5:
            raise ValueError('missing local light response: ' + name)
        # Light should modulate existing textured surfaces. A uniform additive
        # overlay has constant delta, and a flat painted patch loses texture.
        base = [luminance(p) for p in b]
        avg = mean(base)
        spread, variation = deviation(base, avg), deviation(delta, change)
        if spread < 5 or variation < 1.2:
            raise ValueError('missing textured light response: ' + name)
        correlation = mean([(v-avg)*(d-change) for v,d in zip(base,delta)])/(spread*variation)
        if correlation < .2:
            raise ValueError('light does not follow surface detail: ' + name)
        responses.append([mean([p[k]-q[k] for p,q in zip(a,b)]) for k in range(3)])
    # Both surfaces should respond to a common light color.
    first, second = responses
    cosine = sum(a*b for a,b in zip(first,second)) / (
        math.sqrt(sum(a*a for a in first))*math.sqrt(sum(b*b for b in second)))
    if cosine < .8:
        raise ValueError('hero and scene light colors disagree')
