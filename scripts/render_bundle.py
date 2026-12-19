"""Verify current-round samples and explicit master exports, never arbitrary MP4 files."""
from pathlib import Path
import re
from workflow_runtime import read,local,require,sha,BOARD,DELIVERY,RECORD
import check_anti_ppt
from audit_evidence import check_blind,check_cuts
from media_probe import validate_measurement,probe_video,intervals
from extract_evidence import extract

HOOKS="02_story/hook_variants.json"
def delivery(root):
    d=read(local(root,DELIVERY))
    require(set(d["needs"])=={"duration","style","aspect","quality","fps","music","voice","sfx","deliverables"} and
            all(isinstance(v,str) and v.strip() for v in d["needs"].values()),"confirm all nine choices")
    outputs=d["outputs"]
    require(outputs and len({p["id"] for p in outputs})==len(outputs),"missing/duplicate output ID")
    for p in outputs:
        require(re.fullmatch("[A-Za-z0-9_-]+",p["id"]) and all(type(p[k]) is int and p[k]>0 for k in ("width","height"))
                and p["fps"]>0 and type(p["audio"]) is bool,"invalid output specification")
    require(all(p["fps"]==outputs[0]["fps"] for p in outputs),"use the approved frame grid for every output")
    return outputs

def hooks(root):
    h=read(local(root,HOOKS))
    require(h["A"]["storyboard"]==BOARD and h["A"]["direction"]=="02_story/direction.json","A must use the main plan")
    require(h["variable"].strip() and h["A"]["hypothesis"]!=h["B"]["hypothesis"],"explain A/B hypotheses")
    for k in ("A","B"):
        b=read(local(root,h[k]["storyboard"]))
        require(b["hook_variant"]==k and len(b["shots"])>=5,"wrong variant or too few shots")
        local(root,h[k]["direction"])
    a,b=[read(local(root,h[k]["storyboard"])) for k in ("A","B")]
    timeline=lambda s:[(x["shot_id"],x["start"],x["duration"]) for x in s["shots"]]
    require(timeline(a)==timeline(b),"single-variable A/B requires identical shot timing")
    return h

def check_proofs(root):
    plan=read(local(root,"02_story/toolchain_plan.json"))
    probe=read(local(root,"02_story/capabilities.json"))
    require(probe["schema_version"]=="2.4.0" and Path(probe["project_root"]).resolve()==root and probe["checked_at"] and
            {"blender","threejs"}<=set(probe["tools"]),"run probe_toolchain.py in this project")
    pre=read(local(root,"02_story/toolchain_preflight.json"))
    required={r["shot_id"] for r in pre["routes"] if r.get("risk")=="high" or r.get("feasibility")=="proof_needed"}
    for p in plan.get("proof_refs",[]):
        local(root,p)
    if required:
        doc=read(local(root,"04_assets/selection/trials.json"))
        require(doc["capabilities_sha256"]==sha(root/"02_story/capabilities.json"),"probe changed since trials")
        require(doc["storyboard_sha256"]==sha(root/BOARD),"trials from another board")
        seen=set()
        for trial in doc["trials"]:
            require(trial["shot_id"] in {s["shot_id"] for s in pre["routes"]},"trial for unknown shot")
            require(trial["normal"] in plan["proof_refs"] and trial["verdict"]=="pass" and len(trial["observation"].strip())>=6,"trial needs director evidence")
            video=probe_video(local(root,trial["normal"]))
            control=probe_video(local(root,trial["trigger_removed"]))
            require(video["has_motion"] and video["visual_sha256"]!=control["visual_sha256"],"ablation shows no change")
            require(all(video[k]==control[k] for k in ("fps","width","height","frame_count")),"match control duration, fps and framing")
            seen.add(trial["shot_id"])
        require(required<=seen,"need paired trial(s): "+str(required-seen))

def check_copy(trace,plan,duration,meta):
    # Compare rendered visibility intervals (including fade/occlusion) against confirmed captions.
    expected=[c for c in plan.get("captions",[]) if c["start_s"]<duration-0.001]
    seen=trace["visible_captions"]
    require(len(seen)==len(expected),"extra or missing on-screen caption")
    tol=1/meta["fps"]+1e-6
    for c,r in zip(expected,seen):
        require(c["id"]==r["id"] and c["text"]==r["text"],"unapproved screen text")
        require(abs(c["start_s"]-r["start_s"])<=tol and abs(min(duration,c["end_s"])-r["end_s"])<=tol,"caption timing mismatch")
        require(r["occluded"] is False and r["lines"] in (1,2),"unreadable or obstructed caption")
        if trace["no_voice"] and (c["end_s"]<=duration+tol or duration-c["start_s"]>=2.2):
            require(r["end_s"]-r["start_s"]>=2.2-tol,"readable caption shorter than 2.2s")
    require(not trace.get("unapproved_text"),"remove unapproved text from render")

def check_outputs(root,scope):
    sample=scope=="sample"
    manifest=read(local(root,"07_qa/"+scope+"_manifest.json"))
    require(manifest["scope"]==scope,"manifest scope")
    specs=delivery(root)
    variants=hooks(root)
    state=read(root/"00_brief/run_state.json")
    rnd=state["current_round"]
    require(re.fullmatch(r"round-\d{2,}",rnd) and rnd==manifest["round"],"round mismatch")
    rows=manifest["outputs"]
    ids=["A","B"] if sample else [p["id"] for p in specs]
    require([r["id"] for r in rows]==ids,"wrong variants or delivery outputs")
    if not sample:
        selected=read(root/RECORD)["gates"][4]["choice"]
        require(manifest["chosen_hook"]==selected,"full film must follow chosen A/B")
    route={row["shot_id"]:row["engine"] for row in read(root/"02_story/toolchain_plan.json")["shot_routes"]}
    gp="05_audio/doc/beatgrid.json" if (root/"05_audio/doc/beatgrid.json").is_file() else "02_story/beatgrid.json"
    beats=read(local(root,gp))["downbeats"]
    visuals=set()
    used=set()
    for i,r in enumerate(rows):
        item=r["id"]
        spec=specs[0] if sample else specs[i]
        variant=item if sample else selected
        plan=variants[variant]
        require(r["storyboard"]==plan["storyboard"],"wrong storyboard for "+item)
        sbpath=local(root,r["storyboard"])
        sb=read(sbpath)
        direction=read(local(root,plan["direction"]))
        folder=root/"03_preview"/rnd if sample else root/"08_export"
        video=local(root,r["video"])
        check=local(root,r["check"])
        require(video.parent==folder and video.suffix.lower()==".mp4","expected explicit MP4 in "+str(folder))
        require(len(check.read_text("utf-8-sig").strip())>=20,"empty review receipt")
        if sample:
            suffix="" if item=="A" else "_B"
            require(video.name=="sample_first5"+suffix+".mp4" and check==folder/("check"+suffix+".md"),"current A/B names required")
        paths={k:local(root,r[k]) for k in ("trace","audit","measured")}
        for path in [video,check,*paths.values()]:
            require(path not in used,"cannot reuse evidence across variants")
            used.add(path)
        meta=read(paths["measured"])
        audit=read(paths["audit"])
        trace=read(paths["trace"])
        vh=sha(video)
        for obj in (trace,audit):
            require(obj["scope"]==scope and obj["round"]==rnd and obj["variant"]==item and obj["video_sha256"]==vh,
                    "stale audit/trace, wrong round or media: "+item)
        issues=validate_measurement(meta,video,sbpath,scope)
        require(not issues,"; ".join(issues))
        fmt=meta["ffprobe"]
        require(fmt["width"]==spec["width"] and fmt["height"]==spec["height"] and abs(fmt["fps"]-spec["fps"])<0.01,"video does not match confirmed geometry/fps")
        require(fmt["has_motion"] and fmt["has_audio"]==spec["audio"],"still or audio configuration mismatch")
        if fmt["has_audio"]:
            require(fmt["audio_rate"]==48000 and abs(fmt["duration_s"]-fmt["audio_duration_s"])<=1/fmt["fps"]+.0001,"audio duration/rate")
        require(fmt["visual_sha256"] not in visuals or (sample and variants["variable"]=="audio_only" and fmt["has_audio"]),"duplicate picture in A/B")
        visuals.add(fmt["visual_sha256"])
        require(max(meta["sample_size"])==64,"use default measurement size for release QA")
        if sample and i and variants["variable"]=="audio_only":
            require(fmt["has_audio"],"audio-only comparison needs audio")
            from media_probe import audio_digest
            require(len(visuals)==1 and audio_digest(video)!=audio_digest(local(root,rows[0]["video"])),"audio-only must differ only by sound")
        if sample and i:
            require(vh!=sha(local(root,rows[0]["video"])),"same video twice")
        vf_path=None if sample else local(root,r["video_feel"])
        vf=read(vf_path) if vf_path else None
        if not sample:
            require(vf["video_sha256"]==vh,"score report is from another video")
        for tr,shot in zip(trace["shots"],sb["shots"]):
            require(tr["engine_route"]==route[shot["shot_id"]],"engine differs from chosen route "+shot["shot_id"])
            actual=tr["observed_change_frames"]
            require(len(actual)==len(shot["change_events"]),"missing change evidence")
            for frame,event in zip(actual,shot["change_events"]):
                t=beats[event["downbeat_index"]]["time_sec"]
                require(type(frame) is int and 0<=frame<fmt["frame_count"] and
                        abs(frame-t*fmt["fps"])<=1.0001 and abs(frame-event["time_sec"]*fmt["fps"])<=1.0001,
                        "observed change off downbeat "+shot["shot_id"])
            require(all("实作时替换" not in str(v) for v in tr["consumed_evidence"].values()),"replace example evidence")
        dram=read(local(root,"02_story/dramatization_plan.json"))
        errors,warns=check_anti_ppt.validate(audit,trace,sb,dram,vf,root,paths["trace"],sbpath,vf_path,paths["measured"])
        for warn in warns: print("WARN:",warn)
        require(not errors,"; ".join(errors))
        rows_used=sb["shots"][:5] if sample else sb["shots"]
        check_cuts(root,audit,rows_used,fmt["fps"])
        blind=check_blind(root,audit,trace,fmt["duration_s"])
        director=read(root/"02_story/director_plan.json")
        require(trace["no_voice"] is (director["mode_grammar"]["voice_mode"]=="no_voice"),"voice mode mismatch")
        if director.get("sound_design",{}).get("sfx_enabled") is False:
            require(trace["sfx_events"]==[],"SFX prohibited by brief")
        check_copy(trace,direction,fmt["duration_s"],fmt)
        for event in direction["events"]:
            if event["shot_id"] in {s["shot_id"] for s in rows_used} and event["result_s"]<fmt["duration_s"]:
                found=any(x["shot_id"]==event["shot_id"] and all(abs(x[k]-event[k])<=1/fmt["fps"]+1e-6 for k in ("trigger_s","result_s")) for x in blind["events"])
                require(found,"missing, early or delayed consequence: "+event["shot_id"])
        extract(root,meta,video,sbpath,None,trace)
        if not sample:
            ocr=read(local(root,r["readability"]))
            require(ocr["video_sha256"]==vh and ocr["method"].strip() and ocr["issues_open"]==[] and ocr["pass"] is True,"reading QA missing or failed")
