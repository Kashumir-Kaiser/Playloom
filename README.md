# Playloom

Four Codex skills for game design, art, development and playtesting.

| Skill | What it does |
| --- | --- |
| [game-preproduction](skills/game-preproduction/SKILL.md) | Clarifies design choices, compares playable prototypes, and stops for approval. |
| [game-visuals](skills/game-visuals/SKILL.md) | Checks Forge sources, animation, maps, framing and visual quality before each preview. |
| [game-production](skills/game-production/SKILL.md) | Builds approved features, runs tests, and queues each deliverable for review. |
| [game-blind-player-qa](skills/game-blind-player-qa/SKILL.md) | Tests what a first-time player can discover without hints. |

## Release rule

Keep every comparison private until **all** options pass. The [independent publisher](skills/game-visuals/references/publication.md) checks the approved test set and reruns native validation from a clean checkout. Only its complete output is eligible for delivery. The original Cloudwillow R7 failures run in CI.

Use the [host supervisor](skills/game-visuals/references/continuation.md) for automatic retries. After a worker exits it reruns verification, sends failures for repair and waits for the complete release. In ChatGPT, use the managed command session and [capture the original image results](skills/game-visuals/references/forge-host.md). A closed chat needs an explicit resume.

## Install

Run from your game project in Bash or Git Bash. Use Python 3.11+, FFmpeg and FFprobe. Each visual option, art inspection and blind playtest needs a fresh Luna 6.0 agent. The commands below are for a fresh install. For upgrades, back up local changes and replace all four skill directories together.

```bash
git clone --depth 1 https://github.com/Kashumir-Kaiser/Playloom.git ../Playloom
mkdir -p .agents/skills
cp -Rn ../Playloom/skills/game-* .agents/skills/
python3 .agents/skills/game-visuals/scripts/forge_bridge.py --home .playloom/forge install
python3 -m pip install -r .playloom/forge/requirements.txt -r .playloom/forge/requirements-codeart.txt
```

[Forge setup and offline install](skills/game-visuals/references/forge.md) · [Rendering checks](skills/game-visuals/references/rendering.md) · [Evidence format](skills/game-visuals/references/evidence.md)

The [runtime checks](skills/game-visuals/references/runtime.md) require matched memory runs and per-frame character movement evidence in 2D, HD-2D, 2.5D and 3D. The bundled memory probe supports single-process Linux renderers. Recollect old evidence before comparing builds.

[Physical correctness, reference comparison and blind perception](skills/game-visuals/references/motion-release.md) must each pass. [Animation checks](skills/game-visuals/references/actions.md) cover each actor from preparation through recovery. [Riding and free flight](skills/game-visuals/references/carriers.md) use the rider’s actual support. [Research notes](skills/game-visuals/references/motion-sources.md) explain the physics and the limits of the tests. The [assembly check](skills/game-visuals/references/assembly.md) tracks attachment corners through turns. [Grounding checks](skills/game-visuals/references/grounding.md) compare visible hooves against the road and test prop overlap by hiding individual layers.

## Start a new Codex session

> Use $game-preproduction to plan a cave exploration game. Compare two ways to warn players that their lantern is running low. Stop for approval.

The [discovery runner](skills/game-preproduction/references/interview.md) handles one decision at a time across 17 phases. It checks dimensionality, art and camera separately and reaches platform and hardware before progression or story details.

For pixel RPGs, Playloom compares 2.5D sprites in a modeled world and [HD-2D](skills/game-visuals/references/lighting-2d.md) pixel art in a layered 2D world with shared lighting. Each gets its own clip unless the brief limits the options.

Choosing 3D prompts one question about rendering style before camera selection. Low-poly requires an explicit request. [Spatial checks](skills/game-visuals/references/spatial.md) cover sprite lighting and solid props in 2.5D, plus character proportions, movement and foliage stability in 3D.

A [scene reference](skills/game-visuals/references/scene.md) guides every asset from the first prototype through production. Reviewers inspect the actual footage for scale, contact, light and [background motion](skills/game-visuals/references/background.md).

Each comparison locks the proposed view before rendering. A missing, rejected or changed option blocks the selection question until it has a reviewed four-second gameplay clip.

## Verify a change

Use the [Forge coverage and test guide](Forge-audit.md) to set up the checked dependencies. Run `python3 -I -B tools/audit_forge.py` and `python3 -I -B tools/test_playloom.py` from the repository root. Missing tools, test selection, skipped cases and unexpected results stop the run.

For an actual game, [lock the tests and proof obligations](skills/game-production/references/verification.md) before implementation. The production checker runs the exact approved methods against a frozen build. Every owned function needs a checked contract. Version 1 registries and saved test logs cannot authorize completion.

[Optional project instructions](AGENTS-routing-snippet.md) · [MIT License](LICENSE) · [Kaiser](https://github.com/Kashumir-Kaiser)
