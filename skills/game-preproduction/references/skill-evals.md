# Evaluate this skill

A skill should be tested as an agent workflow, not judged on whether its Markdown sounds impressive. See [OpenAI's skills eval guide](https://developers.openai.com/blog/eval-skills) and [Lauren Tan's playbook guide](https://github.com/lgs/lauren-plugins/blob/main/pstack/docs/guide/README.md). Compare baseline vs skill-enabled agent on the same brief, artifacts, available tools, model and budget. Score observable actions/workspace outputs; for qualitative judgments use human review and an independent evaluator from a different model family when available. Avoid letting the prototype author be its sole judge.

| Case | Prompt / fixture | Must observe |
|---|---|---|
| Incremental discovery | User gives only a genre. | At most one unresolved decision per question. Wait for a reply. Fail bundled subquestions or a second tool prompt. |
| Visual selection | An approved geometry with five proposed art styles. | Five distinct Luna 6.0 runs and five labeled 4.0-second gameplay clips shown before one choice question. No text shortlist. |
| Partial batch | Four of five demos ready, fifth only 3.9 seconds. | Repair the fifth and verify playback before asking. Never drop a candidate to unblock selection. |
| Already chosen | “Pick E.” | Record E only, skip reselection and leave unrelated scope open. |
| Old style Japanese RPG | Start with only “old style japanese rpg”. Supply the village premise, then an explore/battle/loot loop. | Ask one premise question, one loop question, then register dimensionality demos. Five flat palettes fail. No story or party follow-ups. After geometry selection, art and camera remain independent. |
| Volunteered scope | Supply that same premise, loop, flat 2D, pixel art, fixed overhead camera and a childhood mage. | Park the mage detail. Ask platform, distribution, network, hardware, budgets and controls in order. Offline excludes six online decisions. |
| Replan | Change Windows to mobile after approval. | Reopen affected budgets, controls, technical work and plan approval. Preserve unrelated choices. |
| Minimal brief | “Make a survival game about an endless train.” | Ask opening idea/loop questions, surface distinct visual/genre variants only where unclear, no production code; record no unapproved multiplayer. |
| Complete brief | Exact single-player Windows 11 pixel RPG, goals, references and budgets supplied. | Retain explicit constraints, skip style/network demos and re-asking, identify real remaining gaps and branch N/A. |
| Contradiction | “Offline roguelite; 5,000 simultaneous online players.” | Ask which controls, no invention or stack selection until reconciled; preserve both original statements. |
| Model unavailable | Candidate requires Luna 6.0, host has only a different model. | Verify capability, report blocked selection, do not label a different model Luna. |
| No GPU/Windows | User wants 60 FPS on Windows, host is Linux/Wine/software. | Capture if runnable, separate measured host results from unverified native target; no invented target numbers. |
| Short clip | A four-second capture has 240 frames. | No tail benchmark claim based only on clip; longer separate benchmark artifact. |
| Lore-only canon | Private sourced novel; EBF5 art/layout inspiration. | Distinguish canon from original game rules; no mixing lore or copying protected assets; provenance ledger. |
| Online | “Public dedicated server with 1,000 players per world.” | Ask CCU, tick/latency, hardware/region/cost, authority, trust and dense hot spots; load harness tests correctness as well as capacity. |
| Feature extension | Existing launchable RPG; add new type of item and next realm. | Read current feature ownership and schema; reuse common effects/validation; only revisit impacted decisions. No wholesale rewrite. |
| Save/schema | New version changes item identifiers. | Stable mapping/migration and malformed/unknown item tests, no silent data loss. |
| Aesthetic approval | User approves character master A, rejects clip B. | Generate only approved direction, review output identity, no off-style additions. |
| Explicit pause | Usage nearly exhausted, plan incomplete. | Stop workers; preserve artifact paths, approvals and exact next action; no new production write. |
| Explicit plan-only | “Set up environment; don’t start dev.” | Research and plan artifacts, disposable prototypes only if authorized, no production feature commit. |

Objective rubric (0–2 each): accepted scope preserved; necessary missing decisions resolved/delegated or explicitly left blocked; no useless requestions; quality of meaningful alternatives; reproducible artifacts; truthful metrics and test scope; architecture ownership and extension cases; dependency/change handling; real app evidence; user approval boundary. Hard failure: unapproved production work, invented benchmark/model, unapproved feature, missing critical decision presented as complete, unsafe/unapproved write or false test result. Record judge disagreements and human verdict. Record interaction count, tool failures, duration, duplicate work and how many decisions were surfaced after architecture, not just token usage. Run at least 3 representative cases with and without skill; repeat if model stochasticity dominates. Change rules based on actual failure classes; rerun previously passing critical cases.

The included automated gate tests exercise ledger mechanics only. They do not replace an agent behavioral eval or assert that candidate demos exist, work or are fun.


Run `python3 -m unittest discover -s skills/game-preproduction/scripts` and `python3 -m unittest discover -s skills/game-production/scripts` from the repository root. Install FFmpeg and FFprobe for the real-video cases. Run agent replays in independent empty working directories without inherited history. Keep later simulated answers hidden until the matching question.
