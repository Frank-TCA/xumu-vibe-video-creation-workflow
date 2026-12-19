#!/usr/bin/env python3
"""Validate story lineage across stage-1 story_actions → stage-3 dramatization_plan → storyboard (v2.4.0).

Check structure and the preservation of locked fields, not visual or semantic truth:
  * ordered beat_id list identical between story_actions and dramatization_plan;
  * beat_function identical for every beat;
  * every dramatization beat has actor/desire/obstacle/visible_action/reaction/
    consequence/before_state/after_state/proof (already checked by check_dramatization);
  * storyboard shots' dramatization_ref exactly equals the plan mapping;
  * each storyboard shot is mapped to exactly one beat and every beat has shots;
  * visible_action / consequence are not silently replaced by unrelated text
    (approved declarations remain immutable, elaborations belong in the shot fields).

Usage:
    python scripts/check_story_lineage.py project/01_rewrite/story_actions.json --dramatization project/02_story/dramatization_plan.json --storyboard project/02_story/storyboard.json
"""
import argparse
import json
import sys
import unicodedata
from pathlib import Path


def normalized(value):
    # Preserve negations, punctuation and token boundaries (e.g. "1 2" != "12").
    if not isinstance(value, str):
        return ""
    return " ".join(unicodedata.normalize("NFC", value).split())


def similar(a, b):
    """Compare locked declarations. Token overlap missed reversed outcomes."""
    return bool(normalized(a)) and normalized(a) == normalized(b)


def validate(story_actions, dramatization, storyboard=None):
    errs, warnings = [], []
    if not isinstance(story_actions, dict) or not isinstance(story_actions.get("beats"), list):
        return ["story_actions.beats missing"], warnings
    if not isinstance(dramatization, dict) or not isinstance(dramatization.get("beats"), list):
        return ["dramatization_plan.beats missing"], warnings
    a_beats = story_actions["beats"]
    d_beats = dramatization["beats"]
    for label, beats in (("story_actions", a_beats), ("dramatization", d_beats)):
        ids = [b.get("beat_id") for b in beats if isinstance(b, dict)]
        if not ids or len(ids) != len(beats) or not all(normalized(v) for v in ids) or len(set(ids)) != len(ids):
            return [label + ": empty or duplicate beat_id or invalid beat"], warnings
    for b in d_beats:
        shots = b.get("shots")
        if not isinstance(shots,list) or not shots or not all(normalized(s) for s in shots):
            return ["dramatization: missing or invalid shots for "+b["beat_id"]], warnings
    if len(a_beats) != len(d_beats):
        errs.append("beat count differs: story_actions=%d vs dramatization_plan=%d (approved story must be the same acted story)" % (len(a_beats), len(d_beats)))
    for i in range(min(len(a_beats), len(d_beats))):
        a, d = a_beats[i], d_beats[i]
        if not isinstance(a, dict) or not isinstance(d, dict):
            errs.append("beats[%d] must be objects in both files" % i); continue
        tag = "beats[%d] %s/%s" % (i, a.get("beat_id"), d.get("beat_id"))
        if a.get("beat_id") != d.get("beat_id"):
            errs.append("%s: beat_id changed from stage1 to stage3" % tag)
        if a.get("beat_function") != d.get("beat_function"):
            errs.append("%s: beat_function changed from stage1 %r to stage3 %r" % (tag, a.get("beat_function"), d.get("beat_function")))
        for key in ("visible_action", "consequence", "before_state", "after_state"):
            if not similar(a.get(key), d.get(key)):
                errs.append(f"{tag}: locked {key} changed. Preserve approved wording, "
                            "elaborate in shots or return to rewrite confirmation.")
        if "causes_next" in a:
            expected = a_beats[i+1]["beat_id"] if i+1 < len(a_beats) else "END"
            if a["causes_next"] != expected:
                errs.append(f"{tag}: causes_next must be {expected}")
    # storyboard mapping
    if storyboard is not None:
        shots = storyboard.get("shots") if isinstance(storyboard, dict) else None
        if not isinstance(shots, list):
            errs.append("storyboard.shots missing")
        else:
            if not shots or not all(isinstance(s, dict) and normalized(s.get("shot_id")) for s in shots):
                return errs + ["storyboard has missing or invalid shot_id"], warnings
            beat_map = {}
            for d in d_beats:
                if isinstance(d, dict):
                    for sid in d["shots"] if isinstance(d.get("shots"), list) else []:
                        if sid in beat_map:
                            errs.append("storyboard shot %s mapped to multiple beats (%s, %s)" % (sid, beat_map[sid], d.get("beat_id")))
                        beat_map[sid] = d.get("beat_id")
            sb_ids = []
            for s in shots:
                if not isinstance(s, dict):
                    continue
                sid = s.get("shot_id"); sb_ids.append(sid)
                ref = s.get("dramatization_ref")
                if not ref:
                    errs.append("storyboard %s missing dramatization_ref" % sid)
                elif beat_map.get(sid) != ref:
                    errs.append("storyboard %s dramatization_ref=%r but plan maps shot to %r" % (sid, ref, beat_map.get(sid)))
            if len(sb_ids) != len(set(sb_ids)) or sb_ids != list(beat_map):
                errs.append("storyboard must cover every mapped shot exactly once in beat order")
            for sid, bid in beat_map.items():
                if sid not in sb_ids:
                    errs.append("dramatization beat %s references missing storyboard shot %s" % (bid, sid))
    return errs, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("story_actions")
    ap.add_argument("--dramatization", required=True)
    ap.add_argument("--storyboard", required=True)
    args = ap.parse_args()
    try:
        sa = json.loads(Path(args.story_actions).read_text(encoding="utf-8-sig"))
        dr = json.loads(Path(args.dramatization).read_text(encoding="utf-8-sig"))
        sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8-sig"))
    except Exception as exc:
        print("ERROR: cannot read JSON: %s" % exc, file=sys.stderr)
        return 2
    errs, warnings = validate(sa, dr, sb)
    for w in warnings:
        print("WARN: " + w)
    if errs:
        for e in errs:
            print("ERROR: " + e, file=sys.stderr)
        print("FAILED: %d lineage error(s)" % len(errs), file=sys.stderr)
        return 1
    print("OK: story lineage: beats=%d, ordered beat_ids/functions preserved, storyboard shots mapped consistently" % len(sa.get("beats", [])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
