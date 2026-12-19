#!/usr/bin/env python3
"""Check renderer evidence. Use check_project_bundle for real deliverables."""
from audit_evidence import validate_trace
from workflow_runtime import local, read
import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

CRITICAL_FIELDS = ["shot_function", "state_change", "shot_link", "motion_plan", "subject_action", "dramatization_ref", "light_time", "detail_notes"]
BY_CONSTRUCTION = {"by construction", "by_construction", "自报", "self-reported", "constructed", ""}
TEXT_BANNED_PREFIXES = ("字幕", "文字", "标题", "旁白", "口播", "纯文字")
ENGINES = {"hyperframes", "remotion", "threejs", "three.js", "blender", "canvas2d", "canvas25d", "webgl", "webgpu", "gsap", "svg", "fframes", "kinetograph", "videoflow", "other"}

TH = read(Path(__file__).resolve().parents[1]/"config/thresholds.json")["thresholds"]
REQUIRED_AUDIT = [
    "scope", "self_assessed", "independent_method", "independent_review", "muted_review",
    "shot_count", "distinct_layout_count", "max_template_share", "max_same_layout_run",
    "pure_text_card_ratio_measured", "background_only_motion_ratio", "hero_motion_shot_ratio",
    "boundary_visual_match_ratio", "depth_layers_measured_avg", "scene_cut_checked",
    "downbeat_method", "video_feel_score", "verdict", "dramatized_shot_ratio",
    "headline_card_ratio_measured", "max_visible_story_event_gap_s", "muted_story_pass",
    "storyboard_hash", "render_trace_hash", "scene_cuts_file", "scene_cuts_hash",
]


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def max_run(items):
    best, cur = (1, 1) if items else (0, 0)
    for i in range(1, len(items)):
        cur = cur + 1 if items[i] == items[i - 1] else 1
        best = max(best, cur)
    return best


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_evidence_file(project_root, rel, errs, label):
    if project_root is None:
        return
    try:
        local(project_root,rel)
    except (OSError,ValueError) as e:
        errs.append("%s: %s"%(label,e))


def validate(audit, trace=None, storyboard=None, dramatization=None, video_feel=None,
             project_root=None, trace_path=None, storyboard_path=None, video_feel_path=None, measured_path=None):
    errs, warnings = [], []
    if not isinstance(audit, dict):
        return ["audit must be a JSON object"], warnings
    for k in REQUIRED_AUDIT:
        if k not in audit:
            errs.append("audit missing field: " + k)
    scope = audit.get("scope")
    if scope not in ("sample", "full"):
        errs.append("audit.scope must be 'sample' (stage 6 / gate 4) or 'full' (stage 9 / gate 5)")
    if audit.get("self_assessed") is not False:
        errs.append("audit.self_assessed must be false; self-assessment cannot pass gate 5 (7.2).")
    if not isinstance(audit.get("independent_method"), str) or len(audit.get("independent_method", "").strip()) < 8:
        errs.append("audit.independent_method must describe the independent method (not empty/self-assessment).")
    # structured independent + muted review artifacts
    ir = audit.get("independent_review")
    if not isinstance(ir, dict):
        errs.append("audit.independent_review object required (reviewer_id/reviewer_role/blind_to_author/method/artifact_path)")
    else:
        for k, n in [("reviewer_id", 2), ("reviewer_role", 2), ("method", 8), ("artifact_path", 3)]:
            if not isinstance(ir.get(k), str) or len(ir.get(k, "").strip()) < n:
                errs.append("audit.independent_review.%s required" % k)
        role = (ir.get("reviewer_role") or "").lower()
        if any(x in role for x in ("author", "same agent", "self")) or (ir.get("reviewer_id") and ir.get("reviewer_id") == audit.get("project")):
            errs.append("audit.independent_review must be by someone other than the author (reviewer_role/id cannot be author/self)")
        if ir.get("blind_to_author") is not True:
            errs.append("audit.independent_review.blind_to_author must be true")
        check_evidence_file(project_root, ir.get("artifact_path", ""), errs, "independent_review")
    mr = audit.get("muted_review")
    if not isinstance(mr, dict):
        errs.append("audit.muted_review object required (mode=muted, retell, understanding_passed, artifact_path)")
    else:
        if mr.get("mode") != "muted":
            errs.append("audit.muted_review.mode must be 'muted'")
        if not isinstance(mr.get("retell"), str) or len(mr.get("retell", "").strip()) < 8:
            errs.append("audit.muted_review.retell must record what a muted viewer can retell (>=8 chars)")
        if mr.get("understanding_passed") is not True:
            errs.append("audit.muted_review.understanding_passed must be true")
        if not isinstance(mr.get("artifact_path"), str) or len(mr.get("artifact_path", "").strip()) < 3:
            errs.append("audit.muted_review.artifact_path required (muted retell/comprehension evidence)")
        else:
            check_evidence_file(project_root, mr.get("artifact_path", ""), errs, "muted_review")
    sc = audit.get("shot_count")
    if not isinstance(sc, int) or isinstance(sc, bool) or sc < 1:
        errs.append("audit.shot_count must be a positive integer."); sc = 1
    if scope == "sample" and sc > 5:
        errs.append("audit.scope='sample' must cover first 5 shots or fewer (shot_count=%d)" % sc)
    # Same framing before/after a change is useful. Warn on repetition, never reward random changes.
    count,share,run=(audit.get(k) for k in ("distinct_layout_count","max_template_share","max_same_layout_run"))
    if not (type(count) is int and 1<=count<=sc and type(run) is int and 1<=run<=sc and is_num(share) and 0<share<=1):
        errs.append("invalid layout metrics")
    elif count<min(8,max(4,math.ceil(sc*.25))) or share>TH["max_template_share"] or run>2:
        warnings.append("Repeated framing: review visible progression and intentional same-angle comparisons.")
    for key, mx, thname in [("pure_text_card_ratio_measured", TH["pure_text_card"], "pure_text_card"),
                            ("background_only_motion_ratio", TH["background_only"], "background_only"),
                            ("headline_card_ratio_measured", TH["headline_card"], "headline_card")]:
        v = audit.get(key)
        if not is_num(v) or v < 0 or v > mx + 1e-9:
            errs.append("audit.%s must be a ratio <= %.2f (got %r; v2 threshold %s)" % (key, mx, v, thname))
    for key, mn in [("hero_motion_shot_ratio", TH["hero_motion"]), ("boundary_visual_match_ratio", TH["boundary_match"]), ("depth_layers_measured_avg", TH["depth_avg"]), ("dramatized_shot_ratio", TH["dramatized_shot"])]:
        v = audit.get(key)
        if not is_num(v) or v < mn - 1e-9:
            errs.append("audit.%s must be a measured ratio/number >= %.2f (got %r)" % (key, mn, v))
    if not is_num(audit.get("max_visible_story_event_gap_s")) or audit["max_visible_story_event_gap_s"] > TH["visible_gap_s"] + 1e-9:
        errs.append("audit.max_visible_story_event_gap_s must be <= %.1f seconds (got %r)" % (TH["visible_gap_s"], audit.get("max_visible_story_event_gap_s")))
    if audit.get("scene_cut_checked") is not True:
        errs.append("audit.scene_cut_checked must be true (independent cut detection/frame-diff/manual per-cut evidence).")
    dm = audit.get("downbeat_method")
    if not isinstance(dm, str) or dm.strip().lower() in BY_CONSTRUCTION:
        errs.append("audit.downbeat_method cannot be 'by construction' / empty; provide independent method and evidence.")
    if audit.get("muted_story_pass") is not True:
        errs.append("audit.muted_story_pass must be true (watch muted: cause→effect is readable and retellable)")
    if not is_num(audit.get("video_feel_score")) or audit["video_feel_score"] < TH["video_feel"]:
        errs.append("audit.video_feel_score must be >= %.0f (v2.4.0 tightened; got %r)" % (TH["video_feel"], audit.get("video_feel_score")))
    if not is_num(audit.get("video_feel_score")) or audit["video_feel_score"]>100 or audit.get("verdict") != "pass":
        errs.append("audit.verdict must be 'pass' for gate 5; otherwise FAIL.")
    # hash integrity
    if storyboard is not None and storyboard_path is not None:
        actual = sha256_file(storyboard_path)
        if audit.get("storyboard_hash") != actual:
            errs.append("audit.storyboard_hash does not match actual sha256(storyboard.json) = %s" % actual)
    elif not isinstance(audit.get("storyboard_hash"), str) or len(audit.get("storyboard_hash", "")) < 16:
        errs.append("audit.storyboard_hash required (sha256 of storyboard.json)")
    if trace is not None and trace_path is not None:
        actual_t = sha256_file(trace_path)
        if audit.get("render_trace_hash") != actual_t:
            errs.append("audit.render_trace_hash does not match actual sha256(render_trace.json) = %s" % actual_t)
    elif not isinstance(audit.get("render_trace_hash"), str) or len(audit.get("render_trace_hash", "")) < 16:
        errs.append("audit.render_trace_hash required (sha256 of render_trace.json)")
    # scene_cuts artifact
    if not isinstance(audit.get("scene_cuts_file"), str) or len(audit.get("scene_cuts_file", "").strip()) < 3:
        errs.append("audit.scene_cuts_file required (e.g. 07_qa/scene_cuts.json)")
    if not isinstance(audit.get("scene_cuts_hash"), str) or len(audit.get("scene_cuts_hash", "").strip()) < 16:
        errs.append("audit.scene_cuts_hash required (sha256 of scene_cuts.json)")
    if project_root is not None and isinstance(audit.get("scene_cuts_file"), str) and audit.get("scene_cuts_file", "").strip():
        p = Path(audit["scene_cuts_file"])
        if not p.is_absolute():
            p = Path(project_root) / p
        if not p.is_file():
            errs.append("audit.scene_cuts_file does not exist: %s" % p)
        elif audit.get("scene_cuts_hash") != sha256_file(p):
            errs.append("audit.scene_cuts_hash does not match scene_cuts.json")
    # optional unified score report
    if video_feel is not None:
        if not isinstance(video_feel, dict):
            errs.append("video_feel_report must be a JSON object");
        else:
            if video_feel.get("self_assessed") is not False or not is_num(video_feel.get("video_feel_score")):
                errs.append("video_feel_report.self_assessed=true is allowed only as an internal draft; final report must be independent (self_assessed=false)")
            if is_num(video_feel.get("video_feel_score")) and is_num(audit.get("video_feel_score")):
                if abs(video_feel["video_feel_score"] - audit["video_feel_score"]) > 1e-6:
                    errs.append("video_feel_report.video_feel_score %r != anti_ppt_audit.video_feel_score %r (single source of truth = audit)" % (video_feel["video_feel_score"], audit["video_feel_score"]))
            if video_feel_path is not None:
                if audit["video_feel_report_hash"] != sha256_file(video_feel_path):
                    errs.append("audit.video_feel_report_hash does not match video_feel_report.json")
    if measured_path is not None:
        m=read(measured_path)
        if not isinstance(m,dict) or not m.get("shot_motion") or m.get("scope")!=scope or m.get("storyboard_sha256")!=audit.get("storyboard_hash") or m.get("video_sha256")!=audit.get("video_sha256") or len(m["shot_motion"])!=sc:
            errs.append("measured metrics empty, incomplete or mismatched")
        if not isinstance(audit.get("measured_metrics_hash"), str) or audit.get("measured_metrics_hash", "") != sha256_file(measured_path):
            errs.append("audit.measured_metrics_hash must equal actual sha256(measured_metrics.json) when --measured is supplied")
    if trace is not None:
        if not isinstance(trace, dict) or not isinstance(trace.get("shots"), list) or not trace["shots"]:
            errs.append("render_trace.shots must be a non-empty array"); shots = []
        else:
            shots = [s for s in trace["shots"] if isinstance(s, dict)]
        if not isinstance(trace,dict):
            return errs+["invalid trace"], warnings
        validate_trace(audit,trace,storyboard,errs)
        if trace.get("scope") != scope:
            errs.append("render_trace.scope %r != audit.scope %r" % (trace.get("scope"), scope))
        if len(shots) != sc:
            errs.append("render_trace has %d shots but audit.shot_count=%d" % (len(shots), sc))
        inst = trace.get("instrumentation")
        if not isinstance(inst, dict):
            errs.append("render_trace.instrumentation object required (mode + evidence_files; proves renderer instrumentation)")
        else:
            if not isinstance(inst.get("mode"), str) or len(inst.get("mode", "").strip()) < 4:
                errs.append("render_trace.instrumentation.mode required (e.g. code_instrumented_runtime_log)")
            evf = inst.get("evidence_files")
            if not isinstance(evf, list) or not evf:
                errs.append("render_trace.instrumentation.evidence_files must be a non-empty list")
            else:
                for f in evf:
                    check_evidence_file(project_root, str(f), errs, "instrumentation")
        # trace storyboard hash vs actual
        if storyboard is not None and storyboard_path is not None:
            actual_sb = sha256_file(storyboard_path)
            if trace.get("storyboard_hash") != actual_sb:
                errs.append("render_trace.storyboard_hash does not match actual sha256(storyboard.json) = %s" % actual_sb)
        elif not isinstance(trace.get("storyboard_hash"), str) or len(trace.get("storyboard_hash", "")) < 16:
            errs.append("render_trace.storyboard_hash required (actual sha256 of storyboard.json)")
        layouts, templates = [], []
        trace_by_id = {}
        for i, s in enumerate(shots):
            sid = s.get("shot_id", "shots[%d]" % i)
            trace_by_id[sid] = s
            for k in ("shot_id", "dramatization_ref", "visible_story_event", "template_id", "layout_id", "engine_route", "renderer_files", "consumed_fields", "consumed_evidence", "subject_motion_layers", "background_motion_layers", "depth_layers_real", "text_area_ratio", "boundary_link", "proof_refs"):
                if k not in s:
                    errs.append("render_trace %s missing %s" % (sid, k))
            if not isinstance(s.get("template_id"), str) or not s.get("template_id"):
                errs.append("render_trace %s template_id required" % sid)
            if not isinstance(s.get("layout_id"), str) or not s.get("layout_id"):
                errs.append("render_trace %s layout_id required" % sid)
            if s.get("engine_route") not in ENGINES:
                errs.append("render_trace %s engine_route %r not in known engines" % (sid, s.get("engine_route")))
            if not isinstance(s.get("dramatization_ref"), str) or not s.get("dramatization_ref"):
                errs.append("render_trace %s dramatization_ref required (story beat acted in this shot)" % sid)
            vse = s.get("visible_story_event", "")
            if not isinstance(vse, str) or len(vse.strip()) < 4 or any(vse.strip().startswith(p) for p in TEXT_BANNED_PREFIXES):
                errs.append("render_trace %s visible_story_event required (what visibly happens on screen, not pure text)" % sid)
            rf = s.get("renderer_files")
            if not isinstance(rf, list) or not rf:
                errs.append("render_trace %s renderer_files must be a non-empty list" % sid)
            else:
                for f in rf:
                    check_evidence_file(project_root, str(f), errs, "renderer_files(%s)" % sid)
            pr = s.get("proof_refs")
            if not isinstance(pr, list) or not pr:
                errs.append("render_trace %s proof_refs must be a non-empty list" % sid)
            else:
                for f in pr:
                    check_evidence_file(project_root, str(f), errs, "proof_refs(%s)" % sid)
            cf = s.get("consumed_fields")
            if not isinstance(cf, dict):
                errs.append("render_trace %s consumed_fields must be an object" % sid); cf = {}
            for k in CRITICAL_FIELDS:
                if cf.get(k) is not True:
                    errs.append("render_trace %s: renderer did not consume storyboard.%s (consumed_fields.%s must be true; see 7.2)" % (sid, k, k))
            ce = s.get("consumed_evidence")
            if not isinstance(ce, dict):
                errs.append("render_trace %s consumed_evidence must be an object mapping critical fields to real evidence" % sid); ce = {}
            for k in CRITICAL_FIELDS:
                if not isinstance(ce.get(k), str) or len(ce.get(k, "").strip()) < 3:
                    errs.append("render_trace %s consumed_evidence.%s required (how/where the renderer consumed it; v2.4.0)" % (sid, k))
            for k in ("subject_motion_layers", "background_motion_layers", "depth_layers_real"):
                if not is_num(s.get(k)) or s.get(k) < 0:
                    errs.append("render_trace %s.%s must be a number >= 0" % (sid, k))
            if is_num(s.get("depth_layers_real")) and s["depth_layers_real"] < TH["depth_min"] - 1e-9:
                errs.append("render_trace %s.depth_layers_real=%r < %.1f (must be real depth layers)" % (sid, s["depth_layers_real"], TH["depth_min"]))
            if not is_num(s.get("text_area_ratio")) or not (0 <= s["text_area_ratio"] <= 1):
                errs.append("render_trace %s.text_area_ratio must be a ratio 0..1" % sid)
            bl = s.get("boundary_link")
            if not isinstance(bl, dict):
                errs.append("render_trace %s.boundary_link must be an object" % sid)
            else:
                is_last = (i == len(shots) - 1)
                if is_last:
                    if bl.get("to_shot") is not None:
                        errs.append("render_trace last shot boundary_link.to_shot must be null")
                else:
                    if not bl.get("primary") or bl.get("primary") == "none":
                        errs.append("render_trace %s boundary_link.primary required for non-last shot" % sid)
                    fr = bl.get("frames")
                    if not isinstance(fr, list) or len(fr) < 2:
                        errs.append("render_trace %s boundary_link.frames must list at least 2 boundary-frame images" % sid)
                    else:
                        for f in fr:
                            check_evidence_file(project_root, str(f), errs, "boundary_frames(%s)" % sid)
                    if not isinstance(bl.get("evidence"), str) or len(bl.get("evidence", "").strip()) < 3:
                        errs.append("render_trace %s boundary_link.evidence required" % sid)
            layouts.append(s.get("layout_id")); templates.append(s.get("template_id"))
        if layouts:
            computed_distinct = len(set(layouts))
            computed_share = max(Counter(templates).values()) / len(templates) if templates else 0
            computed_run = max_run(layouts)
            if audit.get("distinct_layout_count") != computed_distinct:
                errs.append("audit.distinct_layout_count=%r != render_trace measured %d" % (audit.get("distinct_layout_count"), computed_distinct))
            if is_num(audit.get("max_template_share")) and abs(audit["max_template_share"] - computed_share) > 0.02:
                errs.append("audit.max_template_share=%r != render_trace measured %.3f" % (audit.get("max_template_share"), computed_share))
            if audit.get("max_same_layout_run") != computed_run:
                errs.append("audit.max_same_layout_run=%r != render_trace measured %d" % (audit.get("max_same_layout_run"), computed_run))
        if storyboard is not None:
            sb_shots = storyboard.get("shots") if isinstance(storyboard, dict) else None
            if not isinstance(sb_shots, list):
                errs.append("storyboard.shots missing")
            else:
                sb_ids = [s.get("shot_id") for s in sb_shots if isinstance(s, dict)]
                tr_ids = [s.get("shot_id") for s in shots]
                if scope == "sample":
                    sb_ids = sb_ids[:5]
                if sb_ids != tr_ids:
                    errs.append("render_trace shot_id order differs from storyboard.shots")
                else:
                    for sb_s, tr_s in zip(sb_shots, shots):
                        if tr_s.get("dramatization_ref") != sb_s.get("dramatization_ref"):
                            errs.append("render_trace %s dramatization_ref %r != storyboard %r" % (tr_s.get("shot_id"), tr_s.get("dramatization_ref"), sb_s.get("dramatization_ref")))
        if dramatization is not None:
            beats = dramatization.get("beats") if isinstance(dramatization, dict) else None
            if not isinstance(beats, list):
                errs.append("dramatization_plan.beats missing")
            else:
                beat_map = {b.get("beat_id"): b for b in beats if isinstance(b, dict)}
                for tr_s in shots:
                    bid = tr_s.get("dramatization_ref")
                    b = beat_map.get(bid)
                    if not b:
                        errs.append("render_trace %s dramatization_ref %r not found in dramatization_plan" % (tr_s.get("shot_id"), bid))
                    elif isinstance(b.get("shots"), list) and tr_s.get("shot_id") not in b["shots"]:
                        errs.append("render_trace %s is not listed in beat %s.shots" % (tr_s.get("shot_id"), bid))
                    # event must not merely repeat on-screen typography
                    ev = tr_s.get("visible_story_event", "")
                    if isinstance(ev, str) and ev.strip() and ev.strip() == (b.get("visible_action") or "").strip() and b.get("proof") == "字幕":
                        errs.append("render_trace %s visible_story_event only repeats typography; need acted/visible proof" % tr_s.get("shot_id"))
    return errs, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("audit", help="path to anti_ppt_audit.json (or sample_anti_ppt_audit.json)")
    ap.add_argument("--trace", help="path to render_trace.json / sample_render_trace.json")
    ap.add_argument("--storyboard", help="path to storyboard.json")
    ap.add_argument("--dramatization", help="path to dramatization_plan.json")
    ap.add_argument("--video-feel", help="optional video_feel_report.json to reconcile score/hash")
    ap.add_argument("--project-root", help="actual project root: verify referenced renderer/proof/frame/review/scene-cuts files exist")
    ap.add_argument("--measured", help="optional measured_metrics.json; verify audit.measured_metrics_hash matches actual sha256")
    args = ap.parse_args()
    try:
        audit = json.loads(Path(args.audit).read_text(encoding="utf-8-sig"))
        trace = json.loads(Path(args.trace).read_text(encoding="utf-8-sig")) if args.trace else None
        sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8-sig")) if args.storyboard else None
        dram = json.loads(Path(args.dramatization).read_text(encoding="utf-8-sig")) if args.dramatization else None
        vf = json.loads(Path(args.video_feel).read_text(encoding="utf-8-sig")) if args.video_feel else None
        measured = Path(args.measured) if args.measured else None
        if measured is not None and not measured.is_file():
            raise FileNotFoundError("measured metrics file not found: %s" % measured)
    except Exception as exc:
        print("ERROR: cannot read JSON: %s" % exc, file=sys.stderr)
        return 2
    try:
        errs, warnings = validate(audit, trace, sb, dram, vf, args.project_root, args.trace, args.storyboard, args.video_feel, str(measured) if args.measured else None)
    except (TypeError, ValueError, AttributeError, KeyError, OSError, IndexError) as e:
        print("Invalid audit: %s"%e,file=sys.stderr)
        return 1
    for w in warnings:
        print("WARN: " + w)
    if errs:
        for e in errs:
            print("ERROR: " + e, file=sys.stderr)
        print("FAILED: %d error(s)" % len(errs), file=sys.stderr)
        return 1
    print("OK: anti-PPT audit pass (v2.4.0): scope=%s shots=%s distinct_layouts=%s max_template_share=%s pure_text=%s bg_only_motion=%s hero_motion=%s boundary_match=%s score=%s self_assessed=%s" % (
        audit.get("scope"), audit.get("shot_count"), audit.get("distinct_layout_count"), audit.get("max_template_share"),
        audit.get("pure_text_card_ratio_measured"), audit.get("background_only_motion_ratio"),
        audit.get("hero_motion_shot_ratio"), audit.get("boundary_visual_match_ratio"),
        audit.get("video_feel_score"), audit.get("self_assessed")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
