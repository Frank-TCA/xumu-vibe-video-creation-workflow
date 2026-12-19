#!/usr/bin/env python3
"""Validate a shot-first storyboard.json for the Vibe Knowledge Video Workflow v1.4.

Checks: required fields incl. shot_function/state_change/visual_intensity/shot_link;
design-strength rules (consecutive 3-shot variety); motion/depth layers; shot-size /
composition variety and max runs; continuity link rules (chain, visual/action anchor,
sound bridge, strength >=3, avg >=4, >=4 primary link types, max same primary run <=2);
optional downbeat alignment against a beatgrid.json (default fps 60, tolerance 1 frame).

Usage:
    python scripts/check_storyboard.py templates/storyboard.example.json
    python scripts/check_storyboard.py project/storyboard.json --beatgrid project/beatgrid.json
"""
import argparse
import json
import sys
from collections import Counter

REQUIRED = [
    "shot_id", "start", "duration", "copy_lines", "beat_index", "downbeat_index",
    "change_events", "shot_size", "composition", "subject_action", "bg_motion",
    "focus", "gaze_target", "text_role", "narrative_purpose", "narrative_link_to_next",
    "retention_task", "shot_function", "state_change", "visual_intensity",
    "memory_point_refs", "memory_symbol_ref", "visual_peak",
    "depth_layers", "lighting", "light_time", "detail_notes", "lens", "dramatization_ref",
    "motif_before", "motif_after", "visual_metaphor", "motion_verbs", "motion_plan",
    "motion_layers", "camera_move", "transition_in", "exit_transition",
    "sfx_layer", "sfx", "assets", "safe_note", "rewrite_ref", "shot_link",
]
SHOT_FUNCTIONS = {"hook", "setup", "escalate", "evidence", "turn", "payoff", "breathe", "callback"}
LINK_TYPES = {"action_match", "shape_match", "object_match", "motion_match", "gaze_match",
              "camera_match", "color_match", "sound_bridge", "narrative_callback"}
VISUAL_LINKS = {"action_match", "shape_match", "object_match", "motion_match",
                "gaze_match", "camera_match", "color_match"}
PRIMARY_ALLOWED = LINK_TYPES | {"none"}


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def max_run(items):
    best, cur = (1, 1) if items else (0, 0)
    for i in range(1, len(items)):
        cur = cur + 1 if items[i] == items[i - 1] else 1
        best = max(best, cur)
    return best


def validate(storyboard, beatgrid=None):
    errs, warnings = [], []
    if not isinstance(storyboard, dict):
        return ["Top-level JSON must be an object."], warnings
    shots = storyboard.get("shots")
    if not isinstance(shots, list) or not shots:
        return ["shots must be a non-empty array."], warnings

    for i, s in enumerate(shots):
        tag = "shots[%d]" % i
        if not isinstance(s, dict):
            errs.append(tag + " must be an object.")
            continue
        sid = s.get("shot_id", "?")
        tag = "shot %s" % sid
        for k in REQUIRED:
            if k not in s:
                errs.append(tag + ": missing field " + k)
        if not is_num(s.get("start")) or s.get("start", -1) < 0:
            errs.append(tag + ": start must be a number >= 0")
        d = s.get("duration")
        if not is_num(d) or d <= 0:
            errs.append(tag + ": duration must be a number > 0")
        if not isinstance(s.get("visual_peak"), bool):
            errs.append(tag + ": visual_peak must be boolean")
        # design strength
        fn = s.get("shot_function")
        if not isinstance(fn, str) or fn not in SHOT_FUNCTIONS:
            errs.append(tag + ": shot_function must be one of %s" % sorted(SHOT_FUNCTIONS))
        sc = s.get("state_change")
        if not isinstance(sc, str) or not sc.strip() or ("→" not in sc and "->" not in sc):
            errs.append(tag + ": state_change must be a visible X→Y state change")
        vi = s.get("visual_intensity")
        if not isinstance(vi, int) or isinstance(vi, bool) or not (1 <= vi <= 5):
            errs.append(tag + ": visual_intensity must be an integer 1..5")
        ml = s.get("motion_layers")
        if isinstance(ml, int) and not isinstance(ml, bool):
            if ml < 2:
                errs.append(tag + ": motion_layers must be >= 2")
        elif isinstance(ml, list):
            if len(ml) < 2:
                errs.append(tag + ": motion_layers must list at least 2 layers")
        else:
            errs.append(tag + ": motion_layers must be an integer >=2 or a list of layers")
        dl = s.get("depth_layers")
        if not isinstance(dl, list) or len(dl) < 3:
            errs.append(tag + ": depth_layers must list at least 3 layers (foreground/subject/background/atmosphere)")
        for k in ("gaze_target", "narrative_purpose", "narrative_link_to_next", "lighting", "light_time", "lens", "memory_symbol_ref", "subject_action", "dramatization_ref"):
            if not isinstance(s.get(k), str) or not s.get(k, "").strip():
                errs.append(tag + ": %s must be a non-empty string" % k)
        dn = s.get("detail_notes")
        if not isinstance(dn, list) or len([x for x in dn if isinstance(x, str) and x.strip()]) < 3:
            errs.append(tag + ": detail_notes must list at least 3 concrete details (subject/environment/micro-detail/time trace)")
        ev = s.get("change_events")
        if not isinstance(ev, list):
            errs.append(tag + ": change_events must be an array")
            ev = []
        for j, e in enumerate(ev):
            if not isinstance(e, dict):
                errs.append("%s: change_events[%d] must be an object" % (tag, j))
                continue
            if not is_num(e.get("time_sec")) or e.get("time_sec", -1) < 0:
                errs.append("%s: change_events[%d].time_sec invalid" % (tag, j))
            if not isinstance(e.get("type"), str) or not e.get("type"):
                errs.append("%s: change_events[%d].type missing" % (tag, j))
            if not isinstance(e.get("downbeat_index"), int) or isinstance(e.get("downbeat_index"), bool) or e.get("downbeat_index", -1) < 0:
                errs.append("%s: change_events[%d].downbeat_index invalid" % (tag, j))

    # --- design strength / 3-shot variety ---
    fns = [s.get("shot_function") for s in shots if isinstance(s, dict)]
    intensities = [s.get("visual_intensity") for s in shots if isinstance(s, dict)]
    for i in range(max(0, len(shots) - 2)):
        win = fns[i:i + 3]
        if len(win) == 3:
            if len(set(win)) == 1:
                errs.append("shots[%d..%d]: shot_function must not be identical across 3 consecutive shots (%s)" % (i, i + 2, win[0]))
            if all(x in ("setup", "evidence") for x in win):
                errs.append("shots[%d..%d]: 3 consecutive setup/evidence-only shots are a pure explanation run; add escalation/turn/payoff/breathe" % (i, i + 2))
        iw = intensities[i:i + 3]
        if len(iw) == 3 and len(set(iw)) == 1 and isinstance(iw[0], int):
            errs.append("shots[%d..%d]: visual_intensity must not be identical across 3 consecutive shots (%s)" % (i, i + 2, iw[0]))

    # --- visual grammar ---
    sizes = [s.get("shot_size") for s in shots if isinstance(s, dict)]
    comps = [s.get("composition") for s in shots if isinstance(s, dict)]
    if len(shots) >= 3:
        if len(set(sizes)) < 3:
            errs.append("Need at least 3 distinct shot_size values across the storyboard (got %d)." % len(set(sizes)))
        if len(set(comps)) < 3:
            warnings.append("Director review: Need at least 3 distinct composition values across the storyboard (got %d)." % len(set(comps)))
    if max_run(sizes) > 2:
        warnings.append("Director review: Same shot_size repeated more than 2 times consecutively (run=%d)." % max_run(sizes))
    if max_run(comps) > 2:
        warnings.append("Director review: Same composition repeated more than 2 times consecutively (run=%d)." % max_run(comps))

    sym_shots = [s.get("memory_symbol_ref") for s in shots if isinstance(s, dict) and s.get("memory_symbol_ref")]
    sym_counts = Counter(sym_shots)
    if not sym_counts:
        errs.append("memory_symbol_ref must appear in at least 3 shots (opening/mid/ending).")
    else:
        main_sym, main_n = sym_counts.most_common(1)[0]
        if main_n < 3:
            errs.append("memory_symbol_ref %r appears in only %d shot(s); need >=3 (opening/mid/ending)." % (main_sym, main_n))

    # --- shot_link / continuity ---
    links = []
    for i, s in enumerate(shots):
        sid = s.get("shot_id", "?") if isinstance(s, dict) else "?"
        lk = s.get("shot_link") if isinstance(s, dict) else None
        if not isinstance(lk, dict):
            errs.append("shot %s: shot_link must be an object" % sid)
            links.append(None)
            continue
        last = (i == len(shots) - 1)
        if last:
            if lk.get("to_shot") is not None:
                errs.append("shot %s: last shot shot_link.to_shot must be null" % sid)
            if lk.get("primary_link") != "none":
                errs.append("shot %s: last shot shot_link.primary_link must be 'none'" % sid)
            links.append(lk)
            continue
        nxt = shots[i + 1].get("shot_id") if isinstance(shots[i + 1], dict) else None
        if lk.get("to_shot") != nxt:
            errs.append("shot %s: shot_link.to_shot %r != next shot_id %r" % (sid, lk.get("to_shot"), nxt))
        pl = lk.get("primary_link")
        if pl not in PRIMARY_ALLOWED or pl == "none":
            errs.append("shot %s: shot_link.primary_link invalid: %r" % (sid, pl))
        sec = lk.get("secondary_links")
        if not isinstance(sec, list) or len(sec) > 3 or any(x not in LINK_TYPES for x in sec):
            errs.append("shot %s: shot_link.secondary_links must be 0..3 valid link types" % sid)
            sec = []
        all_links = ([pl] if pl in LINK_TYPES else []) + list(sec)
        if not any(x in VISUAL_LINKS for x in all_links):
            errs.append("shot %s: shot_link needs at least one visual/action anchor (action/shape/object/motion/gaze/camera/color_match)" % sid)
        if "sound_bridge" not in all_links and "narrative_callback" not in all_links:
            errs.append("shot %s: shot_link needs at least one sound or narrative anchor" % sid)
        for k in ("carried_anchor", "sound_bridge"):
            if not isinstance(lk.get(k), str) or not lk.get(k, "").strip():
                errs.append("shot %s: shot_link.%s must be non-empty" % (sid, k))
        ls = lk.get("link_strength")
        if not isinstance(ls, int) or isinstance(ls, bool) or not (1 <= ls <= 5):
            errs.append("shot %s: shot_link.link_strength must be integer 1..5" % sid)
        elif ls < 3:
            errs.append("shot %s: shot_link.link_strength %d < 3 (pair must pass for sample)" % (sid, ls))
        if not isinstance(lk.get("cut_on_action"), bool):
            errs.append("shot %s: shot_link.cut_on_action must be boolean" % sid)
        if not isinstance(lk.get("beat_index"), int) or lk.get("beat_index", -1) < 0:
            errs.append("shot %s: shot_link.beat_index must be integer >=0" % sid)
        links.append(lk)

    nonlast = [lk for lk in links[:-1] if isinstance(lk, dict)]
    if nonlast:
        primaries = [lk.get("primary_link") for lk in nonlast]
        if len(set(primaries)) < min(4, len(primaries)):
            errs.append("shot_link needs >=4 distinct primary_link types (got %s)" % sorted(set(primaries)))
        if max_run(primaries) > 2:
            errs.append("shot_link primary_link repeated >2 consecutively (run=%d); avoid mechanical cut language" % max_run(primaries))
        strengths = [lk.get("link_strength") for lk in nonlast if isinstance(lk.get("link_strength"), int)]
        if strengths:
            avg = sum(strengths) / len(strengths)
            if avg < 4.0 - 1e-9:
                errs.append("continuity avg link_strength %.2f < 4.0" % avg)

    # --- cinematic scale / light-time coverage ---
    wide_kw = ("大远景", "远景", "全景", "wide", "WIDE", "WS", "EPIC", "establishing")
    close_kw = ("特写", "微距", "近景", "close", "CLOSE", "CU", "ECU", "macro", "MACRO", "insert")
    shot_sizes_all = [str(s.get("shot_size", "")) for s in shots if isinstance(s, dict)]
    if not any(any(k in x for k in wide_kw) for x in shot_sizes_all):
        errs.append("Need at least one big wide / establishing shot (大远景/远景/全景/WS/wide) in the storyboard.")
    if not any(any(k in x for k in close_kw) for x in shot_sizes_all):
        errs.append("Need at least one intimate close-up / macro detail shot (特写/微距/近景/CU/ECU/macro).")
    lts = [s.get("light_time") for s in shots if isinstance(s, dict) and isinstance(s.get("light_time"), str) and s.get("light_time").strip()]
    if len(shots) >= 3 and len(set(lts)) < 2:
        errs.append("light_time must vary across the storyboard (use light changes to tell time; at least 2 distinct states).")

    # --- optional beat alignment ---
    if beatgrid is not None:
        dbs = beatgrid.get("downbeats", [])
        db_times = [x.get("time_sec") for x in dbs if isinstance(x, dict) and is_num(x.get("time_sec"))]
        if not db_times:
            errs.append("beatgrid has no valid downbeats; cannot verify change_events.")
        else:
            fps = storyboard.get("fps") or 60
            if not is_num(fps) or fps <= 0:
                fps = 60
            tol = 1.0 / fps + 1e-6
            for s in shots:
                if not isinstance(s, dict):
                    continue
                sid = s.get("shot_id", "?")
                for j, e in enumerate(s.get("change_events", []) or []):
                    if not isinstance(e, dict) or not is_num(e.get("time_sec")):
                        continue
                    t = e["time_sec"]
                    nearest_i, nearest_t = min(enumerate(db_times), key=lambda it: abs(t - it[1]))
                    if abs(t - nearest_t) > tol:
                        errs.append("shot %s change_events[%d] at %.4fs is %.4fs from nearest downbeat %.4fs (tol %.4fs)." % (sid, j, t, abs(t - nearest_t), nearest_t, tol))
                    elif isinstance(e.get("downbeat_index"), int) and e["downbeat_index"] != nearest_i:
                        errs.append("shot %s change_events[%d].downbeat_index=%s but nearest downbeat index is %d." % (sid, j, e.get("downbeat_index"), nearest_i))

    for i in range(1, len(shots)):
        a, b = shots[i - 1], shots[i]
        if isinstance(a, dict) and isinstance(b, dict) and is_num(a.get("start")) and is_num(a.get("duration")) and is_num(b.get("start")):
            if b["start"] + 1e-4 < a["start"] + a["duration"]:
                warnings.append("shot %s starts before previous shot ends (overlap or cross-dissolve)." % b.get("shot_id", "?"))
    return errs, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", help="path to storyboard.json")
    ap.add_argument("--beatgrid", help="optional path to beatgrid.json")
    args = ap.parse_args()
    try:
        with open(args.file, encoding="utf-8-sig") as f:
            sb = json.load(f)
        bg = None
        if args.beatgrid:
            with open(args.beatgrid, encoding="utf-8-sig") as f:
                bg = json.load(f)
    except Exception as exc:
        print("ERROR: cannot read JSON: %s" % exc, file=sys.stderr)
        return 2
    errs, warnings = validate(sb, bg)
    for w in warnings:
        print("WARN: " + w)
    if errs:
        for e in errs:
            print("ERROR: " + e, file=sys.stderr)
        print("FAILED: %d error(s)" % len(errs), file=sys.stderr)
        return 1
    shots = sb.get("shots", [])
    total = sum(s.get("duration", 0) for s in shots if is_num(s.get("duration")))
    links = [s.get("shot_link") for s in shots[:-1] if isinstance(s, dict) and isinstance(s.get("shot_link"), dict)]
    strengths = [l.get("link_strength", 0) for l in links if is_num(l.get("link_strength", 0))]
    print("OK: shots=%d duration_sum=%.2fs distinct_shot_size=%d distinct_composition=%d continuity_pairs=%d avg_link_strength=%.2f" % (
        len(shots), total, len(set(s.get("shot_size") for s in shots)),
        len(set(s.get("composition") for s in shots)), len(links), (sum(strengths) / len(strengths) if strengths else 0)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
