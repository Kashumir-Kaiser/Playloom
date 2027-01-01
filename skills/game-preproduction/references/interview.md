# Running discovery

Use Python 3 and a writable planning directory. Keep one ledger per project. In these Bash examples, set G to the absolute path to scripts/plan_gate.py and L to the project's planning/decisions.json. Paths for evidence, clips and the plan are relative to the ledger directory. The manifest argument itself is a normal shell path.

## Start or resume

```sh
python3 "$G" init "$L"                 # new project only
python3 "$G" prefill "$L" genre "Survival" --source "message:survival game" --why "Genre supplied"
python3 "$G" next "$L"                 # resume before every turn
```

Read only the last action after importing known requirements. A brief giving only a genre gets one concept question, followed by one core-loop question if still needed. Save a supplied loop immediately. A volunteered art preference is independent of geometry. Never infer that a turn-based example commits the project to turn-based combat.

Each phase must clear before the next. scripts/phases.py defines the order and dependency edges. The runner checks prerequisites, evidence, selection receipts and applicable branches on every turn. A nonzero exit blocks advancement. Inspect the error and repair it instead of asking a later question.

| Action | Next operation |
|---|---|
| ask | Ask only the returned question. Wait for the answer. For interactive alternatives use options first. |
| plan_demos | Register all IDs before any selection prompt. |
| capture_demos | Generate, review and verify each clip. Retry failures with fresh workers. |
| show_and_ask | Show every verified option and ask one selection question. Record only after the user replies. |
| select_delegated | Present verified comparisons and select according to the explicit criterion. |
| research | Investigate, compare and document the decision. Do not paste the internal task as a user questionnaire. |
| exclude | Record the excluded branch with --na if resuming older data. New offline/local choices handle it automatically. |
| repair | Restore missing evidence or reopen the affected decision. Resolve contradictions before advancing. |
| request_approval | Inspect the complete plan with the user and request approval. |
| approved | Verify the exact plan and check separately for permission to implement. |

## Decisions and depth

Use catalog IDs exactly. The early IDs in sequence are `idea`, `genre`, `core_loop`, `visual_dimension`, `art_direction`, `camera`, `platforms`, `distribution`, `network`, applicable online decisions, `hardware`, `budgets` and `controls`. Art style is `art_direction`. A friend’s class is a narrative note, never evidence for the entire combat system.

Use one primary question per catalog ID. Do not break a single topic into a series of optional questions. For example, the progression step resolves the progression model. Put class names, EXP tables and exact slot costs in the design backlog until coverage is complete. If a user supplies many details, preserve them. Confirm only the unresolved part. Never mark a conflict resolved to avoid a necessary clarification.

```sh
python3 "$G" record "$L" idea "A forest ranger survives the winter" --source "message:hero premise" --why "User premise"
python3 "$G" record "$L" core_loop "Explore, gather supplies and return to camp" --source "message:loop" --why "Repeated activity"
```

Use `record` for the current ID only. `prefill` imports an **existing explicit requirement** from a message or project document, never a recommendation, placeholder or response to an early question. Quote its provenance with message: or project:. No prefill during a registered comparison. A known answer can arrive before its prerequisites but cannot clear their gates.

For explicit category delegation use e.g. `delegate "$L" architecture --source "message:choose the stack for me" --why "Minimize cold start under the approved memory budget"`. Delegation schedules work instead of marking decisions complete. Still record the chosen value, reasoning and evidence. For technical items use one or more `--evidence measurements.json` arguments. Without delegation ground choices in verified facts or existing constraints. Ask for authorization if a preference is needed. Record N/A only with a reason for optional topics, e.g. `record "$L" economy --na --source "message:no resources" --why "No inventory or currency"`.

Use the returned `allowed_values` for network. Map “offline single player” to `offline` and preserve the original wording in the source. The other modes are `local` (same device), `lan`, `p2p`, `dedicated` and `hybrid`. If the user only says “online”, resolve the connection model before recording it. Never guess a host type from player count.

## Demo batches

Prepare the [registered briefs and art files](../../game-visuals/references/evidence.md). Include a shared [style book](../../game-visuals/references/scene.md) and reference image. The CLI pins them before capture. Copy each registered brief into its art file. Reopen older comparisons that lack these records.

```sh
python3 "$G" options "$L" visual_dimension A B C D --brief planning/briefs.json
# Run a separate fresh Luna 6.0 session for each registered ID.
python3 "$G" present "$L" visual_dimension planning/geometry.json
# Show every clip only on success. Wait for a real answer before recording.
python3 "$G" record "$L" visual_dimension "2.5D sprites in a modeled world" --choice B --source "message:pick B" --why "User selected B"
```

Minimal manifest shape (illustrative placeholders only). Keep the richer runtime evidence described in evidence-contract.md alongside it.

```json
{
  "axis": "visual_dimension",
  "options": [
    {"id":"A","kind":"2D","model":"gpt-6-luna","run_id":"first","clip":"A/demo.mp4","art":"A/art.json"},
    {"id":"B","kind":"2.5D","model":"gpt-6-luna","run_id":"second","clip":"B/demo.mp4","art":"B/art.json"},
    {"id":"C","kind":"3D","model":"gpt-6-luna","run_id":"third","clip":"C/demo.mp4","art":"C/art.json"},
    {"id":"D","kind":"HD-2D","model":"gpt-6-luna","run_id":"fourth","clip":"D/demo.mp4","art":"D/art.json"}
  ]
}
```

Use actual host run IDs. For other axes, kind describes the distinct choice, e.g. hand-drawn or pixel art. Register 2D, 2.5D, HD-2D and 3D separately when applicable. A pixel RPG brief includes both 2.5D and HD-2D by default. Supply `--scope-source "message:only compare 2D and 3D"` on `options` only for a real user or project constraint. If the user has already fixed the rendering approach, prefill it directly. Isometric projection belongs to camera. Never use minor variations in scene, palette or labels as proof of different geometry. FFprobe and FFmpeg verify video duration, decoding and visible motion. Hashes bind footage, camera samples, references, source, runtime assets, Forge outputs and independent inspection. Humans must verify the source, actual model, matching interaction, genuine geometry, separate profiling and delivery to the user. A CLI cannot see chat messages.

Full 3D triggers the `art_direction` style clarification immediately unless the user already supplied a style. Record a concrete answer. If the user asks for options or is unsure, use `options` for verified style comparisons, then `present` and `record` the selected ID. Never infer low-poly from 3D, retro or pixel art. When a comparison includes a user-requested low-poly look, pass `--low-poly-source "message:Please include low-poly"` with the actual request. The runner attaches the evidence to the briefs. Do not add that field manually.

## Changes and approval

Use `reopen "$L" platforms --why "Changed target device"` then record the replacement when current. Previous rows and affected comparisons go to history. Reopen unrelated rows only when their assumptions changed too. Use `next` to resume. Never edit the generated JSON in place. Keep backups. Existing v1 ledgers can be read directly. Audit old records for unsupported guesses and reopen them before continuing. They gain an edit-detection digest on the first write.

```sh
python3 "$G" check "$L"
python3 "$G" approve "$L" plan.md --source "message:explicit approval of this exact plan"
python3 "$G" check "$L" --require-approval
```

The plan must exist under the planning directory. Approval binds to the plan bytes. Changed decisions or a changed plan require fresh review. Keep implementation permission separate. Never authorize production from a structural pass.
