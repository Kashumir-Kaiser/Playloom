---
name: game-production
description: Implement, optimize, or fix approved game features and assets. Run regression tests and coordinate blind playtests.
---

# Build and verify

1. Check project instructions, approved scope, architecture, budgets, and branch restrictions. Route unresolved design decisions to `$game-preproduction`.
2. Follow the [coding standard](references/coding-standard.md). Trace callers, tests, and engine APIs. Fix the root cause in the owning module and reuse existing rules.
3. Track each feature, asset, animation, UI component, and HUD element separately in the [registry](assets/qa-registry-template.json). Record IDs, dependencies, and acceptance criteria.
4. Test the integrated change through the actual entry point and run affected regression tests. Benchmark optimizations individually and together on representative workloads. Save [receipts](references/qa-receipts.md).

## Review each deliverable

Follow [parallel QA](references/parallel-qa.md) as soon as each deliverable is testable. Freeze and hash the build and fixture. Spawn a new isolated Luna 6.0 reviewer using `$game-blind-player-qa`. Verify the model and disabled history inheritance. Share only player-visible materials and neutral launch instructions. Continue independent work while reviews run.

Block QA if isolation, model, or runtime is unavailable. Check technical changes through observable integration and separate correctness tests. Compare reports against private criteria. After fixes, retest and assign a different fresh reviewer to each affected revision.

Run `python3 <skill>/scripts/qa_gate.py <registry.json>` at integration. Verify final evidence and clear pending reviews before claiming completion, merging, or shipping. Respect publishing permissions.
