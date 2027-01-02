# Production verification

## Establish trust before implementation

1. From the approved scope, identify each intended behavior, owner, dependencies, entry point and target. Specify success and failure independently of the implementation. Include boundaries, state preserved, side effects, units, precision and termination requirements. An HP cap alone leaves a function that kills everyone valid.
2. Keep the runner and test authority outside the candidate's control. An independent reviewer owns the policy, drivers, oracles, tool versions, flags, benchmark inputs and thresholds. Protect them in CI or a separate read-only checkout. No candidate-supplied approval, generated answer key, matching implementation copied into a test, implicit override or bypass switch.
3. Pin the approved policy before work. A new function, test, dependency or changed contract needs an independent plan update. Freeze a clean candidate and confirm its correspondence to the approved source and build. Verify reviewer identity and original evidence before endorsing its digest. If authority, provenance, independence or execution is unavailable, block.

## Prove the implementation

Enumerate every owned production function, including private helpers, callbacks, generated runtime code, platform variants, adapters and shaders. Use a compiler or language-aware inventory of the actual build inputs before dead-code elimination. Document external engine, OS and library assumptions and check them at their boundaries. An unsupported owned function remains blocked. Do not relabel it as external.

Check the stated postcondition, valid and invalid inputs, preservation of unrelated state and safety. Require reachable preconditions and a counterexample on deliberately incorrect behavior. Prove state transitions compose across the gameplay loop. A proof covering several functions must name the obligation discharged for each. Preserve the theorem, implementation binding, assumptions, version, invocation and raw verifier output.

| Production code | Method | Required check |
|---|---|---|
| Rust | [Kani](https://model-checking.github.io/kani/soundness.html) or [Verus](https://verus-lang.github.io/verus/guide/verus-guarantees.html) | Verify the shipped implementation. Check all unwinding assertions and complete intended bounds. Reject excluded functions and unchecked bodies. |
| C or supported C++ | [Frama-C WP](https://www.frama-c.com/fc-plugins/wp.html) for C, [CBMC](https://www.cprover.org/cbmc/) for supported constructs | Include safety checks, target integer widths, aliasing and full loop coverage. |
| Formal source or translated code | [Lean 4](https://lean-lang.org/doc/reference/latest/ValidatingProofs/), [Aeneas](https://github.com/AeneasVerif/aeneas) or [F* and Low*](https://fstarlang.github.io/lowstar/html/Introduction.html) | Bind by checked translation, extraction or refinement. Review remaining axioms, external models, compiler assumptions and the actual linked artifact. |

Fail on proof holes, unapproved axioms, vacuous or weakened assumptions, unchecked stubs, incomplete domains, unsupported operations, timeout, inconclusive output or unproved termination where required. A green unit test, model of different code or finite sample cannot discharge a theorem.

## Prepare the policy

Use a separate directory containing one JSON policy and the independently reviewed files it names. The policy has exactly four keys.

- `version` is 1. This is separate from [registry schema 2](qa-receipts.md).
- `files` maps **every other file** in that directory to its SHA-256. Include drivers, tests, expected data, configurations and control mutations. Use relative POSIX paths. Pin the system toolchain and environment independently.
- `deliverables` maps each accepted ID to its exact `kind`, `artifact_path` and ordered `dependencies`. For `animation` rows also pin the exact `action_id` from the registry. Match the entire approved inventory.
- `checks` is an ordered array of jobs. Each has exactly `id`, `kind`, `driver`, `args`, `timeout` in positive whole seconds, `expected` and `control`. Use unique alphanumeric IDs with optional internal underscores or dashes. Each argument vector is a list of strings. The driver is a pinned relative Python file.

`expected` maps exact case names to independently specified JSON observations. Use the following kinds.

| Kind | Required observations |
|---|---|
| inventory | Each canonical function ID maps to its frozen source path. The driver must discover functions, including additions. |
| proof | Each inventoried function occurs exactly once with three strings, `tool` including version, `theorem` and `scope`. Emit only after successful machine verification. |
| test | At least one `deliverable::case` per ID. Include every required test and parameter combination. |
| runtime | At least one `deliverable::case` per ID using the actual artifact, target and intended public interaction. |
| benchmark | Required in the approved policy for performance claims. Validate raw runs against locked budgets and equivalence. Report deterministic decisions and keep the measurements. |

For each animation, include the exact case `deliverable::action_id` in both `test` and `runtime`. For example, `ANIM-007::owl-dive` can check timing and pose transitions in the test driver and the resulting movement in the captured replay. Retain additional cases for edge conditions.

Example job for a sequence of hits in a project with an approved `combat` deliverable

```json
{
  "id":"hit-sequence", "kind":"runtime", "driver":"runner.py",
  "args":["runtime","original"], "timeout":60,
  "expected":{"combat::hitSequence":"100,70,0,0"},
  "control":{"args":["runtime","uncapped"],"case":"combat::hitSequence","observed":"100,70,0,4294967294"}
}
```

## Driver contract

Each driver runs in the frozen registry directory as the current Python interpreter with `-I -B`, its absolute script path and the exact approved arguments. The environment contains the system default PATH, `PLAYLOOM_NONCE`, `PLAYLOOM_CHECK_ID` and SystemRoot on Windows. Declare any required tool paths or target environment inside the reviewed driver. Use isolated temporary storage. Capture raw native tool logs in a separate protected CI log store keyed by nonce.

Run the exact command and parse the framework's native records, including all child statuses, assertion results, case identities and counts. Configure fail-fast. Reject skips, filters, ignored or expected failures, unexpected successes, retries, empty discovery, placeholders, weaker checks, unauthorized doubles, changed flags and old outputs. Never turn an error into an expected result. Do not let candidate code produce the verification report or read the answer key.

First, the driver must exercise the same method on a disposable known-bad variant. Return exit 1 with only the named failing case and the exact specified wrong observation. A crash, tool error or different failure cannot count. Only then run the real candidate. Return exit 0 with every expected case exactly once, each passed. Other failures use exit 2. Keep stderr empty on both recognized outcomes. Write one JSON object on stdout with exactly these fields.

- `nonce` and `id` echo the two environment values.
- `cases` is an array of objects with exactly `name`, `status` (failed for the control or passed on the candidate) and `observed` (the actual result). Types matter. A summary count alone cannot replace individual cases.

## Run

Use three disjoint directories. Mount the complete candidate and policy read-only in an isolated job. The output path must be new. Keep the runner and credentials beyond the reach of tested processes. Only run policies reviewed for this environment.

The independent approval job records `PLAYLOOM_POLICY_SHA256` as the SHA-256 of the exact policy file and `PLAYLOOM_CANDIDATE_SHA256` as the digest of all frozen relative paths and file hashes, including the registry and raw reviews. To calculate the latter during review from a trusted scripts directory, use `python3 -B -c 'from strict_checks import Path,snapshot,tree_digest; import sys; print(tree_digest(snapshot(Path(sys.argv[1]))))' /path/to/game`. Supply both values from outside the verification job. Never derive approval pins from unreviewed inputs during acceptance.

```sh
python3 -I -B skills/game-production/scripts/qa_gate.py game/registry.json \
  --policy trusted/policy.json --output runs/final-01
```

Accept only exit 0 with a matching new `receipt.json`. Preserve failed runs. On the first deviation halt acceptance, dependent builds and promotion. Fix the cause, review changed inputs, and rerun in a new directory. A digest checks identity. A trusted driver, independent review and isolated execution are what establish that the approved method actually ran.
