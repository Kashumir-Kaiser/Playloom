# Painted character motion

A painted job uses the pinned Forge `painted_motion.py` tools for side-view
figures with two or four legs. Supply `plan`, `move`, `master`, `legs`,
`asks`, `frames`, and `ticks` in the job. Paths are project-relative. The
`asks` object maps each sheet name in the plan to its upstream `ask.json`.
The runtime `imports` are the ordered PNGs in `frames`. Their pixels and
timing must match the replayed join exactly. The approved master must match
the plan sprite. Bind the original painting, drawing records and all drawing
PNGs. Register each raw painting returned by `source_paths` with its media
provenance.

For a living idle, also supply `idle` pointing to the upstream parts JSON.
Its sprite is the approved master and its single set must match the replayed
move. The painted plan uses the base produced by `living_idle.py parts`.
The gate replays the parts and idle join and compares the runtime frames and
ticks with that result.

Review the upstream look images and each limb in the actual runtime. Forge
reports warnings and explicitly leaves anatomy, action readability and
weapon proportions for visual inspection. The declared leg count alone does
not establish anatomy.
