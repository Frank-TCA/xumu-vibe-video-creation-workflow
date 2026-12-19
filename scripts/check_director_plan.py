#!/usr/bin/env python3
"""Validate stage-3 director_plan.json (auto-decided, not user-confirmed).

Checks narrative seven-beat arc, memory symbol >=3 appearances (opening/mid/ending
distinct shots), cinematic depth settings, sound design, voice/no-voice grammar,
plus optional beatgrid time consistency for memory symbol appearances/heroes.

Usage:
    python scripts/check_director_plan.py templates/director_plan.example.json
    python scripts/check_director_plan.py project/director_plan.json --beatgrid project/beatgrid.json
"""
import argparse
import json
import sys

REQUIRED_BEATS = ["hook", "normal", "conflict", "escalation", "evidence", "insight", "action"]


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validate(dp, beatgrid=None):
    errs, warnings = [], []
    if not isinstance(dp, dict):
        return ["Top-level JSON must be an object."], warnings
    n = dp.get("narrative")
    if not isinstance(n, dict):
        errs.append("narrative must be an object.")
    else:
        for k in ("premise", "protagonist", "desire", "obstacle", "stakes"):
            if not isinstance(n.get(k), str) or not n.get(k, "").strip():
                errs.append("narrative.%s must be a non-empty string." % k)
        beats = n.get("beats")
        if not isinstance(beats, list) or len(beats) < 7:
            errs.append("narrative.beats must have >=7 beats (7-beat arc).")
        else:
            got = [b.get("beat") for b in beats if isinstance(b, dict)]
            for req in REQUIRED_BEATS:
                if req not in got:
                    errs.append("narrative.beats missing required beat: %s" % req)
            prev = None
            for i, b in enumerate(beats):
                if not isinstance(b, dict):
                    errs.append("narrative.beats[%d] must be an object." % i)
                    continue
                for k in ("beat", "label", "purpose", "copy"):
                    if not isinstance(b.get(k), str) or not b.get(k, "").strip():
                        errs.append("narrative.beats[%d].%s required." % (i, k))
                em = b.get("emotion")
                if not is_num(em) or not (1 <= em <= 5):
                    errs.append("narrative.beats[%d].emotion must be 1..5." % i)
                st, en = b.get("start_sec"), b.get("end_sec")
                if not is_num(st) or not is_num(en) or en <= st:
                    errs.append("narrative.beats[%d] needs start_sec < end_sec." % i)
                elif prev is not None and st < prev:
                    errs.append("narrative.beats start_sec must be non-decreasing.")
                if is_num(st):
                    prev = st
                if not isinstance(b.get("shot_ids"), list) or not b.get("shot_ids"):
                    errs.append("narrative.beats[%d].shot_ids required." % i)
            t = n.get("tension_curve")
            if not isinstance(t, list) or len(t) < 7:
                errs.append("narrative.tension_curve must be a list with >=7 values.")
            elif len(set(t)) < 2:
                errs.append("narrative.tension_curve is flat; must vary (not all the same).")
        loops = n.get("open_loops")
        if not isinstance(loops, list) or not loops:
            errs.append("narrative.open_loops must list at least one loop with payoff.")
        else:
            for i, lp in enumerate(loops):
                if not isinstance(lp, dict) or not lp.get("setup_shot") or not lp.get("payoff_shot"):
                    errs.append("narrative.open_loops[%d] must have setup_shot & payoff_shot." % i)

    ms = dp.get("memory_symbol")
    if not isinstance(ms, dict):
        errs.append("memory_symbol must be an object.")
    else:
        for k in ("name", "before", "transformation", "after", "screenshot_frame", "catchphrase"):
            if not isinstance(ms.get(k), str) or not ms.get(k, "").strip():
                errs.append("memory_symbol.%s required." % k)
        apps = ms.get("appearances")
        if not isinstance(apps, list) or len(apps) < 3:
            errs.append("memory_symbol.appearances must list >=3 appearances (opening/mid/ending).")
        else:
            shots = [a.get("shot_id") for a in apps if isinstance(a, dict)]
            if len(set(shots)) < 3:
                errs.append("memory_symbol must appear in >=3 distinct shots.")
            for i, a in enumerate(apps):
                if not isinstance(a, dict) or not a.get("shot_id") or not a.get("state"):
                    errs.append("memory_symbol.appearances[%d] needs shot_id & state." % i)

    cd = dp.get("cinematic_depth")
    if not isinstance(cd, dict):
        errs.append("cinematic_depth must be an object.")
    else:
        sd = cd.get("spatial_depth", "")
        if not isinstance(sd, str) or not ("2.5D" in sd or "3D" in sd or "混合" in sd):
            errs.append("cinematic_depth.spatial_depth should state 2.5D/3D/混合 (default >=2.5D).")
        if not isinstance(cd.get("depth_layers_min"), int) or cd.get("depth_layers_min", 0) < 3:
            errs.append("cinematic_depth.depth_layers_min must be >=3.")
        if not is_num(cd.get("depth_cue_shot_ratio_target")) or not (0.6 <= cd["depth_cue_shot_ratio_target"] <= 1):
            errs.append("cinematic_depth.depth_cue_shot_ratio_target must be 0.6..1.")
        if not is_num(cd.get("hero_shot_interval_sec")) or cd["hero_shot_interval_sec"] > 30:
            errs.append("cinematic_depth.hero_shot_interval_sec must be <=30s.")
        if not isinstance(cd.get("lighting"), str) or not cd.get("lighting", "").strip():
            errs.append("cinematic_depth.lighting required.")
        if not isinstance(cd.get("lens_policy"), str) or not cd.get("lens_policy", "").strip():
            errs.append("cinematic_depth.lens_policy required.")
        if not isinstance(cd.get("rules"), str) or not cd.get("rules", "").strip():
            errs.append("cinematic_depth.rules required.")

    sd = dp.get("sound_design")
    if not isinstance(sd, dict):
        errs.append("sound_design must be an object.")
    else:
        enabled = sd.get("sfx_enabled", True)
        if not isinstance(enabled, bool):
            errs.append("sound_design.sfx_enabled must be boolean")
        for key in ("sfx_layers", "sfx"):
            value = sd.get(key)
            if not isinstance(value, list) or bool(value) != enabled:
                errs.append(f"sound_design.{key} must be non-empty when enabled, [] when disabled")
        pbs = sd.get("per_beat_max_primary_sfx")
        if type(pbs) is not int or pbs not in ((1, 2) if enabled else (0,)):
            errs.append("sound_design.per_beat_max_primary_sfx must be 1..2 if enabled, 0 if disabled")
        if not isinstance(sd.get("mix_policy"), str) or not sd.get("mix_policy", "").strip():
            errs.append("sound_design.mix_policy required.")

    mg = dp.get("mode_grammar")
    if not isinstance(mg, dict):
        errs.append("mode_grammar must be an object.")
    else:
        if mg.get("voice_mode") not in ("voiced", "no_voice", "有口播", "无口播"):
            errs.append("mode_grammar.voice_mode must be voiced/no_voice (or 有口播/无口播).")
        for k in ("voiced", "no_voice"):
            if not isinstance(mg.get(k), str) or not mg.get(k, "").strip():
                errs.append("mode_grammar.%s required." % k)

    vg = dp.get("visual_grammar")
    if not isinstance(vg, dict):
        errs.append("visual_grammar must be an object.")
    else:
        for k in ("rhythm_policy", "motion_policy", "camera_policy", "transition_policy"):
            if not isinstance(vg.get(k), str) or not vg.get(k, "").strip():
                errs.append("visual_grammar.%s required." % k)
        if not isinstance(vg.get("hero_shot_ids"), list) or not vg.get("hero_shot_ids"):
            errs.append("visual_grammar.hero_shot_ids required.")

    if beatgrid is not None:
        duration = beatgrid.get("duration_sec")
        if is_num(duration):
            for b in (n.get("beats") or []) if isinstance(n, dict) else []:
                if isinstance(b, dict) and is_num(b.get("end_sec")) and b["end_sec"] > duration + 0.05:
                    errs.append("narrative beat ends after beatgrid.duration_sec (%.2fs)." % duration)
    return errs, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--beatgrid")
    args = ap.parse_args()
    try:
        dp = json.loads(open(args.file, encoding="utf-8-sig").read())
        bg = json.loads(open(args.beatgrid, encoding="utf-8-sig").read()) if args.beatgrid else None
    except Exception as exc:
        print("ERROR: cannot read JSON: %s" % exc, file=sys.stderr)
        return 2
    errs, warnings = validate(dp, bg)
    for w in warnings:
        print("WARN: " + w)
    if errs:
        for e in errs:
            print("ERROR: " + e, file=sys.stderr)
        print("FAILED: %d error(s)" % len(errs), file=sys.stderr)
        return 1
    beats = dp.get("narrative", {}).get("beats", [])
    apps = dp.get("memory_symbol", {}).get("appearances", [])
    print("OK: beats=%d memory_symbol_appearances=%d hero_shots=%d spatial_depth=%s" % (
        len(beats), len(apps), len(dp.get("visual_grammar", {}).get("hero_shot_ids", [])),
        dp.get("cinematic_depth", {}).get("spatial_depth")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
