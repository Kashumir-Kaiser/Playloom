# Visual evidence

Paths in JSON are relative to the ledger or QA registry directory. Keep everything inside it. The CLI examples use `planning` for that directory and `V=.agents/skills/game-visuals/scripts/art_gate.py`. Use real files and host IDs in place of examples.

## Register before building

Pass a JSON object keyed by option ID to `plan_gate.py options ... --brief planning/briefs.json`. Use one entry per candidate.

```json
{
  "A":{"kind":"2d","format":"2d","projection":"orthographic","view":"side","style":"pixel"},
  "B":{"kind":"2.5d","format":"2.5d","projection":"perspective","view":"oblique","style":"pixel"},
  "C":{"kind":"3d","format":"3d","projection":"perspective","view":"third-person","style":"pixel"},
  "D":{"kind":"HD-2D","format":"hd-2d","projection":"perspective","view":"oblique","style":"pixel"}
}
```

Keep the base art direction fixed during a rendering comparison. The HD-2D treatment has its own profile. Label any necessary camera differences. Compare cameras within one geometry and style, with kind equal to view. For art comparisons use the style as kind and hold camera and geometry fixed.

## One art file per option

```json
{
  "stage":"demo","author":"actual-builder-run-id","placeholders":false,
  "intent":{"kind":"2d","format":"2d","projection":"orthographic","view":"side","style":"pixel"},
  "approval":{"status":"approved","source":"director:discovery sample","sha256":["sha256 of each reference"]},
  "references":["exports/master/source.png","exports/map/background.png"],
  "forge":"exports/forge.json",
  "assets":["A/game.js","A/background.png","A/sheet-1.png","A/sheet-2.png","A/sheet-3.png","A/sheet-4.png"],
  "build":"A/game.html","clip":"A/demo.mp4","camera":"A/camera.json",
  "profile":"A/measurements.json","replay":"A/replay.js","review":"A/review.json"
}
```

List every runtime source and asset. Never place private keys, credentials or confidential briefs in an evidence bundle. Bind imported frame and map bytes to the matching Forge export. A mesh world requires `geometry_source`. Pure mesh or native vector/UI work with no raster art uses `"raster":false` and `source_credit`. Sprite actors always require Forge. XR also requires `stereo_capture`.

For production use `"stage":"production"`, user approval evidence under `message:` or an approved `project:` record and the exact registry artifact as build. Add `--production` to both commands. Attach technical profiling to the QA row. A short integration replay shows static assets and UI in use.

## Runtime camera evidence

Write camera data from the renderer using the actual transforms. First, action and outcome samples use increasing frame indices. Log equal-size near and far probes in pixels at distinct visible depths. Orthographic scales must agree within 1%. Perspective requires a greater than 2% size change, so separate the probes enough. Use degrees for angles.

```json
{
  "format":"2d","projection":"orthographic","actor":"sprite","world":"layers",
  "samples":[
    {"frame":0,"hero":[0,100,0],"camera":[0,0,0],"near_px":2,"far_px":2},
    {"frame":60,"hero":[90,100,0],"camera":[0,0,0],"near_px":2,"far_px":2},
    {"frame":119,"hero":[180,100,0],"camera":[0,0,0],"near_px":2,"far_px":2}
  ]
}
```

Use `sprite/layers`, `sprite/mesh` or `mesh/mesh` for 2D, 2.5D or 3D. Layered UI and vector scenes may use actors `ui` or `vector`. Valid views are `side`, `front`, `top-down`, `oblique`, `isometric`, `first-person`, `third-person`, `screen`, `xr`. Log `pitch_deg` for mesh or angled views and `yaw_deg` for isometric per sample. Use the eye socket as first-person hero. Supply `vertical_fov_deg` for perspective. Mesh worlds include an `occlusion` observation and `geometry.staticTriangles` or `mesh_faces`. Modeled actors also require `geometry.dynamicTriangles`. XR requires `stereo:true` and measured `ipd_m`.

## HD-2D evidence

Use `format` equal to `hd-2d` in the brief, recorded camera data and independent observation. Both 2.5D and HD-2D use `sprite` and `mesh`, with different acceptance checks. Include `effects_on` and `effects_off` as relative paths to matching PNGs in the art file. The gate decodes the sampled frame of the actual clip and compares it with both images. Keep the uncompressed frames.

Add an `hd2d` object to camera data. Log `light` in a sample before the interaction and at the matched frame. Include `focus_depth` and `bloom_radius_px` at that frame. The gate checks the renderer settings against those samples. These values illustrate the shape.

```json
{"hd2d":{"frame":105,"pixel_sampling":"nearest","focus_depth":12,"near_blur_px":4,"far_blur_px":2,"subject_blur_px":0,"bloom_radius_px":3,"light_before":0.1,"light_after":1}}
```

For HD-2D, include the matched frame in the reviewed samples. Add separate notes for `pixel_detail`, `lighting` and `focus` with specific visible evidence. Verify the same camera and pose in both captures. A numeric difference alone cannot establish art quality.

## Independent inspection

```sh
python3 "$V" prepare planning A/art.json
# Freeze the files. Inspect the clip without labels, then reveal the output and evidence.
python3 "$V" check planning A/art.json
```

The reviewer writes `review.json` with the actual `reviewer` run ID, `model` set to `gpt-6-luna`, `fork_turns` set to `none`, exact `snapshot`, `status` of `pass` or `fail`, `blockers` array, and `observed` object with independently identified `format`, `projection` and `view`. List inspected sample numbers under `frames` including frame zero, a sample at 1–3 seconds and the last sample during the fourth second for demos. Record one specific finding per key in `notes` and address every warning under `warning_resolution`.

| Key | Required observation |
| --- | --- |
| silhouette | Character or primary control recognizable at gameplay scale |
| style | Agreement with the approved reference across foreground and background |
| perspective | Visible projection cues, scale and actual tracking |
| occlusion | Correct overlap at a named crossing or UI transition |
| contact | Foot planting, interaction reach or input hit area |
| motion | Readable action, cadence and recovery |
| readability | Target, action and outcome are clear |
| finish | No temporary art, clipping, shimmer or mismatched materials |

The CLI checks consistency and changes to evidence. The parent verifies actual spawn records, independence, image quality, capture fidelity, warnings and approval. Never generate a passing review from metadata.
