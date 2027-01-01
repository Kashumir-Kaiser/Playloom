# Game development skills v2
January 1, 2027

This supersedes the initial single-skill package. The preproduction research, detailed 64-decision catalog, decision ledger, benchmark protocols and original planning guide are retained. New: production engineering standards and asynchronous, genuinely fresh-context first-time-player verification.

## 1. What the research changes

The sources are popular, but stars do not establish quality, so I used the repositories' own descriptions and instructions and transferred the principles that specifically address game development failure modes. Public GitHub star counts are approximate as observed January 1, 2027.

| Repository | Stars | Adopted behavior |
|---|---:|---|
| [Matt Pocock / skills](https://github.com/mattpocock/skills) | 363.8k | Stateful interrogation, shared domain language, prototypes for questions conversation can't settle, deep modules with compact interfaces, bug repro and improvement from failures |
| [Superpowers](https://github.com/obra/superpowers) | 346.6k | Explicit scope/task flow, repeatable failure before fixing, checks on actual artifacts before success claims, independent review |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | 223.3k | Search callers and existing capability first, minimum complete root-cause change, no unnecessary dependencies/abstractions, preserve safeguards, test nontrivial logic |
| [Gstack](https://github.com/garrytan/gstack) | 146.7k | Idea critique, real-app QA, focused review and release evidence |
| [Taste Skill](https://github.com/Leonxlnx/taste-skill) | 136.0k | Real visuals and UI hierarchy rather than judging appearance by source code alone; adapt to approved game art style, not website templates |
| [Addy Osmani / agent-skills](https://github.com/addyosmani/agent-skills) | 127.7k | Constraints, testing, architectural boundaries, adversarial review, simplicity, safety and verified performance |
| [Lauren Tan / pstack](https://github.com/lgs/lauren-plugins/blob/main/pstack/docs/guide/README.md) | not ranked here | Small reusable principles, appropriate routing, project-specific real-app verification skill, feature map, model roles and evidence-driven engineering |

Other important source: [Agent Sprite Forge](https://github.com/0x0funky/agent-sprite-forge), retained from v1 for character, animation and map work. None of these third-party plugins was installed or copied wholesale, and their claims of speed/code reduction are not evidence that this game's performance improved. I synthesized the practices into an original game-specific workflow. For generic implementation prefer the existing project skill when appropriate; don't stack many overlapping workflow routers.

The production layer specifically says: choose the shortest **complete and maintainable** solution, not shortest code blindly. Search for reuse, existing standard patterns, engine APIs and known callers before creating a new function. Shared gameplay rules have a single owner. An extra module or verified fast path is worthwhile when it provides real maintainability or repeatable measured improvement; don't let a minimal-code slogan override your approved 1% performance goal, extensibility or game fidelity. Some new features genuinely require interfaces/traits; abstract lifecycle classes are useful only when there is a real lifecycle to unify.

## 2. Skill format and precise routing

[Agent Skills specification](https://agentskills.io/specification) requires YAML name and description; name max 64 characters, description max 1024 characters. It recommends an entrypoint under 500 lines and 5,000 tokens (not a hard word count). [OpenAI's skill-building guide](https://developers.openai.com/plugins/build/skills) and [GPT-6 Astra skill guidance](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) similarly support concise routing, narrowly scoped instructions, separate deterministic scripts and minimal unnecessary guidance. [Lauren Tan’s own collected prompts](https://poteto.fyi/en/prompts/) favor progressively distilling durable principles and workflows. I couldn't reliably identify the specific Dario post being referenced, so I don't attribute a numeric rule to him.

I use these tighter entrypoint sizing targets for this package: 300–650 words when enough, explicit trigger/exclusion in the description, 1-hop pointers to relevant resources, no large catalogs in the loaded entry, do not load all references each turn. The previous entrypoint was about 1,200 words; v2 is shorter and separates two additional operating modes.

| Skill folder | Approx. entrypoint words | When activated |
|---|---:|---|
| `game-preproduction` | 513 | Initial idea or substantial unresolved scope before coding |
| `game-production` | 526 | Any approved game implementation, asset, UI/HUD, performance change or defect fix |
| `game-blind-player-qa` | 328 | Fresh independent player-facing verification only |

Keep cross-project routing short in AGENTS.md; retain implementation specifics in the production skill and project evidence, the player's procedure in its own skill. The QA worker must **not** load the informed production prompt or project design docs. A single monolithic skill would be precisely the wrong shape when a new reviewer must not inherit the author's knowledge.

## 3. End-to-end flow

```text
User brief
  → game-preproduction (64 decisions; real options, approval, plan)
  → game-production (approved scope and feature map)
      → inspect owner, callers, tests → minimal complete change → author tests
      → freeze exact artifact/fixture → queue fresh Luna reviewer
      → MAIN continues independent approved work
                             ↓
             game-blind-player-qa (no inherited context)
             first impression → actual player actions → sealed report
                             ↓
      parent compares report with hidden acceptance, checks technical evidence
              FAIL/BLOCKED → fix root cause → next NEW Luna
              PASS → verify exact latest revisions + dependency changes
  → integration smoke/QA gate → authorized commit/promotion/release
```

A feature is not done merely when the author finishes the implementation. Every named independent feature, asset, animation, UI or HUD element must be tracked at planning and get a distinct new reviewer when testable, including if multiple use the same build. One frame of one animation is not another named deliverable; do not batch unrelated finished assets to avoid QA. Queue reviews if concurrency limited; let parent keep developing independent work. Avoid editing the exact build being reviewed; snapshot and hash it. Never call all work done or promote unverified dependencies because review is running.

### What “zero memory” means in this workflow

The player reviewer must not know the creator's thought process, expected use, source code, features, bug list, private design decisions or hidden QA answers. It receives a read-only artifact and disposable profile, a neutral location if needed, only player-visible help that ships with the game, and capture instructions. No parent history. Inspect the live spawn schema and explicitly use V2 `fork_turns: "none"` or V1 `fork_context: false` when exposed. The [current Codex V2 handler](https://github.com/openai/codex/blob/main/codex-rs/core/src/tools/handlers/multi_agents_v2/spawn.rs) defaults to all parent history when omitted; numeric legacy values also preserve full history. Never assume a new agent alone is blind. Check [Codex's subagent docs](https://learn.chatgpt.com/docs/agent-configuration/subagents) and the actual runtime schema. Exact model access, no-history controls and memory/project-file isolation vary by client; the skill cannot override those. If genuine reviewer isolation or the requested Luna 6.0 model is unavailable, mark the test blocked rather than silently substituting. There is no promise that the model has zero pretraining or no system instructions; the relevant claim is absence of design/parent context.

The reviewer may use normal keys/buttons and in-game instructions; it may not read source, private feature maps, debug help or designer documentation to find answers. Record first observations before performing any action. Use normal runtime, at representative screen size, and capture evidence of actual outcomes. For an asset, ask what it looks like and whether its role is apparent, without revealing the intended identity. For a technical feature, test a visible integration path and separately run informed correctness/performance checks. An AI reviewer cannot replace human playtesting or specialist accessibility testing.

### Example: a new skill icon and HUD resource bar

- Parent records two independently deliverable IDs and retains intended semantics privately.
- Parent builds a playable snapshot and provides the icon reviewer a neutral visual/scene context without naming the intended skill. A different fresh reviewer gets the HUD scene and no explanation of what bar means.
- Both report what they infer, whether they can identify/use the relevant interaction, and screenshots or a real short input/capture trace.
- Parent compares results with the hidden criteria. If reviewer mistakes the resource for health or cannot discover a control, that's evidence of a problem not a prompt to coach the reviewer. Main fixes layout or icon behavior in the authoritative UI/asset pipeline, repeats author tests, freezes new output, and dispatches a different new Luna.
- The reviewer who learned what the icon/bar means cannot provide another first-impression test for the fixed artifact.

All raw first impressions, even failures, remain evidence. Parent can continue another unrelated feature while reviewers run. No final pass from a still-working subagent, stale build, author's self-review or source-only inspection.

## 4. Mechanical guardrails

In addition to the original 64-decision catalog and preproduction checker, v2 has a QA registry and `qa_gate.py` validator. Every expected deliverable must be covered with distinct fresh reviewer ID, model resolution evidence, actual artifact hash, no-parent-context declaration and isolation evidence, observable runtime/asset evidence, technical checks and parent reconciliation. Changed dependency digests or a failed last attempt block final coverage. The script checks actual artifact or manifest bytes; the parent must also verify manifest contents and truth of the receipts. A passed script is **not** proof of good gameplay, authentic model identity or real isolation.

The included routing snippet is deliberately not installed automatically. Add it to the repository's existing AGENTS.md only after inspecting and preserving previous instructions. At build time, create a project-specific real-runtime verification/capture harness from the approved plan and insert commands into the project policy. Tie the QA registry to your chosen CI/integration gate; a prompt alone cannot guarantee behavior.

## 5. Install

Extract `game-dev-suite-v2.zip`. Place the three skill directories (keep subfolders) under `.agents/skills/` in the target game repository. Merge the short `AGENTS-routing-snippet.md` with existing guidance instead of replacing anything. Open a new Codex session if required. Invoke:
```
Use $game-preproduction for the unresolved design, then stop for approval.
After I approve, use $game-production with the mandatory fresh Luna 6.0
player gate on every named feature, asset, animation, UI, and HUD deliverable.
```
If an existing project already has approved preproduction decisions, invoke `$game-production` against that scope; do not ask every question again. Preserve ongoing implementation tasks and do not start new ones without permission.

## 6. Verification in this package

All three skill structures passed validation. All 36 deterministic tests passed (13 decision tests and 23 QA gate tests, including explicit V1/V2 no-history flags). See the included validation report for limits. Included behavioral evaluation cases cover context contamination, stale artifact, reused reviewer, quota, source leakage, minimal code, UX and feature-ownership issues. I did not actually spawn a game reviewer or run any game during the skill-authoring task. Test on the real Codex host with a harmless sample deliverable before making the production gate mandatory; document actual Luna availability and isolation mechanism.

More references are inside each skill. See `Game-Preproduction-Guide.md` for original research, visual prototyping, architecture/formal verification toolkits and detailed preproduction workflow. This guide overrides its older single-skill installation section.
