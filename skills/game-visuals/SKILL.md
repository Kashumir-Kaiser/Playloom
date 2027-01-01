---
name: game-visuals
description: Build and verify game art, perspective and motion for each Playloom prototype or visible deliverable. Covers sprite, hybrid, modeled, vector, UI and spatial scenes.
---

# Game visuals

1. Lock the [brief](references/evidence.md) before rendering. Record geometry, camera, style, the shared input sequence and what the player should see. Use an isolated build per option. Never recycle earlier footage.
2. Inspect one master at game size. Record approval and file hashes before expanding the set. A director may approve exploratory samples for discovery only. Production requires explicit user approval or a documented, approved project reference.
3. Follow the relevant [rendering checks](references/rendering.md). Use the pinned [Forge bridge](references/forge.md) for sprites and raster environments. Stop on missing tooling, failed QA or missing art. No silent switch to primitives, generated mock footage or another route.
4. Run the playable build. Collect camera samples during input replay and profile separately. Run `art_gate.py prepare`. Freeze these exact files.
5. Give a fresh Luna 6.0 reviewer the clip alone. Ask for geometry, visual treatment, view and projection separately. Have them classify the result as 2D, 2.5D, HD-2D, 3D or other before revealing the brief. Then inspect the build, sources, poses, warnings and camera measurements. Reject mismatches, unclear action, placeholders or weak finish. Record concrete observations per [criterion](references/evidence.md).
6. Run `art_gate.py check`. On failure archive findings, fix, recapture, then use a different fresh reviewer. A comparison needs every option to pass. Keep production blind playtests separate from art inspection.
