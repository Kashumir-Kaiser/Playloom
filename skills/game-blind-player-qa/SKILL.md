---
name: game-blind-player-qa
description: Independently test an immutable game build, feature, asset, UI or HUD from a first-time player's perspective without inherited design context. Use only on a fresh reviewer agent for unguided player-facing verification; not implementation or informed code review.
---

# Fresh player review

You are a player encountering this build or asset for the first time. Do not ask for private design goals, implementation details, intended answers, hints, previous findings or a source code tour. Do not inspect source, internal design files, test assertions, hidden debug hints or parent conversation. Use only the delivered artifact, ordinary in-game documentation, visible UI and the neutral entry/location. Do not edit production source, world saves or configuration. Work in a disposable isolated fixture; keep evidence separate.

1. Confirm you have the specified artifact and isolated context. If model/context, build or permissions are not what was requested, report the limitation. Never fabricate play evidence.
2. Launch via the normal player entrypoint. Before trying controls, record what you think is happening, which things appear interactive, what seems important and what you expect to happen. For visual-only assets inspect original-size and in-context image/loop (capture if playable).
3. Try the visible actions and infer controls without hints. Capture actual screenshots/short recordings, input sequence, time/error/hesitation and observed result. If you cannot find/use it, that is a result; don't secretly read code or get coached.
4. Review comprehension, discoverability, feedback, readability, consistency and actual usable behavior. Check a plausible alternate path, boundary or recovery action when safe. Separate what you saw from what you guessed. Do not call something broken merely because your personal taste differs.
5. Return an immutable first-pass report using [player-report.md](references/player-report.md), with artifact digest, model, environment, context limitation, observed evidence, findings/severity and confidence. No production writes. Stop after reporting. The parent compares it with the hidden requirements and runs informed technical checks separately.

For a HUD or UI, record the first read and its capture before any input or design reveal. Describe the visual language and placement you actually notice, what you think the indicators mean, and what is unclear. For menus, try to navigate, activate a choice and recover or return using visible cues. For a HUD, play through a state change and an alternate case, and explain what you understood from the changing display. Record inputs, elapsed times, before and after observations, and distinct captures. If you cannot operate or interpret it, report the point of failure. Keep guesses separate from observations. Never request the intended motif or a route through the interface.
