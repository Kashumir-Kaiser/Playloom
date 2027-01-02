# Design and rig the whole object

Apply to every actor and its equipment before assigning builders. Block the first stage that fails. Preserve the failed frames and correct the source before continuing.

## Approve the design first

Draw the complete object in its neutral pose, deepest bend and strongest turn. Inspect at game size as a solid silhouette, then with light, seams and surface detail. Use a shared master across formats. Identify the main masses, directional line, negative spaces, material transitions and where fine detail should stop. Give the builder that image and its locked design.

Reject exposed construction shapes, stacked discs, beads for joints, identical tubes for limbs, visible gaps, separate sticker-like shading, or details that vanish into a noisy outline. Use continuous contours, taper, designed overlaps and joint volume. Geometric styles still need a deliberate silhouette. Primitive geometry is useful inside a rig or a blockout. It does not establish finish.

Add an `assembly` object to each actor in [the take](actions.md#register). Describe three distinct design decisions. List **every** rigid detail or contiguous rigid group by name and owner. Include a real feature on at least two independently articulated regions of each biped. Include a feature on each mount with owner `mountID/socket`. For an undecorated surface use identifiable material landmarks tied to that region. Do not add accessories just to pass.

```json
{
  "contour": "The high collar narrows into a flared riding coat.",
  "layers": "The breast clasp bridges the two lapels above a woven belt.",
  "joints": "The boot cuff covers the trouser hem through ankle flexion.",
  "parts": {"clasp":"chest","heelPlate":"rightFoot","browband":"mare/skull"}
}
```

## Bind and stress the joints

Sample the simulation, animation, constraints, equipment and camera at one time. Compose each rigid attachment from its parent's full transform and fixed local offset. Apply root motion and camera once. Snap pixel art as a group. Apply secondary motion only beyond the [attached edge](https://docs.blender.org/manual/en/latest/physics/cloth/settings/shape.html). Rigid hardware keeps its shape. Skin soft surfaces across joints and tune weights in the extreme poses.

- **HD-2D** — use ordered sprite layers, shared pivots and overlap masks. Check outlines, shadows and highlights through facing changes. Lighting must respect attached surface boundaries.
- **2.5D** — transform the complete sprite plane into the modeled world. Test depth, occlusion and contact shadows against nearby geometry during camera movement.
- **3D** — inspect turnarounds, joint compression, volume loss, normals, depth and silhouette from front, side and three-quarter views. Use sockets for rigid pieces and continuous, weighted surfaces for bends.
- **Free spin** — turn through a complete revolution in a diagnostic if gameplay only shows a partial turn. Check visor rim, chest corners, cuffs and pack. Reflections may travel within their material.
- **Flying sword** — tilt the deck while checking blade, guard, heel and toe. Include a foreshortened view. Keep cloth roots sewn to the belt and collar.
- **Riding** — follow spine, withers and haunch through compression and suspension. Check [the three-beat canter](https://horses.extension.org/horse-canter/) when selected. Keep the bridle fitted to the head, saddle on the back, stirrups at the boot and reins between bit and hand.

## Measure and inspect

Map `art.assemblies` from actor ID to a JSON capture. Include `actor`, `build_sha256`, `clip_sha256`, `replay_sha256`, `sheet` (path to a separate rendered contact sheet showing the three design poses in silhouette and finished color) and `parts` keyed as registered. Each part contains:

- `owner` and `local` — fixed XYZ landmarks in owner space. The first three must form a visible triangle spanning the feature. Use zero Z on flat art.
- `frames` — one entry per decoded frame, in order. Record `matrix`, three rows of four numbers mapping homogeneous owner coordinates to pixel X,Y,W before division, and `pixels`, the corresponding XY list from final draw vertices after camera and layer transforms. For affine art the last row is `[0,0,0,1]`. Capture the matrix from the parent independently. Recomputing pixels from the test matrix invalidates the evidence.

The gate checks every landmark within 0.75 output pixels, allowing nearest-pixel rounding on two axes. This is a rendering tolerance. Inspect any visible slip. Identical owner IDs must use one transform per frame. Never loosen the limit or swap landmarks mid-shot.

Run `art_gate.py prepare --board` with the [usual arguments](evidence.md). After the blind read, inspect the renderer calls, sheet and decoded clip. Hover over each part to check the actual surface against its projected landmarks at the greatest change in shape or orientation from frame zero. Scrub the entry, exit and any occlusion. Reject a wrong silhouette, a cutout seam, a detached marker or a proxy trace even if its numbers agree.

In the independent art review, key `assemblies` by actor. Each needs `fit` equal to `pass`, empty `defects`, distinct `silhouette`, `construction` and `deformation` observations and `parts` keyed by detail. For each detail record the reported `extreme` as `frame` and describe the actual join under `observation`. Any disagreement reopens the design and all affected captures and reviews.

## Sources

- [Valve character art guide](https://help.steampowered.com/en/faqs/view/0688-7692-4D5A-1935) covers silhouette, orientation and the hierarchy of detail at play scale.
- [Spine bones](https://en.esotericsoftware.com/spine-bones) and [vertex weights](https://en.esotericsoftware.com/spine-weights) explain inherited transforms and controlled deformation across seams.
- [Godot cutout animation](https://docs.godotengine.org/en/stable/tutorials/animation/cutout_animation.html) covers pivots and draw order. [BoneAttachment3D](https://docs.godotengine.org/en/stable/classes/class_boneattachment3d.html) follows a skeleton bone in space.
- [Blender armature modifier](https://docs.blender.org/manual/en/latest/modeling/modifiers/deform/armature.html) covers vertex groups and volume preservation during rotation.
