"""Extract exact shot and boundary PNGs in one decode. Paths in the trace are project-relative."""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
from workflow_runtime import read, local, save, require, sha
from media_probe import intervals

def frames(video, indices):
    indices=sorted(set(indices))
    require(indices and min(indices)>=0,"invalid evidence frames")
    expr="+".join("eq(n\\,%d)"%n for n in indices)
    result=subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(video),
        "-vf","select="+expr+",scale=480:-2:flags=area,format=rgb24","-an","-fps_mode","passthrough",
        "-threads","1","-f","image2pipe","-vcodec","png","pipe:1"],capture_output=True,timeout=900)
    require(result.returncode==0,"ffmpeg evidence: "+result.stderr.decode("utf8","replace")[:300])
    buf=result.stdout
    off=0
    data={}
    for n in indices:
        start=off
        require(buf[off:off+8]==b"\x89PNG\r\n\x1a\n","missing frame %s"%n)
        off+=8
        while off<len(buf):
            length,kind=struct.unpack_from(">I4s",buf,off)
            off+=12+length
            if kind==b"IEND": break
        require(off<=len(buf) and kind==b"IEND","invalid PNG")
        data[n]=buf[start:off]
    return data

def extract(root,meta,video,storyboard,folder,trace=None):
    rows=intervals(read(storyboard))
    if meta["scope"]=="sample": rows=rows[:5]
    fps=meta["ffprobe"]["fps"]
    refs={}
    for i,(sid,start,end) in enumerate(rows):
        lo=round(start*fps)
        hi=min(round(end*fps)-1,meta["ffprobe"]["frame_count"]-1)
        require(hi>lo,"shot too short for evidence")
        refs[sid]=([lo,(lo+hi)//2,hi],[hi,hi+1] if i<len(rows)-1 else [])
    pixels=frames(video,[n for pair in refs.values() for group in pair for n in group])
    result={}
    for i,(sid,(shot,boundary)) in enumerate(refs.items()):
        row=trace["shots"][i] if trace else None
        result[sid]={}
        for key,indices in (("proof_refs",shot),("frames",boundary)):
            if row:
                names=row[key] if key=="proof_refs" else row["boundary_link"].get(key,[])
                require(len(names)==len(indices),sid+" "+key+": run extract_evidence.py")
                for n,name in zip(indices,names):
                    require(local(root,name).read_bytes()==pixels[n],sid+" stale frame "+name)
            else:
                names=[]
                for n in indices:
                    p=folder/("f%08d.png"%n)
                    p.write_bytes(pixels[n])
                    names.append(p.relative_to(root).as_posix())
            result[sid][key]=names
    return result

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("project","video","storyboard","measured","out"):
        a.add_argument(k)
    args=a.parse_args()
    root=Path(args.project).resolve()
    video=local(root,args.video)
    board=local(root,args.storyboard)
    meta=read(local(root,args.measured))
    require(meta["video_sha256"]==sha(video) and meta["storyboard_sha256"]==sha(board),"stale measurement")
    folder=(root/args.out).resolve()
    require(root in folder.parents and not folder.exists(),"use fresh evidence directory in project")
    folder.mkdir(parents=True)
    refs=extract(root,meta,video,board,folder)
    save(folder/"frames.json",refs)
    print(folder/"frames.json")

if __name__=="__main__":
    main()
