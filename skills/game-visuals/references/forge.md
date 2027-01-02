# Forge release checks

Install once into an empty cache. The [lock](../scripts/forge-lock.json) covers the full upstream tree. Run cached Python commands with `-B` and put outputs outside the cache. For offline installation append `--from-checkout /path/to/checkout`. Replace an older cache by installing to a fresh path.

```sh
F=.agents/skills/game-visuals/scripts/forge_bridge.py
export PLAYLOOM_FORGE_HOME="$PWD/.playloom/forge"
python3 -B "$F" install
python3 -m pip install -r "$PLAYLOOM_FORGE_HOME/requirements.txt" -r "$PLAYLOOM_FORGE_HOME/requirements-codeart.txt"
python3 -B "$F" verify
M="$PLAYLOOM_FORGE_HOME/skills/generate2dmedia/scripts"
python3 -B "$M/forge_doctor.py" --host-tools image_gen --save doctor.json
```

Declare only tools actually available, or `none`. Read the matching cached `skills/<family>/SKILL.md` when starting that family. Use original or licensed art. Respect the user's specified route, budget and approval. Validation never sends a paid request.

## Before building

Add `forge` to the shared style book, keyed by format. Set `world` to `stage` for a fixed scene, `level` for a playable 2D map, `mesh` for 2.5D or textured 3D, or `interface` for a screen. Plan each independent job and name its exact inventory groups. Use one action per imported animation job. For live skinned actors register every action on the same rig. Keep one master per character and the same scale across actions.

```json
{
  "forge": {
    "2d": {
      "world": "stage",
      "jobs": {
        "ride": {"groups":["courier"],"kind":"painted","action":"canter","route":"host_image"},
        "ridge": {"groups":["sky"],"kind":"plate","route":"existing"}
      }
    }
  }
}
```

In the art file, `forge` points to a JSON manifest with the pinned `commit`, a project-relative `doctor` path and `jobs` keyed by those same IDs. Each job needs its registered `kind`, ordered project-relative runtime `imports` listed in `assets`, and the evidence below. Bind every source using `media` keyed by original path. Never store a key or provider token here.

| Kind | Required evidence |
| --- | --- |
| [painted](forge-painted.md) | Approved master, painting requests, source drawings, move, ticks and runtime frames. Include every original painting in media. |
| [video](forge-video.md) | Approved master, one source clip per action, processing and review evidence, chosen package and media. The package name matches the registered action. |
| sheet | `master`, `sheet`, their media records and a bridge `receipt`. Import every frame in order. For animated characters only use existing user-supplied frames, with `supplied: true` and `cycle` of walk, run or none in the plan. |
| [skin](forge-host.md) | Host masters, extracted textures, ordered actions and an independently pinned live replay. |
| plate | `map` image, its media record and a bridge `receipt`. Import the conformed PNG. |
| [map](forge-map.md) | Playable bundle, navigation, actual browser routes and runtime files. Keep the actor's animation job separate. |
| [code art](forge-code.md) | Explicit user direction or confirmed absence of a media route, source specs, disclosure, strict rebuild and exact playback. |

Use an `existing` media record with a SHA-256 and specific `user:`, `project:` or `license:` origin for supplied originals. For generated inputs preserve the exact UTF-8 prompt, SHA-256 of its trimmed text, and the genuine Forge job. For [ChatGPT workspace images and nonuniform prop sheets](forge-host.md) capture the tool results outside the candidate. Desktop thread adoption uses `cli_media.py adopt --codex-thread … --output-dir …`. API and local CLI jobs require their matching ledger. Report the actual route, model, estimated cost or unknown price, and unresolved limits.

```json
{
  "kind": "plate",
  "map": "art/ridge.png",
  "receipt": "out/ridge/forge.json",
  "imports": ["out/ridge/map/background.png"],
  "media": {
    "art/ridge.png": {"route":"existing","origin":"project:approved ridge painting","sha256":"original image digest"}
  }
}
```

For generated media use `route` of `host_image`, `api` or `cli`, plus `sha256`, `prompt`, `prompt_sha256`, `job` and, for API or CLI, `ledger`. For video, the source is the clip. Record the still separately in the approved reference set.

## Process and inspect

```sh
python3 -B "$F" build --route existing --credit "Project landscape" \
  --map art/ridge.png --size 1280x720 --out out/ridge
python3 -B "$F" build --route existing --credit "Supplied walk cycle" \
  --master art/master.png --subject "Village courier" --identity "Crimson cape, straw hat" \
  --sheet art/walk.png --rows 2 --cols 4 --cell 160 --cycle walk --out out/walk
python3 -B "$F" layers --parallax art/plan.json --bundle art/map.json --out out/layers
```

Use a fresh output directory per job. Use `--anchor center` for free effects. Inspect the raw spill overlay, cut frames, edges over light and dark, identity, baseline, scale, contact, loop and recovery. Reject a pasted-in prop, sliding shoe or bad silhouette even with passing numeric checks.

For side views bind the [plan, transformed layers and coverage](grounding.md). For playable maps validate navigation and walk the routes in the game. A conformed background alone never establishes playability.

Run `art_gate.py prepare` and `check` for demos and production. Both verify the cache, registered jobs, source bytes and runtime imports. Keep every warning with its measured value, threshold and affected files. Resolve each separately in the independent review. If a required tool, source, proof or supported replay path is missing, block the release and preserve the last approved export.
