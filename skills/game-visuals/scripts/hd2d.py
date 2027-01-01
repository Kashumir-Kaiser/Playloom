"""HD-2D evidence for Playloom's dedicated rendering direction."""
import math
import subprocess

PROFILE = 'hd-2d'
CRITERIA = ('pixel_detail', 'lighting', 'focus')


def direction(value):
    """Normalize spelling only. HD-2D and 2.5D stay distinct."""
    label = value.strip().casefold()
    for dash in '‐‑‒–—':
        label = label.replace(dash, '-')
    return PROFILE if label in ('hd2d', 'hd 2d', PROFILE) else label


def validate(settings, samples):
    if not isinstance(settings, dict) or settings.get('pixel_sampling') != 'nearest':
        raise ValueError('HD-2D requires pixel sampling and effect measurements')
    frame = settings.get('frame')
    if type(frame) is not int or frame not in {s['frame'] for s in samples}:
        raise ValueError('HD-2D capture must coincide with a camera sample')
    fields = ('focus_depth', 'subject_blur_px', 'near_blur_px', 'far_blur_px',
              'bloom_radius_px', 'light_before', 'light_after')
    values = [settings.get(k) for k in fields]
    if not all(type(v) in (int,float) and math.isfinite(v) and v >= 0 for v in values):
        raise ValueError('invalid HD-2D measurements')
    depth, subject, near, far, bloom, before, after = values
    if depth <= 0 or subject != 0 or min(near,far) <= subject:
        raise ValueError('need sharp actor with near and far focus separation')
    if bloom <= 0 or before == after:
        raise ValueError('need emissive response and changing scene lighting')
    probe = next(s for s in samples if s['frame'] == frame)
    def matches(row, key, expected):
        value = row.get(key)
        return type(value) in (int, float) and math.isclose(value, expected, abs_tol=1e-6)
    if not (matches(probe, 'focus_depth', depth) and matches(probe, 'bloom_radius_px', bloom)
            and matches(probe, 'light', after)
            and any(s['frame'] < frame and matches(s, 'light', before) for s in samples)):
        raise ValueError('HD-2D effects disagree with before and after camera samples')


def thumbnail(path, frame=0):
    # Decode the presented video frame and both source images in the same colour space.
    result = subprocess.run([
        'ffmpeg','-v','error','-nostdin','-protocol_whitelist','file','-i',str(path),
        '-map','0:v:0','-vf',f"select=eq(n\\,{frame}),scale=160:90:flags=area",
        '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'],
        timeout=25, check=True, capture_output=True)
    if result.stderr or len(result.stdout) != 160*90*3:
        raise ValueError('missing HD-2D comparison frame')
    return result.stdout


def compare(clip, effects_on, effects_off, frame):
    try:
        on, off = thumbnail(effects_on), thumbnail(effects_off)
        actual = thumbnail(clip, frame)
    except subprocess.SubprocessError as exc:
        raise ValueError('cannot decode HD-2D evidence') from exc
    if min(max(v)-min(v) for v in (on, off)) < 12:
        raise ValueError('blank HD-2D comparison')
    def error(a,b):
        return sum(abs(x-y) for x,y in zip(a,b))/len(a)
    mismatch = error(actual, on)
    if mismatch > 6 or mismatch >= error(actual, off):
        raise ValueError('effects-on frame does not match the submitted video')
    if error(on, off) < 1:
        raise ValueError('no visible HD-2D effect difference')
