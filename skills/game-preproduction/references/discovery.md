# Discovery playbook

Use [the interview runner](interview.md) before each question. These sections are topic references. The runner sets the order. The user wants complete information, not repeated questions. Resolve dependencies first, synthesize answers from prior messages and approved files, avoid questions the evidence settles. Only the user decides product preferences or delegates them. For unknown type/visual style show competing prototypes; for quantitative decisions use measurement and tradeoffs. If an answer is already fixed, do not prototype alternatives for it merely to check a box.

## A. Design anchors

Ask one question at a time and wait for the answer. Treat every list and compound catalog entry as internal coverage. If the idea is missing, open with “What is your game about?” Resolve the core loop and motivation separately only if still unknown. Follow with a concept capsule recording genre if specified, aesthetic constraints, intended player, novelty, primary loop, platform, online/offline, examples, exclusions and success. Ask about any ambiguity that affects the first candidate demos. Separate reference similarity (camera, animation, pacing, UI, mechanics) from what must be original. If sources supply lore, record chapter/section, facts, adaptations, confidence and the user's permission to invent. Avoid copying protected third-party art, music or distinctive assets; prefer original or explicitly authorized material.

Keep an assumption log with priority: P0 blocks choice/architecture; P1 affects a later milestone; P2 can be delegated/reversible. Do not make “TBD” a solved decision. Research P0 factual uncertainty promptly and document evidence. Use “choose A/B/C, another option, or let Codex decide using [criterion]” where useful. Never assume a “yes” to one decision approves the rest.

## B. Visual style is multiple axes, not one label

After full 3D is selected, ask the returned style clarification immediately. Offer realistic, stylized, cel-shaded or another look, with the option to see comparisons. A concrete answer settles the style. If the user wants options or is unsure, register and show verified comparisons before selecting. Do not infer low-poly from pixel art, retro or 3D. A low-poly brief needs an explicit request or selection.

Before a visual comparison selection, show every option’s verified 4.0-second Luna 6.0 runtime demo as specified in [prototypes.md](prototypes.md). Compare one axis at a time. Keep the other axes matched. Examples include sprite or pixel 2D, hand-drawn or vector 2D, HD-2D with shared local lighting and layered scenes, fully modeled 3D in the requested style, and 2.5D side-on gameplay in a 3D scene. Specify actual world units, camera constraints and depth. Evaluate alignment, silhouette, animation complexity, lighting and UI scale. Show motion, overlapping geometry, interaction, feedback and readable HUD. Reject art options that violate previously approved style. One look should not win by having a more polished demo.

Discuss style-specific costs: raster memory/atlas size; 2D layers/overdraw; rig/mesh/texture size; animation frames, shading, resolution scaling, occlusion, sorting, VFX/audio/UI. Record low-end quality tradeoffs during hardware planning. Pin a reference palette, approved sheet/clip, camera, aspect ratio, action timings and art acceptance rubric.

## C. Game type and loop details

Genre is an interaction contract, not a theme. Demonstrate materially different actions: turn-based choice/commit/outcome vs real-time movement/dodge vs management allocation/time advance vs survival gather/consume/risk. One four-second clip illustrates a single meaningful event; offer a tiny interactive scene to assess feel. Use the same visual style and equal polish. Keep the list bounded by the brief; a simulator should not automatically become an MMO. For hybrid systems ask which loop dominates.

Conditional questions (select only those relevant):
- Combat: turns vs real time, action economy, hitboxes, collision, target selection, telegraph and dodge/interrupt, damage/status order, AoE, friendly fire, enemy AI perception, equipment/stat stacking, death/revive.
- RPG: class/realm/skill tree, character creation, build diversity, stats/limits, loot progression, allies, quest journal, dialogue branching and resets.
- Roguelite: run length, seeds, permadeath, retained unlocks, re-roll limits, repeatability, fail/return loop, whether meta-progression changes challenge.
- Simulation/management: entity schedules, production chain, rates/units, time scaling, offline catch-up, transport capacity, economic sinks/sources, batch equivalence and conservation.
- Survival: hunger/thirst/resources, inventory constraints, weather/time, safe zones, escalation and risk/reward.
- Strategy/tactics: unit orders, fog, simultaneous/alternating turns, opponent model, pathfinding, map scale, visibility, information and victory conditions.
- Puzzle/platformer: move set, physics, camera, level reset, checkpoint, solution validity, sequence breaks, assist modes.
- Story or social: branching state, NPC routines, factions/relationships, choice consequences, skip behavior, objectives, failure recovery.
- Infinite or procedural: seed/version, authored landmarks, bounds and encounter distribution, chunk unload/revisit, persistence of edits, generation guarantees and content repetition.

Quantify all loops and expected completion, not only average campaign length. Use low/mid/high player skill scenarios. Map each core action to expected time and reward cost, then simulate early/mid/late rates, stress the largest value, cap/currency precision and alternate builds. Pacing options are easily misunderstood: show an accelerated replay or interactive tuning toggles plus a timetable/curve; a four-second clip cannot demonstrate a 30-hour campaign. For endless games set target session/run lengths, progression milestones and horizons, not a fictional ending.

## D. World and UX

Ask how the player enters, explores, navigates, interacts, pauses, sees feedback, saves and exits. Every alternate path should have a role (reward, shortcut, narrative, challenge, service, exploration), or be removed. Track tile/geometry navigation, collisions, multi-tile object footprints and interiors, occlusion, spawn points, doors and world changes across save/reload. Require reachable critical paths and intended inaccessible locations. For sourced worlds, keep immutable lore facts separate from game adaptations.

Specify menu flows and failed inputs (invalid selection, no inventory space, inaccessible door, disconnected session), localization/font/glyph coverage, screen scaling, accessibility, readable combat cues even without sound, input remapping and motion options as appropriate. Identify content counts and expected maximum simultaneous entities, not just how many definitions exist. Quantify asset and build footprints.

## E. Platform, distribution, network, hardware and controls

Target platform is not a compiler flag. Ask for supported OS/versions, primary device, hardware tiers, input, screen, update/install experience and exact performance priorities. For web include browser versions, graphics fallback, download/cache budgets, cross-origin isolation if threads, storage and background tab behavior. For Windows include Windows 10 vs 11, architectures, DirectX/OpenGL/Vulkan support, signed installer policy and CPU instruction fallback. Mobile: touch, orientation, low memory, thermal/battery, store and lifecycle resume/background. Linux/macOS: graphics stack, distribution formats, signing/notarization where relevant. Consoles: approved SDK access and limitations, do not imply have access.

If offline: explicitly defer accounts, server, replication, matchmaking, hosting, anti-cheat services and analytics unless separately requested. Local couch co-op is not LAN. For online: decide authoritative ownership, network topology, maximum simultaneous vs expected vs per-lobby player count, server physics/tick, prediction/interpolation, bandwidth, latency and packet loss, regions, churn, reconnection, persistence, version compatibility, trust/cheating, moderation, operating cost. Simulate both ordinary clustering and adversarial hot spots; maintain gameplay correctness for any supported load. Never change benchmark behavior merely to exploit the workload. Show fair comparison of offline/LAN/server only where unresolved; measure via real local sessions and controlled network conditions, not implied real production hosting.

## F. Handoff criteria

Every catalog item has explicit status: confirmed with source, delegated with agreed criterion and completed decision, pending with next action, or not applicable with defensible rationale. The user does not need to personally choose every engineering detail; record delegated decisions and proof. Re-open dependent items when a choice changes. No invented budgets, no unsupported “tested” claims, no irreversible product scope approval inferred from prototype approval.
