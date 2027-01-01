---
name: game-preproduction
description: Clarify a new game or unresolved design scope by interviewing the user, comparing playable prototypes and establishing an evidence-backed architecture and plan. Use before production or for substantial design changes; not routine implementation.
---

# Game preproduction

Produce an approved game design and implementation contract. No production code, promotion or release during discovery. Temporary prototypes are disposable, isolated planning evidence.

## Discover

1. Inspect the project, references and prior answers first. If the idea is missing, ask “What is your game about?” and wait. Preserve agreed goals and exclusions.
2. Read [discovery.md](references/discovery.md) and the [decision catalog](assets/decision-catalog.json). Initialize a durable ledger once:
   `python <skill>/scripts/plan_gate.py init <planning-dir>/decisions.json`.
3. Resolve only applicable unanswered choices in dependency order: concept → presentation → gameplay/genre/pacing → world/UX → platform/hardware/network → architecture → testing/production plan. Confirm product preferences with the user; investigate technical facts and ask for explicit delegation of technical choices. Record source, decision, rationale, evidence, dependencies and unresolved blockers. Mark excluded branches N/A with reason. Never silently add multiplayer, accounts or live service.
4. **Ask one question at a time.** Each question resolves one decision. Wait for the answer before asking another, including through tools. Never bundle subquestions or append a questionnaire. Record volunteered answers and skip settled choices. Reopen only affected decisions if answers change. Preserve checkpoints and stop requests.

## Compare

Read [prototypes.md](references/prototypes.md) for unresolved alternatives. **Before asking the user to pick a visual direction, show a separate 4.0-second playable-runtime demo for every visual option.** This applies from the first turn, including style, camera, UI and visual gameplay comparisons. Never ask for a text-only shortlist first.

1. Verify host capabilities. Spawn one fresh **Luna 6.0** agent per option with matched inputs and isolated workspaces. Queue excess options in batches. Verify each model and capture.
2. Check every clip plays for exactly 4.0 seconds and matches its option. Retry missing or invalid clips. If any option remains blocked, explain the blocker and withhold the selection question. Never silently substitute a model, static image or description.
3. Present all labeled demos together, playable files when feasible, and separate longer benchmarks (frame p95/p99, FPS, RAM/VRAM, disk, target budgets). Never infer performance from clips. Only then ask one selection question and wait.
4. Record the selected candidate and scope. Skip comparisons for a direction already specified by the user. For nonvisual alternatives compare relevant measurements and tradeoffs.

Read [architecture.md](references/architecture.md) and [toolchain.md](references/toolchain.md) before selecting the engine or designing contracts. Compare consequential alternatives; define one authoritative owner per rule, schemas, state/lifecycle, dependency direction, interfaces/traits where actual variation requires them, realistic extension cases, performance and compatibility budgets. Avoid copying rules across features or speculative abstractions. Do not assume a language, engine, online topology or prover is best without representative evidence.

## Deliver and hand off

Read [verification.md](references/verification.md), [evidence-contract.md](references/evidence-contract.md) and [plan template](assets/plan-template.md). Produce the approved GDD, art/audio bible and examples, candidate evidence, architecture/feature map/ADRs, test and tooling plan, risks, dependency-ordered vertical slices and acceptance criteria. Propose the game's actual-runtime verification skill and short repository AGENTS.md routing instructions.

Run `python <skill>/scripts/plan_gate.py check <planning-dir>/decisions.json`. Verify the evidence manually: a structural pass is not proof of validity. State critical unresolved risks; do not call the plan complete if they remain. Obtain explicit approval of the plan and authorization to implement. If planning only, stop.

After authorization, use the sibling `$game-production` skill for all implementation; its fresh-player QA gate applies to every feature/asset/UI/HUD deliverable. If unavailable, obtain the production skill before claiming its checks are met. Read [skill-evals.md](references/skill-evals.md) when evaluating or improving this workflow, not during ordinary discovery.
