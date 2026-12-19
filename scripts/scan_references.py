#!/usr/bin/env python3
"""Two independent, local-only 340-repository searches. Scores order reading, never adoption."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = "references/archive/projects.json"
DEST = {"0": "00_brief/reference_scan_stage0.json", "4": "04_assets/selection/scan_coverage.json"}
VERSION = "2.4.0"
METHOD = "lexical-v1/340: name 4, note 3, subject 1, local cases 4; zero scores included"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def file_digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for buf in iter(lambda: stream.read(1 << 20), b""):
            h.update(buf)
    return h.hexdigest()


def catalog():
    items = load(ROOT / ARCHIVE)
    rows = {item["id"]: item for item in items}
    if len(rows) != 340 or len(items) != 340:
        raise ValueError("archive must contain 340 unique records")
    return rows


def terms(text):
    """ASCII words and overlapping CJK bigrams, no network or model dependency."""
    result = set()
    for part in re.findall(r"[a-z0-9]+|[\u3400-\u9fff]+", text.casefold()):
        if part[0].isascii() or len(part) <= 2:
            result.add(part)
        else:
            result.update(part[i:i + 2] for i in range(len(part)-1))
    return result


def validate_cases(cases, rows):
    if not isinstance(cases, list):
        raise ValueError("casebook must be a JSON list")
    identifiers = set()
    for item in cases:
        if not isinstance(item, dict) or item.get("ref_id") not in rows:
            raise ValueError("casebook has an unknown reference")
        for key in ("case_id", "source", "mechanism", "locator", "limit", "level"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError("casebook record missing " + key)
        if item["case_id"] in identifiers or item["level"] not in ("source", "demo", "trial"):
            raise ValueError("case_id must be unique; level=source/demo/trial")
        identifiers.add(item["case_id"])
        if item["level"] == "demo" and not re.search(r"(?:\d+:\d+|\d+(?:\.\d+)?\s*(?:s|秒))", item["locator"]):
            raise ValueError("demo case must provide a timecode e.g. 00:03–00:06")
        if item["level"] == "trial" and not str(item.get("result") or "").strip():
            raise ValueError("trial case must record the observed result")
    return cases


def rank(rows, query, cases):
    words = terms(query)
    if not words:
        raise ValueError("supply an action or implementation question")
    matches = {}
    for case in validate_cases(cases, rows):
        matches.setdefault(case["ref_id"], []).append(case)
    ranking = []
    for rid, repo in rows.items():
        evidence = matches.get(rid, [])
        fields = [
            (4, repo["full_name"]), (3, repo["note"]),
            (1, " ".join(str(repo.get(k) or "") for k in ("source_major", "source_sub", "layer"))),
            (4, " ".join(x["mechanism"] + " " + str(x.get("result", "")) for x in evidence))
        ]
        score = 0
        found = set()
        for weight, field in fields:
            hit = words & terms(field)
            score += weight * len(hit)
            found.update(hit)
        ranking.append({"id": rid, "score": score, "matches": sorted(found)})
    return sorted(ranking, key=lambda r: (-r["score"], r["id"]))


def save(path, data):
    """Preserve a previous human-edited ledger, then install the new one atomically."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = path.read_bytes()
        history = path.parent / ".xumu-history" / (path.stem + "-" + hashlib.sha256(old).hexdigest() + ".json")
        history.parent.mkdir(exist_ok=True)
        if not history.exists():
            history.write_bytes(old)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    Path(stream.name).replace(path)


def scan(project, stage, query=None, targets=None, cases=None, decisions=None):
    project = Path(project).resolve()
    stage = str(stage)
    if stage not in DEST:
        raise ValueError("stage must be 0 or 4")
    base = decisions or {}
    if base and base.get("stage") != "stage" + stage:
        raise ValueError("wrong decision stage")
    query = query or base.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("--query required")
    cases = base.get("cases", []) if cases is None else cases
    rows = catalog()
    ranked = rank(rows, query, cases)
    targets = targets or base.get("targets")
    storyboard_hash = None
    if stage == "4":
        board = project / "02_story/storyboard.json"
        ids = [shot["shot_id"] for shot in load(board)["shots"]]
        if not ids or len(set(ids)) != len(ids):
            raise ValueError("storyboard needs unique shot ids")
        targets = targets or ids
        if not set(targets) <= set(ids):
            raise ValueError("unknown target in storyboard")
        storyboard_hash = file_digest(board)
    if (not isinstance(targets, list) or not targets or
            any(not isinstance(t, str) or not t.strip() for t in targets) or len(set(targets)) != len(targets)):
        raise ValueError("provide unique --target scheme/event names or shot ids")
    hits = base.get("reference_hits") or [
        {"id": r["id"], "name": rows[r["id"]]["full_name"], "reference_type": "metadata", "used_for": query}
        for r in ranked[:5] if r["score"] > 0
    ]
    field = "applied_to_schemes" if stage == "0" else "applied_to_shots"
    translations = base.get("reference_translations") or [
        {"ref_id": hit["id"], field: [], "mechanism": "", "translation": "",
         "decision": "", "level": "metadata", "source": rows[hit["id"]]["url"],
         "reason": "", "case_id": None} for hit in hits
    ]
    data = {
        "schema_version": VERSION, "stage": "stage" + stage, "project": project.name,
        "scanned_at": datetime.now(timezone.utc).isoformat(), "source_data": ARCHIVE,
        "archive_sha256": digest(rows), "scanned_total": len(ranked), "expected_total": len(rows),
        "scanned_by_category": dict(sorted(Counter(r["category"] for r in rows.values()).items())),
        "scan_method": METHOD, "query": query.strip(), "targets": targets,
        "cases": cases, "ranked": ranked, "reference_hits": hits,
        "reference_translations": translations,
        "coverage_note": "逐条检索本机归档与案例快照。元数据命中不代表已看演示、已安装或已获许可。",
    }
    if stage == "0":
        data.update(director_decision=base.get("director_decision", ""),
                    per_scheme_refs=base.get("per_scheme_refs") or [
                        {"scheme": target, "reference_ids": [], "decision": ""} for target in targets])
    else:
        data.update(storyboard_sha256=storyboard_hash,
                    director_decision_file="04_assets/selection/director_decision.md",
                    reference_basis=base.get("reference_basis", ""))
    data["scan_sha256"] = receipt(data)
    return data


def receipt(data):
    return digest({k: data[k] for k in ("stage", "scanned_at", "archive_sha256", "scan_method",
                                       "query", "targets", "cases", "ranked", "storyboard_sha256") if k in data})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", type=Path)
    ap.add_argument("--stage", choices=sorted(DEST), required=True)
    ap.add_argument("--query", help="action question with useful terms, e.g. 接口 接触 景深 Blender")
    ap.add_argument("--target", action="append", help="repeatable: scheme/event at 0, shot ID at 4")
    ap.add_argument("--casebook", type=Path, help="JSON list of local source/demo/trial notes")
    ap.add_argument("--decisions", type=Path, help="reuse explicit director choices, rescan all records")
    args = ap.parse_args()
    try:
        project = args.project.resolve()
        result = scan(project, args.stage, args.query, args.target,
                      load(args.casebook) if args.casebook else None,
                      load(args.decisions) if args.decisions else None)
        path = project / DEST[args.stage]
        save(path, result)
        rows = catalog()
        print("Scanned 340 metadata records. Complete director choices and run check_reference_scan.py:", path)
        for item in result["ranked"][:10]:
            if item["score"] <= 0:
                break
            print(item["id"], item["score"], rows[item["id"]]["full_name"], " ".join(item["matches"]))
        if result["ranked"][0]["score"] == 0:
            print("No term matches. Try concrete mechanism or engine terms. No assets selected.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
