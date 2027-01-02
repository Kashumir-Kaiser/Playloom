# Agent Sprite Forge

The bridge installs a [pinned MIT subset](https://github.com/0x0funky/agent-sprite-forge/tree/4333ed90aef9fcf52dd65c2b7b412af1eb721aca) including the upstream license, three skill instructions, Python dependencies list and the tools below. Inspect [the lock](../scripts/forge-lock.json) before changing versions. Installation verifies every SHA-256 before publishing the cache. A changed cache blocks execution. Use a new empty cache for a repair.

From the game project, use a Python 3.11+ environment with NumPy, Pillow and SciPy. For offline installation append `--from-checkout /path/to/agent-sprite-forge` to the install command. The checkout must match the lock.

```sh
F=.agents/skills/game-visuals/scripts/forge_bridge.py
python3 "$F" --home .playloom/forge install
python3 -m pip install -r .playloom/forge/requirements.txt
python3 "$F" --home .playloom/forge verify
```

Read the applicable cached instructions under `skills/generate2dmedia`, `skills/generate2dsprite` or `skills/generate2dmap`. Check actual tool availability first. Make or obtain original, licensed source art. Keep the master pose, outfit, palette and proportional landmarks fixed for action frames. Work on a flat removable key or clean alpha. Inspect at target size before approving a master.

```sh
python3 "$F" --home .playloom/forge build --route host_image \
  --credit "Original project art, host image tool" \
  --master art/approved.png --name Rowan --subject "full-body knight" \
  --identity "Copper hair, gold scarf, blue cape" --facing right --key green \
  --sheet art/run.png --rows 2 --cols 2 --cell 160 \
  --map art/valley.png --size 1280x720 --out planning/exports
```

The bridge processes existing inputs. It never requests paid inference. Supply the actual provenance route (`existing`, `host_image`, or authorized `api`). The doctor records declared host tools with execution disabled. Confirm availability yourself. Optional video, code-art and provider warnings are expected on a minimal install. Stop if the required route or dependencies are unavailable.

Omit map flags for a sprite-only build. Omit sprite flags for a background-only build. Use a new export directory each time. The bridge invokes upstream master approval, feet-aligned sheet processing, one shared sprite scale, strict frame QC and strict background conformance as applicable. Keep the full export with `forge.json`. Inspect `qc/frames-review.png` and the report. A warning needs a specific resolution verified at runtime. A failed or clipped export blocks delivery.

Use the exported PNGs in the build. Preserve originals as import evidence if the engine repacks them. Keep authored collision, spawn, exits, occluders and walkable space separate from the painted background. Test navigation in the engine. Background conformance covers image size and crop. Author the playable level separately.

## Layered scenes

Read the pinned map references in `skills/generate2dmap/references/` inside the verified cache. Start with `layered-map-contract.md` and `prop-pack-contract.md`. For side views use `side-scroll-scenes.md` and `parallax-backgrounds.md`. An old partial cache needs a fresh installation directory.

```sh
python3 "$F" --home .playloom/forge layers --out qa/scene \
  --parallax art/plan.json --bundle art/map.json
```

Use the applicable inputs. For 2D and HD-2D side views and every parallax world, submit `qa/scene/parallax.json` as `art.parallax`. Match layer IDs, images, order, viewport, camera limits and supported aspects to the build. When using a map bundle, supply the hashed source as `art.map_bundle` and `qa/scene/bundle.json` as `art.bundle_report`. Fix every failed check. Inspect supported viewports in game. These checks cover the file contract and camera envelope. [Inspect the finished composition](grounding.md) separately.
