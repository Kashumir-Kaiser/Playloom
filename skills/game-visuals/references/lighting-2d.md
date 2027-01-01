# Playloom HD-2D lighting evidence

Build the scene from 2D pixel-art layers and sprites. Use nearest sampling at the pixel-art render resolution. Layer ordering, parallax, sprite sorting and painted or dynamically drawn shadows can establish depth. A local light should visibly affect both the character and a separate scene surface. In Godot, 2D lights, light masks, occluders and shadow filtering are available when useful. Choose the implementation that suits the scene.

## Capture

Record the camera samples from the runtime. Log the same scalar `light` for the shared source at each sampled frame. At the chosen frame, capture two lossless PNGs with identical camera, pose, animation time, layer positions and exposure. The on image enables the local source and the off image disables or reduces it. The submitted clip must contain the on state at the specified frame. Keep both PNGs as `effects_on` and `effects_off` in the art record.

Add the following object to the camera data. Values and regions are examples. Use regions that cover visible, textured portions of the hero and a separate illuminated scene surface. Choose a third, unchanged area as the control. Each box is `[x,y,width,height]` in normalized image coordinates, with the origin at the top left. Boxes must be disjoint and span at least 8 × 8 pixels after decoding to 640 × 360. Fit each lit box entirely inside its recorded draw bounds. Keep the emitter outside both regions. Record the integer draw layer for every inventory group with distant scenery behind the actor and supporting surface.

```json
{
  "hd2d": {
    "frame": 60,
    "pixel_sampling": "nearest",
    "light_before": 0.1,
    "light_after": 1.0,
    "regions": {
      "hero": [0.05, 0.2, 0.25, 0.5],
      "receiver": [0.4, 0.2, 0.25, 0.5],
      "control": [0.75, 0.2, 0.2, 0.5]
    }
  }
}
```

The matched frame must be a camera sample with `light` equal to `light_after`. An earlier sample must record `light_before`. Use actual runtime values. The source may illuminate through a 2D light or a deliberately authored, textured lighting pass.

## Inspection

Record separate observations for `pixel_detail`, `lighting` and `layered_scene`. Inspect crisp pixel clusters, the common light direction and color on both surfaces, and coherent layer overlap and contact. Check the unlit comparison and the full motion clip for shimmer and inconsistent lighting.

The gate decodes the clip and both captures at a common size, checks local agreement, and measures textured brightening in the two lit regions and stability in the control. It rejects common cases of global tint and flat additive patches. The measurement is a consistency check, not proof of scene geometry, source identity, pixel sampling or artistic quality. A carefully painted overlay can imitate a light response. Verify runtime lighting and layer setup during review. Very subtle, purely additive or darkening effects may need a different matched frame to meet the gate.
