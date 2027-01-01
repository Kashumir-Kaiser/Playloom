# Rendering acceptance

Check the rendered sequence at its actual display size. Match the agreed art reference, color hierarchy, shape language, material detail and lighting. A moving camera on a still image, recolored mockup, floating actor or primitive stand-in fails. A deliberately simple style still needs recognizable silhouettes, coherent composition and resolved motion.

## 2D and illustrated layers

- Use Forge for sprites and raster scenery. Verify transparent edges, palette, pivots and consistent character landmarks. For pixel work choose a logical grid, snap camera and anchors, then use integer nearest sampling. Resolve different pixel densities.
- On a side view, maintain a level travel plane and profile silhouette. Overhead art must show compatible roof, floor and foot placement. Check a foreground crossing and constant object size at depth.
- Drive cadence by traveled distance. Inspect contact, passing, flight, landing, opposite lead, idle transitions and the loop seam. A planted foot must remain fixed relative to its support. Check every direction and the impact frame.

## 2.5D

- [Relight the actor and set](spatial.md) together. Model close solid props and check their depth and contact. Match stride to distance through the stop.

- Place Forge sprites in real scene coordinates. Build traversable mesh terrain with elevation, a near occluder and a distant marker. Test depth order both ways. Bind feet to the surface, match shadows and align sprite facing to the path.
- Show a camera move or traversal past a foreground obstruction. Inspect billboard rotation, near-plane clipping, shimmer, texture density, color and fog against the sprite. A flat backdrop plus scrolling layers fails this format.

## HD-2D

Use a fully 2D orthographic world for this option. Compose a crisp pixel hero, walkable surface and scenery on a common logical grid. Establish distance with overlapping forms, value separation, atmosphere and optional parallax. Avoid perspective meshes, lens blur requirements and indiscriminate bloom.

Anchor the sprite to its support. Make one local source affect the hero and a nearby textured surface with a consistent direction and color. Mask the light behind intervening objects. Preserve visible pixel clusters in the highlights. Capture a separate playable clip and [matched 2D light samples](lighting-2d.md). A vignette, halo or whole-screen tint alone fails.

## Backgrounds in mesh worlds

Plan foreground framing, playable ground, distant terrain and sky from the intended camera. Set the horizon, depth range and light direction before building props. Extend terrain beyond the path. Ground architecture, tree roots and supports with visible contact and occlusion. At waterlines show the depth cut, reflected light or disturbance appropriate to the style. Match texture detail and shading at terrain seams.

Reserve the sky for effectively infinite features. Give nearby framing trees and columns world positions. A distant painted ridge can sit on a world-space card or proxy mesh if its parallax, coverage and haze hold through the camera range. Avoid a screen-sized painting containing both foreground and infinity. Thin silhouettes and reduce contrast with distance. Keep sunlight, fog color and sky direction consistent. Depth-test world effects.

Run the [background checks](background.md) for both 2.5D and 3D. Inspect a lateral move, a turn and a crossing. Reject frame-locked finite scenery, holes at the edges, incorrect horizon shifts and effects drawn through solid objects.

## 3D and voxel

- [Measure the model, foot plants, action and foliage](spatial.md) in the chosen treatment. Low-poly needs an explicit user request. Inspect the full environment for accidental faceting.

- Use authored meshes or purpose-built engine geometry. Verify silhouette from rear, side and gameplay angles, scale, normals, UVs, material contrast, lights, depth test, collision and pivots. Check rig deformation, limb timing, foot planting and interaction reach. Show the cause of a remote effect.
- Use a static mesh and a moving modeled subject. Inspect near and far silhouettes, depth occlusion and camera clearance during traversal. Check voxel grid scale, seams and readable faces. For pixel-styled 3D, design color ramps, edge treatment and texture clusters across the scene. Downsampling alone seldom matches an illustrated reference.

## Other projections and interfaces

- True isometric uses parallel projection with 45° diagonal yaw and roughly 35.26° elevation. Register dimetric artwork as oblique. Check parallel axes and stable scale. For first person track the eye origin. For third person check separation and a clear sightline. For XR verify both eyes, head tracking, comfort and scale on target hardware.
- Vector and UI-only work needs source artwork, licensed type, clear focus, contrast, safe areas and visible input response. Use a screen-space replay and log the cursor or focus position. Inspect actual small and large displays. A static menu screenshot fails.
- Unrecognized formats require a documented geometry mapping, measurable probes and tests before presentation. Never relabel unsupported work to pass.
