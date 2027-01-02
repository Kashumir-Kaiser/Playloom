---
name: game-visuals
description: Make game art for Playloom demos and production. Check every asset in motion against the approved scene, camera and lighting.
---

# Game visuals

For authorized comparisons, start or resume the [host supervisor](references/continuation.md). A failed check blocks delivery. Keep repairing and rerunning until the complete set passes. A worker summary, a retry or a new chat cannot clear a failure. Respect user cancellation.

Keep all candidate files private. Before building, lock [acting and place](references/acting-town.md) and the [camera and light plan](references/shot-light.md). No automatic orbit. Verify poses, contact, inhabited uses and local light across the entire take.

1. Set one [scene reference](references/scene.md) at gameplay size before splitting work. Lock [Forge jobs and source routes](references/forge.md) per format. Register the [brief](references/evidence.md) and share its exact art files with each isolated builder. A director can approve discovery studies. Production needs user or approved project evidence.
2. Follow the [format checks](references/rendering.md). [Design whole assets and lock their attachment points](references/assembly.md). Reject exposed primitive joints and sliding layers. For characters, [direct the movement](references/motion.md) and [lock each actor, action and support](references/actions.md) before building. For 2.5D and 3D, lock [lighting, proportions and motion](references/spatial.md) before registration. Low-poly needs an explicit user request. Verify every image, animation and playable map against its registered job. [Lock the draw order, prove prop overlap and check hoof loading](references/grounding.md). Test 4:3 and all target aspects. Test one complete corner with the hero, a prop and their surroundings before making more assets. Repair failed sources and tooling before advancing.
3. Replay the same inputs in each playable build. Log the camera, visible objects, [rendered joints](references/runtime.md#movement) and gameplay events. Capture footage, then run the [memory probe](references/runtime.md#memory) separately for each demo. For actors enforce all [three motion gates](references/motion-release.md), including a separate clip-only viewer. Run `art_gate.py prepare --board …`. Freeze the evidence.
4. Give a fresh Luna 6.0 reviewer the unlabeled clip alone. Have them infer format, view, projection, scale and light, each action, support and outcome. Ask where weight or continuity breaks. Save that first impression. Reveal the reference, board and build. Compare each object, check warnings and verify the actual renderer.
5. Inspect the entire clip yourself. Block any mismatch, unclear action or weak finish even when the scripts pass. Record the failure, repair the source, recapture and use a new reviewer. Run `art_gate.py check` for every option. Keep blind player tests separate. For comparisons, release only the complete [independently verified output](references/publication.md). A failed or missing check blocks every file, including previews.
