"""Check a real project before a hand-off. Never grants human approval."""
import argparse
from pathlib import Path
import subprocess
import sys
from workflow_runtime import (read, local, require, validate_gates, ARTIFACTS, TARGET, STAGES,
                              ROOT, BOARD, DELIVERY, STATE, digest, save, now)
from render_bundle import delivery, hooks, check_outputs, check_proofs

def check(script,*args):
    cmd=[sys.executable,"-B","-X","utf8",str(ROOT/"scripts"/(script+".py"))]+list(map(str,args))
    r=subprocess.run(cmd,capture_output=True,encoding="utf8",errors="replace")
    if r.returncode:
        raise ValueError(script+": "+(r.stderr or r.stdout)[-1500:])
    for line in r.stdout.splitlines():
        if line.startswith("WARN"): print(line)

def scan(root,stage):
    sub="00_brief/reference_scan_stage0.json" if stage==0 else "04_assets/selection/scan_coverage.json"
    path=local(root,sub)
    check("check_reference_scan",path,"--stage",stage,"--project-root",root)
    return read(path)

def textfile(root,name):
    text=local(root,name).read_text("utf-8-sig").strip()
    require(len(text)>=12,"empty/short "+name)
    return text

def plan_checks(root):
    story=root/"02_story"
    grid=next((x for x in (root/"05_audio/doc/beatgrid.json",story/"beatgrid.json") if x.is_file()),None)
    require(grid,"missing beatgrid.json")
    for name in ("visual_style","look_kit","storyboard"):
        textfile(root,"02_story/"+name+".md")
    facts="01_rewrite/facts.md" if (root/"01_rewrite/facts.md").is_file() else "02_story/facts.md"
    textfile(root,facts)
    require(read(local(root,"00_brief/budget_preflight.json"))["paid_api_budget_cny"]>=0,"budget preflight missing")
    check("probe_toolchain",root,"--check")
    check("check_beatgrid",grid)
    check("check_director_plan",story/"director_plan.json","--beatgrid",grid)
    check("check_toolchain_preflight",story/"toolchain_preflight.json","--storyboard",root/BOARD)
    check("check_storyboard_md",story/"storyboard.md")

    # Allow a hand-authored board as long as each ID, its current action and both sections are present.
    md=(story/"storyboard.md").read_text("utf-8-sig")
    for s in read(root/BOARD)["shots"]:
        require(s["shot_id"] in md and s["subject_action"].replace("|",r"\|") in md.replace("\r",""),"stale readable board "+s["shot_id"])
    require("连续性" in md and "镜头" in md,"missing storyboard sections")
    require(bool(read(story/"rhythm_plan.json")),"empty rhythm_plan")
    h=hooks(root)
    copy=read(root/"01_rewrite/approved_copy.json")
    mode=read(story/"director_plan.json")["mode_grammar"]["voice_mode"]
    require(mode==copy["voice_mode"],"director voice mode differs from approved rewrite")
    for key in ("A","B"):
        board=local(root,h[key]["storyboard"])
        captions=read(local(root,h[key]["direction"]))["captions"]
        require(copy[key]==[{"id":x["id"],"text":x["text"]} for x in captions],
                "caption list differs from approved copy "+key)
        require(read(board)["fps"]==delivery(root)[0]["fps"],"variant fps differs from delivery")
        dram=story/"dramatization_plan.json"
        check("check_storyboard",board,"--beatgrid",grid)
        check("check_dramatization",dram,"--storyboard",board)
        check("check_story_lineage",root/"01_rewrite/story_actions.json","--dramatization",dram,"--storyboard",board)
        check("check_direction",root,"--storyboard",board,"--direction",local(root,h[key]["direction"]))
    check("check_animatic_manifest",story/"animatic/animatic_manifest.json","--project-root",root)
    require(read(root/BOARD)["fps"]==delivery(root)[0]["fps"],"fps differs from delivery")
    director=read(story/"director_plan.json")
    needs=read(root/DELIVERY)["needs"]
    if needs["sfx"] in ("不要音效","无音效","none"):
        require(director["sound_design"].get("sfx_enabled") is False,"user disabled SFX")
    if needs["voice"] in ("不要口播","无口播","none"):
        require(director["mode_grammar"]["voice_mode"]=="no_voice","user disabled voice")

def verify(root,stage):
    root=Path(root).resolve()
    ledger=validate_gates(root,stage)
    s0=scan(root,0)
    proposals=read(local(root,ARTIFACTS[0][0]))["schemes"]
    require(2<=len(proposals)<=3 and len(set(s0["targets"]))==len(proposals) and {p["name"] for p in proposals}==set(s0["targets"]),"schemes must match scanned story targets")
    for p in proposals:
        for key in ("claim","visible_test","risk","decision"):
            require(len(p[key].strip())>=3,"missing scheme "+key)
    if stage>=1:
        for rel in ARTIFACTS[1]:
            if rel.endswith(".md"): textfile(root,rel)
        check("check_story_actions",root/"01_rewrite/story_actions.json")
        copy=read(local(root,"01_rewrite/approved_copy.json"))
        require(copy["scheme"]==ledger[0]["choice"],"rewrite must follow chosen scheme")
        rewrite=textfile(root,"01_rewrite/rewrite.md")
        for k in ("A","B"):
            cues=copy[k]
            require(isinstance(cues,list) and len(cues)==len({c["id"] for c in cues}),"duplicate cue")
            require(copy["voice_mode"]!="no_voice" or cues,"no-voice needs full approved text")
            require(all(c["text"].strip() and c["text"] in rewrite for c in cues),"screen copy missing from rewrite "+k)
    if stage>=2:
        outputs=delivery(root)
        needs=read(root/DELIVERY)["needs"]
        require((needs["voice"] in ("不要口播","无口播","none","不要口播（纯字幕）"))==
                (copy["voice_mode"]=="no_voice"),"voice differs from chosen rewrite")
        if needs["music"] not in ("不要音乐","无配乐","无背景音乐","none") or copy["voice_mode"]!="no_voice" or needs["sfx"] not in ("不要音效","无音效","none"):
            require(all(o["audio"] for o in outputs),"silent master conflicts with brief")
        textfile(root,"00_brief/brief.md")
    if stage==3:
        plan_checks(root)
    if stage>=4:
        scan(root,4)
        check("probe_toolchain",root,"--check")
        check("check_toolchain_plan",root/"02_story/toolchain_plan.json","--storyboard",root/BOARD)
        note=textfile(root,"04_assets/selection/director_decision.md")
        require(("参考" in note or "reference" in note) and any(w in note for w in ("采用","自研","优化","改造","弃用","拒绝","adopt","reject","self","borrow")),"missing director choice and reference basis")
        check_proofs(root)
    if stage==6:
        check_outputs(root,"sample")
    if stage>=9:
        for name in ("production_report","review_receipt"):
            textfile(root,"07_qa/"+name+".md")
        check_outputs(root,"full")
    if stage in STAGES:
        index=STAGES.index(stage)
        return {"stage":stage,"gate":"gate%d"%index,"evidence_hash":digest(root,index),"verified_at":now()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--stage",type=int,required=True,choices=sorted(TARGET))
    args=parser.parse_args()
    try:
        receipt=verify(args.project,args.stage)
        if receipt:
            save(args.project/"00_brief"/(receipt["gate"]+".ready.json"),receipt)
            print("USER DECISION REQUIRED:",receipt["gate"],receipt["evidence_hash"])
        print("OK: technical checks passed for stage",args.stage,"(no user confirmation written)")
        return 0
    except Exception as exc:
        print("FAIL stage %d: %s: %s"%(args.stage,type(exc).__name__,exc),file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
