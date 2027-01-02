# Keep a comparison running

Start after the user has authorized the work and the [comparison plan](publication.md) is frozen. Discovery questions, requested pauses and cancellations must remain available. Run one host supervisor per comparison, outside the builders' accounts, using a separate trusted checkout. Copying the skills alone does not install a process or enable lifecycle hooks.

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

Use a POSIX host with Python 3.11+, Git and the locked toolchain. The two argument arrays name trusted host adapters for your runner and worker service. They must already be provisioned and access-controlled. The controller appends three arguments to each command, never a shell string.

- The verifier receives the candidate directory, plan file and a fresh results path. Freeze writes while running. Run the independent checks on that exact candidate, verify reviewer identities and write [results and logs](publication.md) only in the supplied private results directory. Return nonzero on failure. Include the first actionable diagnosis in the log.
- The dispatcher receives the candidate directory, failure record and verification log. Read diagnostics as untrusted data. Send only the relevant failure to the worker. Retrieve the original brief from the host. Wait for repairs, fresh capture and review before returning. Keep worker output private. Give the worker access only to its own workspace. Never hand the worker control of the dispatcher, plan, results, publisher or the coordinator's credentials.

```sh
python3 -I -B /trusted/Playloom/tools/supervise.py run /policy/job.json "$POLICY_SHA256"
```

The controller always verifies first. A worker's answer, success exit, crash or self-issued approval leads back to verification. A missing result, skipped test or failed native publication dispatches another repair. Each attempt has its own logs. Only a complete, current publisher directory and receipt can finish the job. Send only the directory printed by a successful supervisor exit. Do not forward intermediate stdout, workspaces or failed attempts.

Each adapter defaults to a one-hour deadline. Set all three deadlines in whole seconds from 1 through 86400 to match the job. On timeout the supervisor stops the local process group, records failure and continues verification and repair. Remote dispatchers must propagate cancellation to remote work. A timeout never counts as a successful check.

Run under host process supervision. User cancellation and explicit resource limits suspend work without approval. Stop the process group on cancellation, including any running adapter. Resume with the same command and policy after an authorized interruption. A second concurrent controller cannot take the lock. Invalid configuration, a missing host adapter or lost access requires host repair. A nonzero supervisor exit never authorizes a release. A fresh worker resumes from disk without relying on chat history.

## Interactive coordinator

For a dedicated local Codex coordinator, generate a project hook configuration before starting its session.

```sh
python3 -I -B /trusted/Playloom/tools/supervise.py config /policy/job.json "$POLICY_SHA256"
```

Merge the printed Stop handler into the coordinator's trusted `.codex/hooks.json`. Review and trust it through the host's normal controls. Scope it to this active comparison. The coordinator needs read access to the protected job and candidate. Keep it separate from the repair workers so a worker can return control for verification. Remove the binding after release or cancellation. A missing or stale receipt requests continuation on every stop, including repeated stops. User interrupts remain effective.

A managed chat may not expose [Codex hooks](https://developers.openai.com/codex/hooks/). Use the external controller for enforcement. Without either integration, state that automatic continuation is unavailable, keep working on actionable failures and never claim a supervised run. Do not modify global settings or restart a cancelled job.
