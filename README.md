# Playloom

**Three Codex skills for designing, building, and playtesting games.**  
By [Kaiser (@Kashumir-Kaiser)](https://github.com/Kashumir-Kaiser)

Can a first-time player tell that a lantern is running out of fuel? Playloom helps you decide how the warning should work, implement it once, then watch what a reviewer does without telling them where to look.

## Install in a game project

From the project root, run these commands in Bash or Git Bash with Git installed. If you already have skills with the same names, review them before copying.

```bash
git clone --depth 1 https://github.com/Kashumir-Kaiser/Playloom.git ../Playloom
mkdir -p .agents/skills
cp -R ../Playloom/skills/game-* .agents/skills/
```

Optionally merge the [routing snippet](AGENTS-routing-snippet.md) into your existing AGENTS.md. Start a new Codex session in the game project.

## Try it

> Use $game-preproduction to plan a single-player cave exploration game. The lantern is the only light source. Compare two low-fuel warnings in short playable prototypes. Ask about unresolved design choices and stop for approval before production.

| Skill | When to use it | What to inspect |
| --- | --- | --- |
| [game-preproduction](skills/game-preproduction/SKILL.md) | Scope or design is open | Decision ledger, prototypes, performance targets and plan |
| [game-production](skills/game-production/SKILL.md) | A feature is approved | Implementation, regression tests, profiles and a fixed build for review |
| [game-blind-player-qa](skills/game-blind-player-qa/SKILL.md) | A fresh reviewer can play the build | First actions, missed cues and evidence tied to that build |

**Blind review requires a fresh Luna 6.0 agent with no inherited context and access to a runnable build.** If the host cannot provide that setup, review remains blocked. See the [review protocol](skills/game-production/references/parallel-qa.md).

## Check the workflow

Run both test suites with Python 3 from the Playloom repository root.

```bash
python3 skills/game-preproduction/scripts/test_plan_gate.py
python3 skills/game-production/scripts/test_qa_gate.py
```

These tests check the planning and QA rules. Gameplay still needs a runtime test in your project.

[Suite guide](Game-Development-Suite-v2-Guide.md) · [Preproduction research](Game-Preproduction-Guide.md) · [Validation notes](Validation-v2.md)
