# Playloom

Three Codex skills for planning, building, and playtesting games.

| Skill | What it does |
| --- | --- |
| [game-preproduction](skills/game-preproduction/SKILL.md) | Clarifies design choices, compares playable prototypes, and stops for approval. |
| [game-production](skills/game-production/SKILL.md) | Builds approved features, runs tests, and queues each deliverable for review. |
| [game-blind-player-qa](skills/game-blind-player-qa/SKILL.md) | Tests what a first-time player can discover without hints. |

## Install

Run from your game project in Bash or Git Bash. Use Python 3 for the checks and FFmpeg with FFprobe for visual comparisons. Each visual option and blind review needs a fresh Luna 6.0 agent.

```bash
git clone --depth 1 https://github.com/Kashumir-Kaiser/Playloom.git ../Playloom
mkdir -p .agents/skills
cp -Rn ../Playloom/skills/game-* .agents/skills/
```

## Start a new Codex session

> Use $game-preproduction to plan a cave exploration game. Compare two ways to warn players that their lantern is running low. Stop for approval.

The [discovery runner](skills/game-preproduction/references/interview.md) handles one decision at a time across 17 phases. It checks dimensionality, art and camera separately and reaches platform and hardware before progression or story details.

[Optional project instructions](AGENTS-routing-snippet.md) · [MIT License](LICENSE) · [Kaiser](https://github.com/Kashumir-Kaiser)
