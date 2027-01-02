---
name: game-preproduction
description: Plan a new game or resolve major design changes before implementation. Use the ordered discovery CLI to select one decision at a time and compare playable alternatives.
---

# Game preproduction

Keep discovery prototypes isolated. Do not start production, publish, or treat a demo choice as implementation approval.

## Before every question

1. Inspect the brief, project and prior decisions. Use [the CLI](references/interview.md) for every turn. Run `python3 <skill>/scripts/plan_gate.py init <ledger>` once, resume with `next <ledger>`. Use `prefill` only for concrete requirements already volunteered or documented. Save later details without jumping phases. A genre label alone leaves the premise and core loop open. A palette selection never settles geometry, camera or platform.
2. Follow the returned action. **Ask one question about the current ID, then wait.** Use only the question in the latest successful output. Never ask a free-form follow-up chain, a compound question or another tool prompt. Narrow the wording to existing context. Record the answer with `record` before continuing. If incomplete, resolve only the blocking ambiguity. Park optional details in project notes. Respect pause requests.
3. Phase order is mandatory. Concept and core loop → dimensionality → art → camera → platform → distribution → network → hardware and budgets → controls → gameplay → scope → progression → narrative → presentation → architecture → verification → approval. The [catalog](assets/decision-catalog.json) is coverage, not an interview script. Consult [discovery](references/discovery.md) only for the current topic.
4. No question field means **do not solicit a choice**. Follow the required action. Research technical facts, use only explicit delegation, and reopen changed decisions through the CLI. Do not invent online features, platforms, budgets or missing preferences.
5. As soon as full 3D is selected, ask the returned rendering-style clarification before camera or further work. Record a concrete answer or register style comparisons if the user wants options or is unsure. Skip this clarification when the user already specified the style. Pixel art, retro and 3D alone never imply low-poly.

## Visual and interactive comparisons

For authorized comparisons, start or resume the [host supervisor](../game-visuals/references/continuation.md). A failed check blocks delivery. Keep repairing and rerunning until the complete set passes. A worker summary, a retry or a new chat cannot clear a failure. Respect user cancellation.

Read [prototypes](references/prototypes.md). Use [$game-visuals](../game-visuals/SKILL.md) for every option. Pin the shared scene reference and each candidate’s geometry, style, view and projection with `options --brief` before building. Use one fresh **Luna 6.0** agent per option, matched scenarios and isolated workspaces. Queue batches as needed. Compare flat 2D, 2.5D, HD-2D and modeled 3D as applicable. Honor `include_formats`. A broad pixel RPG brief gets separate 2.5D and HD-2D clips. Each needs its own builder, footage and review. Recoloring one renderer fails. Compare art and camera separately. Use this process for visual or interactive choices, including 3D style options when requested. A direct answer to the 3D style clarification needs no comparison.

Verify model, comparable behavior, playback, joint motion, [matched memory runs](../game-visuals/references/runtime.md) and independent art inspection. Reject temporary art or a camera mismatch before asking. Run `present` with the receipts. Require the [independent publisher](../game-visuals/references/publication.md) to release the entire set. Only then show **all** labeled 4.0-second runtime clips, playable artifacts when feasible, and separate longer benchmarks with limitations. Then ask the one returned selection question and wait. No text shortlist, substitute model, unresolved missing option, or performance claim from a clip. Record the chosen ID. Preserve choices explicitly supplied without prompting. Low-poly comparisons require explicit user evidence.

## Plan and handoff

Read [architecture](references/architecture.md) and [toolchain](references/toolchain.md) before evaluating engines. Establish one owner per rule, state and schema contracts, dependency direction, extension cases and measured budgets. Before choosing a stack, demonstrate a viable proof path for every owned function and an independent runner for the intended tests. Surface unsupported code as a blocker. Use [verification](references/verification.md), [evidence](references/evidence-contract.md) and the [plan template](assets/plan-template.md) for the GDD, art/audio references, architecture, feature map, ADRs, test harness, milestones, risks and acceptance criteria.

Run `check`, inspect evidence and resolve critical gaps. Only at `request_approval` show the full plan and ask for explicit approval. Record approval with `approve` and verify `check --require-approval`. Stop for planning-only requests. Require separate implementation authorization before using `$game-production` and its mandatory fresh-player QA. Use [evaluations](references/skill-evals.md) when testing the skill.
