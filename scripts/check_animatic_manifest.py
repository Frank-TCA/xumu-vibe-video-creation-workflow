#!/usr/bin/env python3
"""Validate the four mandatory moving previews and 6–10 distinct stills."""
import argparse
import json
import sys
from pathlib import Path

from media_probe import intervals, number, probe_still, probe_video

ROLES = {"opening": "开场", "climax": "高潮", "middle": "中段", "ending": "收尾"}


def _relative(root, value):
    if not isinstance(value, str) or not value.strip() or Path(value).is_absolute():
        raise ValueError(f"expected a project-relative file: {value!r}")
    if root is None:
        if ".." in Path(value).parts:
            raise ValueError("file must be inside project")
        return Path(value)
    path = (root / value).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"path must point to a file inside the project: {value}")
    return path


def validate(doc, project_root=None):
    errors = []
    if not isinstance(doc, dict):
        return ["animatic_manifest must be an object"], []
    segs = doc.get("segments")
    stills = doc.get("key_stills")
    if not isinstance(segs, list) or len(segs) < 4:
        return ["segments must cover opening, climax, middle and ending"], []
    if not isinstance(stills, list) or not 6 <= len(stills) <= 10:
        errors.append("key_stills must contain 6–10 distinct image paths")
        stills = []
    root = Path(project_root).resolve() if project_root is not None else None
    rows = []
    if root:
        try:
            board = (root / "02_story/storyboard.json").read_text("utf-8-sig")
            rows = intervals(json.loads(board))
        except Exception as exc:
            errors.append(f"invalid animatic storyboard: {exc}")
    ids, roles, spans, paths, visuals = set(), set(), set(), set(), set()
    for i, seg in enumerate(segs):
        try:
            sid = seg["segment_id"]
            label = seg["label"]
            if not all(isinstance(v, str) and v.strip() for v in (sid, label)):
                raise ValueError("segment_id and label required")
            if sid in ids:
                raise ValueError(f"duplicate segment_id {sid}")
            ids.add(sid)
            inferred = [key for key, word in ROLES.items() if word in label]
            role = seg.get("role") or (inferred[0] if len(inferred) == 1 else "extra")
            if role not in (*ROLES, "extra"):
                raise ValueError(f"unknown role {role}")
            roles.add(role)
            start, end = (number(seg[k], k) for k in ("start_s", "end_s"))
            if start < 0 or end <= start:
                raise ValueError("expected 0 <= start_s < end_s")
            span = (round(start, 3), round(end, 3))
            if span in spans:
                raise ValueError("duplicate preview interval")
            spans.add(span)
            if role == "middle" and not 4.999 <= end-start <= 8.001:
                raise ValueError("middle segment must cover 5–8 seconds")
            shots = seg["shots"]
            if (not isinstance(shots, list) or not shots
                    or not all(isinstance(v, str) and v.strip() for v in shots)
                    or len(set(shots)) != len(shots)):
                raise ValueError("ordered shot IDs required")
            p = _relative(root, seg["file"])
            if p in paths or p.suffix.lower() != ".mp4":
                raise ValueError("duplicate segment or invalid MP4 extension")
            paths.add(p)
            if rows:
                expected = [key for key, a, b in rows if a < end-.001 and start+.001 < b]
                if shots != expected or end > rows[-1][2] + .001:
                    raise ValueError(f"interval mismatch, expected shots {expected}")
                if role == "opening" and (start > .001 or abs(end-rows[:5][-1][2]) > .001):
                    raise ValueError("opening must cover exactly the first five shots")
                if role == "ending" and abs(end-rows[-1][2]) > .001:
                    raise ValueError("ending must reach the last shot's end")
                if role == "middle" and (start == 0 or end >= rows[-1][2]):
                    raise ValueError("middle preview must be internal to the film")
            if root:
                info = probe_video(p)
                if abs(info["duration_s"] - (end-start)) * info["fps"] > 1.001:
                    raise ValueError(f"{p.name} duration does not match declared interval")
                if not info["has_motion"]:
                    raise ValueError("static preview has no visual change")
                key = info["visual_sha256"]
                if key in visuals:
                    raise ValueError("duplicate decoded preview content")
                visuals.add(key)
        except Exception as exc:
            errors.append(f"segments[{i}]: {exc}")
    if not set(ROLES).issubset(roles):
        errors.append(f"missing required segment roles: {sorted(set(ROLES)-roles)}")
    for i, path in enumerate(stills):
        try:
            p = _relative(root, path)
            if p in paths or p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}:
                raise ValueError(f"duplicate or invalid still path: {p}")
            paths.add(p)
            if root:
                key = probe_still(p)["visual_sha256"]
                if key in visuals:
                    raise ValueError("duplicate decoded still content")
                visuals.add(key)
        except Exception as exc:
            errors.append(f"key_stills[{i}]: {exc}")
    return errors, []


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", type=Path)
    ap.add_argument("--project-root", type=Path)
    args = ap.parse_args()
    try:
        doc = json.loads(args.file.read_text("utf-8-sig"))
        errors, _ = validate(doc, args.project_root)
    except Exception as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    if errors:
        for e in errors:
            print("ERROR:", e, file=sys.stderr)
        return 1
    print("OK: animatic manifest", "media verified" if args.project_root else "structure only, no media verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
