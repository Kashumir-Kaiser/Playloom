"""Prove complete Forge tree identity and classify every upstream tool at the locked revision."""
from collections import Counter
import hashlib
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/game-visuals/scripts'))
from forge_bridge import LOCK, location, verify

# Files with other roles are still covered by the full tree digest.
ROLES = {
    'generate2dmedia': {
        'gate': 'cli_media forge_doctor media_ledger route_media',
        'generation': 'generate_media media_config media_mp4 media_providers',
    },
    'generate2dsprite': {
        'gate': 'generate2dsprite living_idle master_still painted_motion sheet_qc build_animation_clips',
        'design': 'make_anchor_layout make_layout_guide plan_guide',
        'authoring': 'assemble_frames breakable_parts eight_ways fx_pixelfx hibit_fx key_poses palette_tool pixel_edit pixel_look pixel_reduce scale_frames solid_forms',
        'engine': 'export_engine',
    },
    'generate2dmap': {
        'gate': 'build_scene_preview conform_background map_bundle map_nav side_view top_down validate_parallax',
        'design': 'compose_layered_preview scene_layout_guide scene_words',
        'authoring': 'build_motion_mask edit_locality_check extract_platform_strip extract_prop_pack extract_scene_lights extract_terrain_tiles hd2d_bake hd2d_boards hd2d_kit hd2d_page hd2d_pictures hd2d_stage hibit_plate scene_motion side_view_bake snap_prop_sheet validate_chunks validate_layout validate_stage',
        'engine': 'export_godot export_ldtk export_tiled',
    },
    'codeart2d': {
        'gate': 'ambient_bake autotile_build fx_build fx_verify layout_build parallax_build render_pixelspec rig_animate svg_render',
        'authoring': 'pixel_qa codeart_core',
    },
    'video2dsprite': {
        'gate': 'video2dsprite engine_export finish_frames register_clip validate_animation',
        'authoring': 'animation_review colour_lock gait_loop pixel_motion prepare_i2v_input preview_gif retime sprite_set',
    },
}


def git_object(kind, data):
    return hashlib.sha1(kind+b' '+str(len(data)).encode()+b'\0'+data).digest()


def tree(path):
    data = bytearray()
    # The reviewed tree is exclusively normal 100644 blobs in 040000 directories.
    for f in sorted(path.iterdir(), key=lambda x:(x.name+('/' if x.is_dir() else '')).encode()):
        mode, sha = ((b'40000', tree(f)) if f.is_dir() else (b'100644', git_object(b'blob', f.read_bytes())))
        data.extend(mode+b' '+f.name.encode()+b'\0'+sha)
    return git_object(b'tree', data)


def audit(home):
    verify(home)
    if tree(home).hex() != LOCK['tree']:
        raise ValueError('incomplete Forge Git tree')
    families = {p.name for p in (home/'skills').iterdir()}
    if families != ROLES.keys():
        raise ValueError('unreviewed Forge family')
    counts = Counter()
    for family, groups in ROLES.items():
        folder = home/'skills'/family/'scripts'
        found = set()
        for path in folder.iterdir():
            if path.suffix not in ('.py','.mjs'):
                raise ValueError('unclassified script ' + str(path))
            vendor = home/'shared'/path.name
            if vendor.is_file() and vendor.read_bytes()==path.read_bytes():
                counts['vendored'] += 1
                continue
            found.add(path.stem)
        for role, names in groups.items():
            for name in names.split():
                if name not in found:
                    raise ValueError(f'missing or duplicate classification {family}/{name}')
                found.remove(name)
                counts[role] += 1
        if found:
            raise ValueError(f'unreviewed {family} scripts {sorted(found)}')
    print(LOCK['commit'], LOCK['tree'], len(LOCK['files']), 'files', dict(counts))


if __name__ == '__main__':
    home = location(Path.cwd())
    audit(home)
    for command in (['vendor_sync.py','--check','--strict'], ['check_links.py']):
        subprocess.run([sys.executable, '-B', 'tools/'+command[0], *command[1:]], cwd=home, check=True)
    subprocess.run(['node', '--test', *sorted((home/'tests/js').glob('*.test.mjs'))], cwd=home, check=True)
    verify(home)
