"""Synthetic fixtures test gate logic, not real reviewers or game behavior."""
import hashlib
import json
from io import BytesIO
from PIL import Image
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
        self.interface_fixture(0)

    def interface_fixture(self,i):
        row=self.row(i); attempt=self.last(i); prefix=row['id']
        def write(name,content):
            p=self.root/(prefix+'-'+name)
            p.write_bytes(content if isinstance(content,bytes) else json.dumps(content).encode())
            return {'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        def png(n):
            buf=BytesIO();Image.new('RGB',(12,12),(n*40,20,80)).save(buf,format='PNG');return buf.getvalue()
        captures=[write(str(n)+'.png',png(n)) for n in range(5)]
        (self.root/row['art']).write_text(json.dumps({'author':'creator','approval':{'sha256':[captures[4]['sha256']]}}))
        row['surface_id']=prefix+'-surface'
        self.visual_evidence[row['art']]={'quality':{'interface':{row['surface_id']:{
            'kind':'hud' if row['kind']=='hud' else 'menu','group':'test-group',
            'views':[],'world_sha256':captures[4]['sha256']}}}}
        words='The copper gauge fills as the engine warms'
        roles=['navigate','activate','recover'] if row['kind']=='ui' else ['observe_change','alternate']
        player={'artifact_sha256':row['artifact_sha256'],'reviewer_run_id':attempt['reviewer_run_id'],
                'deliverable_id':prefix,'player_report_sha256':hashlib.sha256((self.root/attempt['player_report']).read_bytes()).hexdigest(),
                'first_read':dict.fromkeys(('scene','goal','interactive','uncertainty','visual_read'),words),
                'steps':[dict({k:words+' '+k for k in ('input','before','after','interpretation')},role=role,
                              elapsed_ms=n*1000,capture=captures[n]) for n,role in enumerate(roles,1)]}
        player['first_read'].update(capture=captures[0],elapsed_ms=0)
        p=write('player.json',player);attempt['ui_player_evidence']=p['path']
        design={'artifact_sha256':row['artifact_sha256'],'style_sha256':self.doc['style_sha256'],
                'deliverable_id':prefix,'player_evidence_sha256':p['sha256'],'status':'pass','blockers':[],
                'reviewer':'independent-design-reviewer','world_reference':captures[4],'surface_capture':captures[1]}
        design['design_result']='world_specific'
        fields={'world_motif':('world_feature','interface_feature','relationship'),
                'material_and_form':('world_material','surface_treatment','relationship'),
                'layout':('placement','play_reason'),'typography':('type_treatment','world_reason','legibility'),
                'state_feedback':('state_change','visible_cue','meaning'),
                'safe_areas':('viewport','obstruction_check','result'),
                'generic_comparison':('substitute','lost_or_changed_cue','reason')}
        for key,names in fields.items(): design[key]={n:words+' '+n for n in names}
        row['ui_design_review']=write('design.json',design)['path']

    def edit_record(self,path,edit):
        p=self.root/path; obj=json.loads(p.read_text());edit(obj);p.write_text(json.dumps(obj))

    def test_interface_requires_blind_and_informed_evidence(self):
        del self.last()['ui_player_evidence'];self.expect_issue('structured interface player evidence')
        self.interface_fixture(0);del self.row()['ui_design_review'];self.expect_issue('informed interface design review')

    def test_interface_first_read_and_real_state(self):
        path=self.last()['ui_player_evidence']
        self.edit_record(path,lambda p:p['first_read'].update(scene=True))
        self.expect_issue('first read needs concrete')
        self.interface_fixture(0)
        self.edit_record(path,lambda p:p['steps'][0].update(elapsed_ms=0))
        self.expect_issue('follow the first read')
        self.interface_fixture(0)
        self.edit_record(path,lambda p:p['steps'][0].update(capture=p['first_read']['capture']))
        self.expect_issue('distinct state capture')
        self.interface_fixture(0)
        self.edit_record(path,lambda p:p['steps'][1].update(role='observe_change'))
        self.expect_issue('alternate case')

    def test_ui_requires_playable_navigation_and_recovery(self):
        self.row()['kind']='ui';self.interface_fixture(0);self.assertEqual(self.issues(),[])
        self.edit_record(self.last()['ui_player_evidence'],lambda p:p['steps'].pop())
        self.expect_issue('navigation, activation and recovery')

    def test_surface_binding_and_world_reference(self):
        for surface in (None,' HUD-1-surface','other'):
            self.row()['surface_id']=surface
            self.expect_issue('surface_id must match')
        self.interface_fixture(0)
        self.visual_evidence[self.row()['art']]['quality']['interface'][self.row()['surface_id']]['kind']='menu'
        self.expect_issue('correct kind')
        self.interface_fixture(0)
        self.visual_evidence[self.row()['art']]['quality']['interface'][self.row()['surface_id']]['world_sha256']='0'*64
        self.expect_issue('approved world reference')

    def test_feature_cannot_hide_a_menu_from_the_review_queue(self):
        surface=self.row()['surface_id']
        observed=self.visual_evidence[self.row()['art']]['quality']['interface']
        shared={surface:dict(observed[surface])}
        self.visual_evidence[self.row(1)['art']]={'quality':{'interface':shared}}
        self.assertEqual(self.issues(),[])
        shared['journal']=dict(shared[surface],kind='menu')
        self.expect_issue('menu journal lacks its own interface review')
        del shared['journal']
        shared[surface]['world_sha256']='b'*64
        self.expect_issue('lacks its own interface review')

    def test_relabelling_the_only_hud_as_a_feature_is_rejected(self):
        self.row()['kind']='feature'
        del self.row()['surface_id']
        self.expect_issue('hud HUD-1-surface lacks its own interface review')

    def test_surface_cannot_be_claimed_twice(self):
        self.row(1)['kind']='hud';self.interface_fixture(1)
        surface=self.row()['surface_id']
        self.row(1)['surface_id']=surface
        interfaces=self.visual_evidence[self.row(1)['art']]['quality']['interface']
        interfaces[surface]=interfaces.pop(next(iter(interfaces)))
        self.expect_issue('already claimed')

    def test_decode_and_compare_pixels_not_file_bytes(self):
        path=self.last()['ui_player_evidence']
        player=json.loads((self.root/path).read_text())
        first=self.root/player['first_read']['capture']['path']
        step=self.root/player['steps'][0]['capture']['path']
        with Image.open(first) as img:
            from PIL.PngImagePlugin import PngInfo
            meta=PngInfo();meta.add_text('comment','Different encoding same pixels')
            img.save(step,pnginfo=meta)
        self.edit_record(path,lambda p:p['steps'][0]['capture'].update(sha256=hashlib.sha256(step.read_bytes()).hexdigest()))
        self.expect_issue('distinct state capture')
        step.write_bytes(b'\x89PNG\r\n\x1a\nX')
        self.edit_record(path,lambda p:p['steps'][0]['capture'].update(sha256=hashlib.sha256(step.read_bytes()).hexdigest()))
        self.expect_issue('distinct state capture')

    def test_design_reviewer_cannot_be_creator_or_player(self):
        path=self.row()['ui_design_review']
        for who in ('creator',self.last()['reviewer_run_id'],' independent-design-reviewer '):
            self.edit_record(path,lambda d:d.update(reviewer=who))
            self.expect_issue('independent reviewer identity')

    def test_design_review_requires_world_links_and_frozen_blind_read(self):
        path=self.row()['ui_design_review']
        self.edit_record(path,lambda d:d.update(world_motif=True,generic_comparison='pass'))
        self.expect_issue('world_motif');self.expect_issue('generic_comparison')
        self.interface_fixture(0)
        self.edit_record(path,lambda d:d.update(player_evidence_sha256='0'*64))
        self.expect_issue('follow the frozen blind evidence')
        self.interface_fixture(0)
        self.edit_record(path,lambda d:d.update(world_reference={'path':'missing','sha256':'0'*64}))
        self.expect_issue('verified approved world reference')
        self.interface_fixture(0)
        self.edit_record(path,lambda d:d.update(design_result='reskinned'))
        self.expect_issue('generic or reskinned')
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
