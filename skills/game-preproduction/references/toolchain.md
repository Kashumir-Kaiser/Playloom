# Tool and skill inventory, capability-driven

Do not install everything globally or assume a skill/tool/model exists. A cloud environment needs setup and maintenance scripts only after the design selects a stack. For each needed capability record installed tool, version, license, target support, install source/hash where possible, preflight command, permissions/cost, fallback or blocker, and reproducibility. Read primary docs, pin exact tested versions and save raw commands. Keep optional heavy tools separate from required build/test tools.

## Skill architecture

One routing skill (this package) plus project-specific specialists, loaded when applicable. Lauren Tan's [pstack guide](https://github.com/lgs/lauren-plugins/blob/main/pstack/docs/guide/README.md) is the useful pattern: interrogation and architecture alternatives before implementation, orchestrated playbook, evidence and a project verification capability, audit of actual performance claims and iterative evaluations. The following names are **recommended skills to author or discover**, not claims that all exist:

| Skill role | Trigger and concrete return |
|---|---|
| game-preproduction | Discovery, choices, plan, gate and checkpoint |
| game-concept-research | Primary sources, reference playthroughs, feature provenance, exclusions |
| game-architecture | ADRs, ownership/API map, migration/extension cases |
| game-option-prototype | Isolated alternatives with matched scenario, real clips and measurements |
| sprite / 2D-map / animation | Approved master, frames/maps, manifest, engine import and QA; use verified Forge skills |
| game-3d-art | Mesh/rig/material, LODs, export, collision and engine look check |
| game-ui-audio-accessibility | HUD/UX, input and localization; sound rights and readability checks |
| game-content-authoring | Validated schema, IDs, progression, map/narrative and item catalogs |
| game-balance-sim | Reference formulas, seeded simulation, curves, conservation and sensitivity tests |
| game-render-capture | Real runtime screenshot/playthrough capture, clip validation and compact export |
| game-platform-build | Pinned build, clean install/startup/repair, updater/rollback checks |
| game-benchmark | Matched workload, raw samples, budgets, regression reports and profiles |
| game-formal-verify | Proof/property design, verifier narrowing, harness and limitations |
| game-live-verify | Project-specific Launch/Doctor/Drive/Evidence/Cleanup and feature map |
| game-network-test | Actual clients + load generator, fairness, latency/loss/soak and correctness |
| game-feature-review | Blast radius, reused owners/contracts, tests, no unauthorized scope drift |
| game-skill-evals | Realistic scenario evaluation, objective gates, revise recurring mistakes |

Do not create fifteen sprawling overlapping skills automatically. Use the existing skill registry when it has the capability. Generate small project-local skills only for repeated, project-specific workflows: real launch/capture, deterministic benchmark, content checks or release. Keep durable universal constraints in AGENTS.md; detailed mode playbooks in skills; deterministic logic in scripts and CI; project requirements and exact chosen models in project docs/config. Avoid a forest of redundant descriptions that every agent must scan.

## Engines and languages: compare before choosing

Candidates depend on need. For 2D/small 3D: Godot (typed GDScript/C#/GDExtension), Unity where licensing/platform/export fits, Bevy/MonoGame/raylib/custom native, browser Canvas/WebGL/WebGPU with TypeScript/WASM. For large/high-resolution 3D Unreal or Unity/Godot depending on workload. For simulation-heavy native cores Rust/C/C++/C# or data-oriented methods inside an engine. For web, prototype real browser execution, graphics fallback, threading and JS↔WASM overhead. Compare actual integrated workload rather than treating native language microbenchmarks as game performance. Use engine-supported scene/asset workflow, exporter, target support, tooling, debugability, team familiarity, install size, CI compatibility and quality. Verify license terms and export constraints for selected versions. Reserve experimental languages (including Blood if the intended compiler/tool is available), hand-tuned SIMD/assembly, C ABI bridges, language mixing, or compiler switches for measured bottlenecks and portable fallback. Never promise a percentage gain in advance. Keep reproducible baseline and reversible candidates.

## Setup and quality tools by capability

| Need | Candidates to evaluate and pin |
|---|---|
| Build and dependencies | Git, Git LFS only for appropriate large assets, compiler toolchain, Cargo/CMake/Ninja/Gradle/npm/.NET, package lockfiles, Python venv, checksums |
| Debug/profile | engine profiler and frame debugger, native debugger (GDB/LLDB/Visual Studio), perf/stat, ETW/WPR/WPA and PresentMon on Windows, Nsight/PIX/RenderDoc where API/driver allows |
| CPU/memory | flamegraphs/sampling profiler, heaptrack/Massif, sanitizers, allocation counters, cachegrind/callgrind (instrumented not real-time), VTune/uProf if available, CPU/GPU clocks, compiler asm dump/LLVM-MCA for targeted kernels |
| Benchmarks | Criterion or equivalent, hyperfine for process timing, benchmark CLI with raw traces, repeat and variance, asset size, end-to-end gameplay/replay; sample times without capture overhead |
| Compiler optimization | release LTO/PGO/BOLT only where supported and verified, SIMD feature dispatch and scalar equivalence, compiler flags with before/after, no architecture-specific binaries without support |
| Asset authoring | Pinned Agent Sprite Forge via game-visuals for sprites and raster backgrounds, Aseprite for editing, Blender, glTF, Tiled/LDtk, Krita/Inkscape, engine import presets, texture compression tools (PNG/WebP/KTX2/Basis where supported) |
| Media capture and visual QA | engine screenshots/movie mode (offline mode not perf evidence), actual runtime capture FFmpeg/OBS, ffprobe, Xvfb/virtual display, Playwright for web, screenshot diffs/contact sheets, visual reviews |
| Unit, property, fuzz | engine/framework tests, pytest, Catch2/GoogleTest, Rust cargo test/proptest/cargo-fuzz, sanitizers/Miri, deterministic seeds; property and regression fixtures |
| Code structure | language lint, formatting, dependency graph (cargo tree, import graph/linter), duplicate-code detectors, complexity/coverage and unused-dependency analysis. Flag duplication for semantic review, not automatic deletion. |
| Platform | native Windows 11 test runner where target; Wine only compatibility proxy; fresh install and launch, DirectX/OpenGL/Vulkan renderer and CPU feature fallback; browser matrix on real browsers; actual mobile devices or documented emulators |
| Networking | actual peer/client/server launch, controlled delay/loss/reorder (tc netem on Linux or platform equivalent), packet capture Wireshark/tcpdump where allowed, load generator, metrics/error counters, replay and soak |
| CI & release | build matrix, reproducible artifacts and hashes, dependency/security/licence audit, signing/secrets separated from code, installer/updates/rollback and clean install test, approved distribution |

Setup: install exact versions from authoritative sources; verify checksums/licensing if supported; no arbitrary curl-to-shell or unaudited scripts; no secret in repo or captures. Check network/registry access; cache safe tool downloads; record every optional group unavailable. Maintenance must detect version drift and missing tool, not rebuild everything unnecessarily; test idempotence, offline cache where promised, and clean install. For cloud, separate what the Linux container can verify from the actual release platform; build Windows artifacts via appropriate runner/toolchain and mark Wine/emulation limits. Provide one command to doctor the environment and one command per verification workload.

## Formal verification and optimizer selection

Before selecting the stack, require a machine-checked contract for every project-owned production function. Include engine adapters and generated runtime logic. Verify the integration assumptions at the real boundary. Start with a property, code boundary, semantics, proof scope and real failure risks. Tool choice follows language/logic, not tool count.

| Property | Candidates and limits |
|---|---|
| Rust kernel arithmetic, overflow, memory | Kani bounded/model-checking harnesses; Verus for specification/contracts on compatible subset; Aeneas translates supported Rust into proof assistants; Miri and sanitizers detect some dynamic issues; not interchangeable. |
| C / C++ kernel | CBMC bounded model checking, Frama-C ACSL/WP for C, sanitizers, differential tests; assess unsupported constructs, compiler semantics, bounds. |
| Algebra/data rules | Lean 4, Rocq/Coq, F*, HOL4, Isabelle or Z3/SMT for an appropriate theorem or finite constraints; connect the proven spec to actual implementation via refinement/extraction/translation/equivalence, not a disconnected math proof. |
| Concurrent protocols/state machines | TLA+/TLC, PlusCal, Alloy, Spin or explicit/stateful property tests, invariant and bounded exploration; specify fairness, failure models and model-to-code gap. |
| Native/assembly kernels | Model exact ISA, overflow, alignment and feature dispatch; differential testing vs reference and vetted existing verifiers. Verify fallback and compiler/ABI boundary; proof of kernel is not proof of whole program. |
| World/quest/generation | reachability/graph validators, SAT/SMT where useful, property/fuzz tests across seeds, invalid content and save migration; human review for experiential quality. |

Each proof records code digest, tool/version, theorem, preconditions, bound/assumptions, result, counterexample and reproduction. A failed/timeout/unsupported proof is not a pass. Separate formal statement, verified implementation scope, and performance. A verifier is not an optimizer: proof can justify a transformation's correctness but profiling demonstrates speed or memory gains. Prefer simplest proof tool that covers the relevant property; compare hard cases if needed. Do not claim all code or whole game proved from small kernels.

Optimization process: instrument → reproduce baseline → profile CPU/GPU/I/O/allocation/cross-boundary bottleneck → propose candidate → test correctness/quality equivalence → benchmark alone → benchmark combination → test on target → keep only meaningful improvements. Preserve raw results including regressions. Optimize expected workload and stress load including late game. Do not remove core behavior to improve a benchmark without explicit product decision, and never weaken a release budget silently. A 1% gain is desirable only if repeatable under measurement noise, maintains user-approved behavior and justified complexity.
