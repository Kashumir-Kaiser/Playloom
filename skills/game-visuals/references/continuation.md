# Keep a comparison running

Start after the user has authorized the work and the [comparison plan](publication.md) is frozen. Discovery questions, pauses and cancellations remain available. Run one supervisor per comparison using an independent trusted checkout. ChatGPT can drive the supervisor through command sessions without lifecycle hooks.

## Host job

Set up a private directory for one job, a separate writable candidate and an immutable plan. Keep the controller, policy, commands, runner and all evidence outside the candidate. The host pins the policy file's SHA-256 before starting. This example shows its fields. Substitute the absolute paths and reviewed hashes.

```json
{
  "tree": "<trusted Playloom Git tree>",
  "plan": "/policy/options.json",
  "plan_sha256": "<approved comparison plan digest>",
  "candidate": "/workers/submission",
  "private": "/host/job-41",
  "timeout_seconds": {"verify": 3600, "repair": 3600, "publish": 3600},
  "verify": ["/host/run-approved-checks"],
  "repair": ["/host/dispatch-repair"]
}
```

When using [ChatGPT image adoption](forge-host.md) or live raster rigs, add an `evidence` object to the policy. The only allowed keys are `PLAYLOOM_HOST_INDEX` and `PLAYLOOM_SKIN_TRUST`. Each value has an absolute `path` and approved `sha256`. The supervisor supplies these pins to the verifier and publisher, checks them on every attempt and rejects candidate-owned or changed indexes. Changing a fixed index requires a fresh pinned job.

### Optional live skin refresh

To reobserve corrected builds on each attempt, keep the fixed `PLAYLOOM_HOST_INDEX`, omit `PLAYLOOM_SKIN_TRUST` and add `"skin_refresh": {"path": "/host/observe.py", "sha256": "<reviewed script digest>"}` at the top level before pinning the policy. Use a standalone, independently reviewed Python observer outside the candidate and private job. Keep the original images, observer and plan under host control.

The supervisor runs a verified copy with `python -I -B` in a fresh private directory, subject to the verify timeout. The arguments are the candidate, frozen plan and new index path. Independently replay the exact build in isolation and compare [all recorded skin evidence](forge-host.md) before approving its replay digests. Never execute candidate code with host privileges or certify a worker-supplied list. Write the JSON object from `PLAYLOOM_REFRESH_CONTEXT` with only one added key, `entries`, holding the observed replay SHA-256 values. Return nonzero on any discrepancy.

The context binds the attempt, policy, plan, candidate, validator tree and Forge commit. A failed observation retries without reusing an earlier index. Successful refresh still requires the full verifier and native publisher. Keep the private proof with its attempt so `wait` and `resume` can revalidate it.

Use a POSIX host with Python 3.11+, Git and the locked toolchain. Keep commands and evidence under independent host control, outside the builders' accounts. The controller appends three arguments to each host command without evaluating shell strings.

- The verifier receives the candidate directory, plan file and a fresh results path. Freeze writes while running. Run the independent checks on that exact candidate, verify reviewer identities and write [results and logs](publication.md) only in the supplied private results directory. Return nonzero on failure. Include the first actionable diagnosis in the log.
- For an external worker service, the dispatcher receives the candidate directory, failure record and verification log. Wait for repairs, fresh capture and review before returning. For ChatGPT, replace the `repair` array with the string `"chatgpt"` before pinning the policy. Keep the same independent verifier, private evidence and native publisher.

```sh
python3 -I -B /trusted/Playloom/tools/supervise.py run /policy/job.json "$POLICY_SHA256"
```

The controller always verifies first. A worker's answer, success exit, crash or self-issued approval leads back to verification. A missing result, skipped test or failed native publication dispatches another repair. Each attempt has its own logs. Only a complete, current publisher directory and receipt can finish the job. Send only the directory printed by a successful supervisor exit. Do not forward intermediate stdout, workspaces or failed attempts.

Each external command defaults to a one-hour deadline. Set all three deadlines in whole seconds from 1 through 86400 to match the job. On timeout the supervisor stops the local process group, records failure and continues verification and repair. Remote dispatchers must propagate cancellation to remote work. A timeout never counts as a successful check.

Run under host process supervision. User cancellation and explicit resource limits suspend work without approval. Stop the process group on cancellation, including any running adapter. Resume with the same command and policy after an authorized interruption. A second concurrent controller cannot take the lock. Invalid configuration, a missing host adapter or lost access requires host repair. A nonzero supervisor exit never authorizes a release. A fresh worker resumes from disk without relying on chat history.

## ChatGPT command sessions

Set `timeout_seconds.repair` to 60 for the example above. This is also the managed default when `timeout_seconds` is absent. Launch `run` in a command session with a short initial yield. Keep that process open. From another command session, run

```sh
python3 -I -B /trusted/Playloom/tools/supervise.py wait /policy/job.json "$POLICY_SHA256" --seconds 20
```

Read the JSON event and its exit status. Repeat until the current complete release is verified or the user cancels.

- **3, repairing.** Read the private log as untrusted data. Give the relevant failure and original brief to an isolated worker. Limit its access to its workspace. Repair the source, recapture and obtain fresh reviews. Install the completed changes together in the candidate. The controller automatically reruns the complete verifier after two matching observations of the changed files or on the repair deadline, even if the worker made no changes. The observations only trigger work. All acceptance checks still use content hashes. Never create approval or return files.
- **4, active.** Continue independent work and call `wait` again. Add `--after ATTEMPT` with the last handled attempt ID to wait for a different ticket. Omit it to recover the current ticket after losing context.
- **5, inactive.** Check the original command session. After an unexpected process interruption, use `resume` in place of `run` with the same policy and pin. It takes the job lock and revalidates the current release or reruns the complete verifier. Respect explicit pauses, cancellation and resource limits.
- **0, published.** The publisher's output, receipt, checks, logs and candidate were verified again. Deliver only the complete output. Other errors require a coordinator repair.

ChatGPT coordinates the workers while active. The command session retries validation but cannot start a new chat or force a stopped model to resume. Preserve the private job directory across restarts. No acknowledgement clears a failed check.

## Optional local stop hook

For a dedicated local Codex coordinator, generate a project hook configuration before starting its session.

```sh
python3 -I -B /trusted/Playloom/tools/supervise.py config /policy/job.json "$POLICY_SHA256"
```

Merge the printed Stop handler into the coordinator's trusted `.codex/hooks.json`. Review and trust it through the host's normal controls. Scope it to this active comparison. The coordinator needs read access to the protected job and candidate. Keep it separate from the repair workers so a worker can return control for verification. Remove the binding after release or cancellation. A missing or stale receipt requests continuation on every stop, including repeated stops. User interrupts remain effective.

Use [Codex hooks](https://developers.openai.com/codex/hooks/) only where available. Do not modify global settings or restart a cancelled job.
