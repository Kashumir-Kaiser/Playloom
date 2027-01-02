# Design interfaces with the game

Before building, draw one complete gameplay frame and one interaction in the game's art direction. Pick a detail the player can trace to the world. Make it do a job. A notched scabbard could show remaining charges. A subway map could organize destinations. Match line weight, type, light, spacing and motion. Minimal, technical and diegetic treatments are valid when the setting and controls support them.

Try replacing the interface with a stock dashboard. If only the tint, crest, names or background would change, redesign the information layout and interaction. Inspect the busiest and quietest scenes, damage, depletion, long text, selection, disabled states and recovery wherever applicable. Keep cues readable without color alone.

## Lock the study

In the style book, add `interface` alongside `ui_fx`. Identify every HUD, menu and standalone screen. A deliberately clear scene uses only `{"none":"<specific design reason>"}`, no UI group or UI proof, and an independently empty first read. Screen work cannot opt out.

```json
{
  "world_motif": "The bell at the ford has a cracked brass lip.",
  "materials": "Dark iron stems hold the hammered brass reeds.",
  "typography": "Carved, square numbers match the ferry marker.",
  "hierarchy": "Reeds above the waterline leave the landing clear.",
  "swatches": ["light", "shadow"],
  "inset": 4,
  "surfaces": {
    "breath": {
      "kind": "hud", "group": "bell",
      "purpose": "Count the breaths left before the crossing.",
      "response": "Each dive silences a brass reed from the right.",
      "states": ["full", "diving", "empty", "recovered"],
      "detail": "study/bell-lip.png", "sha256": "<digest>"
    }
  }
}
```

Use `hud` for gameplay, `screen` for a primary interface and `menu` for a secondary interaction. Name the runtime inventory group with role `ui`. Include the approved RGBA detail crop in art references and approval hashes. Use a visible, stable part of the control in output pixels at each tested size. Register each imported illustration inside the format’s Forge `jobs` table. The study locks before implementation. Keep the scene key separate. Follow normal source checks for imported art.

## Record actual play

Set art `interface` to a proof JSON path. Map every surface ID to a list of views. Each has `clip` and ordered `samples`. Record the native view, 4:3 and every target viewport. Use the actual native presentation for HUDs and primary screens. For a secondary menu record navigation in the same build, including a visible focus change. Replay the locked inputs. Compare the raw input log to the effects in the build.

A sample looks like this.

```json
{
  "state": "diving", "input": "hold Dive", "frame": 42,
  "under": "play/42-scene.png", "layer": "play/42-ui.png",
  "detail": [12, 16, 14, 18], "action": [278, 134, 160, 220],
  "content": {"reeds": [10, 10, 107, 34], "depth": [132, 10, 50, 30]},
  "feedback": "reeds"
}
```

Export the full scene underneath and the straight-alpha RGBA interface before compositing. Give pixel rectangles as x, y, width, height. Cover the actual readouts, controls and prompts separately from decorative bleed. For HUDs give the protected action area. Include presentation samples in camera draws. Track one stable feedback region through a state sequence, including moving indicators inside it. Record each state's trigger, even when it is a held input. The gate checks the approved detail, palette, spacing, protected area, composite against decoded footage, and visible response in the same pixels. The checker also compares overlapping six-pixel squares within each control, including its edges. A stale digit or changed marker can otherwise vanish in a panel average. The playback check requires at least eight local pixel pairs with 4.5:1 luminance contrast in the active readout, using the standard-text target from [Xbox Accessibility Guideline 102](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/102). This catches flat controls. Inspect each glyph, prompt and focus change separately at playing size.

## Blind and informed review

First give the reviewer only the unlabeled recording, then the uncoached controls and secondary interaction. Preserve their own words before revealing the study. Under `first_read.interface` record each surface's `theme`, `purpose`, `readout`, `feedback` and boolean `interchangeable`. Map observations to IDs after the blind pass. A generic result blocks release even if perfectly readable.

After reveal, supply `notes.interface` and `interface.<id>` with concrete `world_link`, `type_and_edges`, `hierarchy`, `legibility` and `interaction` findings. Include the reviewed `states` and `sizes` in proof order and list `defects`. Inspect every state at playing size. Repair any mismatch, capture again and obtain a fresh review. Production also requires [independent player evidence](../../game-production/references/qa-receipts.md).
