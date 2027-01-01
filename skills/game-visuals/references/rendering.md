# Rendering acceptance

Check the rendered sequence at its actual display size. Match the agreed art reference, color hierarchy, shape language, material detail and lighting. A moving camera on a still image, recolored mockup, floating actor or primitive stand-in fails. A deliberately simple style still needs recognizable silhouettes, coherent composition and resolved motion.

## 2D and illustrated layers

- Use Forge for sprites and raster scenery. Verify transparent edges, palette, pivots and consistent character landmarks. For pixel work choose a logical grid, snap camera and anchors, then use integer nearest sampling. Resolve different pixel densities.
- On a side view, maintain a level travel plane and profile silhouette. Overhead art must show compatible roof, floor and foot placement. Check a foreground crossing and constant object size at depth.
- Drive cadence by traveled distance. Inspect contact, passing, flight, landing, opposite lead, idle transitions and the loop seam. A planted foot must remain fixed relative to its support. Check every direction and the impact frame.

## 2.5D

- Place Forge sprites in real scene coordinates. Build traversable mesh terrain with elevation, a near occluder and a distant marker. Test depth order both ways. Bind feet to the surface, match shadows and align sprite facing to the path.
- Show a camera move or traversal past a foreground obstruction. Inspect billboard rotation, near-plane clipping, shimmer, texture density, color and fog against the sprite. A flat backdrop plus scrolling layers fails this format.

## HD-2D

HD-2D is a distinct visual treatment. Its scene can share the sprite and mesh geometry of a 2.5D game. Playloom requires a separate rendering pass, clip and independent verdict.

- Stage a sharply sampled pixel character in a textured, dimensional set. Keep the character and interaction plane in focus. Show nearer occluders and softer distant depth as the camera moves. Check the sprite silhouette against both light and shade.
- Show light reaching nearby surfaces, a grounded shadow and an emissive object that changes the scene through player input. Keep highlights legible and bloom localized. A uniform blur or screen tint fails.
- At the same sampled frame, replay the same camera, input, animation and geometry with the lighting and focus effects on and off. Confirm the visible difference in the [evidence](evidence.md#hd-2d-evidence). An effects-off diagnostic is never a second playable option.
- Have the reviewer identify HD-2D from the clip alone and independently describe pixel clarity, illumination and depth separation. Reject a generic hybrid render with an HD-2D label.

## 3D and voxel

- Use authored meshes or purpose-built engine geometry. Verify silhouette from rear, side and gameplay angles, scale, normals, UVs, material contrast, lights, depth test, collision and pivots. Check rig deformation, limb timing, foot planting and interaction reach. Show the cause of a remote effect.
- Use a static mesh and a moving modeled subject. Inspect near and far silhouettes, depth occlusion and camera clearance during traversal. Check voxel grid scale, seams and readable faces. For pixel-styled 3D, design color ramps, edge treatment and texture clusters across the scene. Downsampling alone seldom matches an illustrated reference.

## Other projections and interfaces

- True isometric uses parallel projection with 45° diagonal yaw and roughly 35.26° elevation. Register dimetric artwork as oblique. Check parallel axes and stable scale. For first person track the eye origin. For third person check separation and a clear sightline. For XR verify both eyes, head tracking, comfort and scale on target hardware.
- Vector and UI-only work needs source artwork, licensed type, clear focus, contrast, safe areas and visible input response. Use a screen-space replay and log the cursor or focus position. Inspect actual small and large displays. A static menu screenshot fails.
- Unrecognized formats require a documented geometry mapping, measurable probes and tests before presentation. Never relabel unsupported work to pass.
