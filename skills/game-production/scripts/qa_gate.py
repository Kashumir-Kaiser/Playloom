#!/usr/bin/env python3
"""Verify review receipts, then execute the approved checks on a frozen candidate."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from PIL import Image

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


def check_interface_review(root, row, attempt, style_sha, world_sha):
    """Check blind interaction evidence and the subsequent informed design review.

    The reviewer and parent verify the observations against the captures. These
    checks establish scope and provenance, and cannot judge artistic merit.
    """
    errors=[]
    def require(condition, message):
        if not condition: errors.append(message)
    def detail(value):
        return (isinstance(value,str) and len(value.split()) >= 5
                and not re.search(r'(?i)\b(todo|tbd|placeholder|synthetic|dummy|pending)\b',value))
    def read_record(path):
        p=safe_file(root,path)
        if not p: return {}
        try:
            data=json.loads(p.read_text())
            return data if isinstance(data,dict) else {}
        except (ValueError, OSError, UnicodeError): return {}
    def bound_file(ref, media=False, pixels=False):
        if not isinstance(ref,dict): return None
        p=safe_file(root,ref.get('path'))
        if not p or ref.get('sha256')!=digest(p): return None
        if media:
            try:
                with Image.open(p) as image:
                    image.load()
                    if pixels:
                        rgb=image.convert('RGBA')
                        return hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
            except (OSError, ValueError, SyntaxError, Image.DecompressionBombError): return None
        return ref['sha256']

    player_path=attempt.get('ui_player_evidence')
    player=read_record(player_path)
    require(bool(player), 'missing structured interface player evidence')
    if not player: return errors
    for key,expected in [('artifact_sha256',row.get('artifact_sha256')),
                         ('reviewer_run_id',attempt.get('reviewer_run_id')),
                         ('deliverable_id',row.get('id'))]:
        require(player.get(key)==expected, 'interface player '+key+' does not match')
    report=safe_file(root,attempt.get('player_report'))
    require(report is not None and player.get('player_report_sha256')==digest(report),
            'interface player report digest does not match')
    first=player.get('first_read',{})
    if not isinstance(first,dict): first={}
    require(all(detail(first.get(k)) for k in ('scene','goal','interactive','uncertainty','visual_read')),
            'first read needs concrete scene, goal, interaction, uncertainty and visual observations')
    first_capture=bound_file(first.get('capture'),True,True)
    require(bool(first_capture),'first read needs a verified capture')
    time=first.get('elapsed_ms')
    require(type(time) is int and time >= 0,'first read needs elapsed time before input')
    if type(time) is not int: time=-1
    steps=player.get('steps')
    if not isinstance(steps,list): steps=[]
    require(len(steps)>=2,'interface play needs multiple observed actions')
    roles=[]
    captures={first_capture} if first_capture else set()
    for step in steps:
        if not isinstance(step,dict):
            errors.append('invalid interface play step');continue
        role=step.get('role');roles.append(role)
        now=step.get('elapsed_ms')
        require(type(now) is int and now>time,'player actions must follow the first read in order')
        if type(now) is int: time=now
        inp=step.get('input')
        require(isinstance(inp,str) and len(inp.split())>=2 and
                all(detail(step.get(k)) for k in ('before','after','interpretation')) and
                step.get('before')!=step.get('after'),
                'player action needs concrete input, states and interpretation')
        capture=bound_file(step.get('capture'),True,True)
        require(bool(capture) and capture not in captures,'player action needs a distinct state capture')
        if capture: captures.add(capture)
    needed={'navigate','activate','recover'} if row.get('kind')=='ui' else {'observe_change','alternate'}
    require(needed.issubset(set(r for r in roles if isinstance(r,str))),
            'player must exercise navigation, activation and recovery' if row.get('kind')=='ui'
            else 'HUD player must observe a gameplay state change and alternate case')

    design=read_record(row.get('ui_design_review'))
    require(bool(design),'missing informed interface design review')
    if not design: return errors
    player_file=safe_file(root,player_path)
    require(player_file is not None and design.get('player_evidence_sha256')==digest(player_file),
            'design review must follow the frozen blind evidence')
    require(design.get('artifact_sha256')==row.get('artifact_sha256') and
            design.get('style_sha256')==style_sha and design.get('deliverable_id')==row.get('id'),
            'interface design review scope or style does not match')
    require(design.get('status')=='pass' and design.get('blockers')==[],
            'interface design review must pass without blockers')
    art=read_record(row.get('art'))
    reviewer=design.get('reviewer')
    require(isinstance(reviewer,str) and bool(reviewer.strip()) and reviewer==reviewer.strip() and
            reviewer not in (attempt.get('reviewer_run_id'),art.get('author')),
            'interface design review needs an independent reviewer identity')
    world=bound_file(design.get('world_reference'),True)
    approved=art.get('approval',{}).get('sha256',[]) if isinstance(art.get('approval'),dict) else []
    require(world is not None and world==world_sha and isinstance(approved,list) and world in approved,
            'interface design review needs a verified approved world reference image')
    surface=bound_file(design.get('surface_capture'),True,True)
    require(surface is not None and surface in captures,'design review must reference a blind state capture')
    observations={
        'world_motif':('world_feature','interface_feature','relationship'),
        'material_and_form':('world_material','surface_treatment','relationship'),
        'layout':('placement','play_reason'),
        'typography':('type_treatment','world_reason','legibility'),
        'state_feedback':('state_change','visible_cue','meaning'),
        'safe_areas':('viewport','obstruction_check','result'),
        'generic_comparison':('substitute','lost_or_changed_cue','reason'),
    }
    for key,fields in observations.items():
        value=design.get(key)
        require(isinstance(value,dict) and all(detail(value.get(f)) for f in fields)
                and len({value[f].strip() for f in fields})==len(fields),
                'interface design review needs concrete '+key+' evidence')
    require(design.get('design_result')=='world_specific',
            'generic or reskinned interface cannot pass design review')
    return errors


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
    if not isinstance(model,str) or not model.strip() or model!=model.strip():
        bad("model","exact model ID not resolved")
    if not evidence(root,policy.get("catalog_evidence")):
        bad("model","model availability evidence absent")
    expected=doc.get("expected_deliverables")
    items=doc.get("deliverables")
    if (not isinstance(expected,list) or not expected or
            any(not isinstance(x,str) or not x or x!=x.strip() for x in expected)):
        return errors+["registry: expected deliverable list empty or invalid"]
    if len(set(expected))!=len(expected):
        bad("registry","duplicate expected deliverable")
    if not isinstance(items,list):
        return errors+["registry: deliverables must be an array"]
    by_id={}
    for row in items:
        if (not isinstance(row,dict) or not isinstance(row.get("id"),str)
                or not row["id"] or row['id']!=row['id'].strip()):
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
    interface_ids=set()
    visible_surfaces=set()
    reviewed_surfaces=set()
    design_reviewers=set()
    for i,row in by_id.items():
        world_sha=None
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
                # A feature recording can reveal a menu omitted from the registry.
                interfaces=receipt.get('quality',{}).get('interface',{})
                for surface, entry in interfaces.items():
                    visible_surfaces.add((surface,entry['kind'],entry['world_sha256']))
                if row.get('kind') in ('hud','ui'):
                    surface=row.get('surface_id')
                    entry=interfaces.get(surface) if isinstance(surface,str) else None
                    allowed={'hud'} if row['kind']=='hud' else {'menu','screen'}
                    if (not isinstance(surface,str) or not surface or surface!=surface.strip()
                            or not isinstance(entry,dict) or entry.get('kind') not in allowed
                            or not isinstance(entry.get('world_sha256'),str)
                            or not SHA.fullmatch(entry['world_sha256'])):
                        bad(i,'surface_id must match a reviewed interface of the correct kind')
                    elif surface in interface_ids:
                        bad(i,'interface surface_id already claimed by another deliverable')
                    else:
                        interface_ids.add(surface)
                        world_sha=entry['world_sha256']
                        reviewed_surfaces.add((surface,entry['kind'],world_sha))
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
            if rid!=a['reviewer_run_id']: bad(i,'reviewer run ID has surrounding whitespace')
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
        if row.get('kind') in {'ui','hud'}:
            design_path=safe_file(root,row.get('ui_design_review'))
            if design_path:
                try:
                    design_id=json.loads(design_path.read_text()).get('reviewer')
                    if isinstance(design_id,str): design_reviewers.add(design_id.strip())
                except (ValueError, AttributeError, OSError): pass
            for reason in check_interface_review(root,row,last,doc.get('style_sha256'),world_sha):
                bad(i,reason)
    for surface,kind,_ in sorted(visible_surfaces-reviewed_surfaces):
        bad('registry',f'{kind} {surface} lacks its own interface review')
    if (artists & visual_reviewers) or (seen_reviewers & (artists | visual_reviewers)):
        bad("registry","creator, visual reviewer and blind player roles must be separate")
    if design_reviewers & (artists | seen_reviewers):
        bad('registry','interface design reviewers must be separate from creators and blind players')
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
