# One visual standard

## Before splitting work

Lock the [interface study and interactions](interface.md) before rendering.

Choose a representative view that shows the actor touching the ground, a prop, midground and distance together. Inspect it at playing size and as a thumbnail. For a menu, use a complete screen. Keep a stable master for each character and material. Give every builder the same image, style book and interaction. Include them when prompting Forge, making models, painting backgrounds or authoring shaders, particles and UI.

Build the smallest complete section first. Put the hero beside a door or other scale reference. Place a prop across their path. Match the outline width, texel or pixel density, shape motifs, shadow direction and material response. Check it in light and shade, in motion and at rest. Expand only after that section works.

## Style book

Store the approved image and a JSON file such as `look.json` under the evidence root. The example describes a single scene. Use a real SHA-256 for the image. Name the book in every brief. Registration pins the exact file and image. Change only the art treatment during an art comparison and retain the same `design` text.

```json
{
  "style":"pixel",
  "spatial":{"motion":"biped","takes":{"ford":{"hero":"hero","actors":{
    "hero":{"motion":"biped","assembly":{
      "contour":"Cropped cape above the tall boots","layers":"Bronze pin secures the left fold",
      "joints":"Boot cuff overlaps the shin wrap","parts":{"pin":"chest","buckle":"foot"}
    },"actions":[
      {"id":"approach","kind":"walk","reference":"Ford rehearsal, four footfalls then a stop."},
      {"id":"ring","kind":"reach","side":0,"target":"bell","reference":"Ford rehearsal, right hand contacts the bell and releases."}
    ]}
  }}}},
  "key":"look.png",
  "key_sha256":"replace with the image digest",
  "design":"A red-cloaked courier crosses a snowy ford to light a bell.",
  "palette":{"light":"#FBD797","shadow":"#28334B","accent":"#DE4539"},
  "scale":"A doorway is one and a half couriers tall.",
  "edges":"Use a one-pixel indigo contour at the hero's scale. Soften distant edges.",
  "materials":"Snow breaks in blue steps. Wet stone picks up thin warm reflections.",
  "lighting":"Amber light from upper left. Cool fill and short lower-right shadows.",
  "depth":"Dark framing branches, clear middle values on the path, pale far ridge.",
  "interface":{"none":"This ford study shows the bell ringing in the world without overlays."},
  "ui_fx":"Repeat the bell motif. Reserve red for the cloak and small action marks."
}
```

Treat swatches as value and color roles. Let distance, surface and light modify them. Keep the same style book when changing view or format. Record how a pixel cluster translates to a mesh texture or how the scene changes at night. Reopen the art decision before replacing the standard. In production copy the chosen `style_sha256` to the QA registry. If the project already has an approved look, use that book's digest.

Add the [per-format Forge plan](forge.md) before registering a 2D, HD-2D, 2.5D or textured 3D view. For every actor, add [action evidence](actions.md). For a 2.5D or 3D option, include the [spatial targets](spatial.md) in the same book before registration.

## Inventory and observations

In the art file give each visible asset or repeated family a short ID. Split the spark, pedestal, foliage, HUD and character even if one script draws them all. Group animation frames and identical instances. Cover every file in `assets`, the build and any geometry source. A source can occur in several groups. Use roles `actor`, `surface`, `prop`, `scenery`, `sky`, `fx` and `ui`. World scenes need a character, supporting surface and surrounding scenery. An entirely free-floating take may omit the supporting surface. Standalone screens need UI. For HD-2D add the actual integer draw layer to each group, ordered back to front.

```json
{
  "inventory":{
    "courier":{"role":"actor","sources":["A/run.png","A/game.js"],"layer":2},
    "ford":{"role":"surface","sources":["A/world.png"],"layer":1},
    "ridge":{"role":"scenery","sources":["A/world.png"],"layer":0},
    "bell":{"role":"prop","sources":["A/game.js"],"layer":2},
    "sparks":{"role":"fx","sources":["A/game.js"],"layer":3},
    "prompt":{"role":"ui","sources":["A/game.html"],"layer":4}
  }
}
```

Log visible IDs under `draws` in each camera sample. Use the clipped screen bounds of a representative visible instance, normalized to [0,1] in top-left x, y, width, height order. For example, `"draws":{"courier":[0.2,0.35,0.08,0.22],"ford":[0,0.55,1,0.45],"ridge":[0,0,1,0.4]}`. Sample again when the other objects appear. The board uses those bounds over frames decoded from the actual clip. Compare the board with the renderer and asset list. Omitted draws, a catch-all entry for a whole scene or boxes that miss their objects fail inspection.

In `review.json`, retain the independent `first_read` with `light_and_scale`, `weakest_join` and an array of `mismatches`. A mismatch blocks the take. Keep the original failed review. After revealing the brief, add one entry per ID under `assets`. Give a sampled frame where the object is visible, `fit` of `pass` or `fail`, and two distinct observations. The bell entry below illustrates the format.

```json
{"bell":{"frame":60,"fit":"pass","appearance":"The bell lip repeats the roof's two-step brass highlight.","integration":"The bracket overlaps the post and casts a short shadow down its right edge."}}
```

## What fails

- **Scale or finish changes at a join.** Compare the hero, props and ground at the same distance. Look for vector edges against textured stone, inconsistent cluster sizes, halos or different shadow colors.
- **No shared surface.** Pause on footfall, shorelines, supports and door thresholds. Look for gaps, sliding feet, missing water masks, shadows moving with the camera or pasted reflections.
- **Lighting stops at an asset boundary.** Trace one source onto the hero, a ground patch and the prop. Check occluders and nearby receivers before and after an effect. Glows must respect the scene's depth.
- **The wrong thing draws attention.** Squint at the frame. Preserve the route and interactable across the darkest and brightest poses. Reduce background contrast, detail or motion where it competes. Check interface type, icons, effects and outlines alongside the world.

## Production references

- [Valve, GameFest 2008](https://cdn.akamai.steamstatic.com/apps/valve/2008/GameFest08_ArtInSource.pdf) shows model sheets, silhouettes and color swatches for a shared visual vocabulary.
- [Riot's environment artists](https://playvalorant.com/en-us/news/dev/the-art-of-valorant-map-environments/) describe setting direction early and testing visual noise from the player's viewpoint.
- [Square Enix and Acquire](https://www.unrealengine.com/developer-interviews/octopath-traveler-ii-builds-a-bigger-bolder-world-in-its-stunning-hd-2d-style) discuss lighting pixel characters and backgrounds together. Their renderer used a 3D environment. Playloom's HD-2D option here uses layered 2D.
- [Godot 2D lights and shadows](https://docs.godotengine.org/en/stable/tutorials/2d/2d_lights_and_shadows.html) and [2D parallax](https://docs.godotengine.org/en/stable/tutorials/2d/2d_parallax.html) cover local illumination, occlusion and depth in flat scenes.
- [LearnOpenGL skyboxes](https://learnopengl.com/Advanced-OpenGL/Cubemaps) and [Epic's aerial perspective guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/sky-atmosphere-component-in-unreal-engine) cover camera-relative sky rendering and separation of distant terrain.
