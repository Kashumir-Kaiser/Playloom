# Background projection evidence

For 2.5D and 3D mesh worlds, record finite scenery in world coordinates. A distant castle, trees, cliffs, or terrain are finite landmarks even if drawn as camera-facing sprites. An infinite sky may use a solid color or a directional environment. HD-2D uses the separate layered-scene evidence in its profile.

## Camera evidence

Add `backdrop` to the camera JSON. Each main sample also records `basis` and `landmark_px`, plus `sky_px` for a directional sky. Coordinates use world +Y up and pixel origin at the top left. The basis contains unit vectors for camera right, up, and forward, with right × up pointing opposite forward. Pitch magnitude must agree with the forward vector's elevation within one degree.

Each landmark ID must identify a distinct visible finite asset in the art inventory. Its position is a fixed world-space anchor on the asset. Its radius is the world-space radius of a camera-facing diagnostic probe centered on that anchor. Record the observed center and diameter of this probe in pixels as `[x,y,diameter]`. The probe measures projection scale, and is not the asset's bounding box. Record the observations from a diagnostic render of the actual scene. Use the same camera, viewport and projection as the clip.

Perspective uses the camera's vertical FOV. Orthographic uses the full visible world height in `ortho_height`. For directional sky, `direction` is a fixed unit world direction toward a recognizable sky feature. Its observed `sky_px` depends only on camera orientation. Orthographic directional skies also specify the virtual sky camera's `vertical_fov_deg`. Use `solid` only for an actually uniform sky and `none` when no sky is visible.

Use at least two visible landmarks at different depths. A landmark that leaves the shot or passes behind geometry may be omitted from that row's `landmark_px` only if listed in `hidden_landmarks` as `offscreen` or `occluded`. Verify the blocker visually. Show every tracked object at least once in the submitted clip. Use the same two visible probes for the translation measurement. Include a camera translation at fixed orientation that moves both probes at least 12 pixels. Perspective must show different motion at different depths. Orthographic translation can move both by the same amount. Directional sky also needs a camera turn that moves its feature at least five pixels. If the gameplay camera cannot perform these moves, add rows with the same projection and observations to `backdrop.diagnostic`. These are additional diagnostic renders and need not be part of the gameplay clip. Each row uses `camera`, `basis`, `landmark_px` and, for directional sky, `sky_px`. Include pitch if available.

## Example

This is a camera JSON excerpt for a perspective world with an 800 by 400 viewport. It illustrates the projection fields. Add the normal camera, actor, geometry and frame evidence required by the main gate. The last diagnostic row turns the camera to show sky rotation.

```json
{
  "format": "3d", "projection": "perspective", "vertical_fov_deg": 90,
  "samples": [
    {"frame": 0,"camera": [0,0,0],"pitch_deg": 0,"basis": {"right": [1,0,0],"up": [0,1,0],"forward": [0,0,-1]},"landmark_px": {"gate": [360,200,20],"castle": [440.0,200,6.666666666666667]},"sky_px": [400,200]},
    {"frame": 1,"camera": [1,0,0],"pitch_deg": 0,"basis": {"right": [1,0,0],"up": [0,1,0],"forward": [0,0,-1]},"landmark_px": {"gate": [340,200,20],"castle": [433.3333333333333,200,6.666666666666667]},"sky_px": [400,200]},
    {"frame": 2,"camera": [2,0,0],"pitch_deg": 0,"basis": {"right": [1,0,0],"up": [0,1,0],"forward": [0,0,-1]},"landmark_px": {"gate": [320,200,20],"castle": [426.6666666666667,200,6.666666666666667]},"sky_px": [400,200]}
  ],
  "backdrop": {
    "viewport_px": [800,400],
    "sky": {"mode": "directional","direction": [0,0,-1],"vertical_fov_deg": 90},
    "landmarks": [{"id": "gate","position": [-2,0,-10],"radius": 0.5},{"id": "castle","position": [6,0,-30],"radius": 0.5}],
    "diagnostic": [
    {"frame": 0,"camera": [0,0,0],"pitch_deg": 0,"basis": {"right": [0.9950041652780258,0,0.09983341664682815],"up": [0,1,0],"forward": [0.09983341664682815,0,-0.9950041652780258]},"landmark_px": {"gate": [338.7030231688738,200,20.512031968277793],"castle": [419.5409388446656,200,6.568333145541849]},"sky_px": [379.9330655829099,200]}
  ]
  }
}
```

## Review

Inspect the clip and diagnostic renders together. Check that anchors belong to the named assets, that the probes track those assets, and that the foreground and middle distance remain attached to the world during movement. Check sky rotation and translation separately. A uniform sky should have no directional detail. Review the scene's occlusion, contact and perspective, including any camera-facing sprites.

The validator checks projection, scale, pose, depth and motion against the recorded observations. It cannot establish that the observations came from the clip, that the probes were rendered with the named assets, or that a declared uniform sky is actually uniform. The independent visual review must check these points against the render and source scene. Synthetic coordinates alone are insufficient.
