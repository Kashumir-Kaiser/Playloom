# Agent Sprite Forge coverage

Playloom pins [Forge 1.2.2](https://github.com/0x0funky/agent-sprite-forge/tree/5fec55e849e05a789fd53aff0d6623ad94bebf38). The old bridge pinned 25 files at `4333ed9`. It handled a master, a processed sheet and a conformed background. Its receipts did not prove coverage of every runtime image. A parallax report could pass with a failed optional aspect.

[The new lock](skills/game-visuals/scripts/forge-lock.json) lists the SHA-256 of every file. [The repository audit](tools/audit_forge.py) reconstructs Git tree `5acc903107db3871331ca10d2a5031720918e803`, checks every skill script has a reviewed role and runs the upstream vendor, link and JavaScript checks. Any missing, added or changed file in the installation blocks execution. Both archive and offline installs have to produce the same tree.

## Inventory

| Area | Files | How Playloom uses it |
| --- | ---: | --- |
| generate2dmedia | 22 | Doctor, route availability, host adoption, prompt and source identity, job outcome, cost and reservation evidence. Validation makes no paid request. |
| generate2dsprite | 56 | Approved master, raw sheet spill before slicing, shared scale, exact ordered frames and QA. Painted actions replay requests, readings, checks and joins. Living idles replay the parts and movement. |
| generate2dmap | 87 | Conform plates. Match each parallax image, transform and draw order to its recorded samples. Revalidate expanded 4:3 and declared aspects. Playable maps require a verified bundle, navigation, real Chromium route checks and Node runtime traversal. |
| video2dsprite | 36 | Decode source, replay matte, registration and supported HD finishing, validate selected frames, timing, approved review, atlas, hashes and transport verification. |
| codeart2d | 42 | Restrict fallback and require disclosure. Strictly rebuild PixelSpec, SVG, rigs, FX, tiles, layouts, parallax and ambient motion. Check action frames and durations, tile seams and JS effects. |
| shared | 17 | Canonical modules, schemas and vendor map. The strict vendor check covers all 43 copies. |
| tests | 611 | Upstream Python, Node, fixtures, expected output and opt-in benchmarks. Kept outside game context. |
| docs | 30 | Workflow, deployment, privacy, historical validation, limitations and translations. |
| tools | 3 | Installer, link checker, vendor synchronizer. Playloom installs from the hash lock. |
| src | 3 | Project artwork and branding. Never use as game content. |
| Plugin descriptors and root files | 21 | Package metadata, notices, license, dependency lists, test configuration, change log, contribution guide and localized introductions. |
| **Total** | **928** | **All files pinned. Only load the relevant workflow into context.** |

## Release boundary

[Registration](skills/game-visuals/scripts/scene.py) freezes the style book, including the jobs for each view. [Acceptance](skills/game-visuals/scripts/forge_gate.py) joins those jobs to the runtime inventory, evidence and blind review. Every imported picture needs a verified job, including PNGs stored under other extensions and glTF textures. A job cannot stand in for an unrelated object or a missing action. A changed source, partial clip, changed duration, stale selection, unavailable verifier or failed required check blocks release.

The [script classification](tools/audit_forge.py) covers all 113 scripts in the five families, including 27 vendored Python copies. Design helpers, provider execution, authoring utilities and engine exporters are available at the pinned revision. They are not all commands that every game must run. For example, eight-direction drawings, destructible parts, lighting bakes, palette editing and engine-specific exports need their own native checks when used. Their outputs alone cannot approve a release. If the final asset cannot be validated through a supported job, stop and add a tested adapter. Do not relabel it as supplied art.

A generated report still requires inspection. Check occlusion, sprite identity, style, action intent, scene lighting and contact with the ground against the approved reference. For sheet props without a gait, the two leg tests do not apply. A flat tile with no periodic noise cannot undergo a noise perturbation. Its exhaustive adjacency and random-map comparisons still have to pass. No failed metric becomes a warning. Unknown or missing required results block the job.

For each view, run a full gameplay capture and compare actual pixels at both camera extremes. The aspect checker measures canvas bounds, not transparent holes, animation quality or the taste of the artist. A passing motion trace cannot overrule a viewer's finding.

## Reproduce

Start with an empty virtual environment in the repository root, Python 3.11+, Node, npm, FFmpeg and ffprobe.

```sh
export PLAYLOOM_FORGE_HOME="$PWD/.playloom/forge"
export PYTHONDONTWRITEBYTECODE=1
python3 -B skills/game-visuals/scripts/forge_bridge.py install
python3 -m pip install -r "$PLAYLOOM_FORGE_HOME/requirements-dev.txt"
npm install --no-save --ignore-scripts playwright@1.62.1
npx playwright install --with-deps chromium
export NODE_PATH="$PWD/node_modules"
python3 -I -B tools/audit_forge.py
python3 -I -B tools/test_playloom.py
```

CI requires the complete registered Playloom inventory, source digest and test-ID digest. Every approved test must run and pass. The audit also runs the upstream JavaScript suite. For an independent upstream Python run, copy the verified tree to a temporary folder, then run `NODE_OPTIONS=--test-reporter=tap python3 -B -m pytest -ra` there. The TAP setting matches the text expected by upstream Node wrappers. Keep separate results for optional browser, Blender, platform, private-data and benchmark cases. Never count a skip or an unavailable input as a pass.

[Job format and setup](skills/game-visuals/references/forge.md) · [Aspect and grounding evidence](skills/game-visuals/references/grounding.md) · [Upstream limitations](https://github.com/0x0funky/agent-sprite-forge/blob/5fec55e849e05a789fd53aff0d6623ad94bebf38/docs/known-limitations.md)
