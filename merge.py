"""Merge shard artifacts; preserve partial results and flag missing shards."""
import argparse
import json
import os
import shutil
from pathlib import Path
from render import digest, package, write_report

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--artifacts",default="artifacts")
    p.add_argument("--output",default="merged")
    p.add_argument("--dist",default="dist")
    p.add_argument("--shards",type=int,required=True)
    p.add_argument("--part-mib",type=int,default=1500)
    p.add_argument("--allow-partial",action="store_true")
    p.add_argument("--descriptions-only",action="store_true")
    p.add_argument("--no-zip",action="store_true")
    a=p.parse_args(argv)
    if not 1<=a.shards<=8 or a.part_mib<1: p.error("Invalid shard/part limits")
    output, dist=Path(a.output),Path(a.dist)
    for dest in (output,dist):
        if dest.exists() and any(dest.iterdir()): p.error(f"Folder must be empty: {dest}")
        dest.mkdir(parents=True,exist_ok=True)
    (output/"videos").mkdir(); (output/"logs").mkdir()
    rows=[]
    for i in range(a.shards):
        folder=Path(a.artifacts)/f"questnest-shard-{i}"
        try:
            report=json.loads((folder/"report.json").read_text(encoding="utf-8"))
            if report["shard"]!=i or report["shards"]!=a.shards: raise ValueError("Invalid shard metadata")
            for row in report["results"]:
                row=dict(row)
                for field,kind in (("file","videos"),("log","logs")):
                    if not row.get(field): continue
                    rel=Path(row[field])
                    if len(rel.parts)!=2 or rel.parts[0]!=kind or rel.name in {".",".."}: raise ValueError("Invalid report path")
                    src=folder/rel; dst=output/rel
                    if not src.is_file() or src.is_symlink():
                        row.update(status="failed",error=f"Missing shard file: {rel}");row.pop(field,None);continue
                    if field=="file" and digest(src)!=row.get("sha256"):
                        row.update(status="failed",error=f"Checksum mismatch: {rel}");row.pop(field,None);continue
                    if dst.exists(): raise ValueError(f"Duplicate result {rel}")
                    try: os.link(src,dst)
                    except OSError: shutil.copy2(src,dst)
                rows.append(row)
        except (OSError,ValueError,KeyError,TypeError) as e:
            rows.append({"source":f"runner {i}","scene":"","status":"failed","error":str(e)})
    if not a.descriptions_only and not any(r.get("file") and r["status"] in {"cached","rendered"} for r in rows):
        rows.append({"source":"all runners","scene":"","status":"failed","error":"No valid MP4 produced."})
    if a.descriptions_only and not any(r["status"]=="described" for r in rows):
        rows.append({"source":"all runners","scene":"","status":"failed","error":"No descriptions produced."})
    report=write_report(output,rows,{"shards":a.shards,"descriptions_only":a.descriptions_only})
    # Small metadata files are always downloadable, even without a video ZIP.
    for name in ("report.json","social_metadata.json","social_metadata.csv","social_metadata.html","failed_lessons.txt"):
        shutil.copy2(output/name,dist/name)
    if a.no_zip:
        print(json.dumps(report["counts"]))
        return 0 if a.allow_partial or not report["counts"]["failed"] else 1
    # Independent archives, rather than proprietary split ZIP segments.
    import zipfile
    videos=sorted((output/"videos").glob("*.mp4"))
    misc=[p for p in sorted(output.rglob("*")) if p.is_file() and p.parent!=output/"videos"]
    groups=[[]]; total=0; cap=a.part_mib*1024**2
    for vid in videos:
        size=vid.stat().st_size
        if groups[-1] and total+size>cap: groups.append([]);total=0
        groups[-1].append(vid);total+=size
    for i,group in enumerate(groups,1):
        name="QuestNest-MP4.zip" if len(groups)==1 else f"QuestNest-MP4-part-{i:02d}-of-{len(groups):02d}.zip"
        target=dist/name
        with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
            for path in misc+group: z.write(path,path.relative_to(output).as_posix())
        with zipfile.ZipFile(target) as z:
            if z.testzip(): raise RuntimeError(f"CRC failed: {target}")
    # Easy machine-readable status without opening ZIP.
    shutil.copy2(output/"report.json",dist/"report.json")
    print(json.dumps(report["counts"]))
    return 0 if a.allow_partial or not report["counts"]["failed"] else 1

if __name__=="__main__": raise SystemExit(main())
