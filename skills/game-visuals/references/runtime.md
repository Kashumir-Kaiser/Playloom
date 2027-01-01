# Measure a real replay

## Memory

Use one fresh process per option, sequentially on the same machine and boot. Pin the same four-second scenario, actor count, interactions, seed, presentation size and frame rate. Keep native art resolutions visible in the report. Test session memory separately from encoding, interactive frame pacing and startup time.

Use a trusted driver for the actual game. Set `driver` and a new `profile` path in the art JSON. The probe takes the evidence root, relative art path, renderer label, native width and height, output width and height, FPS and launch command.

```sh
python3 -B "$V/memory_probe.py" planning A/art.json "Node Canvas CPU" 320 180 1280 720 30 node planning/A/bench.cjs
```

- The driver runs the normal simulation and draw path. For each ASCII `+` on stdin, write exactly one top-down, tightly packed RGBA8 output frame to stdout and flush. Put logs on stderr. Repeat the scripted inputs from initial state at each loop, keeping the renderer and caches alive. Exit successfully only after `!`.
- Run one complete warm-up and three measured loops at the captured 30 or 60 Hz simulation step. Allow normal event processing. No forced collection, process or renderer replacement, retained frame history, precomputed animation playback or video decoding. The observer drains each frame and samples the renderer's resident set and OS high-water mark. Keep the probe and encoder outside the measured process.
- The included collector needs Linux procfs and a single renderer process. A browser process tree or another OS needs a separately reviewed collector with equivalent whole-runtime accounting. Block unsupported claims. Record GPU memory separately when available. Never use CPU RSS as VRAM.
- Keep raw rows in order. Each contains index, RSS KiB, high-water KiB, elapsed nanoseconds including transfer and RGBA SHA-256. Keep the first loop's RGB grids. The gate verifies identical output on repeated inputs, checks decoded footage, binds the build, assets, replay and driver, and rejects incompatible or overlapping runs. Review the command and rerun from trusted code. The evidence file by itself cannot authenticate its producer.
- Report warm RSS, three loop medians, retained growth and the largest observed high-water mark. Block first-to-last median growth above the greater of 8 MiB and 5% of the first median, or final growth above the greater of 16 MiB and 10% of warm RSS. Investigate a rising trend even below these limits. A short stable run does not establish long-session safety.
- Separate pass/fail from ranking. If runtime, internal resolution or memory accounting differs, report costs for these implementations only. Measure target hardware before predicting requirements. Do not convert transfer timings into gameplay FPS.

## Movement

Lock `spatial.motion` in the style book for every scene with a character. Use `biped` for a humanoid, including drawn sprites. Use `other` only for a genuinely different body plan with a specific `rig` description and real articulated `joints` in the [motion log](spatial.md). Outside 3D, bind this log as `rig_trace`. Screens with no actor need no rig.

For bipeds, bind `anatomy` in the art JSON to a file containing `build_sha256`, `clip_sha256`, standing `height`, `units_per_world` and `frames`. Export from the joints used to draw each pose before projection, including occluded limbs. For hand-drawn animation, use frame-specific artist landmarks and the actual draw transforms. Missing or guessed joints block approval.

Each row contains its zero-based `index`, `root`, paired `hip`, `knee`, `ankle`, `foot` (sole), `shoulder`, `elbow`, `wrist` and two boolean `planted` flags. Keep side order fixed. Use XYZ, forward X, up Y and lateral Z, including root travel. Ground is Y zero. Use optional `support` XYZ for platform translation. The scale converts one camera-world unit to trace units.

Show an ordinary stride and grounded stop for locomotion. Include a separate test for unusual moves such as flight or a jump. Check fixed link lengths within 6% of each segment's median, coordination, moving stance and swing, plant drift, abrupt joint changes and support at rest. Fix unreachable targets by changing stride and weight transfer. Never stretch limbs or adjust recorded points to satisfy the thresholds.

Include `contacts` in the same trace. Each entry gives `index`, `soles` (both projected XY sole centers in top-left viewport pixels) and `mask` (relative path to width × height bytes in row order, 1 for the visible actor after alpha and depth tests, 0 elsewhere). Exclude shadows, scenery and effects. Sample each single-foot stance side, braking and the final hold. A visible actor pixel must land within 1.5% of silhouette height, rounded up with a two-pixel minimum. Inspect enlarged overlays for clipping and wrong attribution even when nearby clothing passes this test.

The fresh reviewer records `observed.motion`, `motion_frames` covering every frame and, for bipeds, `notes.anatomy`. Watch at speed and step through contact, braking and recovery. Verify joints against the actual artwork and camera. Reject visible sliding, knee snaps, incorrect arm timing, hovering, concealed gaps and weak silhouettes even when numerical tests pass.
