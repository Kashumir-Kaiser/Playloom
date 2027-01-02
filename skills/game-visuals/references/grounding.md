# Contact and depth at gameplay size

## Build the shot first

Block in the actual camera. Separate sky and distant forms, land, play surface, rooted objects, actor, foreground occluders and effects. Give each plane its own art, origin and camera rule. A shared plane uses one world transform. Reuse the [Forge layer contracts and validators](forge.md) for flat art. With meshes use true depth, shadow receivers and actual geometry.

Design each junction in the painting. For a post on a verge, leave a break in the crop row, give the plinth exposed soil and a cast shadow, then draw a few nearer blades **over** its lower edge. Keep its cap and silhouette clear. The actor passes in front of a far post and behind a near one. Reject wheat crossing the road, a floating base, buried steps, or independently sliding shadows. Inspect isolated layers, their progressive composite, extremes of travel and the final grade. Include a legible example in the first playable corner.

- Give every 2D and HD-2D inventory entry an integer `layer` in back-to-front order. Keep separate IDs and bounds for distinct depths. A prop with its own depth is a prop even if decorative.
- Before drawing, lock `spatial.joins` by prop ID. Each entry names `rear`, `front` and a specific `footing` description. An unobstructed or carried prop needs a reviewed reason in `spatial.clear_props` instead. Mounted supports have their own contact tests. Never waive an actual overlap.
- Record `art.layer_probes[prop]` at two or more increasing camera sample frames. Each has `frame`, the clipped prop `bounds` in pixels [x,y,width,height], and full-size still paths `without_prop`, `without_front`, `without_both`. Render the same tick, seed, lighting, camera and inputs with only those draws disabled. The gate measures exposed and hidden pixels in the **encoded** shot. Review the actual seam and each toggle on the board. Coverage alone cannot judge placement.

## Mounted movement in every format

For each horse action add `ground_plate` to the actor trace. Render the entire replay again without the horse and rider, retaining the road, shadows, prints and effects. Use the original frame count and dimensions. Per frame export `mount.screen` in hoof order. Each entry contains pixel pairs `sole` (rendered bearing point), `ground` (independently project the original world landing patch on the current surface) and `fetlock`. In swing project the track beneath the hoof. Use top-left pixels after camera motion and snapping. Never copy the sole into ground.

Check every support frame against a road detail. Show a planted shoe, the fetlock yielding and shoulders or hindquarters accepting the load, then unloading and lifting into swing. Inspect the saddle and rider response at the same instants. Distinguish real suspension from hovering. Preserve the shape and contact patch through heel or toe roll. Keep effects clear of this test.

Integrate the actual travel across the stride, including acceleration. From the last swing frame to touchdown the hoof must move horizontally no more than 3% of the reference height in world space at the capture rate. This is a Playloom screening threshold. Inspect the transition in motion. The gate checks every planted world anchor, projected gap, actual silhouette against the horse-free pass, lateral drift and compression through each complete stance. At least one supporting sole must read every supported frame. A single unclear edge per stance requires visual inspection. Review every hoof and every transition even if the measured sample passes.

The blind action, director finding and art action note each require `grounding` with `placement`, `load`, `release` and `occlusion` each judged `clear`, `uncertain` or `fail`, plus `grounding_defects` listing every concern. The director records `stance` as one measured [hoof, landing, compression, last support] tuple. Preserve the original verdict. Any defect or uncertainty anywhere in the review overrides a general pass. Rebuild and use a fresh viewer.

## Parallax coverage

For a side-view layered scene, bind `art.parallax_plan` and `art.parallax` to the source plan and Forge report. The bridge adds `source_plan` (relative to the report) and `source_plan_sha256` to the genuine report. Keep image paths relative to the plan and bind the same images to the corresponding inventory IDs in draw order. The gate replays the pinned validator and checks every declared aspect plus 4:3 using the expand policy. Sky, repeated and near/foreground layers must retain canvas coverage. Extend the actual images and transforms when coverage fails.

Record `camera.parallax` with `viewport`, `camera` and ordered `layers`. The camera object contains the plan's `x`, `y`, `zoom` intervals and `pivot`. Each layer records `id`, `scale`, `offset`, `anchor_px`, `scroll_factor` and `repeat`, using the effective values drawn by the runtime. Each camera sample records `parallax_camera` as [x,y,zoom] and `parallax_bounds` keyed by layer ID with the full transformed canvas rectangle [left,top,right,bottom] in screen pixels. Capture at least three samples and show camera movement when the envelope varies. Use the same transform for the actual draw and its measurements.
