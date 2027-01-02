# QA registry and evidence contract

Copy [qa-registry-template.json](../assets/qa-registry-template.json) into a disposable frozen candidate root alongside the production sources, build, fixtures and evidence. Use schema version 2 and [the approved execution policy](verification.md). Track every named deliverable at the time it is planned. `expected_deliverables` must match the current feature/asset inventory, including new features, individual independently approved assets, UI and HUD. The parent updates both from the approved work; no deleting expected entries to pass the gate. Dependencies use deliverable IDs. A digest is the SHA-256 of the exact immutable artifact or manifest covering its constituent files; a source revision alone cannot replace it.

Set the registry’s `style_sha256` to the approved [style book](../../game-visuals/references/scene.md) digest from discovery or the approved project record. Changing that standard requires approval and fresh inspections. Every feature, visual asset, animation, UI or HUD row requires an `art` path to a [production art file](../../game-visuals/references/evidence.md). Use `technical` for work without a visible surface. The creator, independent art reviewer and blind player must be separate. Keep art reports away from blind players.

For each `animation` deliverable, set `action_id` to one exact actor action ID from the [motion evidence](../../game-visuals/references/runtime.md#movement), such as `owl-dive`. The production inspection must include that ID in `quality.actions` for this build. A UI-only clip or a different action cannot satisfy the row. Give each animation its own ID across all actors and use it in the approved test and runtime cases.

## HUD and UI review

For every `hud` or `ui` row, add `ui_design_review` to the row and `ui_player_evidence` to the latest attempt. Both point to JSON files under the registry root. The player supplies the evidence before any design reveal. Freeze it and the player report before the informed reviewer evaluates the design. Keep the design review private until the blind session ends.

Register every surface seen in any art inspection, including feature recordings. Set `surface_id` on the row and in the approved execution policy to the exact `quality.interface` ID. A HUD row requires kind `hud`, and a UI row requires `menu` or `screen`. One review covers repeated appearances of the same ID, kind and approved world. Use separate IDs for independently accepted surfaces. The world reference must match that surface’s `world_sha256` and an approved art reference.

The player evidence contains `deliverable_id`, `artifact_sha256`, `reviewer_run_id`, and `player_report_sha256`. Its `first_read` records `elapsed_ms`, `capture`, and specific `scene`, `goal`, `interactive`, `uncertainty`, and `visual_read` observations made before input. Its `steps` array records `elapsed_ms`, `role`, `input`, `before`, `after`, `interpretation`, and `capture` for each actual action. Each capture is an image object with a root-relative `path` and its `sha256`. Captures must decode and have distinct pixels, even when file metadata differs. UI steps must cover `navigate`, `activate`, and `recover`. HUD steps must cover `observe_change` and `alternate` through actual gameplay, including what the changed indicator meant. A failure to discover or operate the interface remains a finding and blocks a pass.

The informed review contains `deliverable_id`, `artifact_sha256`, `style_sha256`, `player_evidence_sha256`, `reviewer`, `status`, `blockers`, and `design_result`. Set `status` to `pass` and `design_result` to `world_specific` only when the observed design supports those conclusions. Bind `world_reference` and `surface_capture` to hashed images or captures using the same path/hash objects. The world reference must match an approved reference digest in the art file. The surface capture must be one of the blind captures. Record these observations as objects with the named fields

| Observation | Fields |
| --- | --- |
| `world_motif` | `world_feature`, `interface_feature`, `relationship` |
| `material_and_form` | `world_material`, `surface_treatment`, `relationship` |
| `layout` | `placement`, `play_reason` |
| `typography` | `type_treatment`, `world_reason`, `legibility` |
| `state_feedback` | `state_change`, `visible_cue`, `meaning` |
| `safe_areas` | `viewport`, `obstruction_check`, `result` |
| `generic_comparison` | `substitute`, `lost_or_changed_cue`, `reason` |

Compare the actual screen with the approved world and style book. Explain how its visual language and placement serve play, and what would be lost if a generic panel or recolored stock HUD replaced it. Legibility alone cannot establish a world-specific design. Familiar controls and conventions can remain when they serve the interaction. Judge the evidence against the approved direction and playable context, including viewport edges, overlays, action visibility and text expansion where relevant. The parent verifies capture authenticity, chronology and the substance of each judgment. JSON validation cannot establish visual quality or truth on its own.

Each row includes

- id, kind (feature, asset, animation, ui, hud, technical), required model ID confirmed from actual host catalog for Luna 6.0 (or explicit approved change stored separately).
- current artifact SHA-256, human/private acceptance evidence, dependency IDs and disposition.
- reviewer attempts chronologically (unique reviewer run ID, actual model, explicit no-history spawn parameters, context mode, contamination flag, artifact digest, status, player report file and screenshot/clip/input trace file). Mark the last attempt passed only after parent compared it against private acceptance and reconciled findings. The raw reviewer report is archived unchanged; separate parent reconciliation included.
- On changes, update current artifact digest when output or dependencies may differ; invalidate all affected rows even if their own source didn't change. Pending is not complete. Keep old attempts as history; last receipt must match current digest and be from a new reviewer. Record a dependency snapshot mapping every direct and transitive dependency ID to its exact reviewed digest.
- Use existing relative evidence files below registry directory; hashes and provenance should be recorded in them. Registry may refer to shared evidence only if file covers the particular row; the parent checks this. The script validates structure, paths, scope, mode, model, current revision and reviewer uniqueness; it cannot determine whether claims are true or screenshot content meets the spec.

If a reviewer cannot use a feature or cannot access the correct runtime, save observation/report, mark blocked or failed, and don't ship. No hidden exception that converts blocked to passed. A changed scope requires a new independently approved policy and full rerun. Preserve failed attempts.

### Concrete shape of a completed registry entry (illustrative)

```json
{
  "id": "HUD-001",
  "art": "private/HUD-001-art.json",
  "kind": "hud",
  "status": "passed",
  "artifact_path": "builds/HUD-001.zip",
  "artifact_sha256": "<64-character actual SHA-256>",
  "acceptance_evidence": "private/HUD-001-acceptance.md",
  "dependencies": [],
  "attempts": [{
    "reviewer_run_id": "<actual unique agent identifier>",
    "actual_model_id": "<verified runtime model identifier>",
    "context_mode": "fresh_no_parent_history",
    "spawn_parameters": {"fork_turns": "none"},
    "contaminated": false,
    "artifact_sha256": "<same actual SHA-256>",
    "dependency_digests": {},
    "observed_real_artifact": true,
    "status": "passed",
    "isolation_evidence": "qa/HUD-001-spawn.json",
    "player_report": "qa/HUD-001-player.md",
    "observation_evidence": "qa/HUD-001-capture.mp4",
    "parent_reconciliation": "private/HUD-001-reconciliation.md"
  }]
}
```

None of those example values constitute actual proof. Store actual files and values. Set the model policy's catalog evidence to a genuine runtime model availability receipt. If required model is unavailable or review not complete, the registry must remain blocked. The checker hashes the actual frozen archive or complete hashed manifest; the latter must be verified against all underlying asset bytes separately.
