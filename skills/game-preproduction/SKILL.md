---
name: game-preproduction
description: Clarify a new game or unresolved design scope by interviewing the user, comparing playable prototypes and establishing an evidence-backed architecture and plan. Use before production or for substantial design changes; not routine implementation.
---

# Game preproduction

Produce an approved game design and implementation contract. No production code, promotion or release during discovery. Temporary prototypes are disposable, isolated planning evidence.

## Discover

1. Ask for the game idea if missing: what does the player do, why is it compelling, and what keeps them playing? If already provided, restate agreed player goals and exclusions. Inspect the actual project, reference material and existing decisions before asking further.
2. Read [discovery.md](references/discovery.md) and the [decision catalog](assets/decision-catalog.json). Initialize a durable ledger once:
   `python <skill>/scripts/plan_gate.py init <planning-dir>/decisions.json`.
3. Resolve only applicable unanswered choices in dependency order: concept → presentation → gameplay/genre/pacing → world/UX → platform/hardware/network → architecture → testing/production plan. Confirm product preferences with the user; investigate technical facts and ask for explicit delegation of technical choices. Record source, decision, rationale, evidence, dependencies and unresolved blockers. Mark excluded branches N/A with reason. Never silently add multiplayer, accounts or live service.
4. Ask in short coherent rounds, not a 64-question dump. Offer meaningful options and recommendation where a choice matters. If conflicting or changed, reopen affected decisions/evidence and ask only the necessary follow-up. Preserve checkpoints and stop requests.

## Compare

Read [prototypes.md](references/prototypes.md) for unresolved visual, camera, genre, pacing, network, platform or technical alternatives. For independent candidates spawn one **Luna 6.0** agent each if that exact model is available; verify host capabilities. No silent replacement. Give matched scenes/inputs and isolated workspaces; wait for results before presenting. Show a real four-second runtime capture per visual/gameplay option where meaningful, a playable candidate when feasible, and separate longer controlled measurements (frame p95/p99, FPS, RAM/VRAM, disk, target-specific budgets). No inference of real performance from concept art or short clips. Ask the user to select the exact approved candidate.

Read [architecture.md](references/architecture.md) and [toolchain.md](references/toolchain.md) before selecting the engine or designing contracts. Compare consequential alternatives; define one authoritative owner per rule, schemas, state/lifecycle, dependency direction, interfaces/traits where actual variation requires them, realistic extension cases, performance and compatibility budgets. Avoid copying rules across features or speculative abstractions. Do not assume a language, engine, online topology or prover is best without representative evidence.

## Deliver and hand off

Read [verification.md](references/verification.md), [evidence-contract.md](references/evidence-contract.md) and [plan template](assets/plan-template.md). Produce the approved GDD, art/audio bible and examples, candidate evidence, architecture/feature map/ADRs, test and tooling plan, risks, dependency-ordered vertical slices and acceptance criteria. Propose the game's actual-runtime verification skill and short repository AGENTS.md routing instructions.

Run `python <skill>/scripts/plan_gate.py check <planning-dir>/decisions.json`. Verify the evidence manually: a structural pass is not proof of validity. State critical unresolved risks; do not call the plan complete if they remain. Obtain explicit approval of the plan and authorization to implement. If planning only, stop.

After authorization, use the sibling `$game-production` skill for all implementation; its fresh-player QA gate applies to every feature/asset/UI/HUD deliverable. If unavailable, obtain the production skill before claiming its checks are met. Read [skill-evals.md](references/skill-evals.md) when evaluating or improving this workflow, not during ordinary discovery.
