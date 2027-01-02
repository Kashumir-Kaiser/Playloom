# Acting and inhabited places

Lock `acting` and `settlement` in the style book before art. Keep these decisions fixed across comparison options. The acting check covers every visible actor. Classify the place even when the scene is outside a settlement. Use `{"kind":"none"}` for a scene without an inhabited place. A market, camp, ruin or interior can have its own route and uses without needing a residential district.

## Acting

Register the visible rig landmarks and ordered action phases. Coordinates below are illustrative. Use the actual frame clock. An action can name a `prop` when its ownership continues throughout the action. Register prop owners and transfer intervals explicitly.

```json
{
  "acting":{
    "actors":{
      "courier":{
        "rig":"biped",
        "links":[["hip","neck"],["neck","nose"],["neck","elbow"],["elbow","wrist"]],
        "front":"nose","back":"neck",
        "actions":[
          {"id":"look","kind":"turn","start":0,"peak":12,"end":24,
           "cue":"bell","cue_frame":0,"reference":"Bell rehearsal, 00:02. The head turns toward the bell."}
        ]
      }
    },
    "props":{}
  }
}
```

Use `idle`, `hold`, `gesture`, `turn`, `travel`, `reach`, `strike`, `hop` or `articulation`. For a hold or idle name a `channel` landmark that moves with the breath, mouth or another visible action. Holds need ongoing articulation through the interval. Log the visible deformation or sprite frame key as `pose` in each idle or hold row. Nine consecutive copies of one key fail. The camera and acting evidence must agree on actual world roots and joint transforms. Sprite rectangle corners cannot establish anatomy. A moving effect or camera does not establish an acting pose. Use a hold for sustained meditation. Before a biped goes from a hold to travel, a jump or a strike, show a motivated change of attention. A head turn toward a visible destination works without rotating the whole body. For a turn, show the cue before the turn and settle toward it. For a quadruped use `rig:"quadruped"` and name four persistent `feet`. Travel rows carry `planted` keyed by all four feet and an optional moving `support` world position. Use `other` for a different body plan.

In the art file set `acting` to the bound JSON evidence file. Include `build_sha256`, `clip_sha256` and `replay_sha256`, and these maps.

- `actors` maps each actor to `palette` (visible hex colors) and `frames`. Each frame has `frame`, `root` in video pixels, `world_root` in the camera log's units, `joints` mapping landmark names to pixel pairs, and `world_joints` mapping the same names to XYZ. The front and back landmarks define facing. Keep bone lengths and identities consistent.
- `cues` maps each cue ID to `world` XYZ, `palette` and `points` containing `{frame,point}` in video pixels. Include the cue in the camera sample before the turn.
- `props` maps each attached prop to `palette` and `points` containing `{frame,point}`. In the book, register each prop as `{"owners":[{"actor":"courier","joint":"wrist","start":0,"end":24}]}`. At a handoff, overlap the owners at the shared contact frame.

Sample the actor in camera `draws` at each start, peak, end, intermediate quarter and cue frame. Sample each eight-frame hold window and prop transfer. The checker compares root-relative landmarks, visible art, world facing and prop contact. Keep the normal action, assembly and independent motion reviews as well.

## Route and uses

For a place, set `settlement.kind` to `town`, `village`, `city`, `market`, `camp`, `ruin` or `interior`. Set `scope` to `whole`, `district` or `route` and give a specific `reference`. Map `nodes` to pairs of plan coordinates, `edges` to connected node pairs, and `route` to an ordered list of adjacent nodes. Define `districts` with a `function`, a specific `purpose`, and `nodes`. Functions are residential, commercial, civic, work, transit, market, camp, ruins, interior and mixed.

Define `sites` with `use`, `district` and `node`. Uses are home, shop, stall, gate, civic, work, landmark, shelter, ruin, resident and detail. A detail also names its façade using `on`. Whole towns and cities need homes, shops, daily-use places, landmarks and residents. Place them along a coherent route. For a whole settlement, show at least as many homes as permanent shops and at least as many homes as gates. A concentrated shopping street belongs to a district or market. Include the viewer’s independent reading of the visible extent in `first_read.scope` for every place. A market can consist of trading stalls. A district or route can show only part of a larger town. Record the scope honestly and have the independent reviewer confirm it.

Set art `settlement` to a bound JSON file with the three build, clip and replay digests used above.

- `route` maps each route node to `{frame,point,surface,palette}`. Use video-pixel points on the actual route surface and an inventory ID for `surface`.
- `sites` maps each planned site ID to `{group,source,raw,raw_box,views}`. `source` belongs to the inventory group. For a raster source, `raw` is that source. `raw_box` is the crop in normalized left, top, right, bottom coordinates. For code or geometry, provide an isolated render as `raw`, plus `render_source` matching `source` and a specific `render_method`. Keep the render aligned with the visible view.
- Each view has `frame`, a normalized `box` in x, y, width, height order and `features` mapping functional feature names to positions in the source crop, from 0 to 1. Feature names are listed in `settlement.FEATURES`. The source crop and visible footage must agree. Show each detail on its actual façade in the same frame as its parent.

Repeated façades need at least two visible details on each copy, with different artwork or placement. Repeated landmarks and residents should have distinct silhouettes and uses. Compare raw art and footage, including the positions of doors, windows, counters, signs and goods. Recoloring a repeated building alone does not establish a different function.

Before revealing the brief, record `first_read.place` using the setting categories above, including `none` when applicable. In the independent review, add `settlement` with `kind`, a specific `route` observation and `sites` keyed by site ID. Each site needs `use`, a visible `frame`, `fit:"pass"` and a distinct `observation` describing the functional features. Block an unreadable or falsely labeled façade.
