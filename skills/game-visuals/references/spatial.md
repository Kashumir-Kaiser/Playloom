# Lighting, scale and motion in mesh worlds

Lock the relevant fields under `spatial` in the shared style book before registration. Include both sets when comparing 2.5D and 3D. Pick ratios from the approved character image. The values below illustrate a single character.

```json
{
  "props": ["shrine"],
  "foliage": ["maple"],
  "reference": "art/hero.png",
  "sha256": "replace with the reference digest",
  "ratios": {"head": 0.36, "hip": 0.38, "shoulders": 0.27},
  "motion": "biped"
}
```

Point each art file's `quality` at a JSON file under the evidence root. Use actual inventory IDs and zero-based decoded frames. Export passes and transforms from the same replay. The checks below are Playloom tolerances. Passing them still requires a visual inspection.

## 2.5D

Shape the sprite's lighting with normals, painted light masks or directional ramps. Keep its ambient color separate. Use the set's key direction, fill, contact shadows, fog and exposure. Give a close solid landmark actual sides, silhouette changes, occlusion and a grounded base. Keep flat impostors in the distance. A sign painted on a wall belongs to that surface. Mark all close solid props in `props`, or use an empty list when absent.

```json
{
  "actor": "hero", "surface": "road",
  "lights": [
    {"frame": 30, "on": "a.png", "off": "a-off.png", "mask": "a-id.png"},
    {"frame": 90, "on": "b.png", "off": "b-off.png", "mask": "b-id.png"}
  ],
  "props": {"shrine": {
    "kind": "mesh", "triangles": 2400, "frame": 90, "depth": "stone.png",
    "base_y": 0, "ground_y": 0, "height": 3,
    "contact": "The bottom course meets the road and casts a short shadow to the right."
  }}
}
```

- Render two camera samples with different poses. Disable only the key for each off pass. Freeze time, camera, exposure and particles. Save lossless images. The on pass must match gameplay globally and at each subject.
- Use an unfiltered grayscale ID pass. Assign 0 elsewhere, 1 to the full visible actor, 2 to the supporting surface, 3 to an unlit control patch and 4 onward to visible props in locked order. Keep each test region at least 64 pixels at 640×360. The gate rejects missing light, a uniform gain or tint, diverging light colors and a moving control.
- Isolate each prop's visible camera depth in one sample. Encode background as 0 and depth linearly across 1–255. Keep a tight, fixed scale. A fitted plane catches tilted cards. Base separation must stay within 2.5% of prop height. Inspect the actual side, contact shadow, scale and occlusion during the camera move.

## 3D

Confirm the requested rendering treatment. With no choice yet, use the approved scene's materials and smooth silhouettes for the dimensional comparison. Low-poly requires an explicit user request. Check both character and environment for unintended facets. Distinguish intentional cel bands from triangle edges.

- Include `reference` in the approved images. Set `actor`, world `height`, measured `ratios` and `neutral` (front model render) in the quality file. For bipeds record `neutral_px` with top-origin Y values for `crown`, `chin`, `hip`, `sole` and X values for shoulder edges `left`, `right`. Measure head height, hip height above sole and shoulder width relative to standing height. Stay within 20% of each target and 0.05 of height. Inspect foreshortening and limb lengths in motion.
- Log one `motion` row per frame. Use world XYZ with Y up. Include `frame`, `root`, two `feet` sole positions, two `hands`, two `ground` heights and two boolean `plant` flags in consistent order. Optional `support` is moving platform translation. Fit cadence to distance, show a moving stance for each foot over at least three frames, and swing both arms. During stance the sole must remain within 2.5% of height vertically and 5.5% from its first contact. Inspect toe roll and sliding at the stop.
- Record `"action":{"start":70,"peak":88,"end":112}` for actual anticipation, contact and recovery. Check the target, hand or tool, effect timing and follow-through. For another body plan lock `motion: "other"`, describe `rig`, specify at least two relevant ratios and trace at least two articulated `joints` instead of biped limbs.
- Lock representative foliage IDs. If there is none, use empty lists and verify absence in review. Use stable geometry, filtered cutouts and coverage-preserving mipmaps where applicable. Avoid frame-random coverage. Check silhouettes, wind and level changes while approaching and turning.
- Log `foliage` entries such as `{"id":"maple","method":"Depth-tested crown landmark with filtered alpha","points":[[30,340,112],[31,342,113]]}`. Extend each track to 14–60 consecutive frames including a camera sample. Coordinates are decoded frame, screen X and Y in pixels. Select at least two distinct visible patches by distance and coverage **before** measuring noise. Include near and far detail when present. Each must move at least six pixels. The gate measures abrupt shifts in mean and contrast within a moving 9×9 patch. Inspect other plants and the full sequence for missed flicker.

## Independent review

Play the entire clip at speed, then step through contacts, transition poses and moving edges. Save `motion_frames` as the first and last decoded indices. In 2.5D include every lighting sample in `frames` and add `sprite_shading` and `prop_volume` notes. In 3D record boolean `observed.low_poly` from the unlabeled take. Add `character_scale`, `animation`, `foliage_stability` and `render_treatment` notes. Reject an unsupported finish, a pasted prop, sliding, rigid movement or flicker even if the numerical checks pass.

## Technique references

- [Unity on sprite normals and lighting](https://discussions.unity.com/t/2d-light-and-shadow-techniques-with-the-universal-render-pipeline/1641848) and [Epic on distant impostors](https://dev.epicgames.com/documentation/en-us/unreal-engine/impostor-baker-plugin-in-unreal-engine)
- [Epic on foot planting](https://dev.epicgames.com/documentation/unreal-engine/fix-foot-sliding-with-ik-retargeter-in-unreal-engine?lang=en-US) and [distance matching](https://dev.epicgames.com/documentation/unreal-engine/animation-in-lyra-sample-game-in-unreal-engine)
- [Godot on antialiasing in motion](https://docs.godotengine.org/en/stable/tutorials/3d/3d_antialiasing.html)
