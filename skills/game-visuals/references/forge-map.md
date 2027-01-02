# Playable map verification

Use a map job with `kind: "map"`, `bundle` pointing to a project-relative
map bundle, and `imports` listing that bundle and every file it references.
Include a media record for every imported picture without its own verified art job. The gate binds each file, reruns the pinned bundle validator and navigation
check, builds a strict scene preview and verifies its routes in Chromium.
It also runs the pinned map runtime's route traversal in Node. Include at
least one spawn and one interaction, anchor or portal target.

For a packed Forge page, set `mode: "page"` and
`page: {"tool": "top_down", "data": ["project/packed/maps.json", ...]}`.
Use `side_view` for a side view. Include every packed file in `imports`.
The gate builds with the pinned default game script and plays the resulting
page. It does not execute project JavaScript or accept a supplied HTML page.
Page QA warnings are returned to the caller. The page play test covers the
packed page, while bundle navigation and scene routes cover the bundle.

## CI dependencies

Use Python 3.11+, the pinned Forge requirements, Node 18+, Playwright and
Chromium. Install Playwright in the Node environment that runs the gate.

```sh
python3 -m pip install -r "$PLAYLOOM_FORGE_HOME/requirements.txt"
npm install playwright
npx playwright install --with-deps chromium
export NODE_PATH="$PWD/node_modules"
python3 -B .agents/skills/game-visuals/scripts/test_forge_map.py
```

Set `PLAYLOOM_FORGE_HOME` to the verified Forge cache before running the tests.
For page play, the upstream tools locate Chrome or Chromium automatically.
Set `FORGE_BROWSER` to its executable when needed. A missing or skipped
browser check blocks the gate.
