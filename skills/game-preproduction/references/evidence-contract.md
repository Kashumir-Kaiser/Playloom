# Evidence and decision contract

Ledger entry states:
- pending: unanswered/inconsistent, record next step;
- confirmed: explicit user choice or unambiguous existing approved project requirement; for technical facts verified evidence and explicit delegation if not in brief;
- delegated: user expressly delegated the decision, selected value exists and agreed criterion/rationale and evidence are recorded. “Choose later” is pending.
- not_applicable: out of scope, branch selector or explicit reason. Never mark an applicable core decision N/A. Preserve skipped branches rather than silently dropping them.
- superseded: not a complete active decision; record old entry in history and replace with current or mark pending.

Each entry must record value, source (message or approved artifact/path/line), rationale, evidence list (relative existing file paths or exact provenance), and dependencies. Record what is observed, expected, predicted or blocked. Re-open affected dependents after change and invalidate evidence produced under stale assumptions. Store version, approvals, risk and change history alongside ledger.

Every prototype artifact manifest should include:
```json
{
  "candidate_id":"visual-a",
  "objective":"show approved comparison scene",
  "variant":"isometric sprite 2D",
  "commit_or_source_hash":"actual value",
  "model_requested":"Luna 6.0",
  "model_actual":"verified identifier or unavailable",
  "scope_and_deviations":[],
  "playable_artifact":"relative path or unavailable reason",
  "capture":{"path":"relative path","duration_s":4,"method":"real runtime","resolution":"1280x720","fps":30},
  "benchmark":{"raw_samples":"relative path or unavailable reason","duration_s":60,"warmup_s":15,"repetitions":3,"target":"actual environment","workload_seed":"actual value","metrics":{},"limits":{}},
  "qa":{"status":"pending","observations":[]},
  "asset_credits":"relative path",
  "status":"pending"
}
```
Example values are targets or placeholders only, not measured facts. Replace every claim with observed data and source. For unsupported metrics record explicit unavailable reason, not fictitious zero. Candidate QA must cover comparable input/workload, rendered output, runtime behavior, performance sample length and measurement confidence. Metrics use units: frame-time ms, average FPS, RAM and VRAM MiB, install/download bytes, tick/network ms if applicable. Data and raw evidence link from plan.

At handoff, attach or link artifacts through the host's supported sharing mechanism. Final decision approval is separate from approving the plan to implement. Persist what the user approved (version, identity, timestamp) and the exact remaining uncertainty. An automated gate cannot certify that a claim is truthful; the parent must inspect evidence, current source and dependencies.
