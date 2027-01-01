---
name: game-preproduction
description: Plan a new game or resolve major design changes before implementation.
---

# Plan the game

1. Inspect the project, references, and prior decisions. Ask for the core loop if missing. Keep prototypes isolated from production.
2. Follow [discovery](references/discovery.md). Resume the decision ledger or create it once with `python3 <skill>/scripts/plan_gate.py init <planning-dir>/decisions.json`. Read only relevant [catalog](assets/decision-catalog.json) entries.
3. Ask short rounds of unanswered questions in dependency order. Recommend options, verify technical facts, and record explicit delegation. Explain exclusions, including offline scope. Reopen affected decisions when answers change.
4. For unresolved alternatives, follow [prototype comparisons](references/prototypes.md). Assign each independent option to a Luna 6.0 agent with matched inputs. Report unavailable models. Show four-second runtime clips for visual or gameplay choices. Measure frame p95/p99, FPS, memory, and disk separately in longer runs. Ask which candidate to keep.
5. Compare [tools](references/toolchain.md) against target budgets. Define [architecture](references/architecture.md) with one owner per rule, module boundaries, and concrete extension cases.
6. Complete the [plan](assets/plan-template.md) with [verification](references/verification.md) and [evidence](references/evidence-contract.md). Run `python3 <skill>/scripts/plan_gate.py check <planning-dir>/decisions.json`. Inspect evidence and resolve critical gaps before requesting approval.

Stop for planning-only requests. Start `$game-production` only after explicit plan approval and authorization to implement.
