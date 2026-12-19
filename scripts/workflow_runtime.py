"""Version lock, project-local paths, and six user-only decisions."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "2.4.0"
GATES = ("爆款改写方案", "改写稿", "九项需求", "分镜与预演", "前五镜 A/B", "成片预览")
STAGES = (0, 1, 2, 3, 6, 9)
TARGET = {0:0, 1:1, 2:2, 3:3, 4:4, 6:4, 8:5, 9:5, 10:6}
RECORD = "00_brief/gates.json"
STATE = "00_brief/run_state.json"
LOCK = "00_brief/workflow.lock.json"
BOARD = "02_story/storyboard.json"
DELIVERY = "00_brief/delivery.json"
ARTIFACTS = (
 ("01_rewrite/schemes.json","00_brief/reference_scan_stage0.json"),
 ("01_rewrite/rewrite.md","01_rewrite/story_actions.json","01_rewrite/narrative_arc.md","01_rewrite/retention_curve.md","01_rewrite/approved_copy.json"),
 ("00_brief/brief.md",DELIVERY),
 (BOARD,"02_story/storyboard.md","02_story/direction.json","02_story/dramatization_plan.json",
  "02_story/animatic/animatic_manifest.json","02_story/hook_variants.json","02_story/director_plan.json",
  "02_story/continuity_matrix.json","02_story/rhythm_plan.json","02_story/visual_style.md","02_story/look_kit.md"),
 ("07_qa/sample_manifest.json",),
 ("07_qa/full_manifest.json",),
)

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as src:
        for block in iter(lambda:src.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def read(path):
    return json.loads(Path(path).read_text("utf-8-sig"),
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("invalid number "+x)))

def save(path,obj):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='w',encoding='utf8') as t:
        json.dump(obj,t,ensure_ascii=False,indent=2,allow_nan=False)
        t.write("\n")
    os.replace(t.name,path)

def require(value, message):
    if not value:
        raise ValueError(message)

def local(root,rel):
    require(isinstance(rel,str) and rel.strip() and not Path(rel).is_absolute(), "require relative path: %r"%rel)
    root=Path(root).resolve()
    p=(root/rel).resolve()
    require(root in p.parents and p.is_file() and p.stat().st_size>0, "missing, empty or outside project: "+rel)
    return p

def fingerprint(root=ROOT):
    files=[root/"SKILL.md",root/"references/workflow.md",root/"references/archive/projects.json"]
    for folder in ("config","scripts","schemas","templates","references"):
        files.extend(p for p in (root/folder).rglob("*") if p.is_file() and p.suffix in (".json",".md",".py",".csv"))
    h=hashlib.sha256()
    for p in sorted(set(files),key=lambda f:f.relative_to(root).as_posix()):
        h.update(p.relative_to(root).as_posix().encode())
        h.update(hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).digest())
    return h.hexdigest()

def initialize(root,model):
    root=Path(root).resolve()
    require(not (root/LOCK).exists(), "Already initialized. Verify the existing lock, do not reset.")
    for folder in ("01_rewrite","02_story","03_preview","04_assets","05_audio","06_video","07_qa","08_export"):
        require(not (root/folder).is_dir() or not any((root/folder).iterdir()),
                "Existing project: preserve version, migrate only on a copy.")
    for name in (RECORD,STATE,BOARD,"01_rewrite/story_actions.json","00_brief/brief.md","01_rewrite/schemes.json"):
        require(not (root/name).exists(),"Existing project: preserve version, migrate only on a copy.")
    for name in ("00_input","00_brief","01_rewrite","02_story/animatic","03_preview","04_assets/selection",
                 "05_audio/doc","06_video","07_qa","08_export","09_growth"):
        (root/name).mkdir(parents=True,exist_ok=True)
    head=ROOT/".git/HEAD"
    revision=None
    if head.is_file():
        revision=head.read_text().strip()
        if revision.startswith("ref: "):
            ref=ROOT/".git"/revision[5:]
            revision=ref.read_text().strip() if ref.is_file() else None
    if (ROOT/"REVISION").is_file():
        revision=(ROOT/"REVISION").read_text("utf8").strip()
    save(root/LOCK,dict(version=VERSION,root=str(ROOT),package_sha256=fingerprint(),revision=revision,
        validator=str(ROOT/"scripts/check_project_bundle.py"),
        archive_sha256=sha(ROOT/"references/archive/projects.json"),created_at=now(),model=model))
    save(root/RECORD,dict(schema_version=VERSION,gates=[dict(gate_id="gate%d"%i,name=n,status="pending",
        confirmed_artifact=ARTIFACTS[i][0]) for i,n in enumerate(GATES)]))
    save(root/STATE,dict(schema_version=VERSION,current_stage=0,brief_confirmed=False,auto_continue=False,
        pending_gate="gate0",target_stage=10,current_round="round-01",stop_only_on=["user_gate_confirmation","explicit_user_instruction","true_blocker"]))

def evidence(root,i):
    names=list(ARTIFACTS[i])
    if i==3:
        names.extend(["00_brief/budget_preflight.json","02_story/capabilities.json","02_story/toolchain_preflight.json",
                      "01_rewrite/facts.md" if (root/"01_rewrite/facts.md").is_file() else "02_story/facts.md"])
        an=read(root/names[4])
        hooks=read(root/"02_story/hook_variants.json")
        for k in ("A","B"):
            names.extend([hooks[k]["storyboard"],hooks[k]["direction"]])
        names.extend(x["file"] for x in an["segments"])
        names.extend(an["key_stills"])
        names.extend(["05_audio/doc/beatgrid.json" if (root/"05_audio/doc/beatgrid.json").is_file() else "02_story/beatgrid.json"])
    if i==4:
        names.extend(["04_assets/selection/scan_coverage.json","04_assets/selection/director_decision.md","02_story/toolchain_plan.json"])
        trials="04_assets/selection/trials.json"
        if (root/trials).is_file():
            names.append(trials)
            for x in read(root/trials)["trials"]:
                names.extend([x["normal"],x["trigger_removed"]])
    if i==5:
        names.extend(["07_qa/review_receipt.md","07_qa/production_report.md"])
    if i in (4,5):
        for item in read(root/names[0])["outputs"]:
            names.extend(item[k] for k in ("video","audit","trace","measured","check","storyboard"))
            if i==5:
                names.extend([item["readability"],item["video_feel"]])
            tr=read(local(root,item["trace"]))
            for shot in tr["shots"]:
                names.extend(shot["proof_refs"])
                names.extend(shot["boundary_link"].get("frames",[]))
            review=read(local(root,item["audit"]))
            names.extend([review[k]["artifact_path"] for k in ("muted_review","independent_review")])
            names.append(review["scene_cuts_file"])
    return {name:sha(local(root,name)) for name in names}

def digest(root,i):
    files=evidence(root,i)
    return hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()

def validate_gates(root,stage):
    lock=read(local(root,LOCK))
    require(lock["version"]==VERSION and lock["package_sha256"]==fingerprint() and
            lock["archive_sha256"]==sha(ROOT/"references/archive/projects.json"), "workflow lock mismatch; use pinned version")
    entries=read(local(root,RECORD))["gates"]
    require([g["gate_id"] for g in entries]==["gate%d"%i for i in range(6)],"need six ordered gates, no missing/duplicate gate")
    n=TARGET[stage]
    state=read(local(root,STATE))
    require(state["pending_gate"]==("gate%d"%n if n<6 else None),"pending_gate mismatch")
    if n>=5:
        require(state["current_round"]==read(local(root,ARTIFACTS[4][0]))["round"],"current round differs from approved sample")
    if n>=3:
        require(state["brief_confirmed"] is True and state["auto_continue"] is True and str(state["target_stage"]) in ("10","11"),"brief or continuation not set")
    last=None
    replies=set()
    for i,g in enumerate(entries):
        if i>=n:
            require(g["status"]=="pending" and not g.get("confirmed_by") and not g.get("confirmed_at"),"premature or invalid gate%d"%i)
            continue
        require(g["status"]=="confirmed" and g.get("confirmed_by")=="user","human confirmation required gate%d"%i)
        ref=g.get("reply_ref")
        require(isinstance(ref,str) and len(ref.strip())>=3 and ref.strip().lower() not in ("auto","agent","assistant","system","none"),"missing user reply reference")
        require(ref.strip() not in replies,"same reply reused for multiple gates")
        replies.add(ref.strip())
        require(g.get("decision_hash")==decision_hash(g),"confirmation record changed gate%d"%i)
        at=datetime.fromisoformat(g["confirmed_at"])
        require(at.tzinfo and (not last or at>=last),"out of order confirmation time")
        last=at
        require(g["confirmed_artifact"]==ARTIFACTS[i][0] and g["artifact_hash"]==sha(local(root,ARTIFACTS[i][0]))
                and g["evidence_hash"]==digest(root,i),"gate%d changed after confirmation; return to affected gate"%i)
        if i==0:
            require(g.get("choice") in {p["name"] for p in read(root/ARTIFACTS[0][0])["schemes"]},"approved scheme missing")
        if i==4:
            require(g.get("choice") in ("A","B"),"sample choice missing")
    return entries

def decision_hash(row):
    return hashlib.sha256(json.dumps({k:v for k,v in row.items() if k!="decision_hash"},sort_keys=True).encode()).hexdigest()

def record(root,index,reply,choice=None):
    require(isinstance(reply,str) and len(reply.strip())>=3 and reply.strip().lower() not in ("auto","agent","assistant","system","none"),"provide real user reply reference")
    if index==4:
        require(choice in ("A","B"),"record accepted A/B")
    rows=validate_gates(root,STAGES[index])
    require(all(r.get("reply_ref","").strip()!=reply.strip() for r in rows),"reply already used")
    if index==0:
        require(choice in {p["name"] for p in read(root/ARTIFACTS[0][0])["schemes"]},"approved scheme missing")
    row=rows[index]
    row.update(status="confirmed",confirmed_by="user",confirmed_at=now(),reply_ref=reply,
               artifact_hash=sha(local(root,ARTIFACTS[index][0])),evidence_hash=digest(root,index))
    if choice: row["choice"]=choice
    row["decision_hash"]=decision_hash(row)
    state=read(root/STATE)
    state.update(pending_gate="gate%d"%(index+1) if index<5 else None,current_stage=(1,2,3,4,8,10)[index],
                 brief_confirmed=index>=2,auto_continue=index>=2)
    save(root/RECORD,dict(schema_version=VERSION,gates=rows))
    save(root/STATE,state)
