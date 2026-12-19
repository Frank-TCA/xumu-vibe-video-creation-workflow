#!/usr/bin/env python3
"""Check full catalog coverage, per-project search trace and the director's evidence."""
import argparse
from datetime import datetime
from pathlib import Path
import re
import sys

if __package__:
    from .scan_references import ARCHIVE, METHOD, VERSION, catalog, digest, file_digest, load, rank, receipt
else:
    from scan_references import ARCHIVE, METHOD, VERSION, catalog, digest, file_digest, load, rank, receipt

EXPECTED = {
    "P00": 46, "P01": 13, "P02": 60, "P03": 14, "P04": 11, "P05": 13,
    "P06": 18, "P07": 7, "P08": 17, "P09": 8, "P10": 22, "P11": 34,
    "P12": 20, "P13": 13, "P14": 20, "P15": 24,
}
DECISIONS = {"reference_only", "borrow_mechanism", "adapt", "reject", "self_create", "adopt"}


def nonempty(v, n=1):
    return isinstance(v, str) and len(v.strip()) >= n


def names(items):
    return isinstance(items, list) and bool(items) and all(nonempty(v) for v in items) and len(set(items)) == len(items)


def _validate(data, project_root=None, stage=None):
    errs = []
    which = data.get("stage")
    if which not in ("stage0", "stage4") or (stage is not None and which != "stage" + str(stage)):
        return ["reference scan has wrong or missing stage"]
    early = which == "stage0"
    rows = catalog()
    root = Path(project_root).resolve() if project_root else None
    if data.get("schema_version") != VERSION or data.get("source_data") != ARCHIVE:
        errs.append("expected v2.4.0 archive and source_data")
    if data.get("scanned_total") != 340 or data.get("expected_total") != 340 or data.get("scanned_by_category") != EXPECTED:
        errs.append("must scan all 340 reference records in the 16 categories")
    targets = data.get("targets")
    if not names(targets):
        return errs + ["targets must be a nonempty list of unique schemes/events or shot IDs"]
    query = data.get("query")
    if not nonempty(query, 2) or not nonempty(data.get("coverage_note"), 4):
        return errs + ["query and coverage_note required"]
    cases = data.get("cases", [])
    ranked = rank(rows, query, cases)
    by_case = {c["case_id"]: c for c in cases}
    if root or "ranked" in data:
        if root and data.get("project") != root.name:
            errs.append("project mismatch: regenerate this project's search ledger")
        if data.get("archive_sha256") != digest(rows) or data.get("scan_method") != METHOD:
            errs.append("stale/missing archive digest or scan method")
        if data.get("ranked") != ranked or data.get("scan_sha256") != receipt(data):
            errs.append("ranked inventory or search receipt mismatch; rerun scan_references.py")
        ts = datetime.fromisoformat(data.get("scanned_at", ""))
        if ts.tzinfo is None:
            errs.append("scanned_at must include timezone")
    if not early:
        if data.get("director_decision_file") != "04_assets/selection/director_decision.md" or not nonempty(data.get("reference_basis"), 6):
            errs.append("stage4 requires director_decision_file and reference_basis")
        if root:
            board = root / "02_story/storyboard.json"
            if data.get("storyboard_sha256") != file_digest(board):
                errs.append("stage4 storyboard changed after search")
            if not set(targets) <= {shot["shot_id"] for shot in load(board)["shots"]}:
                errs.append("stage4 target not in current storyboard")
    elif (not nonempty(data.get("director_decision"), 4) or not nonempty(data.get("scan_method"), 4)
          or any(re.fullmatch(r"S\d+", target, re.I) for target in targets)):
        errs.append("stage0 requires scheme/event targets, scan_method and director_decision")
    hits = data.get("reference_hits")
    if not isinstance(hits, list) or len(hits) < 3:
        return errs + ["at least three different references required; adoption is optional"]
    seen = set()
    for hit in hits:
        rid = hit.get("id")
        if rid in seen or rid not in rows:
            errs.append("unknown or repeated reference ID: " + str(rid))
            continue
        seen.add(rid)
        if (hit.get("name") != rows[rid]["full_name"] or not nonempty(hit.get("reference_type"))
                or not nonempty(hit.get("used_for"))):
            errs.append("invalid reference name/type/use: " + rid)
    mapping = {}
    if early:
        for scheme in data.get("per_scheme_refs", []):
            key, ids = scheme.get("scheme"), scheme.get("reference_ids")
            if (key not in targets or key in mapping or not names(ids) or not set(ids) <= seen
                    or not nonempty(scheme.get("decision"))):
                errs.append("invalid per_scheme_refs entry: " + str(key))
                continue
            if len(set(ids)) < 3:
                errs.append("at least three distinct references per scheme: "+key)
            mapping[key] = set(ids)
        if set(mapping) != set(targets):
            errs.append("each stage0 scheme/event needs its own references and decision")
    trans = data.get("reference_translations")
    if not isinstance(trans, list) or len(trans) < 3:
        return errs + ["at least three unique reference translations required"]
    unique = set()
    translated = set()
    resolved = {name: set() for name in targets}
    for i, item in enumerate(trans):
        rid = item.get("ref_id")
        dest = item.get("applied_to_schemes" if early else "applied_to_shots")
        prefix = "reference_translations[%d]: " % i
        if (rid not in seen or not names(dest) or not set(dest) <= set(targets)
                or ("applied_to_shots" if early else "applied_to_schemes") in item):
            errs.append(prefix + "unknown reference or target for this stage")
            continue
        decision, level = item.get("decision"), item.get("level")
        if decision not in DECISIONS or level not in {"metadata", "demo", "source", "trial"}:
            errs.append(prefix + "decision and level must use supported values")
        for key, n in (("mechanism", 4), ("translation", 6), ("reason", 4), ("source", 4)):
            if not nonempty(item.get(key), n):
                errs.append(prefix + key + " is missing")
        if level == "metadata":
            if item.get("source") != rows[rid]["url"] or decision in {"adopt", "adapt", "borrow_mechanism"}:
                errs.append(prefix + "metadata needs the archive URL and cannot prove adoption or mechanism borrowing")
        else:
            case = by_case.get(item.get("case_id"), {})
            if (case.get("ref_id"), case.get("source"), case.get("level")) != (rid, item.get("source"), level):
                errs.append(prefix + "missing or mismatched case evidence")
        if decision in {"adopt", "adapt"} and (early or level != "trial" or not nonempty(item.get("license_check"), 4)):
            errs.append(prefix + "direct adoption/adaptation requires stage4 trial and license_check")
        if decision in {"adopt", "adapt"} and root and not early:
            evidence = (root / item.get("proof", "")).resolve()
            if root not in evidence.parents or not evidence.is_file() or not evidence.stat().st_size:
                errs.append(prefix + "trial proof must exist inside this project")
            elif item.get("proof_sha256") != file_digest(evidence):
                errs.append(prefix + "trial proof hash mismatch")
        for target in dest:
            row = (rid, re.sub(r"\s+", "", item.get("mechanism", "")).casefold(), target)
            if row in unique:
                errs.append(prefix + "duplicate mechanism/target")
            unique.add(row)
            resolved[target].add(rid)
        translated.add(rid)
    if len(translated) < 3:
        errs.append("at least three distinct reference IDs must be evaluated")
    if early and resolved != mapping:
        errs.append("scheme references and translated target links differ")
    return errs


def validate(data, project_root=None, stage=None):
    try:
        return _validate(data, project_root, stage)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return ["invalid scan or missing project evidence: " + str(exc)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", type=Path)
    ap.add_argument("--stage", choices=("0", "4"))
    ap.add_argument("--project-root", type=Path, help="check real inventory and storyboard binding")
    args = ap.parse_args()
    try:
        data = load(args.file)
    except (OSError, ValueError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    errs = validate(data, args.project_root, args.stage)
    for err in errs:
        print("ERROR:", err, file=sys.stderr)
    if errs:
        return 1
    mode = "project: 340 ranked records verified" if args.project_root else "structure only, not a project receipt"
    print("OK:", data["stage"], mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
