"""Detect raster assets and require explicit texture images for glTF geometry."""
import base64
import hashlib
import json
from pathlib import Path
import struct
from urllib.parse import unquote, unquote_to_bytes, urlsplit

from PIL import Image

IMAGE_SUFFIXES = {'.png','.jpg','.jpeg','.jfif','.webp','.svg','.bmp','.avif','.gif',
                  '.tga','.ktx','.ktx2','.dds','.tiff','.tif','.aseprite','.apng',
                  '.ico','.icns','.heic','.heif','.jxl','.ppm','.pgm','.pbm','.pnm',
                  '.psd','.exr','.hdr','.qoi','.pcx','.sgi','.rgb'}
IMAGE_MAGIC = (b'\x89PNG',b'\xff\xd8\xff',b'GIF8',b'BM',b'DDS ',b'\xabKTX',
               b'\x00\x00\x01\x00',b'icns',b'II*\x00',b'MM\x00*',b'8BPS',
               b'qoif',b'v/1\x01',b'#?RADIANCE',b'#?RGBE')


def visual(path):
    path = Path(path)
    with path.open('rb') as stream:
        head = stream.read(256).lstrip()
    if (path.suffix.lower() in IMAGE_SUFFIXES or head.startswith(IMAGE_MAGIC)
            or head[8:12] in (b'WEBP', b'ftyp') or b'<svg' in head):
        return True
    # Pillow recognizes additional image signatures even without a filename suffix.
    try:
        with Image.open(path):
            return True
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return False


def sha(data):
    return hashlib.sha256(data).digest()


def gltf_document(path):
    """Return JSON and the optional GLB binary chunk without loading any URIs."""
    raw = path.read_bytes()
    if raw[:4] != b'glTF':
        return json.loads(raw.decode('utf-8-sig')), None
    if len(raw) < 12:
        raise ValueError('truncated GLB header')
    _, version, length = struct.unpack_from('<4sII', raw)
    if version != 2 or length != len(raw):
        raise ValueError('invalid GLB header')
    pos, document, binary = 12, None, None
    while pos < len(raw):
        if pos+8 > len(raw):
            raise ValueError('truncated GLB chunk')
        size, kind = struct.unpack_from('<II', raw, pos)
        pos += 8
        if size % 4 or pos+size > len(raw):
            raise ValueError('invalid GLB chunk length')
        chunk = raw[pos:pos+size]
        if kind == 0x4e4f534a:
            if document is not None:
                raise ValueError('duplicate GLB JSON chunk')
            document = json.loads(chunk.decode('utf-8').rstrip(' \x00'))
        elif kind == 0x004e4942:
            if binary is not None:
                raise ValueError('duplicate GLB binary chunk')
            binary = chunk
        pos += size
    if document is None:
        raise ValueError('missing GLB JSON')
    return document, binary


def is_gltf(path):
    with path.open('rb') as stream:
        return path.suffix.lower() in ('.glb','.gltf') or stream.read(4) == b'glTF'


def texture_bytes(path, explicit):
    """Resolve only embedded data and explicitly bound local files."""
    document, binary = gltf_document(path)
    if not isinstance(document, dict) or document.get('asset', {}).get('version') != '2.0':
        raise ValueError('invalid glTF 2.0 asset: ' + str(path))

    def uri_bytes(uri):
        if not isinstance(uri, str) or not uri:
            raise ValueError('invalid glTF URI')
        if uri.startswith('data:'):
            header, sep, payload = uri.partition(',')
            if not sep:
                raise ValueError('invalid glTF data URI')
            try:
                return (base64.b64decode(payload, validate=True) if header.endswith(';base64')
                        else unquote_to_bytes(payload))
            except (ValueError, TypeError) as exc:
                raise ValueError('invalid glTF data URI') from exc
        parsed = urlsplit(uri)
        if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment:
            raise ValueError('external glTF URI must be a bound local file')
        rel = Path(unquote(parsed.path))
        if rel.is_absolute():
            raise ValueError('absolute glTF URI')
        target = (path.parent / rel).resolve()
        if target not in explicit:
            raise ValueError('unbound glTF URI: ' + uri)
        return target.read_bytes()

    def buffer(index):
        if type(index) is not int or not 0 <= index < len(document.get('buffers', [])):
            raise ValueError('invalid glTF buffer index')
        entry = document['buffers'][index]
        content = uri_bytes(entry['uri']) if 'uri' in entry else binary
        size = entry['byteLength']
        if content is None or type(size) is not int or not 0 <= size <= len(content):
            raise ValueError('invalid glTF buffer length')
        return content[:size]

    images = []
    for image in document.get('images', []):
        if ('uri' in image) == ('bufferView' in image):
            raise ValueError('glTF image needs exactly one source')
        if 'uri' in image:
            data = uri_bytes(image['uri'])
        else:
            index = image['bufferView']
            views = document.get('bufferViews', [])
            if type(index) is not int or not 0 <= index < len(views):
                raise ValueError('invalid glTF image buffer view')
            view = views[index]
            data = buffer(view['buffer'])
            offset, size = view.get('byteOffset', 0), view['byteLength']
            if type(offset) is not int or type(size) is not int or not 0 <= offset <= offset+size <= len(data):
                raise ValueError('invalid glTF image buffer range')
            data = data[offset:offset+size]
        images.append(data)
    return images


def required(art, data, bind):
    """Validate texture bindings even when the project already declares Forge."""
    assets = [Path(bind(name)).resolve() for name in art['assets']]
    explicit = set(assets)
    image_hashes = {sha(path.read_bytes()) for path in assets if visual(path)}
    sources = set(assets)
    if 'geometry_source' in art:
        sources.add(Path(bind(art['geometry_source'])).resolve())
    textured = False
    for path in sources:
        if is_gltf(path):
            images = texture_bytes(path, explicit)
            for image in images:
                if sha(image) not in image_hashes:
                    raise ValueError('glTF texture must be an explicit image asset: ' + str(path))
            textured |= bool(images)
    return (data['actor'] in ('sprite','vector','ui') or 'forge' in art or art.get('raster') is not False
            or textured or any(visual(path) for path in assets))
