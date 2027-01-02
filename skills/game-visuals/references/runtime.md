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

For longer captures, place `--seconds 30` before the positional arguments and use 24, 30 or 60 FPS. The driver repeats the entire declared scenario at each loop boundary. Extended profiles use `rgba-rss-v2` and record `seconds`. The gate checks the decoded video cadence and duration and compares the RGB grid at every frame. The default four-second 30/60 FPS probe retains `rgba-rss-v1` and its original discovery checks.

## Shot-local backdrops

For a mesh sequence with multiple shots, replace `backdrop` in the camera data with `backdrops`, a map from shot IDs to the existing backdrop object. Add `shot` to every camera sample. Each shot occupies one continuous interval and needs at least three samples. All shots share the output viewport. Each independently needs finite landmarks, correct projections and a translation probe. A directional sky also needs a rotation probe. Place fixed-camera diagnostics in the corresponding shot's `diagnostic` list. Keep the single-shot format unchanged for one continuous scene.

## Movement

Follow the [action contract](actions.md). Log each biped in `traces` with standing `height`, `units_per_world` (trace units per camera-world unit), `frames`, `contacts` and action evidence. Export actual joints before projection and snapping, including occluded limbs. Hand-drawn animation needs frame-specific landmarks and actual draw transforms. Missing or guessed data blocks approval.

Each row contains its zero-based `index`, `root`, paired `hip`, `knee`, `ankle`, `foot` (sole), `shoulder`, `elbow`, `wrist`, two unit `knee_forward` vectors from the calibrated local bend poles transformed to world axes and two boolean `planted` flags. Keep side order fixed. Use XYZ with Y up and actual travel. Preserve separate depth for left and right in a drawn rig. Check link lengths within 6% of their medians, folding, bend direction, continuity and support. Inspect twist limits in the source rig.

Ordinary ground is Y zero. Optional `support` XYZ translates a platform. Keep planted soles within 1% of height vertically and from their contact origin. For a grounded seated or kneeling action without sole contact, log `anchor` with `joint` hip, knee or wrist, numeric `side` and actual world `point` on the translated support. For riding and floating use the [support-specific rules](carriers.md).

Each `contacts` entry gives `index`, `soles` (two projected XY centers in top-left viewport pixels) and `mask` (relative path to width × height bytes in row order, 1 only for the visible actor after alpha and depth tests). Exclude shadows, scenery and effects. Sample each single-foot stance side, braking and the last planted frame of every beat. A visible pixel must land within 1.5% of silhouette height, rounded up with a two-pixel minimum. Check enlarged overlays for clipping or clothing mistaken for feet. Use an empty list only when no soles are planted. Review the actual non-foot supports visually.

The independent reviewer records `observed.motion`, `motion_frames` covering every frame, [action observations](actions.md#review) and, for bipeds, `notes.anatomy`. Watch at speed and step through each transition. Reject any discrepancy between live motion, capture and data even when numerical checks pass.
