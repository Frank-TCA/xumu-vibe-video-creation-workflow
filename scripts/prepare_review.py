"""Prepare measured metrics and PNG evidence; never score a video, sign a review or replace an earlier pass."""
from pathlib import Path
import argparse
from workflow_runtime import read,save,require,local
from media_probe import measure
from extract_evidence import extract

def prepare(root,scope):
    root=root.resolve()
    manifest=read(local(root,"07_qa/"+scope+"_manifest.json"))
    require(manifest["scope"]==scope and manifest["round"]==read(root/"00_brief/run_state.json")["current_round"],"stale manifest")
    for item in manifest["outputs"]:
        v=local(root,item["video"])
        board=local(root,item["storyboard"])
        path=(root/item["measured"]).resolve()
        require(root in path.parents and path.suffix==".json","unsafe evidence path")
        frames=path.parent/"frames"
        if path.exists() or frames.exists():
            require(path.is_file() and (frames/"frames.json").is_file(),"partial evidence; use a fresh QA directory")
            previous=read(path)
            from workflow_runtime import sha
            require(previous["video_sha256"]==sha(v) and previous["storyboard_sha256"]==sha(board) and
                    previous["scope"]==scope,"previous pass is immutable; use fresh folder")
            continue
        data=measure(v,board,scope)
        frames.mkdir(parents=True)
        index=extract(root,data,v,board,frames)
        save(frames/"frames.json",index)
        save(path,data)
        print(item["id"],data["video_sha256"],frames/"frames.json")
    print("Evidence prepared. Independent review and user decision still required.")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project",type=Path)
    ap.add_argument("--scope",required=True,choices=["sample","full"])
    args=ap.parse_args()
    prepare(args.project,args.scope)
