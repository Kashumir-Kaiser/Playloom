# Game engineering workflow (merge with existing AGENTS.md)

- Before new game or substantial unresolved design: use `$game-preproduction`; no production code until the approved plan and permission to implement.
- For every implementation/design-preserving change: use `$game-production`, inspect canonical owners and callers, reuse contracts and approved scope; keep smallest complete, tested change without sacrificing measured performance or planned extensibility.
- Each independently completed feature, asset, animation, UI or HUD needs a new Luna 6.0 first-time-player review on an immutable, isolated artifact. Use `$game-blind-player-qa` with no inherited history, source or private design intent. Main continues independent work while reviews run. Failed/pending/stale/missing QA blocks completion and promotion.
- Freeze the required tests, proof scope, independent oracles and methods before implementation. Block release on any substitution, skip, placeholder, failure, missing proof or unverified target. Fix the cause and rerun the approved checks in full.
- Preserve feature map, evidence and approval checkpoints. Respect branch/release authorization and pause/stop directives. Never invent measurements or bypass a gate.
- For comparisons, only the independent publisher may release the whole approved set. Never send a failed or partial preview, even with a warning. Local gate edits, substitute scripts and self-issued approvals cannot authorize delivery.
- Run authorized comparisons under the independent host supervisor. An unfinished worker response triggers verification and repair. Resume pending work from the protected job until full release or explicit interruption.
