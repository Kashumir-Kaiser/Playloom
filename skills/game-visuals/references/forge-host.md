# ChatGPT image results

The coordinator records the actual image tool response before handing files to builders. Keep the original workspace, the tool's returned filename, the SHA-256 of that output and the exact generation prompt together. For an edit, preserve its references. Stop on missing evidence. Never infer authorship from a filename, copy a candidate into the host output folder or invent a thread ID.

For a flat workspace output, make a private JSON object keyed by each returned `exec-<uuid>.png`. Each value contains `prompt` and `sha256`. Use the real workspace parent of `generated_images` and a fresh protected destination.

```sh
export PLAYLOOM_HOST_INDEX=/host/session/index.json
PLAYLOOM_HOST_INDEX_SHA256=$(python3 -B "$S/forge_host.py" "$WORKSPACE" /host/results.json /host/session)
export PLAYLOOM_HOST_INDEX_SHA256
```

Here `S` is the trusted game-visuals scripts directory. The adapter uses the locked Forge artifact reader, fingerprint and atomic publisher. Its adoption method is `chatgpt-workspace`. It records an adoption of a prior tool result, without claiming a provider signature or a new generation. Protect this evidence independently of the build. A local process with write access to both sides is outside this trust model.

Give the builder only the matching per-image directory. Use its generated PNG, job and prompt for the normal `host_image` record. Add the index path and printed SHA-256 to the [supervisor policy](continuation.md). Release checks the original again, including its timestamp and bytes. A missing index, changed prompt or switched receipt fails. The separate thread-folder workflow still uses the upstream CLI.

## Nonuniform prop grids

If a fixed grid cuts through objects, correct the layout before exporting. For an isolated static green-key prop, lock `region` as the four integer boundaries of its cell in the approved RGB master, right and bottom exclusive. Preserve three pixels of clear gutter on every edge. Use the exact lossless crop as the single-cell sheet and the entire original painting as master. Supply the master's host record. Use `--role prop --rows 1 --cols 1 --cycle none --key green`. The checker reconstructs the crop and still reruns strict spill, slice, approval and import checks. This route cannot certify an animated actor.

## Live skinned characters

Use one `skin` job per live actor or animated support. Register `actor`, `groups`, `route` of `host_image` and all ordered `actions`. For actors these must equal the full spatial action list. Recorded frames and painted animation keep their own routes.

1. Approve every original using Forge master_still with the recorded prompt. Bind each original and its media record, every extracted texture and the exact master output inventory. Record extraction settings and independently reproduce the derivatives.
2. In a separate trusted replay of the inspected game, collect the actual loaded texture paths, submitted actor-only RGBA, position, dimensions, world pose, frame number and ordered action markers. Bind the replay to the exact clip, driver, controls, build and every asset. Keep the raw RGBA frames concatenated in order in a gzip archive. Use the [verifier schema](../scripts/forge_skin.py) and [executable example](../scripts/test_forge_skin.py).
3. Pin the independently observed replay digests outside the submission in `PLAYLOOM_SKIN_TRUST` with schema `playloom.skin-trust.v1`, locked Forge `commit` and `entries` containing the SHA-256 values. Set `PLAYLOOM_SKIN_TRUST_SHA256` and pin the same evidence in the supervisor. Reobserve changed builds.
4. Every active frame must match the camera and the replay. The hero spans the full clip. A spawning fox can register inclusive `active_frames` on both rigs. Use absolute footage times for acting and local zero-based physics frames with `first_source_frame`. Timed rigid parts use `assembly.active_frames` keyed by part. Every interval must equal independent observations. Inspect all action, anatomy, contact, attachment, lighting, motion and blind review evidence as usual.
