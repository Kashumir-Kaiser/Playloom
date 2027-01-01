# Verification, risk and plan readiness

Adopt a project-specific real-app verification workflow patterned after [Lauren Tan's pstack setup](https://github.com/lgs/lauren-plugins/blob/main/pstack/docs/guide/01-setup.md), not just abstract unit tests. For each feature, record what the player sees, controllable input/state, reproducible fixture, expected visible effect, data/state invariant, evidence path, cleanup, and falsifying counterexample. A green CI alone is not gameplay verification.

## Lock the intended method

Map each requirement to the actual entry point, fixture, assertion, negative control, approved runner, target and observable result. Compare against an independently worked answer. For optimizations lock a full benchmark and correctness oracle. Plan the [production checks](../../game-production/references/verification.md) before implementation. Missing prerequisites, skipped checks, alternate paths and unsupported proofs remain blocked. Keep prototype observations separate from production acceptance.

## Test layers and scope

- Requirement/contract: approved design IDs and authority; valid and invalid inputs; dependency graph and extension fitness tests.
- Unit/reference: pure formula and transition rules; table-driven fixtures, edge values, integer/float accuracy, ordering, rounding, overflow and caps. Account for real game semantics, not tests matching code accidentally.
- Property/fuzz/formal: invariant, adversarial data, random seeds, no dupes, loss/conservation, determinism, IDs, reachability, bounded state; cross-check optimized vs reference.
- Content lint: missing/dupe IDs, dangling references, invalid grade/currency/action/schema, cycles and unreachable critical paths, impossible spawn or collision, dialogue/localization missing glyphs, asset licenses.
- Integration: systems interacting (combat/effect/inventory/reward, map/quest/state, economy/time, save/progression); old saves/load; rollback, cancellation, recovery; offline/online boundaries.
- Real runtime smoke: build launch and interact through actual target entrypoint, new game/control/transition/reward/save/reload/quit. Replay scripted actions with seeded fixture, validate visible state and invariants, no crashes/hangs. Use copied disposable saves.
- Visual/animation: real frames and videos on approved style, readable silhouette, art continuity, alignment/foot sliding, hit feedback, depth/occlusion, animation start/finish, UI overflow and text scaling, representative resolutions/aspect ratios, screenshots before/after and human review. Exercise story playback, skip, interrupted animation and save/reload; no reliance on screenshot diff alone.
- Audio and accessibility: feedback without audio, subtitles/readability, motion options, remapped input, volume/controls and independent settings.
- Performance: repeated, controlled realistic and stress runs; cold/warm, late game, dense effects and pathfinding; raw sample evidence, actual work count, no hidden failures; correctness and quality gate before accepting improvements.
- Network if applicable: actual local connections, multiple clients, network loss/reorder/latency, join/disconnect, host failure, authentication, state divergence, duplicate packet and replay, version mismatch, load/hotspots, long soak and fairness. No simulation-only claim of a real server capacity.
- Compatibility: appropriate OS/hardware/driver/build configs and minimum device, CPU feature fallback, input & display matrix; label tests on Wine/emulator/headless separately.
- Packaging/operations: clean download/extract/install/launch, no dev tools required, unsigned status, update signature/hash, interrupted/malformed update, rollback, save retention, offline launch, uninstall policy, recovery, backup, version scope. If no updater/online release, mark out of scope.
- Security/privacy: malformed or malicious content/save/file, untrusted input, credential leakage in logs, unauthorized access, integrity/replay, rate limit/abuse where relevant; keep security effort proportional to approved features.

Negative tests are mandatory for core state. Include impossible actions, unauthorized/unknown item, out-of-range realm/currency, huge counts, missing files, corrupted save, duplicate command, interrupted operation, no valid path, simultaneous effects, out-of-order events, slow/low-memory device. Explicitly test late-game maxima and worst plausible inputs. Expected failure is safe rejection, not surprise state mutation.

## Project verification skill draft

Generate a small project-specific `verify-<game>` skill or documented equivalent after the plan is approved. Include:
1. **Launch:** supported entry point, deterministic fixture, isolated working dir/save path, fresh test environment, command and version.
2. **Doctor:** dependencies, renderer capability, GPU vs software paths, asset registry, platform checks, network/port readiness if applicable.
3. **Drive:** actual runtime input methods plus reliable test hook/replay; use normal player path where meaningful.
4. **Evidence:** screen clips/screenshots/logs/state snapshot, exact inputs/seeds, reference test/expected outputs, raw perf sample arrays, actual status counts.
5. **Cleanup:** kill only started processes, remove temporary fixtures, restore environment without touching real saves.
6. **Feature map:** feature ID → owner path/symbol/API → fixture → action/observable expected effect → failure and artifact paths. Keep updated whenever behavior changes.

Every implementation milestone later requires the same real-entry-point verification; add regression fixtures for user-reported bugs so later agents can rerun them. Test the test (make one relevant behavior deliberately fail in disposable fixture to see the check detect it). Prevent regressions mechanically with code/types/schema/lint/tests rather than generic instructions.

## Milestones and acceptance

Stage 0 discovery and option prototypes (no production scope writes).
Stage 1 vertical slice: smallest representative from launch to loop outcome/save, with selected engine/visual and one example of each major system; benchmark and user review.
Stage 2 foundation: shared capabilities, contracts, migration, content validations; prove extension scenarios with one data-only and one new behavior feature.
Stage 3 content: incremental vertical slices and milestone pacing; feature map, content quality and actual playthrough evidence, audit source fidelity.
Stage 4 scale/polish: target-platform budgets, worst-case and soak, accessibility, visual consistency, profile-driven optimization.
Stage 5 release if approved: build, packaging, clean launch, update/save recovery, user-facing handoff and rollback.

Each milestone item needs dependency IDs, owner, requirements, concrete acceptance, test commands, expected artifact, estimated effort/risk and explicit stop/review. Define release must-pass vs stretch. No arbitrary target from a different project. If evidence cannot be obtained, show why and what hardware/authorization would settle it; do not pass the milestone on self-report. No shipping until actual entry-point and target checks meet approved scope or the user explicitly accepts the stated limitation.
