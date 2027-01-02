# Releasing a comparison

The publisher is a separate trusted job. Give only that job write access to the delivery location. A builder's checkout, working directory, exports and logs stay private. The script cannot control attachments sent through another tool or account. If no independent publisher is available, keep the comparison blocked.

## Freeze the scope

Before rendering, the coordinator records the complete option list, the original test IDs and the registered art briefs. Keep this plan outside the candidate. Its JSON has four fields.

- `axis` names the registered decision, such as `visual_dimension`. The publisher rechecks the entire set of briefs against their locked style book digests.

- `stage` is `demo` or `production`.
- `checks` is the nonempty list of mandatory runner job IDs. Include actual play, aspect, motion and source audits, the full approved suite and all required proof, QA and benchmark jobs. Production requires the existing production QA and strict verification runner.
- `options` maps each option ID to its relative `art` manifest path, `clip` MP4 path, `author` run ID and complete registered `intent`. Keep both alternatives in one frozen plan. Use separate creators, art reviewers and blind motion reviewers.

The coordinator pins the externally reviewed validator Git tree ID and plan SHA-256. Mount a pristine checkout read-only. Put Python, media tools and the pinned Forge install outside it. Exclude local skills, gate scripts and caches from the submission. A local fix to a checker requires a reviewed change in Playloom and a fresh run.

## Run and release

Freeze the candidate. Use the SHA-256 of the canonical file map from `strict_checks.tree_digest(strict_checks.snapshot(root))`. Run every approved job in isolation against that exact snapshot. Only the trusted runner may produce results and pin their SHA-256. Never translate a failed, partial or skipped run to a pass. Preserve original logs, including any repair attempts, outside the delivery directory.

The runner's results JSON contains `candidate` (the frozen digest) and `runs` keyed by every planned job ID. Each result has `status` set to `passed`, integer `exit`, `failed` and `skipped` equal to zero, a positive integer `cases` and the actual `log_sha256` of the adjacent `<id>.log`. A supplemental review cannot replace any job. The host must verify the runner and the identities of reviewers before it pins results. A checksum by itself does not establish who ran a test.

Supply `PLAYLOOM_TREE`, `PLAYLOOM_RELEASE_SHA256`, `PLAYLOOM_CANDIDATE_SHA256` and `PLAYLOOM_RESULTS_SHA256` from the protected host. Keep the checkout, candidate, plan, runner results and output in separate directories.

```bash
python3 -I -B /trusted/Playloom/tools/release.py \
  /frozen/game /policy/options.json /runner/results.json /delivery/new-run
```

The publisher reruns native art inspection for every option, compares world poses and demo memory runs, then stages only the approved clips and receipt. A single directory rename makes them available together. A missing pin, failed job, stale review, changed byte or failed second option blocks the entire delivery. Use a fresh destination every time. Never attach an intermediate MP4, board, screenshot, ZIP or external link to a failed build. Repair the source, recapture and repeat review and verification.

## Permanent failure case

`tools/fixtures/cloudwillow-r7.json` contains compact measurements from the original R7 archive. The archive and source file digests identify the evidence. Shot ranges are half open. Pose, contact and lighting runs use value/count pairs. The light flag records whether the original scalar was positive. Yaw in degrees is derived from the right vector of each rendered camera basis. The street counts come from the original placement loops. No private clips, code or art are required to run the regression. Both withdrawn file hashes and each independent defect remain negative controls.
