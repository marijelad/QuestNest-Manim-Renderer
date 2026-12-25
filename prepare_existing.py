"""Prepare previously rendered artifacts without executing their contents."""
import argparse,json,shutil,zipfile,sys
from pathlib import Path
from render import digest,write_report
from merge import main as merge_main

def prepare(final,fallback,shards,output):
    # Prefer the validated final package; if expired, use temporary shards/fallback.
    for candidate in (final,fallback):
        report_path=candidate/"report.json"
        if not report_path.is_file():continue
        report=json.loads(report_path.read_text(encoding="utf-8"))
        rows=[]
        output.mkdir(parents=True,exist_ok=True);(output/"videos").mkdir(exist_ok=True);(output/"logs").mkdir(exist_ok=True)
        archives=sorted(candidate.glob("QuestNest-MP4*.zip"))
        for row in report.get("results",[]):
            row=dict(row);row.pop("log",None)
            if row.get("status") not in {"rendered","cached"}:rows.append(row);continue
            rel=Path(row.get("file") or "")
            if len(rel.parts)!=2 or rel.parts[0]!="videos" or rel.suffix.lower()!=".mp4":
                row.update(status="failed",error="Invalid MP4 path");row.pop("file",None);rows.append(row);continue
            target=output/rel;src=candidate/rel
            try:
                if src.is_file() and not src.is_symlink():shutil.copy2(src,target)
                else:
                    found=False
                    for archive in archives:
                        with zipfile.ZipFile(archive) as z:
                            try:info=z.getinfo(rel.as_posix())
                            except KeyError:continue
                            if info.file_size>20*1024**3:raise ValueError("MP4 too large")
                            with z.open(info) as f,target.open("wb") as out:shutil.copyfileobj(f,out)
                            found=True;break
                    if not found:raise FileNotFoundError(rel)
                if digest(target)!=row.get("sha256"):raise ValueError("MP4 checksum mismatch")
            except (OSError,ValueError,zipfile.BadZipFile) as e:
                target.unlink(missing_ok=True);row.update(status="failed",error=str(e));row.pop("file",None)
            rows.append(row)
        if any(r.get("file") and r["status"] in {"rendered","cached"} for r in rows):
            write_report(output,rows,{"existing_run":True})
            return
        shutil.rmtree(output)
    reports=sorted(shards.glob("questnest-shard-*/report.json"))
    if not reports:raise FileNotFoundError("No current MP4 artifacts; source run's artifacts may have expired.")
    count=json.loads(reports[0].read_text())["shards"]
    merge_main(["--artifacts",str(shards),"--output",str(output),"--dist","existing-dist","--shards",str(count),"--allow-partial","--no-zip"])
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--final",default="existing-final");p.add_argument("--fallback",default="existing-fallback")
    p.add_argument("--shards",default="existing-shards");p.add_argument("--output",default="merged")
    a=p.parse_args()
    prepare(Path(a.final),Path(a.fallback),Path(a.shards),Path(a.output));return 0
if __name__=="__main__":sys.exit(main())
