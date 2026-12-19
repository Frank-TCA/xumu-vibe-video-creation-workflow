"""Manage project state. 'confirm' records an actual user reply only; it never obtains consent."""
import argparse
import sys
from pathlib import Path
from workflow_runtime import (VERSION,ROOT,read,save,require,initialize,validate_gates,record,
                              STATE,RECORD,STAGES,LOCK,digest,now,fingerprint)
from check_project_bundle import verify

def confirm(root,i,reply_ref,choice):
    receipt=read(root/"00_brief"/("gate%d.ready.json"%i))
    require(receipt["gate"]=="gate%d"%i and receipt["evidence_hash"]==digest(root,i),
            "changed since last receipt: verify and show changes to user again")
    if i==0:
        names={s["name"] for s in read(root/"01_rewrite/schemes.json")["schemes"]}
        require(choice in names,"use --choice with the approved scheme name")
    if i==4:
        require(choice in ("A","B"),"use --choice A or B")
    verify(root,STAGES[i])
    require(receipt["evidence_hash"]==digest(root,i),"artifacts changed during verification")
    record(root,i,reply_ref,choice)

def reopen(root,i,reason):
    require(reason.strip(),"reason required")
    ledger=read(root/RECORD)
    state=read(root/STATE)
    count=sum(g.get("status")=="confirmed" for g in ledger["gates"])
    require(i<=count,"cannot skip a gate")
    stamp=now().replace(":","-")
    file=root/"00_brief"/("history-%s-%d.json"%(stamp,i))
    require(not file.exists(),"history entry already exists")
    save(file,dict(previous=ledger,state=state,reason=reason))
    for j,g in enumerate(ledger["gates"][i:],i):
        ledger["gates"][j]={k:g[k] for k in ("gate_id","name","confirmed_artifact")}
        ledger["gates"][j]["status"]="pending"
        (root/"00_brief"/("gate%d.ready.json"%j)).unlink(missing_ok=True)
    if i<=4 and (root/"07_qa/sample_manifest.json").exists():
        state["current_round"]="round-%02d"%(int(state["current_round"].split("-")[-1])+1)
    state.update(pending_gate="gate%d"%i,current_stage=STAGES[i],brief_confirmed=i>=3,auto_continue=i>=3)
    save(root/RECORD,ledger)
    save(root/STATE,state)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="command",required=True)
    for name in ("init","status","confirm","reopen"):
        cmd=sub.add_parser(name)
        cmd.add_argument("project",type=Path)
        if name in ("confirm","reopen"): cmd.add_argument("--gate",type=int,choices=range(6),required=True)
        if name=="init": cmd.add_argument("--model",default="unknown")
        if name=="confirm":
            cmd.add_argument("--reply-ref",required=True,help="reference to the actual human reply in this session")
            cmd.add_argument("--choice",help="approved name at gate 0, A or B at gate 4")
        if name=="reopen": cmd.add_argument("--reason",required=True)
    a=ap.parse_args()
    p=a.project.resolve()
    try:
        if a.command=="init":
            initialize(p,a.model)
        else:
            require(read(p/LOCK)["package_sha256"]==fingerprint(),"use the version locked for this project")
            if a.command=="confirm": confirm(p,a.gate,a.reply_ref,a.choice)
            if a.command=="reopen": reopen(p,a.gate,a.reason)
        state=read(p/STATE)
        expected=state["pending_gate"]
        validate_gates(p,STAGES[int(expected[-1])] if expected else 10)
        print("v%s | %s | next human decision: %s | workflow: %s"%(VERSION,p,expected or "none",ROOT))
        return 0
    except Exception as e:
        print("ERROR:",e,file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
