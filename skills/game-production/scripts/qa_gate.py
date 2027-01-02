#!/usr/bin/env python3
"""Verify review receipts, then execute the approved checks on a frozen candidate."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path[:0] = [str(SCRIPTS),str(SCRIPTS.parents[1] / 'game-visuals' / 'scripts')]
import art_gate
import strict_checks

KINDS = {"feature", "asset", "animation", "ui", "hud", "technical"}
SHA = re.compile(r"^[0-9a-f]{64}$")

def safe_file(root, path):
    if not isinstance(path, str) or not path.strip():
        return None
    p=(root/path).resolve()
    try:
        p.relative_to(root.resolve())
        return p if p.is_file() and p.stat().st_size else None
    except (ValueError, OSError):
        return None

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def evidence(root, path):
    p = safe_file(root, path)
    if not p:
        return False
    # Reject obvious substitutes. The independent reviewer still authenticates the contents.
    with p.open('rb') as stream:
        raw = stream.read(8192)
    if not raw.strip():
        return False
    try:
        text = raw.decode('utf-8').strip()
    except UnicodeDecodeError:
        return True  # actual media is checked by the corresponding reviewer
    return not re.search(r'(?i)^(?:synthetic|placeholder|dummy|mock|todo|fixme|tbd|stub|skipped|pending)\b|^(?:pass(?:ed)?|ok|n/a|[.]+|<[^>]*>)$',text)


def dependency_snapshot(rows, item):
    pending = list(rows[item].get("dependencies", []))
    result = {}
    while pending:
        dep = pending.pop()
        if isinstance(dep,str) and dep in rows and dep not in result:
            result[dep] = rows[dep].get("artifact_sha256")
            more = rows[dep].get("dependencies")
            if isinstance(more,list):
                pending.extend(more)
    return result


def check(doc, root):
    """Internal receipt validation only. Only the complete CLI run can issue a pass."""
    errors=[]
    def bad(label, reason): errors.append(f"{label}: {reason}")
    if not isinstance(doc,dict) or type(doc.get("schema_version")) is not int or doc.get("schema_version")!=2:
        return ["registry: invalid schema_version or root"]
    policy=doc.get("model_policy",{})
    if not isinstance(policy,dict):
        return ["registry: missing model policy"]
    model=policy.get("resolved_model_id")
    label=policy.get("requested_label")
    if label!="Luna 6.0":
        # A replacement is only documented, never inferred. Human verifies approval.
        if not (isinstance(label,str) and label and evidence(root,policy.get("explicit_user_model_change_evidence"))):
            bad("model","requested model is not Luna 6.0 and explicit user change evidence is absent")
    if not isinstance(model,str) or not model.strip():
        bad("model","exact model ID not resolved")
    if not evidence(root,policy.get("catalog_evidence")):
        bad("model","model availability evidence absent")
    expected=doc.get("expected_deliverables")
    items=doc.get("deliverables")
    if not isinstance(expected,list) or not expected or any(not isinstance(x,str) or not x for x in expected):
        return errors+["registry: expected deliverable list empty or invalid"]
    if len(set(expected))!=len(expected):
        bad("registry","duplicate expected deliverable")
    if not isinstance(items,list):
        return errors+["registry: deliverables must be an array"]
    by_id={}
    for row in items:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not row["id"]:
            bad("registry","invalid deliverable");continue
        i=row["id"]
        if i in by_id: bad(i,"duplicate deliverable")
        by_id[i]=row
    for i in sorted(set(expected)-by_id.keys()): bad(i,"missing expected deliverable")
    for i in sorted(by_id.keys()-set(expected)): bad(i,"unregistered deliverable")
    seen_reviewers=set()
    artists=set()
    visual_reviewers=set()
    animation_ids=set()
    for i,row in by_id.items():
        if row.get("kind") not in KINDS: bad(i,"unknown deliverable kind")
        if row.get("status")!="passed": bad(i,"deliverable not passed")
        sha=row.get("artifact_sha256")
        if not isinstance(sha,str) or not SHA.fullmatch(sha):
            bad(i,"invalid artifact digest")
        artifact=safe_file(root,row.get("artifact_path"))
        if artifact is None:
            bad(i,"immutable artifact or complete manifest missing")
        elif sha!=digest(artifact):
            bad(i,"artifact bytes do not match current digest")
        if "technical_evidence" in row:
            bad(i,"legacy test logs cannot authorize a pass")
        if not evidence(root,row.get("acceptance_evidence")):
            bad(i,"acceptance_evidence absent or placeholder")
        if row.get("kind") != "technical":
            try:
                receipt=art_gate.inspect(root, row["art"], production=True)
                pinned = doc.get("style_sha256")
                if not isinstance(pinned,str) or not SHA.fullmatch(pinned) or receipt["intent"]["style_sha256"] != pinned:
                    bad(i,"does not match the approved project style book")
                if receipt["build"] != row["artifact_path"]:
                    bad(i,"art inspection covers another artifact")
                if row["kind"] == "animation":
                    action = row.get("action_id")
                    actions = receipt.get("quality", {}).get("actions")
                    if (not isinstance(action, str) or not action or action != action.strip()
                            or not isinstance(actions, dict) or action not in actions):
                        bad(i,"animation action_id must match a reviewed actor action")
                    elif action in animation_ids:
                        bad(i,"animation action_id already claimed by another deliverable")
                    else:
                        animation_ids.add(action)
                if "blind_motion_reviewer" in receipt:
                    observer=receipt["blind_motion_reviewer"]
                    if observer in visual_reviewers:
                        bad(i,"motion reviewer reused")
                    visual_reviewers.add(observer)
                if receipt["reviewer"] in visual_reviewers:
                    bad(i,"visual reviewer reused")
                artists.add(receipt["author"])
                visual_reviewers.add(receipt["reviewer"])
            except art_gate.ERRORS as exc:
                bad(i,f"visual inspection blocked ({exc})")
        deps=row.get("dependencies",[])
        dep_expected=dependency_snapshot(by_id, i) if isinstance(deps, list) else {}
        if not isinstance(deps,list) or any(not isinstance(x,str) for x in deps) or len(set(deps))!=len(deps):
            bad(i,"invalid dependency list");deps=[]
        for dep in deps:
            if dep==i or dep not in by_id:
                bad(i,f"invalid dependency {dep}")
            else:
                if by_id[dep].get("status")!="passed": bad(i,f"dependency {dep} not passed")
        attempts=row.get("attempts")
        if not isinstance(attempts,list) or not attempts:
            bad(i,"no reviewer attempts");continue
        for a in attempts:
            if not isinstance(a,dict):
                bad(i,"malformed reviewer receipt");continue
            rid=a.get("reviewer_run_id")
            if not isinstance(rid,str) or not rid.strip():
                bad(i,"missing reviewer run ID")
                continue
            rid=rid.strip()
            if rid in seen_reviewers:
                bad(i,f"reviewer run {rid} reused")
            else:
                seen_reviewers.add(rid)
        last=attempts[-1]
        if not isinstance(last,dict): continue
        if last.get("status")!="passed": bad(i,"latest reviewer attempt not passed")
        if last.get("actual_model_id")!=model: bad(i,"wrong or unverified reviewer model")
        if last.get("context_mode")!="fresh_no_parent_history" or last.get("contaminated") is not False:
            bad(i,"review was not verified fresh and uncontaminated")
        params=last.get("spawn_parameters",{})
        explicit_fresh=isinstance(params,dict) and (
            (params.get("fork_turns")=="none" and "fork_context" not in params) or
            (params.get("fork_context") is False and "fork_turns" not in params))
        if not explicit_fresh:
            bad(i,"missing or invalid explicit no-history spawn parameters")
        if last.get("artifact_sha256")!=sha: bad(i,"stale reviewer artifact receipt")
        if last.get("dependency_digests")!=dep_expected: bad(i,"reviewed dependency digests are stale or missing")
        if last.get("observed_real_artifact") is not True: bad(i,"no actual play/asset observation")
        for f in ("isolation_evidence","player_report","observation_evidence","parent_reconciliation"):
            if not evidence(root,last.get(f)): bad(i,f"{f} absent or placeholder")
    if (artists & visual_reviewers) or (seen_reviewers & (artists | visual_reviewers)):
        bad("registry","creator, visual reviewer and blind player roles must be separate")
    done=set(); visiting=set()
    def visit(i):
        if i in visiting:
            bad(i,"dependency cycle");return
        if i in done:return
        visiting.add(i)
        deps=by_id[i].get("dependencies",[])
        if isinstance(deps,list):
            for dep in deps:
                if isinstance(dep,str) and dep in by_id:visit(dep)
        visiting.remove(i);done.add(i)
    for i in by_id:visit(i)
    return errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        count = strict_checks.run(args.registry, args.policy, args.output, check)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        print(json.dumps({"status":"blocked","error":str(exc)}))
        return 2
    print(json.dumps({"status":"passed","checks":count,"receipt":str(args.output/"receipt.json")}))
    return 0


if __name__=="__main__":
    sys.exit(main())
