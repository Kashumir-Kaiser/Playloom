# Playloom

Four Codex skills for game design, art, development and playtesting.

| Skill | What it does |
| --- | --- |
| [game-preproduction](skills/game-preproduction/SKILL.md) | Clarifies design choices, compares playable prototypes, and stops for approval. |
| [game-visuals](skills/game-visuals/SKILL.md) | Processes sprites and backgrounds with Agent Sprite Forge. Checks geometry, camera and art quality before each preview. |
| [game-production](skills/game-production/SKILL.md) | Builds approved features, runs tests, and queues each deliverable for review. |
| [game-blind-player-qa](skills/game-blind-player-qa/SKILL.md) | Tests what a first-time player can discover without hints. |

## Install

Run from your game project in Bash or Git Bash. Use Python 3.11+, FFmpeg and FFprobe. Each visual option, art inspection and blind playtest needs a fresh Luna 6.0 agent. The commands below are for a fresh install. For upgrades, back up local changes and replace all four skill directories together.

```bash
git clone --depth 1 https://github.com/Kashumir-Kaiser/Playloom.git ../Playloom
mkdir -p .agents/skills
cp -Rn ../Playloom/skills/game-* .agents/skills/
python3 .agents/skills/game-visuals/scripts/forge_bridge.py --home .playloom/forge install
python3 -m pip install -r .playloom/forge/requirements.txt
```

[Forge setup and offline install](skills/game-visuals/references/forge.md) · [Rendering checks](skills/game-visuals/references/rendering.md) · [Evidence format](skills/game-visuals/references/evidence.md)

## Start a new Codex session

> Use $game-preproduction to plan a cave exploration game. Compare two ways to warn players that their lantern is running low. Stop for approval.

The [discovery runner](skills/game-preproduction/references/interview.md) handles one decision at a time across 17 phases. It checks dimensionality, art and camera separately and reaches platform and hardware before progression or story details.

A pixel RPG comparison includes separate 2.5D and HD-2D demos unless the brief narrows the options. [HD-2D checks](skills/game-visuals/references/rendering.md#hd-2d) cover pixel clarity, focus and changing light.

Each comparison locks the proposed view before rendering. A missing, rejected or changed option blocks the selection question until it has a reviewed four-second gameplay clip.

[Optional project instructions](AGENTS-routing-snippet.md) · [MIT License](LICENSE) · [Kaiser](https://github.com/Kashumir-Kaiser)
