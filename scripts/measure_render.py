#!/usr/bin/env python3
"""Measure every shot in the declared scope. A sample uses the first five shots."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from media_probe import intervals, measure


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", type=Path)
    ap.add_argument("--storyboard", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scope", default="full", choices=("sample", "full"))
    ap.add_argument("--size", help="WIDTHxHEIGHT, by default 64px long edge, source aspect ratio")
    ap.add_argument("--max-shots", type=int, help="legacy ceiling, fails instead of skipping shots")
    args = ap.parse_args()
    try:
        if args.out.resolve() in (args.video.resolve(), args.storyboard.resolve()):
            raise ValueError("output must not overwrite either input")
        if args.max_shots is not None:
            total = len(intervals(json.loads(args.storyboard.read_text("utf-8-sig"))))
            required = min(total, 5) if args.scope == "sample" else total
            if required > args.max_shots:
                raise ValueError(f"--max-shots would omit required shots ({required}); remove the flag")
        result = measure(args.video, args.storyboard, args.scope, args.size)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=args.out.parent, mode="w", encoding="utf-8", newline="\n", delete=False) as tmp:
            json.dump(result, tmp, ensure_ascii=False, indent=2, allow_nan=False)
            tmp.write("\n")
        Path(tmp.name).replace(args.out)
    except Exception as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    print("OK:", args.out, args.scope, result["summary"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
