"""Synthetic fixtures test gate logic, not real reviewers or game behavior."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from qa_gate import check

class Gate(unittest.TestCase):
    def setUp(self):
        self.visual_evidence={}
        self.inspect=patch('qa_gate.art_gate.inspect', side_effect=lambda root,name,production:
                           dict(author="creator",intent=dict(style_sha256="a"*64),reviewer="art-"+name,
                                build=name+".bin",**self.visual_evidence.get(name,{})))
        self.inspect.start()
        self.addCleanup(self.inspect.stop)
        self.t=tempfile.TemporaryDirectory()
        self.root=Path(self.t.name);self.addCleanup(self.t.cleanup)
        for fname in ("catalog.txt","acceptance.txt","technical.txt","isolation.txt","player.txt","capture.txt","parent.txt"):
            (self.root/fname).write_text("Unit test data for "+fname)
        self.doc={"schema_version":2,"style_sha256":"a"*64,"model_policy":{"requested_label":"Luna 6.0","resolved_model_id":"synthetic-model-fixture","catalog_evidence":"catalog.txt"},
                  "expected_deliverables":["HUD-1","FEAT-1"],"deliverables":[]}
        for name,kind,deps in (("HUD-1","hud",[]),("FEAT-1","feature",["HUD-1"])):
            file=name+".bin";(self.root/file).write_bytes(name.encode())
            sha=hashlib.sha256(name.encode()).hexdigest()
            dep_hashes={x:next(y["artifact_sha256"] for y in self.doc["deliverables"] if y["id"]==x) for x in deps}
            row={"id":name,"art":name,"kind":kind,"status":"passed","artifact_path":file,"artifact_sha256":sha,
                 "acceptance_evidence":"acceptance.txt","dependencies":deps,
                 "attempts":[{"reviewer_run_id":"fixture-"+name,"actual_model_id":"synthetic-model-fixture",
                              "context_mode":"fresh_no_parent_history","spawn_parameters":{"fork_turns":"none"},"contaminated":False,"artifact_sha256":sha,
                              "dependency_digests":dep_hashes,"observed_real_artifact":True,"status":"passed",
                              "isolation_evidence":"isolation.txt","player_report":"player.txt",
                              "observation_evidence":"capture.txt","parent_reconciliation":"parent.txt"}]}
            self.doc["deliverables"].append(row)
    def issues(self):return check(self.doc,self.root)
    def row(self,i=0):return self.doc["deliverables"][i]
    def last(self,i=0):return self.row(i)["attempts"][-1]
    def expect_issue(self,phrase):self.assertTrue(any(phrase in x for x in self.issues()),self.issues())
    def test_trimmed_reviewer_id_reuse(self):
        for first,second in [('run', ' run '), ('\trun\n', 'run')]:
            with self.subTest(first=first):
                self.last(0)['reviewer_run_id']=first
                self.last(1)['reviewer_run_id']=second
                self.expect_issue('reused')

    def test_style_lock(self):
        for sha in (None,'b'*64,'invalid'):
            self.doc["style_sha256"]=sha
            self.expect_issue('approved project style book')

    def test_art_required(self):
        del self.row()["art"]
        self.expect_issue("visual inspection blocked")

    def test_animation_matches_reviewed_action(self):
        row = self.row(1)
        row.update(kind="animation", action_id="owl-dive")
        self.expect_issue("reviewed actor action")
        evidence = self.visual_evidence[row["art"]] = {"quality": {}}
        for actions in (["owl-dive"], {}, {"owl-land": [2, 5, 9]}):
            with self.subTest(actions=actions):
                evidence["quality"]["actions"] = actions
                self.expect_issue("reviewed actor action")
        evidence["quality"]["actions"] = {"owl-dive": [2, 5, 9]}
        self.assertEqual(self.issues(), [])
        del row["action_id"]
        self.expect_issue("action_id")
        for action in (True, [], "", " owl-dive"):
            with self.subTest(action=action):
                row["action_id"] = action
                self.expect_issue("action_id")

    def test_animation_cannot_claim_another_deliverables_action(self):
        for row in self.doc["deliverables"]:
            row.update(kind="animation", action_id="hero-vault")
            self.visual_evidence[row["art"]] = {"quality": {"actions": {"hero-vault": [3, 8, 12]}}}
        self.expect_issue("already claimed")

    def test_blind_cannot_review_art(self):
        self.last()["reviewer_run_id"]="art-HUD-1"
        self.expect_issue("roles must be separate")
    def test_wrong_art(self):
        self.row()["art"]="different"
        self.expect_issue("another artifact")

    def test_blank_reviewer(self):
        self.last()['reviewer_run_id']='  \t'
        self.expect_issue('missing reviewer')

    def test_complete(self):self.assertEqual(self.issues(),[])
    def test_missing(self):
        self.doc["deliverables"].pop();self.expect_issue("missing expected deliverable")
    def test_legacy_log(self):
        self.row()["technical_evidence"]="technical.txt"
        self.expect_issue("legacy test logs")

    def test_placeholder_review(self):
        (self.root/"player.txt").write_text("TODO")
        self.expect_issue("player_report absent or placeholder")

    def test_transitive_review(self):
        import copy
        row=copy.deepcopy(self.row(1))
        row.update(id="FX",kind="technical",dependencies=["FEAT-1"])
        receipt=row["attempts"][0]
        receipt.update(reviewer_run_id="r3",dependency_digests={"FEAT-1":self.row(1)["artifact_sha256"]})
        self.doc["expected_deliverables"].append("FX")
        self.doc["deliverables"].append(row)
        self.expect_issue("dependency digests are stale")
        receipt["dependency_digests"]["HUD-1"]=self.row()["artifact_sha256"]
        self.assertEqual(self.issues(),[])

    def test_empty_expected(self):
        self.doc["expected_deliverables"]=[];self.expect_issue("expected deliverable list empty")
    def test_pending(self):
        self.row()["status"]="pending";self.expect_issue("deliverable not passed")
    def test_wrong_model(self):
        self.last()["actual_model_id"]="other";self.expect_issue("wrong or unverified reviewer model")
    def test_model_unknown(self):
        self.doc["model_policy"]["resolved_model_id"]="";self.expect_issue("exact model ID not resolved")
    def test_model_substitute_without_permission(self):
        self.doc["model_policy"]["requested_label"]="other";self.expect_issue("explicit user change evidence is absent")
    def test_inherited(self):
        self.last()["context_mode"]="forked";self.expect_issue("not verified fresh")
    def test_default_history_blocks(self):
        self.last()["spawn_parameters"]={};self.expect_issue("explicit no-history")
    def test_numeric_fork_blocks(self):
        self.last()["spawn_parameters"]={"fork_turns":"1"};self.expect_issue("explicit no-history")
    def test_explicit_v1_optional(self):
        self.last()["spawn_parameters"]={"fork_context":False};self.assertEqual(self.issues(),[])
    def test_mixed_fork_blocks(self):
        self.last()["spawn_parameters"]={"fork_turns":"none","fork_context":False};self.expect_issue("explicit no-history")
    def test_contamination(self):
        self.last()["contaminated"]=True;self.expect_issue("not verified fresh")
    def test_reused_reviewer(self):
        self.last(1)["reviewer_run_id"]=self.last(0)["reviewer_run_id"];self.expect_issue("reviewer run")
    def test_reused_after_fix(self):
        self.row()["attempts"].append(self.last().copy());self.expect_issue("reused")
    def test_stale(self):
        self.last()["artifact_sha256"]="0"*64;self.expect_issue("stale reviewer artifact")
    def test_artifact_changed(self):
        (self.root/self.row()["artifact_path"]).write_bytes(b"changed");self.expect_issue("artifact bytes do not match")
    def test_dependency_stale(self):
        self.last(1)["dependency_digests"]={};self.expect_issue("dependency digests are stale")
    def test_no_observed_artifact(self):
        self.last()["observed_real_artifact"]=False;self.expect_issue("no actual play/asset observation")
    def test_evidence_missing(self):
        self.last()["observation_evidence"]="nope.mp4";self.expect_issue("observation_evidence absent")
    def test_private_escape(self):
        self.last()["player_report"]="../outside.txt";self.expect_issue("player_report absent")
    def test_latest_fail_blocks_old_pass(self):
        a=self.last().copy();a.update(reviewer_run_id="new-reviewer",status="failed");self.row()["attempts"].append(a)
        self.expect_issue("latest reviewer attempt not passed")
    def test_cycle(self):
        self.row()["dependencies"]=["FEAT-1"];self.expect_issue("dependency cycle")
if __name__=="__main__":unittest.main()
