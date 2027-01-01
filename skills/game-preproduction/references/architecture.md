# Extensibility and engineering architecture

## 1. Map the domain before selecting implementation style

Create a capability/feature registry (one row per known capability) from the approved design:
Feature ID | player use case | authoritative owner | inputs/outputs | shared state/schema | depends on | limits | test/drive step | evidence | extension points | status.

Create a dependency diagram and ownership table, e.g. domain/simulation is independent of presentation, asset import, UI or infrastructure. Use ports/adapters only where a boundary matters (input, rendering, persistence, networking, external services). Rules have one authoritative implementation, not copies for each screen, enemy, item, quest or player type. Examples:
- One effect engine interprets effects defined by immutable item/skill data; combat, inventory preview and UI read the same computed result or query API rather than copies of damage formulas.
- A quest state machine records world-state transitions; story scenes issue commands, and map renderer reads state. Skip or reloading cannot bypass the authoritative transition.
- Offline and networked simulation, if both approved, use the same rules and validated commands; server owns state online, UI submits intents. Do not prebuild an online stack for a strictly offline title.
- World content definitions and runtime instances use different, stable IDs and explicit lifetimes; deleting/replacing content does not silently change existing saves.
- Resource production/crafting validates once; bulk and per-step simulation share a specification and differential tests rather than duplicate subtly different rules.

Architecture choices are contextual, not a religion. Compare e.g. engine scene/component architecture, modular service domain, ECS/data-oriented hot systems, state machines/event queue, or small bespoke implementation where justified. Interface/trait/protocol boundaries make substitutable behavior and test seams explicit; abstract classes are appropriate only for genuinely invariant shared lifecycle. Prefer composition and data-driven configuration; do not force every feature into inheritance, ECS or an event bus. Avoid duplicate global manager/singleton responsibilities and service locator coupling. Preserve fast concrete paths for hot code; if indirection or allocation is expensive, measure monomorphized/static dispatch and data-oriented alternatives. Do not introduce a second language solely because of a microbenchmark.

## 2. Contract design

For each capability specify:
- Purpose, owner, command/query/event/schema types and caller/callee dependency direction.
- Preconditions, postconditions, invariants (ranges, ownership, conservation, uniqueness, reachability, ordering, deterministic seed behavior, no invalid transitions), errors and rollback when interrupted.
- Time/unit conventions, integer/floating precision and rounding, overflow, tick/time base; canonical resolved formula version.
- State authority, read/write boundary, lifecycle, memory/thread ownership, event ordering, cancellation and resource cleanup.
- Stable serialized identity, versioning/migration and compatibility; explicit unknown fields and missing content behavior; schema-driven validation at input/import.
- Intended variability (data, policy/strategy or plugin interface), expected extension use cases and unsupported changes.

Use an architecture decision record: decision, alternatives, constraints, measurements, risks, consequences and conditions to revisit. Include a small graph of boot/scene lifecycle, gameplay loop, persistence, rendering/input and any network layers. Record engine-specific ownership: for Godot, scene roots/Resources/signals/native bridge and singleton boundaries; for Unity, GameObjects/ScriptableObjects/Jobs/Burst or Entities only when warranted; for Bevy or custom ECS, schedules/resources/ownership; for web, render loop, Workers, WASM/JS interop and storage. Select a primary implementation, not all stacks.

## 3. Extension-driven fitness tests

Before implementation planning, simulate extension scenarios using the proposed schemas/contracts and lightweight fixtures or pseudocode, not production features:
1. Add a new item and an existing effect using data alone. No new formula, UI logic or item-specific switch needed.
2. Add a truly new effect/mechanic by extending one owner and its contract; existing callers still behave identically.
3. Add an enemy/NPC/content variant with reuse and validation, without a copy of pathfinding/combat.
4. Add a map/quest and a world state change; save/load and skip preserve it, existing IDs untouched.
5. Add a platform/input modality or optional renderer quality only if planned. Verify that domain state and rules are independent.
6. Version a save/protocol/content schema; previous fixtures load or fail cleanly, no silent data loss, stable IDs.
7. Add a feature that spans two domains. Explicit integration owner coordinates dependency update; disallow circular imports and competing sources of truth.
8. Scale to expected maximum and stress load; preserve behavior and record actual performance limits.

Select relevant tests and add project-specific future scenarios. Require a planned acceptance check for each. Avoid preimplementing speculative extension points; explicit non-goals keep the design smaller. A simple local-only puzzle may need fewer boundaries than a persistent simulation.

## 4. Plan future changes to avoid accumulation of duplicated code

When adding a feature: search symbols/callers, registry, existing schemas and ADRs; trace authoritative rules and user-visible behavior; show what will be reused and any overlapping capability before adding new code. If a shared abstraction would simplify two *actual* consumers, compare before/after complexity and measured impact. Update registry/feature map/contract, extend tests and migration where needed. Static checks for module import restrictions, data schema uniqueness, forbidden duplicate authoritative rules or lintable dependency patterns. Use duplicate-code tooling to flag investigation candidates, not auto-delete lookalike but semantically distinct code. Keep tests checking actual outputs and extension scenarios.

For future parallel agents: define task DAG, independent ownership/write paths and a single integration owner; lock shared contracts and expected interfaces first; give each worker a bounded fixture and acceptance; no global refactor or unrelated changes. Run integration and regression at every merge boundary, not just isolated unit tests. No write conflicts or automatic promotion until the authorized integration plan passes. If a requirement changes, stop affected agents, invalidate prior decision/benchmark evidence, update contracts and restart only necessary work.

## 5. Technical acceptance

Require concrete module/file map (proposed, not fabricated), allowed imports, API/type definitions or equivalent interface contracts, data schemas, resource budgets, lock/pin plan, error and compatibility behavior, risk register, representative extension cases and tests. Compare alternatives using both quality and end-to-end latency/memory/size/complexity. Formal verification cannot guarantee fun, visuals, all bugs or speed; proof scopes and performance measurement are separate. No proof/architecture tool should be made mandatory if it cannot settle an actual project risk.
