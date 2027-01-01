# Game design and implementation contract

Version / scope / source brief / planning status / approval status / last update:
## Executive concept
Player role, core verbs, experience pillars, audience, constraints, approved reference, excluded scope.
## Confirmed decisions
Ledger link, contradictions resolved, choices selected by user vs explicitly delegated, remaining unknowns, changed decisions.
## Game design
Moment-to-moment, session and long-term loop; state/lifecycle; gameplay mechanics; controls; difficulty and failure; economy/progression; pacing table from first action to ending or replay horizon; content taxonomy and maximum scale; map topology, source provenance; UX, settings, accessibility/localization.
## Visual/audio bible
Approved style and reference artifacts; camera, pixel/mesh scale, animation/FX specs, HUD, audio direction, asset manifests/rights, visual QA and import steps.
## Target and budgets
Device/OS/input/platform; graphics target; network topology/scale if applicable; distribution; p50/p95/p99 frame/tick/input, memory, disk, load/save, other budgets and stretch; unverified environments labeled.
## Alternative experiments
Matched scenario, candidate clips/playable artifacts, raw measurements, environment and confidence; approved visual/genre and rationale; ADRs and rejected candidates.
## Architecture and contracts
Domain/feature ownership map, dependency graph (modules/interfaces or equivalent), data schema, invariants, API/state authority, timing/precision, error/recovery, compatibility, extension points and examples.
## Verification and tooling
Pin tool versions, independent test authority, approved methods and negative controls, actual entry points, function inventory, per-function contracts, proof tools and trusted boundaries, target replays and release checks.
## Implementation DAG
| Feature ID | Depends on | Owner | Scope | Acceptance and test | Evidence | Milestone | Risk |
## Risks and exclusions
| Risk | likelihood/impact | evidence | mitigation | owner | go/no-go |
## Change process and handoff
Single-owner extension checks, source control boundaries, verification after merge, decisions invalidated by changes. Pending tasks and checkpoints. 
## Plan approval
No production work until the user explicitly approves this scope and requests implementation.
