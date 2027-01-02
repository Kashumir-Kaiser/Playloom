# Action evidence

[Direct the performance](motion.md) before building it. Use the same checks for discovery and production. Keep logs outside the prompt. These thresholds are regression screens for the named actions, not human limits. If a model does not fit the move, block it and add a reviewed contract, passing example and failing controls. Never relabel it, edit the exported joints or change a tolerance to pass a take.

## Register

Add `takes` beside `motion` in the style book's `spatial`. Each take names the primary actor and lists ordered actions per visible actor. Select the take in `intent.take`. Registration fills this field only for a single take. Lock identical actors and action plans across comparison options. Keep action IDs unique throughout the book. Use concrete source, time and observation in each reference. Example for a contact and reply, with illustrative reference labels only.

```json
{
  "motion":"biped",
  "takes":{"duel":{"hero":"hero","actors":{
    "hero":{"motion":"biped","assembly":{
      "contour":"Cropped cape above the tall boots","layers":"Bronze pin secures the left fold",
      "joints":"Boot cuff overlaps the shin wrap","parts":{"pin":"chest","buckle":"foot"}
    },"actions":[
      {"id":"cut","kind":"sword","side":0,"outcome":"block","event":"clash",
       "reference":"Rehearsal 3, 01.20 s. Guard redirects the blade."}]},
    "guard":{"motion":"biped","assembly":{
      "contour":"A high crest above wide shoulders","layers":"Lamellar plates overlap the tunic",
      "joints":"The bracer covers the sleeve opening","parts":{"crest":"head","bracer":"forearm"}
    },"actions":[
      {"id":"brace","kind":"hit","direction":[1,0,0],"outcome":"block","event":"clash",
       "reference":"Rehearsal 3, 01.20 s. Forearm yields towards the chest."}]}
  }}}
}
```

In the art JSON map `traces` from each actor ID to its trace file. Each file has `actor`, actual `build_sha256`, `clip_sha256`, `replay_sha256`, `height` and `beats`. For bipeds include the [per-frame anatomy](runtime.md#movement). Use one world basis and scale for interacting characters. Each camera sample logs `hero` plus `roots` keyed by every other actor. Capture a draw sample at every peak and contact. Show secondary actions in separate takes if necessary.

For each actor, partition every decoded frame once in order. Use inclusive indices, with at least two intervals before and after the peak. A beat contains exactly `id,start,peak,end` plus its required markers. Keep clocks consistent across rendering, gameplay and review. Example sender and receiver beats in their respective traces for a 120-frame clip.

```json
[
  {"id":"cut","start":0,"load":24,"peak":36,"contact":36,"point":[1.2,1.1,0],"end":119},
  {"id":"brace","start":0,"contact":36,"peak":41,"end":119}
]
```

## Choose the actual action

- **idle** checks relaxed standing throughout, both feet planted, flexion ≤23° on each knee and pelvis over the stance. A deeper guard needs its own reference and test. Inspect rest poses before and after every transition.
- **walk, run** cover straight travel through a complete stop. Include at least four alternating touchdown events at steady speed. Walk screens at 1–2.7 and run at 2.4–4.4 steps/s by median spacing. Test each gap against the median within 25% or one frame, whichever is larger. Inspect startup and braking separately. Check both moving plants, swing height and counter-swing along actual travel. Use dedicated tests for asymmetric or weapon-constrained gaits.
- **jump** covers one unpowered flight. Lock positive `gravity` in trace units/s². Supply mass-weighted XYZ `com` throughout. Sample at least five airborne frames, feet clear at the apex and include absorption after touchdown. The gate checks the path between takeoff and landing against constant downward acceleration.
- **reach** names an inventory `target` and `side` (0 or 1). Each row has a world-space target socket `target`. Show approach, contact at peak and release.
- **sword, strike** lock `side` and `outcome` (hit, block or miss). Strike supports `limb` hand or foot. Mark `load` between start and peak. Show linked preparation, drive, braking and recovery. For swords export `grip` and `tip` XYZ throughout. Check grip, length, angular sweep and sampled contact. Record the engine's swept collision test separately for fast rotations.
- **hit** covers a receiving actor. Lock a nonzero world impulse `direction` and matching outcome. For connections lock one shared `event` ID. Emit it in both rows' `events` lists exactly once at `contact`, the attack peak, before maximum recoil. Log the attacker's XYZ contact `point`. Check both actors' separation, weapon or limb proximity, receiver geometry and response. Export `head` for head-level contacts. A miss has none of these contact markers. Capture separate beats for repeated impacts.
- **chant, prayer, cast** lock `mode` and a descriptive `cue` tied to the reference. Record the actual cue index as beat `cue`, within one frame of peak. A `stroke` moves a wrist in torso space through preparation and recovery. Cast requires stroke. A `hold` locks `pose` as two (wrist − same shoulder)/height vectors in world axes and `channel` as breath or mouth. Each held frame carries that channel's two XYZ chest or lip landmarks. Show a measured opening or closure with intermediate positions on either side of the cue. Use optional `contact:"palms"` only when intended. Log `palm` as the two skin contact points throughout a hold or at stroke peak. Confirm sound sync yourself.
- **[Horse, flying sword, car, plane and free flight](carriers.md)** may be the main action or the support for another action.
- **articulation** requires a genuinely different body plan. Use `motion:"other"` and a specific `rig` on that actor and on the spatial plan if primary. Record one action with matching `action` start/peak/end and `motion` rows of `frame,root,joints` in camera world units. Record at least two distinct landmarks and multi-frame articulation relative to the root both ways. A primary 3D nonhuman uses the quality file as its trace. Require dedicated constraints for each creature or mechanism in the project tests.

## Review

Record a blind `first_read.actions` array with `kind` and an independent `observation` per actor action. Include `support` for riding and zero gravity. Preserve ambiguity as a blocker. After reveal, map `actions` by ID to the zero-based `read` index, `fit` (pass or fail), sorted unique frame indices for all markers and distinct `weight` and `continuity` findings. These are separate from sampled asset review frames. Review all frames, including transitions, and compare event markers to the live build. Never derive the blind answer from the trace.

Production animation rows pin `action_id` to the reviewed action and require the exact test and runtime case [in the protected policy](../../game-production/references/verification.md).
