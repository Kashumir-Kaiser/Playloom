# Game Preproduction: research, architecture and installation guide

**Version note:** this is the retained preproduction research guide. Use the installation and production workflow in Game-Development-Suite-v2-Guide.md for the current three-skill suite.

## What I would build

A reusable Codex pre-production gate, not one enormous prompt and not an automatic game generator. The first goal is to settle what game the user wants; the second is to settle how to make it testable, maintainable, extensible and performant. Do not begin production implementation until this contract is reviewed and explicitly authorized.

The supplied `game-preproduction` package contains one routing skill, a 64-decision machine-readable catalog, a gate script, structured references, a plan template and test/evaluation cases. It is engine-neutral by design. If you choose Godot, it should help design Godot-native architecture; if the same evidence favors a custom native renderer or web stack, choose that instead.

## Key research findings

### Lauren Tan: pstack is a workflow, not an instruction dump

Lauren Tan's public [pstack guide](https://github.com/lgs/lauren-plugins/blob/main/pstack/docs/guide/README.md) organizes agent work into playbooks for task routing, design interrogation, prototypes, implementation and independent verification. Its [setup guide](https://github.com/lgs/lauren-plugins/blob/main/pstack/docs/guide/01-setup.md) explains model-role setup and project-level real-app verification. The public [benchmark checklist](https://github.com/cursor/plugins/blob/main/pstack/skills/benchmark-checklist/SKILL.md) focuses on checking the actual proposed performance claim against reproducible, representative experiments and correctness.

My recommendation is to adapt those principles, not copy her skill collection wholesale:

- Route by task and project phase; don't load every tool manual into every agent.
- Ask questions where the user has a real preference. Research or test facts. Explicitly record decisions the user delegated.
- Encode repetitive procedures in scripts with well-defined outputs, logs and failure states; leave judgments to the agent and human.
- Build a runtime verification capability specific to each game, with a feature map.
- Compare competing architecture approaches when they matter. Log what lost and why, rather than pretending every idea is a requirement.
- Fix repeated mistakes upstream (contracts/types/lint/tests) rather than adding an ever-growing list of prohibitions.
- Evaluate the skill itself on representative prompts, objectively where possible and with human approval on taste.

### Agent Sprite Forge: approve a master, then verify the pipeline

[0x0funky/agent-sprite-forge](https://github.com/0x0funky/agent-sprite-forge) is particularly relevant. Its [tools guide](https://github.com/0x0funky/agent-sprite-forge/blob/main/docs/tools.md) describes multiple art and map routes and their outputs. The key lesson is to separate media creation from deterministic asset processing and actual engine verification.

| Existing skill / capability | Appropriate use |
|---|---|
| [generate2dsprite](https://github.com/0x0funky/agent-sprite-forge/blob/main/skills/generate2dsprite/SKILL.md) | Approved character master → animation frames/import bundle; QA before reuse |
| [generate2dmap](https://github.com/0x0funky/agent-sprite-forge/blob/main/skills/generate2dmap/SKILL.md) | Terrain, layered props, collision and walkable map previews; check actual navigation |
| [generate2dmedia](https://github.com/0x0funky/agent-sprite-forge/blob/main/skills/generate2dmedia/SKILL.md) | Discover available media routes, record provenance and results; authorized routes only |
| video2dsprite, codeart2d | Motion-to-sprite or procedural art routes; use only as appropriate and label the source |
| Engine runtime capture | Existing video recording skill, FFmpeg/OBS, engine or browser capture; demonstrate real play |

Use Forge for an appropriate 2D prototype rather than forcing it on 3D. A 3D workflow needs separate mesh/rig/material validation and exact engine import. Verify license and tool routes before installing dependencies; no unapproved paid media. Never infer performance from generated cinematic footage.

### Codex skill structure and actual agent configuration

[OpenAI's skills build guide](https://developers.openai.com/plugins/build/skills) and [Agent Skills overview](https://agentskills.io/home) describe the folder-based, progressively disclosed workflow. [Codex customization](https://learn.chatgpt.com/docs/customization/overview) distinguishes repo guidance from skills. [Subagents documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=app) explains explicit model selections and custom agents in supported clients; exact model IDs and surface availability must be checked before spawning. A skill cannot grant new tools, quota, environments or model access.

For your preferred workflow, the parent conducts the interview and consolidates options, each candidate prototype agent requests the available exact Luna 6.0 model, and a separate comparison/verification pass checks the outputs. Do not pretend the model is available on a particular account or cloud task. A missing model must be surfaced, not silently substituted. Parallel candidate development is useful; shared-host benchmarks should be run sequentially to avoid contention.

## Scope coverage

The decision catalog is intentionally broad and conditional. It includes the questions below in detailed form and the discovery playbook adds genre-specific follow-ups and examples.

| Group | Questions | Why |
|---|---:|---|
| Vision | 7 | Idea, audience, pillars, references, scope, success, decision authority |
| Presentation | 7 | Dimensionality, camera, art, animation, HUD, audio and pipeline |
| Gameplay | 12 | Genre, loops, rules, input, challenge, combat, progression, pacing, economy, failure, time and tuning |
| World and content | 8 | Maps, generation, lore, NPCs, data taxonomy, scale, persistence and authoring |
| Player experience | 7 | Onboarding, accessibility, localization, settings, saves, distribution and commercial scope |
| Platform and network | 6 | Device/OS, hardware, network, privacy, budgets and packaging |
| Online (conditional) | 6 | Scale, topology, session rules, network limits, operations and load harness |
| Architecture and planning | 11 | Engines/languages, ownership, schemas, extensibility, runtime architecture, concurrency, integrity, toolchain, verification and milestones |

A complete brief will skip many questions. An offline game, for example, excludes the six online decisions unless the user actually asks for them. If information is missing, ask small batches in dependency order. Keep a ledger of each approved choice and its origin; preserve it when agents stop or context is compacted.

## Prototype comparison and performance

For a missing visual choice, build representative comparable scenes, e.g. 2D pixel art, high-resolution 2D, HD-2D sprites in a lit 3D environment, 2.5D and stylized 3D. Only show serious candidates fitting this game's goals, not every conceivable aesthetic. Each has a four-second runtime clip and a separate, repeatable measurement report. Apply the same principle to alternate gameplay mechanics, pacing simulations, network modes and target platforms: a clip if it conveys the difference, plus the experiment that actually resolves it.

| Metric | What is measured |
|---|---|
| FPS, p50/p95/p99 frame time | Real run; representative workload; uncapped/capped labels; not playback FPS |
| CPU/GPU time and utilization | Profiling tool and hardware documented; frame/tick separate |
| RAM and VRAM | Working set/RSS vs private commit and peak; VRAM where observable |
| Disk | Installed footprint and compressed download size separately |
| Responsiveness | Startup, scene transitions, input and save/load latency as relevant |
| Online | Tick latency, concurrency, packets/bytes, connection stability and correctness |
| Quality | Visual consistency, motion readability, interaction, correct state and feature parity |

Four seconds is enough to communicate style, not enough to establish tail performance. Use a longer separate run (e.g. 60–120 seconds after warmup, repeated at least three times, with enough frames/work samples), identical scene/input/load, raw samples and machine/build settings, and compare uncertainty. This matters especially when you want to keep 1% improvements. 60 FPS means a 16.67 ms average frame interval; the p99 goal and allowable stutter must be separately decided. Do not treat Wine/cloud/software-renderer numbers as native Windows 11 performance.

For target-specific tools see [Godot performance docs](https://docs.godotengine.org/en/stable/tutorials/performance/index.html), [PresentMon](https://github.com/GameTechDev/PresentMon), and [FFmpeg documentation](https://ffmpeg.org/ffmpeg.html). The skill's toolchain guide also covers Rust/C/C++/C#/GDScript, browser runtimes, Blender, Tiled/LDtk, native profiling, CI, packaging, formal verification and candidate optimizers.

## The root of duplicated functions and inflexible code

The problem is not that every project needs maximum abstraction. It is that without a decided set of domain boundaries, agents independently invent behavior. Each new item becomes a special case, each UI recalculates a rule differently, and future mechanics need new copies of existing commands.

Require a stable capability map: **feature ID → authoritative owner → contract → schema/state → invariant → extension path → actual verification**. Each feature must reuse the existing owner for existing behavior and add one coherent extension for new behavior. Demand a concrete architecture decision record before implementing any subsystem with costly alternatives. Distinguish interfaces/traits/API boundaries (useful for genuine substitution) from abstract base classes (useful only for an established shared lifecycle). Composition and data-driven definitions usually fit game content better than deep inheritance. Optimize hot paths using profiling, not layer proliferation.

Example: damage rules should be computed by one domain/effect implementation. Item definitions, enemies, NPCs, preview UI and server authority reference it or its result. If a new skill changes the rules, it extends the owning module and test contract, not another duplicate damage function. Persist stable IDs and use versioned schema/migrations so future content can be added without invalidating saves. The package includes more examples and extension fitness tests.

Read [Godot's scene organization](https://docs.godotengine.org/en/stable/tutorials/best_practices/scene_organization.html) for engine-specific considerations rather than forcing a generic architecture onto every engine. Choose a system appropriate for the scale and performance evidence.

## What happens before permission to develop

1. Interview and evidence ledger.
2. Approved visual, gameplay and pacing choices and benchmark targets.
3. Game design, item/NPC/world rules, UX, target platform, network topology and scope exclusions.
4. Candidate technical experiments and stack decision.
5. Architecture ownership, schemas, interfaces/traits/contracts, extension tests and risk register.
6. Dependency-ordered milestones, real app verification method, feature/content maps, tool setup, release checks and measurable pass criteria.
7. Final user approval before production.

Asking for a plan does not authorize development or pushes. Temporary prototype files are disposable planning evidence; do not merge them into production unless separately approved.

## Formal verification and optimization

A formal verifier is not an optimization engine. It demonstrates a specific property under assumptions, so a faster kernel can be proven equivalent to its reference. Use the right tool for the property:
- Rust: [Kani](https://github.com/model-checking/kani), Verus, Aeneas, Miri or native property/fuzz testing as appropriate.
- C/C++: CBMC, Frama-C for supported C programs, sanitizers and differential tests.
- Math, rules and constraints: Lean 4, F*, Rocq/Coq, HOL4, Z3; prove the actual spec and link it to implementation.
- Stateful or concurrent behavior: TLA+/TLC, Alloy, Spin or an equivalent finite model plus real runtime replay.

Check tool/version compatibility first and scope each proof honestly. Benchmark Blood or other experimental languages only if the tool actually exists, fits the target and gives a better integrated result. Verify semantics, compare real target workload separately, including engine/native call overhead. Choose a portable fallback where native instruction sets differ. Do not blindly install every proof/optimizer tool or promise that the result is faster because a proof passed.

## Accessibility and playable validation

[Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/basic/) is a useful reference early, before menus, controls and audio get locked in. Build project-specific verification for gameplay, UI motion/readability, accessibility, save versions, content validity, error cases, performance, network (if applicable) and distribution. Include actual player inputs and outcomes. No testing exclusively through internal functions when the real entry point is available.

## How to apply the supplied Codex skill

1. Extract the ZIP. It contains the `game-preproduction/` folder; keep the whole folder, not just SKILL.md.
2. Put it in the target repository's `.agents/skills/game-preproduction/` directory (preferred for a project-specific copy). For a personal shared skill use the skill directory supported by your Codex client; verify current documentation/discovery.
3. Restart/open a new Codex session if required by the client, then invoke:
   ```
   Use $game-preproduction for this game. Ask me all unresolved design decisions, compare real prototypes and benchmark alternatives. Produce the approved plan and architecture contracts. Do not start production development yet.
   ```
4. Optional: after you choose the workflow, append a short rule to the repo AGENTS.md (do not replace other instructions):
   ```
   For new game scope, design changes or major features, use $game-preproduction.
   Read the approved game decisions and feature ownership map before editing.
   Reuse authoritative existing capabilities and contracts; update and verify
   extension cases and real runtime behavior. Do not introduce unapproved scope
   or production changes before the applicable plan or change is approved.
   ```
5. Establish the project-specific verification/capture/benchmark skills after the architecture has been selected. Keep the reusable discovery skill engine-neutral.

## What has been verified here

The package's frontmatter and structure passed the Codex skill validator. Thirteen deterministic Python unit tests passed for ledger coverage, offline vs online decisions, unresolved inputs, missing evidence, invalid selectors, dependency cycles, contradictory branches, and path escapes. A blank 64-field ledger properly blocked completion, and initializing twice refused to overwrite the first ledger. These are mechanics tests, not live Codex behavioral evaluations. I have not run candidate Luna subagents, generated game demos, installed external art skills, measured actual game performance or changed any of your repositories. The package contains a behavioral evaluation rubric and 13 scenario cases for those next tests, inspired by [OpenAI's systematic skills eval guide](https://developers.openai.com/blog/eval-skills).
