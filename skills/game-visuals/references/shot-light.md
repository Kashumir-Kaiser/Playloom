# Shot lighting and camera evidence

Use explicit shot boundaries in camera data. Frame numbers are decoded video frame indices. Shot ranges are half open and must cover the entire clip without gaps or overlaps. Use the same frame rate and timeline for alternatives.

In the style book, `cameras` maps each format to its locked `shots`, `camera_lock` and optional `camera_cues`. Register these before capture. Match the same shot boundaries across all options. Put the corresponding `shots` and `camera_lock` in camera data and authorized cues in the art manifest. Keep the format and underlying art style separate.

## Lighting

Every decoded frame has a `light_track` row with `frame`, `center`, `radius` and positive `power`. Capture the actual runtime values. Each paired probe must match its row. A single illuminated cultivation shot cannot establish lighting elsewhere.

For HD-2D and 2.5D, record `art.shot_lights` as a list of entries. Each entry has `shot` matching the shot ID, `hero` and `receiver` matching inventory IDs, and `probes`. The hero must be an actor and the receiver a separate surface or scenery group. Capture at least two distinct camera samples spanning each shot. Each probe has the following fields.

- `frame` is the matching camera sample frame.
- `on` and `off` are paths to lossless stills rendered at the same pose, camera, exposure and animation time. Disable only the local light for the off render. The on render must match the submitted clip.
- `mask` is a lossless grayscale ID render at the same pose. Use 0 for other pixels, 1 for the visible hero, 2 for the receiver and 3 for an unchanged control area outside the light. Capture real visible silhouettes, including occlusion. The gate decodes at 640 × 360 with nearest sampling.
- `light` contains `center: [u,v]`, `radius` and `power` from the runtime. Center uses normalized screen coordinates with a top-left origin. Radius is in image-width units. The source should illuminate both surfaces with spatial falloff.

A source may stay stationary while the actor and receiver move through its falloff. Select samples with measurably different responses. Check the scene and the full clip for light direction, occlusion, material response and stable movement. The image tests check local agreement, unchanged distant pixels, color consistency and measurable falloff. They cannot establish source identity or rule out a carefully painted imitation by themselves.

## Camera

In camera data, `shots` contains entries with `id`, `start`, `end` and `camera_mode` of `locked` or `cue`. The `camera_lock` object contains `yaw_deg`, `pitch_deg` and positive `zoom`. Log `camera_track` at every decoded frame, with `frame`, `position` as a three-number world vector, `yaw_deg`, `pitch_deg`, `zoom` and `world_pose`. Each world pose maps actor IDs to `root` and `joints`, where joints maps named joints to world-space positions. Record at least two joints per actor. For sprites record `pose_ids` on every camera row, keyed by actor, with the actual `atlas` and integer `index` drawn from it. Use the same logical pose identifiers across options and preserve the same input recording. Export world transforms before camera projection.

Locked shots keep the declared orientation and zoom. A cue requires `art.camera_cues[shot_id]` with a `source` identifying the prior user or project authorization, and inclusive two-number ranges for `yaw_deg`, `pitch_deg` and `zoom`. Keep changes within those ranges. Declare cuts explicitly. Do not add automatic orbit or zoom to a locked shot.

Yaw zero faces negative Z, positive yaw turns toward positive X, and positive pitch looks upward. Mesh camera sample bases use right, up and forward vectors without roll. Sample positions and available angles must agree with the frame track. Compare alternatives with `shot_camera.compare` to verify the same world poses at every frame. Review the actual footage for camera intent and ensure the track comes from the runtime.
