---
name: game-production
description: Implement an approved game plan or feature with minimal reusable code, profiling, regression tests, immutable build receipts and concurrent fresh-context player verification. Use for game coding, art, UI/HUD, optimization, fixes and integration after scope approval; route unresolved game design to game-preproduction.
---

# Game production

## Start
For a Playloom discovery ledger, run `python3 <game-preproduction>/scripts/plan_gate.py check <ledger> --require-approval` first. If blocked, resume discovery with `next`. Check implementation permission separately. Preserve established approvals for projects without a Playloom ledger.

Read the approved plan, current decision ledger, project AGENTS.md, feature map, architecture contracts, target budgets and repository state. If a substantial scope decision is missing, use `$game-preproduction`; don't improvise a new game. Respect user's branch, file and publish restrictions.

Read [coding-standard.md](references/coding-standard.md). Find the owner, usages, tests and available engine APIs before writing. Reuse validated game rules, schemas, utilities and components. Choose the smallest complete root-cause change that satisfies the actual scope. Do not add speculative infrastructure, duplicate logic, dependencies, unnecessary wrappers or abstractions. Do not sacrifice approved extensibility, validation, accessibility, safety or a meaningful measured optimization to reduce LOC.

## Build
Use [$game-visuals](../game-visuals/SKILL.md) for every visible deliverable. Pin the chosen style book in the registry. Review every asset in the playable scene against that reference and attach the inspection. Keep feature registry updated. For each independently completed feature, asset, animation, UI or HUD, assign stable deliverable ID, acceptance criteria and dependency IDs. Implement an integrated slice, run affected regression/negative/property/visual tests and actual runtime verification. Use relevant project verification skills; for optimization, compare isolated variants and combinations, real workloads, quality and raw results. Review code and check the actual entry point. Record commands, outputs, code/build/asset hashes and limitations.

## Fresh-player QA (mandatory at every completion event)
Read [parallel-qa.md](references/parallel-qa.md). As soon as a deliverable is testable, freeze the exact runnable artifact and disposable fixture; spawn **one new Luna 6.0** agent for that deliverable with no inherited conversation/memory and no private design intent. Use `$game-blind-player-qa` as the behavior contract. Inspect the live spawn schema: V2 requires explicit `fork_turns: "none"`; V1 uses `fork_context: false` if exposed. Never rely on defaults or numeric fork counts. Verify actual model and context mode. Never silently substitute a model or claim isolation you cannot obtain. The main agent keeps coding independent work, not work that assumes a pending review passed.

Give only the build/reference artifact, neutral location, safe launch and ordinary player-visible information; no intended UX, target interpretation, correct actions, known bugs, design docs, source, test answers or coaching. Capture first observations and unguided use before any explanation. Technical-only deliverables get a fresh observable integration check, with a separate informed correctness check if not player-visible. If no playable surface or genuine model isolation is available, mark QA blocked, not passed.

On receipt, triage evidence and fix objective defects, reopen product decisions if needed, rerun affected tests, then freeze the new affected artifact and spawn a **different fresh reviewer**. Never lend the test agent prior feedback. Required QA remains pending until all deliverables are validated on final affected revisions. Do not merge/promote/ship unverified work or call it done. User authorization still governs branch/publish actions.

## Finish
Maintain the [QA registry](assets/qa-registry-template.json) and [receipt contract](references/qa-receipts.md). Run `python <skill>/scripts/qa_gate.py <registry.json>` at integration points. Verify evidence, test outputs, no pending tasks, scope and actual revision. A mechanical pass is not a subjective or runtime proof. Stop/record a blocker rather than inventing scores or hiding skipped tests. Save checkpoints and stop all relevant workers when the user pauses. Read [production-evals.md](references/production-evals.md) only to evaluate or improve the workflow.
