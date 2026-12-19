"""Recompute what a trace can establish. Semantic verdicts stay with the blind reviewer."""
import math
from pathlib import Path
from collections import Counter
from workflow_runtime import local, read, require, sha

def trace_metrics(rows):
    n=len(rows)
    def ratio(key):
        return sum(r[key] for r in rows)/n
    for r in rows:
        for k in ("pure_text_card","headline_card","dramatized"):
            require(type(r.get(k)) is bool, "%s: explicit %s boolean required"%(r["shot_id"],k))
        for k in ("subject_motion_layers","background_motion_layers","depth_layers_real"):
            require(type(r[k]) is int and r[k]>=0, "invalid "+k)
        if r["text_area_ratio"]>=1:
            require(r["pure_text_card"] and not r["dramatized"],"100% text contradicts shot classification")
        if r["pure_text_card"]:
            require(not r["dramatized"],"pure text cannot count as dramatized action")
    matches=[]
    for r,nxt in zip(rows,rows[1:]):
        b=r["boundary_link"]
        require(b["to_shot"]==nxt["shot_id"] and type(b.get("matched")) is bool,"boundary target or matched flag invalid")
        matches.append(b["matched"])
    return dict(pure_text_card_ratio_measured=ratio("pure_text_card"),headline_card_ratio_measured=ratio("headline_card"),
        dramatized_shot_ratio=ratio("dramatized"),depth_layers_measured_avg=ratio("depth_layers_real"),
        background_only_motion_ratio=sum(r["subject_motion_layers"]==0 and r["background_motion_layers"]>0 for r in rows)/n,
        hero_motion_shot_ratio=sum(r["subject_motion_layers"]>0 and not r["pure_text_card"] for r in rows)/n,
        boundary_visual_match_ratio=sum(matches)/len(matches) if matches else 1.0)

def validate_trace(audit,trace,board,errors):
    rows=trace.get("shots")
    if not rows: return
    try:
        stats=trace_metrics(rows)
        if board:
            times=[]
            for s,r in zip(board["shots"],rows):
                time=r.get("visible_event_s")
                start=s.get("start",s.get("start_s"))
                end=start+s.get("duration",s.get("duration_s"))
                if r["dramatized"]:
                    require(type(time) in (int,float) and start<=time<end,"visible event outside shot "+r["shot_id"])
                    times.append(time)
            timeline=[0]+times+[end]
            stats["max_visible_story_event_gap_s"]=max(b-a for a,b in zip(timeline,timeline[1:]))
        for k,v in stats.items():
            if abs(audit[k]-v)>0.001 or not math.isfinite(audit[k]):
                errors.append("trace contradicts audit.%s (computed %.5f)"%(k,v))
    except (KeyError,TypeError,ValueError,AttributeError,IndexError) as exc:
        errors.append("invalid per-shot evidence: "+str(exc))

def check_blind(root,audit,trace,duration):
    # Bind the independent and muted passes to the exact cut reviewed.
    author=trace["author_id"]
    ir=audit["independent_review"]
    require(author and ir["reviewer_id"].strip().casefold()!=author.strip().casefold(),"reviewer must differ from author")
    muted=read(local(root,audit["muted_review"]["artifact_path"]))
    blind=read(local(root,ir["artifact_path"]))
    for obj in (muted,blind):
        require(obj["video_sha256"]==audit["video_sha256"] and obj["reviewer_id"]==ir["reviewer_id"],"stale review or reviewer mismatch")
        require(obj["blind_to_plan"] is True,"reviewer must first view without plan")
    require(muted["without_explanatory_text"] is True and muted["retell"]==audit["muted_review"]["retell"],"need muted, no-copy retell")
    require(blind["order"]==["muted_no_copy","with_copy_audio","compare_plan"],"incorrect review sequence")
    for obj,keys in ((muted,("goal","obstacle","action","consequence")),(blind,("knowledge","wrong_reading","why_excluded"))):
        for k in keys:
            require(isinstance(obj[k],str) and len(obj[k].strip())>=3,"review missing "+k)
    require(blind["verdict"]=="pass" and blind["issues_open"]==[], "unresolved review issues")
    require(len(blind["events"])>=1,"need timed cause and effect")
    valid={r["shot_id"] for r in trace["shots"]}
    for e in blind["events"]:
        require(e["shot_id"] in valid and 0<=e["before_s"]<e["trigger_s"]<e["result_s"]<duration, "causal event order or shot invalid")
        require(len(e["visible_evidence"].strip())>=5 and e["outcome_visible"] is True,"result not visible")
    return blind

def check_cuts(root,audit,rows,fps):
    doc=read(local(root,audit["scene_cuts_file"]))
    require(doc["video_sha256"]==audit["video_sha256"],"cuts from wrong video")
    require(doc["method"].strip().lower() not in ("","by construction","by_construction","scheduled","plan"),"need observed cut method")
    cuts=doc["cuts"]
    require(len(cuts)==len(rows)-1,"wrong number of boundaries")
    for a,b,c in zip(rows,rows[1:],cuts):
        require([a["shot_id"],b["shot_id"]]==[c["from_shot"],c["to_shot"]],"wrong cut IDs")
        require(abs(c["cut_time"]-b.get("start",b.get("start_s")))<=1/fps+1e-6,"cut offset exceeds one frame")
        require(c.get("detected") is True or len(c.get("manual_evidence","").strip())>=6,"unverified cut")
