# Motion release

Use this for every actor in every format. For horses, [inspect the measured stances](grounding.md#mounted-movement-in-every-format). A defect in a reviewer’s notes vetoes their overall pass. Preserve failed attempts. A single blocker stops release. Fix the source, recapture and restart with fresh reviewers. Never edit a rejection into a pass or keep polling reviewers on unchanged footage.

## Physical correctness

Check the [assembled artwork](assembly.md) against its own renderer before review. Run the [full action timeline](actions.md) through art_gate.py prepare. Keep the actual input, simulation, renderer and trace on one clock. Reject disconnected pose generators, hand-entered telemetry, shorter test windows, fake contacts and successes awarded by timers. Demonstrate a miss with omitted or mistimed input. Check the last rendered frame as carefully as the first. Changing scenery or cloth cannot stand in for joint articulation.

## Visual authenticity

The director watches the frozen clip at speed and inspects the complete sequence, contacts and transitions frame by frame. Compare each marked pose against the locked reference. Use a physical analogue for fantasy movement. Identify both the shared mechanics and any intentional departures. Check silhouettes at game size, deformation, anticipation, weight transfer, support, follow-through and recovery. Inspect depth, control travel, scenery and inertia from the gameplay camera. Reject rigid cutouts, elastic bones, sliding, detachment, unmotivated motion, unreadable outcomes and unfinished assets.

## Blind perception

Before revealing any brief, give a fresh isolated Luna 6.0 agent only an opaque copy of the clip and the snapshot token. Ask it to identify each action, support and outcome, locate the weakest moment and assess weight and continuity. It must view the entire clip. Preserve its unedited decision in the file named by art.blind_motion. Keep this viewer separate from the builder, director, existing asset reviewer and blind gameplay tester. Verify actual run IDs, model and isolation against spawn records. JSON cannot authenticate a person or establish visual quality.

Both files use the prepare snapshot, span [0,lastFrame], status pass or fail and blockers array. A pass requires no blockers.

- **blind_motion** also records reviewer, model gpt-6-luna, fork_turns none, clip_only true, clip_sha256, outcome, weakest and an actions list in observation order. Each entry records kind, optional support as in the action read, frame, weight and continuity.
- **motion_review** records director and actions keyed by locked ID. Each entry has its own status and blockers, zero-based read index, HTTPS reference, landmark or timecode, silhouette, contact, secondary, outcome_fit and phases. Give each phase its frame and comparison in the exact order of the prepared action frames. Write independent observations, including why any limited movement is appropriate.

Run art_gate.py check. Never deliver isolated model checks as full art approval. Preserve the complete inspection receipt with the build.
