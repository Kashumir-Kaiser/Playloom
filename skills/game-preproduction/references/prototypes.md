# Comparable playable prototypes and media

## Candidate brief and isolated execution

For each unresolved choice that benefits from seeing it, send identical briefs except for the variable under test. Include user idea, locked decisions, approved reference images/animation, scene and workload, target platform/hardware assumption, actual input script, assets budget, output folder, capture/benchmark contract and stop condition. Vary one main axis in a matched experiment. A multi-axis experiment is valid when comparing whole coherent designs, but do not attribute causality to one axis. Reuse an identical deterministic scenario across art variants: same actor count, interactable, movement path, camera extent, lighting difficulty, UI elements and sequence; document any unavoidable differences. Genre prototypes share assets and a comparable scale, not identical mechanics.

Before parallel execution check the host's actual subagent model list and permissions. Require one fresh Luna 6.0 agent per visual option, even when execution is sequential. Explicitly request it, and use actual selected model ID in receipts. If concurrency is limited, queue the remaining agents. If Luna 6.0 is unavailable, report the blocker and pause visual selection. Model labels and availability can change. Limit concurrency to independent tasks, respect quota and avoid unapproved external services. Keep each candidate outside production worktree; seed and isolate config/cache/save paths and do not touch project branches. Assign one artifact owner per candidate and a single parent reviewer. Record failed/skipped agents as such.

A visual prototype should contain a representative partly interactive scene, not just screenshots:
- 0–1s show framing and readable silhouette/HUD;
- 1–3s execute one real movement/interact/attack action;
- 3–4s show outcome or change in state.
The template is illustrative, adapt to the core mechanic. Record a separate 4.0s video per candidate. Use 720p/30 or 60 fps according to the visual goal; label resolution, frame rate, duration, build/ref, and format. Prefer smooth capture at actual runtime speed, no interpolation, speedup or staged it-would-look-like footage presented as real. Provide one frame comparison sheet and a link/file to playable scene if feasible. Trim and shrink copies, always retain raw evidence.

## Art process and available skills

Review [Agent Sprite Forge](https://github.com/0x0funky/agent-sprite-forge) and its [tool contracts](https://github.com/0x0funky/agent-sprite-forge/blob/main/docs/tools.md). It is a useful external 2D skill suite, not a required engine or permission for paid media. Verify current commit, license, installation requirements, model routes and capability detection; pin known working version. Read the relevant SKILL.md rather than guessing command flags. Inspect scripts before installation; only user-authorized external access/costs may be used.
- Portrait/reference and character art: generate2dsprite establishes one approved master per character, then makes per-action frames and exports them. video2dsprite uses a reference motion clip route. Verify identity, silhouette, scale, pivots, transparency, alignment, feet/ground relation, direction, hit frames and timing. Use contact sheet and loop previews.
- Map production: generate2dmap builds terrain, layers, props, collision/footprints, spawn/exits/navigation data; validate reachability, occlusion and engine import. A standalone map image is not a playable level. Tiled or LDtk is useful for authored maps where it fits.
- Media route: generate2dmedia performs capability preflight and records route/artifact/hash/cost. codeart2d is a procedural alternative when requested or default asset route unavailable; disclose it. A generated cinematic/motion clip is concept art unless it actually comes from the game. Preserve CREDITS and asset licenses.
- 3D/hybrid: select Blender or engine-native asset/rig tooling, export glTF where suitable, verify units, scale, pivots, LODs, material consistency, rig deformation, collision, frame-time cost and actual engine import. A rendered Blender scene is art evidence, not game-runtime evidence.
- Asset contracts: source/original file, license/provenance, author/provider, version/hash, engine import preset, sprite frame names/timing, texture dimensions/format, palette, pivot/collision, direction, motion type, loop, budgets and approval. Keep approved exemplar; do not generate an entire asset family from an unapproved style.

## Capture procedure

Find and use the installed video-recording skill if one exists and inspect its actual output contract. If absent, use an appropriate real runtime: engine screenshot/video mode where representative, desktop capture/OBS/FFmpeg, browser Playwright + screen capture for actual browser gameplay, virtual display/Xvfb where valid. Use scripted inputs or a reproducible recorded input sequence; do not run in-game simulation with an export-only clock and claim real-time FPS. Capture with profiler off, separately measure profiler overhead, and retain raw data.

Example only for transcoding a real previously captured recording (not a capture command):
```sh
ffmpeg -y -i captured_runtime.mp4 -ss 2 -t 4 -vf "scale=-2:720,fps=30" -c:v libx264 -crf 24 -preset fast -pix_fmt yuv420p -movflags +faststart -an candidate-preview.mp4
ffprobe -v error -show_format -show_streams candidate-preview.mp4
```
Check true duration, playback, first/middle/last frames, no black screen, cursor/letterboxing leakage and corrupted frames. Prefer small shareable MP4, e.g. target under 5 MiB if mobile delivery is intended; test host playback/limits instead of claiming it will play everywhere. Deliver via host-supported artifact/link mechanisms. For original audio use authorized generation or local assets; mute demo if audio rights/route are unknown.

## Benchmark contract

A 4s 60fps clip contains only about 240 frames; p99 would depend on very few tail samples. It cannot establish stable performance. Benchmark the identical workload separately, at least three repeated runs; illustrative default warm test: 10–30s warm-up, 60–120s capture per candidate (target >= 3,000 frames overall and preferably >=10,000 for tail inference), enough time to sample the slow states, and explicit cold startup repeats. Use longer/denser or soak tests when relevant. For network, steady arrival and dense clustered workloads, record offered vs completed and timeouts (avoid coordinated omission).

Set the budget before measuring. Record raw per-frame/tick arrays and measurement method; report p50/p95/p99/max milliseconds, average FPS = frame count / measured wall time, 1% low FPS with explicit computation if used, stutter counts/frames over budget, CPU/GPU utilizations and timings, RAM (process working set/RSS and private commit/peak separately), VRAM where meaningful, on-disk installed and compressed download sizes, build/start/load time, render settings, screen resolution, state correctness and errors. For online: tick p95/p99, end-to-end latency, throughput goodput, payload/transport bytes, loss, server memory/CPU, clients per instance, cost and recovery. FPS alone hides tails; report milliseconds because direction matters. Example target: 60 Hz frame budget 16.67 ms, 30 Hz 33.33 ms; choose percentile target with user. Do not conflate frame time with simulation tick; GPU time with CPU wall time; resident memory with peak commit; archive with installed size.

Use release builds with comparable optimization, VSync/frame cap configured consistently; report capped and uncapped separately when useful. Match seeds, routes, game state, device, renderer, asset quality, resolution, run duration and load. Record machine CPU/GPU/driver, RAM, OS, engine/compiler versions, flags, power settings, environment (native, VM, Wine, software renderer, cloud), timestamps and measurement tools. Randomize/alternate run order; verify identical outputs, counts and error-free work. Repeat small changes; report distribution/confidence or uncertainty. A 1% claim needs measurement noise demonstrably smaller than the claimed gain. Keep baseline, variants, raw logs, replay command and quality comparison; don't optimize only artificial microbenchmarks.

If target device unavailable, report observed cloud/VM/native-host numbers with clear label and target metrics “unverified”; request target run if needed. Do not invent VRAM, p99, real-player scale or extrapolated FPS. Do not benchmark concurrently on a shared machine and compare contention as performance; run candidates' measurement stages serially. Capture is not evidence of live target performance.

## Comparison to present to user

Per candidate: title; 4s runtime clip; one line describing what differs; representative playable artifact if available; metrics table (frame p95/p99, average FPS, RAM/VRAM, installed and download size, other chosen budgets); constraints/limitations; recommendation with reason. Separate evidence from predictions/targets. Verify each option has a distinct playable runtime capture, a matching model receipt and exactly 4.0 seconds of video (120 frames at constant 30 fps or 240 at 60 fps). Show all clips before asking “Which direction do you prefer?” Wait for the answer. Missing, broken or mismatched evidence blocks the question. Record approval on one exact clip/version and its specs. Return to choices only if the user changes direction or evidence invalidates it.

## Which decisions get demonstrations?

| Unresolved dimension | Visual option to show (4.0 seconds per visual option) | Additional evidence needed |
|---|---|---|
| Dimensionality | Compare actual flat sprites, sprites in volumetric environments and modeled 3D as applicable. Keep the camera and style comparable. | Verify source geometry and depth behavior |
| Art style | Change visual treatment while holding geometry and viewpoint fixed. | Asset, lighting, memory and readability checks |
| Camera | Change projection or tracking within the approved geometry and art. | Integrated frame/CPU/GPU/memory/disk; visual QA and asset workflow cost |
| Game type / combat / control | One representative player input and differing feedback loops | Interactive candidate/feel test; state transition and input delay |
| Pacing and progression | Short early/mid/late action or accelerated illustrative timeline labeled as such | Seeded balance sim, milestone/completion-time distributions, sensitivity, actual human playtest later |
| Network topology | Real same-device/LAN/client-server interactions where shortlisted | Latency/loss, authoritative state, reconnect, maximum and hotspot workload; capacity/cost estimates labeled |
| Supported platform or renderer | Real launches and the same replay on shortlisted targets or actual supported emulators | Native-target compatibility, input, build size/install, frame times; mark unavailable platforms explicitly and avoid claiming cross-platform verification |
| Engine/language/interop | Same scene or rule run in each feasible implementation | Integrated vs micro latency, native bridge overhead, reproducibility, tooling, extension cost and maintainability |
| UI / animation | A representative control/menu transition, attack, motion loop or interaction | Visual/readability review at relevant display/input settings, state correctness and load budget |

If a dimension is fixed by the user, don't create redundant alternatives. For options that are meaningfully numerical rather than visual, prioritize measurements and show an explanatory four-second clip only if it actually helps the user. This is still a compare-and-approve step; never replace it with an unsupported preference.
