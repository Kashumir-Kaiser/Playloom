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
- **articulation** requires a genuinely different body plan. Use `motion:"other"` and a specific `rig` on that actor and on the spatial plan if primary. Record one action with matching `action` start/peak/end and `motion` rows of `frame,root,joints` in camera world units. Record at least two distinct landmarks and multi-frame articulation relative to the root both ways. A primary 3D nonhuman uses the quality file as its trace. Use a dedicated profile for repeated combat actions.

## Grounded fox combat

Set `motion:"other"`, a specific descriptive `rig`, and `rig_profile:"fox_quadruped"` on the actor. The spatial plan also identifies the rig when the fox is primary. Each action has a unique `id`, `kind`, and concrete `reference`. For example, a fox can receive two hits, swipe at the hero, receive a third hit, and fall. Partition all decoded frames into contiguous beats, including the transitions.

| Kind | Locked fields | Additional beat fields |
| --- | --- | --- |
| `strike` | `limb:"paw"` and `side:0` or `1`, or `limb:"bite"` with no side. `outcome` is hit, block or miss. | `load`, plus `contact,point` for a connection |
| `hit` | `direction` as a nonzero world impulse vector, `outcome` hit or block | `contact` before peak |
| `recover` | No combat fields. Follows a strike or hit. | None |
| `defeat` | `direction` aligned with the preceding hit. Follows a hit with outcome hit and ends the sequence. | None |

Connected strikes and hits require a shared `event` ID with the counterpart, including a biped counterpart. A miss has no event or contact fields. Export the ID once in each actor's frame `events` list at the same contact frame. The attacker's point must touch the striking surface and the receiver's skeleton. The incoming surface motion must agree with the receiver's impulse direction. Inspect both actors in the rendered scene.

Each fox trace has the common actor, file hashes, height, units per world and beats. Export `frames` in the same world basis as the biped and camera. Each frame has `index,root,com,joints,planted`, with optional `support` for a moving ground origin. `joints` contains these world-space XYZ landmarks.

| Field | Shape |
| --- | --- |
| `shoulder,elbow,wrist` | Two foreleg landmarks, side 0 then side 1 |
| `hip,knee,hock` | Two hindleg landmarks, side 0 then side 1 |
| `paw` | Four sole points, fore 0, fore 1, hind 0, hind 1 |
| `neck,head,muzzle,tail_base,tail_mid,tail_tip` | One XYZ point each |
| `planted` | Four booleans in paw order |

For defeat, a grounded body contact can be recorded as `body_contact:{"joint":"hip","point":[x,y,z]}`. The joint can be neck, head, tail_base, shoulder or hip. The final two frames require body contact. A hit immediately before defeat holds its directional response into the collapse. Other hits show sampled recovery. Capture the actual mass center, preserve bone lengths and keep planted paws fixed relative to the support. A paw strike transfers weight toward the supporting paws. A bite transfers weight forward. Show linked movement, braking, recoil and settling. The defeat rolls or collapses with foreleg and hindleg articulation.

Export `contacts` with an `index`, actor-only binary mask path `mask`, and four projected `paws` in pixels. Include each beat's end. When a sampled frame has a body contact, also export its projected `body_point`. Review the actual masks and footage alongside the joint trace. The same blind action review and unique observations apply to every beat.

## Review

Record a blind `first_read.actions` array with `kind` and an independent `observation` per actor action. Include `support` for riding and zero gravity. Preserve ambiguity as a blocker. After reveal, map `actions` by ID to the zero-based `read` index, `fit` (pass or fail), sorted unique frame indices for all markers and distinct `weight` and `continuity` findings. These are separate from sampled asset review frames. Review all frames, including transitions, and compare event markers to the live build. Never derive the blind answer from the trace.

Production animation rows pin `action_id` to the reviewed action and require the exact test and runtime case [in the protected policy](../../game-production/references/verification.md).
