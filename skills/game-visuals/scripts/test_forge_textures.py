"""Exercise texture detection with real PNG, ICO and glTF/GLB files."""
import base64
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest

from PIL import Image

import forge_textures as textures


class TextureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.image = self.root / 'texture.png'
        Image.new('RGBA', (16, 16), (220, 30, 50, 255)).save(self.image)
        self.mesh = self.root / 'mesh.glb'

    def glb(self, document, binary):
        text = json.dumps(document, separators=(',', ':')).encode()
        text += b' ' * (-len(text) % 4)
        binary += b'\0' * (-len(binary) % 4)
        chunks = (struct.pack('<II', len(text), 0x4e4f534a) + text +
                  struct.pack('<II', len(binary), 0x004e4942) + binary)
        self.mesh.write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + len(chunks)) + chunks)

    def required(self, assets=(), **extra):
        art = dict(raster=False, assets=list(assets), geometry_source=self.mesh.name, **extra)
        return textures.required(art, {'actor': 'mesh'}, lambda name: self.root / name)

    def test_ico_detected_by_suffix_and_signature(self):
        ico = self.root / 'texture.ico'
        Image.open(self.image).save(ico, sizes=[(16, 16)])
        renamed = self.root / 'opaque.bin'
        renamed.write_bytes(ico.read_bytes())
        self.assertTrue(textures.visual(ico))
        self.assertTrue(textures.visual(renamed))

    def test_embedded_glb_requires_explicit_image_even_with_forge(self):
        image = self.image.read_bytes()
        self.glb({'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(image)}],
                  'bufferViews': [{'buffer': 0, 'byteLength': len(image)}],
                  'images': [{'bufferView': 0, 'mimeType': 'image/png'}]}, image)
        with self.assertRaisesRegex(ValueError, 'explicit image asset'):
            self.required()
        with self.assertRaisesRegex(ValueError, 'explicit image asset'):
            self.required(forge='forge.json')
        self.assertTrue(self.required([self.image.name]))

    def test_external_gltf_uri_must_be_bound(self):
        self.mesh = self.root / 'mesh.gltf'
        doc = {'asset': {'version': '2.0'}, 'images': [{'uri': 'texture.png'}]}
        self.mesh.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, 'unbound glTF URI'):
            self.required()
        self.assertTrue(self.required([self.image.name]))
        doc['images'][0]['uri'] = 'https://example.invalid/texture.png'
        self.mesh.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, 'bound local file'):
            self.required([self.image.name])

    def test_data_uri_requires_matching_bytes(self):
        self.mesh = self.root / 'mesh.gltf'
        payload = base64.b64encode(self.image.read_bytes()).decode()
        self.mesh.write_text(json.dumps({'asset': {'version': '2.0'},
                              'images': [{'uri': 'data:image/png;base64,' + payload}]}))
        with self.assertRaisesRegex(ValueError, 'explicit image asset'):
            self.required()
        self.assertTrue(self.required([self.image.name]))

    def test_untextured_mesh_does_not_force_forge(self):
        self.glb({'asset': {'version': '2.0'}}, b'')
        self.assertFalse(self.required())

    def test_invalid_buffer_range_rejected(self):
        self.glb({'asset': {'version': '2.0'}, 'buffers': [{'byteLength': 4}],
                  'bufferViews': [{'buffer': 0, 'byteOffset': 3, 'byteLength': 8}],
                  'images': [{'bufferView': 0}]}, b'abcd')
        with self.assertRaisesRegex(ValueError, 'buffer range'):
            self.required()


if __name__ == '__main__':
    unittest.main()
