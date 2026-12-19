"""Synthetic fixture only: real decodable MP4s, explicitly simulated reviews and replies.
No test result is an assessment of picture quality or a confirmation on behalf of a person.
"""
import json
import shutil
import sys
import subprocess
import tempfile
from pathlib import Path
import unittest
from copy import deepcopy
from contextlib import contextmanager
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from workflow_runtime import read,save,initialize,record,sha,STATE,RECORD,validate_gates,ARTIFACTS
from check_project_bundle import verify,check
from render_bundle import check_outputs
from prepare_review import prepare
from xumu import confirm,reopen

T=ROOT/"templates"

def example(name):
    return read(T/(name+".example.json"))

def project(p):
    initialize(p,"TEST-FIXTURE-ONLY")
    for folder,names in {
        "01_rewrite":"schemes story_actions approved_copy",
        "00_brief":"delivery budget_preflight",
        "02_story":"storyboard director_plan direction hook_variants storyboard_B direction_B toolchain_preflight toolchain_plan continuity_matrix dramatization_plan",
        "02_story/animatic":"animatic_manifest","05_audio/doc":"beatgrid",
        "07_qa":"sample_manifest full_manifest"}.items():
        for n in names.split():
            save(p/folder/(n+".json"),example(n))
    for i in (0,4):
        template="reference_scan_stage0" if not i else "selection/scan_coverage"
        check("scan_references",p,"--stage",i,"--decisions",T/(template+".example.json"))
    check("probe_toolchain",p)
    check("export_storyboard_md",p/"02_story/storyboard.json","-o",p/"02_story/storyboard.md")
    for name in ("01_rewrite/rewrite.md","01_rewrite/narrative_arc.md","01_rewrite/retention_curve.md",
                 "01_rewrite/facts.md","00_brief/brief.md","02_story/visual_style.md","02_story/look_kit.md",
                 "04_assets/selection/director_decision.md","06_video/events.log","06_video/scene.js",
                 "07_qa/review_receipt.md","07_qa/production_report.md"):
        (p/name).write_text("SYNTHETIC ONLY 参考方案采用自研测试，非真实用户审片。 "+name,"utf8")
    with (p/"01_rewrite/rewrite.md").open("a",encoding="utf8") as rewrite:
        for k in ("A","B"):
            for cue in example("approved_copy")[k]: rewrite.write("\n"+cue["text"])
    save(p/"02_story/rhythm_plan.json",{"bpm":120})
    return p

def ff(*args):
    subprocess.run(["ffmpeg","-v","error","-nostdin","-y",*map(str,args)],check=True,timeout=90)

def video(dest,duration,color=0,audio=False,still=False):
    dest.parent.mkdir(exist_ok=True,parents=True)
    src=f"testsrc2=size=320x180:rate=30:duration={duration},hue=h={color}"
    if still: src=f"color=c=red:size=320x180:rate=30:duration={duration}"
    more=["-f","lavfi","-i",f"sine=frequency=480:sample_rate=48000:duration={duration}","-c:a","aac"] if audio else []
    ff("-f","lavfi","-i",src,*more,"-threads","2","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",dest)

def previews(p):
    doc=example("animatic_manifest")
    for i,s in enumerate(doc["segments"]):
        video(p/s["file"],s["end_s"]-s["start_s"],i*30)
    ff("-i",p/doc["segments"][0]["file"],"-vf","fps=1","-frames:v","6",p/"02_story/animatic/key_%02d.png")
    trial=example("trials")
    trial.update(capabilities_sha256=sha(p/"02_story/capabilities.json"),storyboard_sha256=sha(p/"02_story/storyboard.json"))
    for row in trial["trials"]:
        video(p/row["normal"],2,10)
        video(p/row["trigger_removed"],2,40,still=True)
        row["verdict"]="pass"
    save(p/"04_assets/selection/trials.json",trial)

def render(p,scope,chosen="A"):
    # Deliberately stand-in media to test integrity checks, not a film or actual reviews.
    sample=scope=="sample"
    pre="sample_" if sample else ""
    doc=example(scope+"_manifest")
    if not sample and chosen=="B":
        doc["chosen_hook"]="B"
        doc["outputs"][0]["storyboard"]="02_story/storyboard_B.json"
        save(p/"07_qa/full_manifest.json",doc)
    for i,item in enumerate(doc["outputs"]):
        video(p/item["video"],12 if sample else 18,90*i,True)
        (p/item["check"]).write_text("Synthetic only, not real approval: "+scope+item["id"],"utf8")
    prepare(p,scope)
    for item in doc["outputs"]:
        path=p/item["measured"]
        m=read(path)
        key=item["id"]
        vh=m["video_sha256"]
        prefix=path.parent.relative_to(p).as_posix()+"/"
        refs=read(path.parent/"frames/frames.json")
        ad=example(pre+"anti_ppt_audit")
        tr=example(pre+"render_trace")
        for obj in (ad,tr):
            obj.update(variant=key,video_sha256=vh,storyboard_hash=m["storyboard_sha256"])
        tr["author_id"]="fixture-author"
        if key=="B" or (not sample and chosen=="B"): tr["visible_captions"][0]["text"]=example("direction_B")["captions"][0]["text"]
        for s in tr["shots"]:
            for k in s["consumed_evidence"]:
                s["consumed_evidence"][k]="06_video/scene.js: fixture "+k+" "+s["shot_id"]
            row=refs[s["shot_id"]]
            s["proof_refs"]=row["proof_refs"]
            s["boundary_link"]["frames"]=row["frames"]
        save(p/item["trace"],tr)
        ad["render_trace_hash"]=sha(p/item["trace"])
        ad["measured_metrics_hash"]=sha(path)
        for k in ("independent_review","muted_review","scene_cuts"):
            obj=example(pre+k)
            destination=prefix+k+".json"
            obj.update(video_sha256=vh)
            save(p/destination,obj)
            if k=="scene_cuts":
                ad["scene_cuts_file"]=destination
                ad["scene_cuts_hash"]=sha(p/destination)
            else: ad[k]["artifact_path"]=destination
        if not sample:
            for field,template in (("video_feel","video_feel_report"),("readability","ocr_readability")):
                obj=example(template)
                obj.update(video_sha256=vh)
                if field=="readability":obj["pass"]=True
                save(p/item[field],obj)
            ad["video_feel_report_hash"]=sha(p/item["video_feel"])
        save(p/item["audit"],ad)

@contextmanager
def change(path,fn):
    old=path.read_bytes()
    try:
        obj=read(path)
        fn(obj)
        save(path,obj)
        yield
    finally:
        path.write_bytes(old)

class Pipeline(unittest.TestCase):
    def test_complete_project(self):
        with tempfile.TemporaryDirectory(prefix="七拍 xumu ") as temp:
            p=project(Path(temp)/"样例 项目")
            self.assertRaises(ValueError,validate_gates,p,3)
            self.assertRaises(ValueError,initialize,p,"overwrite")
            for i in range(3):
                receipt=verify(p,i)
                save(p/"00_brief"/("gate%d.ready.json"%i),receipt)
                if i==0:
                    with change(p/ARTIFACTS[0][0],lambda x:x.update(changed=True)):
                        self.assertRaises(ValueError,confirm,p,0,"TEST-ONLY","第一封回信")
                confirm(p,i,"TEST-ONLY-"+str(i),"第一封回信" if not i else None)
            with change(p/RECORD,lambda d:d["gates"][1].update(confirmed_by="agent")):
                self.assertRaises(ValueError,validate_gates,p,3)
            with change(p/RECORD,lambda d:d["gates"].pop()):
                self.assertRaises(ValueError,validate_gates,p,3)
            previews(p)
            print("Gate 0–2 simulated. No user approvals or production projects involved.",flush=True)
            with change(p/"01_rewrite/approved_copy.json",lambda d:d["B"].pop()):
                self.assertRaisesRegex(ValueError,"gate1 changed",verify,p,3)
            save(p/"00_brief/gate3.ready.json",verify(p,3))
            confirm(p,3,"TEST-ONLY-3",None)
            with change(p/"02_story/storyboard.json",lambda d:d.update(changed=True)):
                self.assertRaises(ValueError,validate_gates,p,4)
            with change(p/"02_story/toolchain_preflight.json",lambda d:d.update(changed=True)):
                self.assertRaisesRegex(ValueError,"gate3 changed",verify,p,4)
            verify(p,4)
            print("Stages 3 and 4 verified.",flush=True)
            render(p,"sample")
            manifest=p/"07_qa/sample_manifest.json"
            with change(manifest,lambda d:d.update(round="round-00")):
                self.assertRaisesRegex(ValueError,"round",check_outputs,p,"sample")
            with change(manifest,lambda d:d["outputs"].pop()):
                self.assertRaisesRegex(ValueError,"variants",check_outputs,p,"sample")
            with change(manifest,lambda d:d["outputs"][0].update(video="03_preview/round-01/sample_first5_B.mp4")):
                self.assertRaisesRegex(ValueError,"names",check_outputs,p,"sample")
            a=p/"07_qa/round-01/A"
            with change(a/"measured_metrics.json",lambda d:d.clear()):
                self.assertRaisesRegex(ValueError,"empty",check_outputs,p,"sample")
            with change(a/"anti_ppt_audit.json",lambda d:d.update(variant="B")):
                self.assertRaisesRegex(ValueError,"stale",check_outputs,p,"sample")
            with change(a/"render_trace.json",lambda d:d["shots"][0]["observed_change_frames"].__setitem__(0,3)):
                self.assertRaisesRegex(ValueError,"off downbeat",check_outputs,p,"sample")
            save(p/"00_brief/gate4.ready.json",verify(p,6))
            self.assertRaises(ValueError,verify,p,8)
            confirm(p,4,"TEST-ONLY-4","A")
            with change(p/RECORD,lambda d:d["gates"][4].update(choice="B")):
                self.assertRaisesRegex(ValueError,"confirmation record",validate_gates,p,8)
            verify(p,8)
            print("5 of 7, distinct A/B and stage 8 verified.",flush=True)
            render(p,"full")
            with change(p/"07_qa/full_manifest.json",lambda d:d.update(chosen_hook="B")):
                self.assertRaisesRegex(ValueError,"chosen",check_outputs,p,"full")
            with change(p/"07_qa/full_manifest.json",lambda d:d["outputs"][0].update(video="03_preview/round-01/sample_first5.mp4")):
                self.assertRaisesRegex(ValueError,"explicit MP4",check_outputs,p,"full")
            m=p/"07_qa/round-01/master/independent_review.json"
            with change(m,lambda d:d["events"][0].update(result_s=7.4)):
                self.assertRaisesRegex(ValueError,"causal event",check_outputs,p,"full")
            save(p/"00_brief/gate5.ready.json",verify(p,9))
            self.assertRaises(ValueError,verify,p,10)
            confirm(p,5,"TEST-ONLY-5",None)
            verify(p,10)
            print("Stages 9 and 10 verified.",flush=True)
            reopen(p,3,"Synthetic revision")
            validate_gates(p,3)
            self.assertEqual(read(p/STATE)["current_round"],"round-02")
            self.assertRaises(ValueError,validate_gates,p,9)

    def test_chosen_b_full(self):
        # Isolate B routing, using simulated entries only in an ephemeral fixture.
        with tempfile.TemporaryDirectory(prefix="B 版 ") as temp:
            p=project(Path(temp)/"工程")
            previews(p)
            for i in range(4):record(p,i,"TEST-B-"+str(i),"第一封回信" if i==0 else None)
            render(p,"sample")
            record(p,4,"TEST-B-4","B")
            render(p,"full","B")
            with change(p/"07_qa/full_manifest.json",lambda o:o["outputs"][0].update(storyboard="02_story/storyboard.json")):
                self.assertRaisesRegex(ValueError,"wrong storyboard",check_outputs,p,"full")
            with change(p/STATE,lambda o:o.update(current_round="round-02")):
                self.assertRaisesRegex(ValueError,"approved sample",validate_gates,p,9)
            save(p/"00_brief/gate5.ready.json",verify(p,9))
            confirm(p,5,"TEST-B-5",None)
            verify(p,10)

    def test_old_project_and_duplicate_replies(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/"08_export").mkdir()
            (root/"08_export/old.mp4").write_bytes(b"old")
            self.assertRaisesRegex(ValueError,"Existing project",initialize,root,"fixture")
            p=project(root/"fresh")
            record(p,0,"FIXTURE-ONE","第一封回信")
            self.assertRaisesRegex(ValueError,"already used",record,p,1,"FIXTURE-ONE")
            self.assertRaisesRegex(ValueError,"outside project",__import__("workflow_runtime").local,p,"../08_export/old.mp4")

    def test_trace_regression(self):
        import check_anti_ppt as anti
        board=example("storyboard")
        trace=example("sample_render_trace")
        audit=example("sample_anti_ppt_audit")
        def errors():
            return anti.validate(audit,trace,board,example("dramatization_plan"))[0]
        self.assertFalse(errors())
        trace["shots"][0],trace["shots"][1]=trace["shots"][1],trace["shots"][0]
        self.assertIn("order differs"," ".join(errors()))
        trace=example("render_trace")
        audit=example("anti_ppt_audit")
        audit["scope"]="sample"
        self.assertIn("first 5"," ".join(errors()))
        audit["scope"]="full"
        for row in trace["shots"]:row.update(subject_motion_layers=0,text_area_ratio=1)
        self.assertIn("100% text"," ".join(errors()))

if __name__=="__main__": unittest.main(verbosity=2)
