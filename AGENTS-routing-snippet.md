# Game engineering workflow (merge with existing AGENTS.md)

- Before new game or substantial unresolved design: use `$game-preproduction`; no production code until the approved plan and permission to implement.
- For every implementation/design-preserving change: use `$game-production`, inspect canonical owners and callers, reuse contracts and approved scope; keep smallest complete, tested change without sacrificing measured performance or planned extensibility.
- Each independently completed feature, asset, animation, UI or HUD needs a new Luna 6.0 first-time-player review on an immutable, isolated artifact. Use `$game-blind-player-qa` with no inherited history, source or private design intent. Main continues independent work while reviews run. Failed/pending/stale/missing QA blocks completion and promotion.
- Preserve feature map, evidence and approval checkpoints. Respect branch/release authorization and pause/stop directives. Never invent measurements or bypass a gate.
