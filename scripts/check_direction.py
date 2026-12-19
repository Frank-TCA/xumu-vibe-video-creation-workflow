#!/usr/bin/env python3
"""Cross-check editable stage 3 plans. These tests never certify what viewers saw."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

from check_story_lineage import normalized

# Flag typical leaked production notes. A film about cameras can explicitly
# document an intentional exception in a caption's editorial_reason.
PRODUCTION_NOTE = re.compile(
    r"穹顶大远景|金墨引语落定|三张题卷压落|[·｜|]\s*(?:大远景|中景|微距|推进|拉远|特写)|"
    r"^\s*(?:镜号|导演备注|焦段|机位|运镜|样片|shot[_ ]?id|camera_move|S\d{2,}\s*[·:：])", re.I)


def number(t):
    return type(t) in (float, int) and math.isfinite(t)


def fields(obj, names, label, errors):
    for key in names.split():
        if not normalized(obj.get(key)):
            errors.append(f"{label}.{key} must be meaningful text")


def check_captions(cues, shots, silent, duration, aligned, scheduled, tol, errors):
    if not isinstance(cues, list) or (silent and not cues):
        errors.append("captions must be a list, non-empty for no_voice")
        return
    seen, edges, active = {}, [], []
    for c in cues:
        a, b = c["start_s"], c["end_s"]
        fields(c, "id text", "caption", errors)
        cid = c["id"]
        if cid in seen:
            errors.append(f"duplicate caption {cid}")
        seen[cid] = c
        if not (number(a) and number(b) and 0 <= a < b <= duration + 1e-6):
            errors.append(f"{cid} caption outside timeline")
            continue
        if silent and b-a < 2.2-1e-6:
            errors.append(f"{cid} readable duration shorter than 2.2 s")
        if not aligned(a):
            errors.append(f"{cid} caption onset off downbeat")
        if not any(abs(a-t)<=tol for t in scheduled):
            errors.append(f"{cid} caption onset missing from change_events")
        if PRODUCTION_NOTE.search(c["text"]) and not normalized(c.get("editorial_reason")):
            errors.append(f"{cid} possible production note in caption")
        lines = len(c["text"].splitlines())
        edges.extend([(a, lines), (b, -lines)])
        active.append(c)
    count = 0
    for _, change in sorted(edges):  # drop ending captions before adding new ones
        count += change
        if count > 2:
            errors.append("more than two simultaneous caption lines")
            break
    used = set()
    for s in shots:
        sid = s["shot_id"]
        a, b = s["start"], s["start"]+s["duration"]
        visible = [c for c in active if min(b, c["end_s"]) - max(a, c["start_s"]) > 1e-6]
        used.update(c["id"] for c in visible)
        if silent and (not isinstance(s["rewrite_ref"],list) or any(c["id"] not in s["rewrite_ref"] for c in visible)):
            errors.append(f"{sid} missing caption in rewrite_ref")
        # Compare the audience text, not camera notes or motion descriptions.
        if not isinstance(s["copy_lines"], list) or not all(isinstance(x,str) for x in s["copy_lines"]):
            errors.append(f"{sid} copy_lines must list audience text")
            continue
        actual = "".join("".join(s["copy_lines"]).split())
        expected = "".join("".join(c["text"] for c in visible).split())
        if actual != expected:
            errors.append(f"{sid} copy_lines mismatch with caption windows")
    if set(seen)-used:
        errors.append("caption not covered by a shot")


def check_plan(direction, board, story, matrix, director, grid, errors, warnings):
    fields(direction, "claim wrong_reading disproof", "direction", errors)
    if len({normalized(direction[k]) for k in ("claim","wrong_reading","disproof")}) < 3:
        errors.append("claim, wrong reading and disproof must be distinct")
    shots = board["shots"]
    ids = [s["shot_id"] for s in shots]
    by_id = dict(zip(ids, shots))
    if not ids or len(by_id) != len(shots):
        raise ValueError("shots missing or duplicate")
    fps = board["fps"]
    if not number(fps) or fps <= 0:
        raise ValueError("invalid fps")
    tol = 1/fps + 1e-6
    downbeats = [v["time_sec"] for v in grid["downbeats"]]
    if not downbeats or not all(number(t) for t in downbeats):
        raise ValueError("invalid downbeats")
    def aligned(t):
        return any(abs(t-d) <= tol for d in downbeats)
    duration = board["total_duration_sec"]
    if not number(duration) or duration<=0 or abs(duration-grid["duration_sec"])>tol:
        raise ValueError("beatgrid duration vs storyboard")
    sound = director["sound_design"]
    enabled = sound.get("sfx_enabled", True)
    if type(enabled) is not bool:
        raise ValueError("sfx_enabled must be boolean")
    if not enabled and (sound["sfx"] != [] or sound["sfx_layers"] != []):
        errors.append("disabled SFX in director plan must be empty")
    if enabled:
        for e in sound["sfx"]:
            if not number(e["time_sec"]) or not 0 <= e["time_sec"] < duration or not aligned(e["time_sec"]):
                errors.append("SFX outside timeline or off downbeat")
    beats = {b["beat_id"]: b for b in story["beats"]}
    if not beats or len(beats) != len(story["beats"]):
        raise ValueError("missing or duplicate story beats")
    covered = {bid:[] for bid in beats}
    cursor = 0
    scheduled = set()
    shot_schedule = {}
    for s in shots:
        sid, ref = s["shot_id"], s["dramatization_ref"]
        covered[ref].append(s)
        a, length = s["start"],s["duration"]
        if not number(a) or not number(length) or a<0 or length<=0:
            raise ValueError(f"{sid} invalid time window")
        if abs(a-cursor)>tol or not aligned(a):
            errors.append(f"{sid} timeline gap, overlap or off-beat cut")
        cursor = a+length
        changes = s["change_events"]
        if not changes or not any(abs(e["time_sec"]-a) <= tol for e in changes):
            errors.append(f"{sid} missing change at shot start")
        shot_schedule[sid] = set()
        for e in changes:
            t = e["time_sec"]
            if not number(t) or not a <= t < cursor or not aligned(t):
                errors.append(f"{sid} off-beat or out-of-shot change event")
            scheduled.add(t)
            shot_schedule[sid].add(t)
        if not enabled and (s["sfx"] != [] or s["sfx_layer"] != []):
            errors.append(f"{sid} SFX present when disabled")
        for e in s["sfx"]:
            t = e["time_sec"] if "time_sec" in e else a+e["time_offset"]
            if not number(t) or not a <= t < cursor or not aligned(t):
                errors.append(f"{sid} off-beat or out-of-shot SFX")
        before, sep, after = s["state_change"].replace("->","→").partition("→")
        if not sep or not normalized(before) or not normalized(after) or normalized(before)==normalized(after):
            errors.append(f"{sid} no visible state change")
    if abs(cursor-duration)>tol:
        errors.append("last shot does not end with timeline")
    if [s["shot_id"] for group in covered.values() for s in group] != ids:
        errors.append("shots do not follow approved story beat order")
    for bid, group in covered.items():
        if not group:
            errors.append(f"{bid} has no shots")
            continue
        # Keep the approved endpoints. Individual shots can add intermediate states.
        first = group[0]["state_change"].replace("->","→").split("→")[0]
        last = group[-1]["state_change"].replace("->","→").split("→")[-1]
        for key, text in (("before_state",first),("after_state",last)):
            if normalized(beats[bid][key]) != normalized(text):
                errors.append(f"{bid} shot endpoint differs from approved {key}")
    if len(shots)>=5:
        for key in ("subject_action","motion_plan","detail_notes","depth_layers","assets"):
            if len({json.dumps(s[key],sort_keys=True) for s in shots})==1:
                warnings.append(f"all shots reuse {key}: inspect repeated staging before approval")

    pairs = matrix["pairs"]
    summary = matrix["summary"]
    if (len(pairs) != len(shots)-1 or summary["pair_count"] != len(pairs)
            or summary["pair_pass_count"] != len(pairs) or summary["pair_pass_ratio"] != 1):
        errors.append("continuity matrix does not cover all boundaries")
    for s,n,p in zip(shots,shots[1:],pairs):
        if (s["shot_id"],n["shot_id"]) != (p["from_shot"],p["to_shot"]):
            errors.append("misordered continuity pair for "+s["shot_id"])
        if s["shot_link"]["to_shot"] != n["shot_id"] or p["pass"] is not True:
            errors.append("continuity link incomplete for "+s["shot_id"])
        for k in ("primary_link","carried_anchor","sound_bridge","link_strength","beat_index",
                  "secondary_links","screen_anchor","motion_direction","cut_on_action"):
            if k not in p and k in ("secondary_links","screen_anchor","motion_direction","cut_on_action"):
                continue
            if p[k]!=s["shot_link"][k]:
                errors.append(f"{s['shot_id']} stale continuity matrix field {k}")
    parts = director["narrative"]["beats"]
    if [sid for p in parts for sid in p["shot_ids"]] != ids:
        errors.append("director beat shots do not match storyboard in order")
    if set(director["visual_grammar"]["hero_shot_ids"])-set(ids):
        errors.append("unknown hero shot")
    for part in parts:
        block = [by_id[sid] for sid in part["shot_ids"]]
        if not block or abs(part["start_sec"]-block[0]["start"])>tol or abs(
                part["end_sec"]-block[-1]["start"]-block[-1]["duration"])>tol:
            errors.append("director beat bounds mismatch with shots")
    for ref in director["memory_symbol"]["appearances"]:
        if ref["shot_id"] not in by_id:
            errors.append("unknown memory symbol shot")
    for loop in director["narrative"]["open_loops"]:
        if ids.index(loop["setup_shot"]) >= ids.index(loop["payoff_shot"]):
            errors.append("payoff must follow setup")

    silent = director["mode_grammar"]["voice_mode"] in ("no_voice","无口播")
    check_captions(direction["captions"],shots,silent,duration,aligned,scheduled,tol,errors)
    events = direction["events"]
    if not isinstance(events,list) or not events:
        raise ValueError("missing causal proof events")
    early = False
    for e in events:
        sid = e["shot_id"]
        fields(e, "trigger result without_trigger risk trial", sid, errors)
        if len({normalized(e[k]) for k in ("trigger","result","without_trigger")})<3:
            errors.append(f"{sid} specify distinct trigger, result and no-trigger prediction")
        a,b = e["trigger_s"],e["result_s"]
        if not number(a) or not number(b) or not 0 <= a < b < duration:
            errors.append(f"{sid} trigger must precede result on the timeline")
            continue
        for at,target in ((a,sid),(b,e.get("result_shot_id",sid))):
            s=by_id[target]
            if not s["start"] <= at < s["start"]+s["duration"]:
                errors.append(f"{target} cause or result outside named shot")
            if not aligned(at) or not any(abs(at-t)<=tol for t in shot_schedule[target]):
                errors.append(f"{target} cause or result not in change_events on a downbeat")
        if b < shots[min(4,len(shots)-1)]["start"]+shots[min(4,len(shots)-1)]["duration"]:
            early = True
    if not early:
        errors.append("first five shots lack a demonstrable cause and visible result")


def validate(direction, board, story, matrix, director, grid):
    errors,warnings=[],[]
    try:
        check_plan(direction,board,story,matrix,director,grid,errors,warnings)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError) as exc:
        errors.append("invalid or missing direction input: "+str(exc))
    return errors,warnings


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    for name in ("direction","storyboard","story-actions","continuity","director","beatgrid"):
        p.add_argument("--"+name,type=Path)
    args=p.parse_args()
    root=args.project
    def get(path,rel):
        return json.loads((path or root/rel).read_text("utf-8-sig"))
    try:
        errors,warnings=validate(
            get(args.direction,"02_story/direction.json"),
            get(args.storyboard,"02_story/storyboard.json"),
            get(args.story_actions,"01_rewrite/story_actions.json"),
            get(args.continuity,"02_story/continuity_matrix.json"),
            get(args.director,"02_story/director_plan.json"),
            get(args.beatgrid,"05_audio/doc/beatgrid.json" if (root/"05_audio/doc/beatgrid.json").is_file() else "02_story/beatgrid.json"))
    except (ValueError,OSError) as exc:
        print("ERROR:",exc,file=sys.stderr)
        return 2
    for issue in warnings:
        print("WARN:",issue)
    for issue in errors:
        print("ERROR:",issue,file=sys.stderr)
    if errors:
        return 1
    print("OK: direction plan, causal timing, continuity and captions. Render & viewer review still required.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
