# Code-drawn art

Use code art only on explicit request or after Forge finds no media route. For a request, preserve the affirmative request excerpt (for example, “Use code-drawn art”) and register the project-relative `request` file and `request_sha256` in the style book. Otherwise the gate checks the doctor and reruns the non-generating resolver. Only a real no-route result with exit 3 qualifies. Never use skipped generation, refusal, a failed call or an unapproved budget as a substitute.

Use native Forge example specs under `skills/codeart2d/examples`. The job's `disclosure` and the delivery must say “code-drawn, no image model”. Each job rebuilds in a clean directory with strict QC. The inputs below are project-relative files unless noted.

| Kind | Job fields and checks |
| --- | --- |
| pixels | `spec`. For animation include the variant's `clips` such as `green/clips.json`. |
| svg | `svg` and `palette`. Crisp portable SVG at zoom 4. |
| rig | `rig` SVG and `anim` JSON. Inspect planted feet, contacts and joint covers. |
| fx | `spec`. Rebuild clips and verify the generated JavaScript runtime with Node. |
| tiles | `material-spec`. Inspect the seam and random-map comparisons. |
| layout | `spec`, `material-spec` and the rebuilt `tileset` filename. A playable level also needs the map job. |
| parallax | `spec`. Validate the camera sweep and inspect the rendered planes. |
| ambient | `plate` with its registered route and media record, plus effect `spec`. Compare the loop and unchanged regions. |

For clips, register the `action` in the plan and job. Include `playback` with one `{"file":"runtime/step.png","duration_ms":100}` per displayed frame, including repeats. List each file once in imports. Ambient loops use the same playback array. Inspect previews at both native and game size. Keep code art out of painted HD-2D plates.
