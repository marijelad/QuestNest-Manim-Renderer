"""Validate workflow inputs without shell interpolation."""
import json
import os
import sys
from pathlib import Path
import render

def main():
    root=Path("input").resolve()
    source=(root/os.environ.get("QN_SOURCE","")).resolve()
    if not source.is_relative_to(root):
        raise ValueError("Source must be inside input/")
    args=[str(source),"--output","out-shard","--cache",".questnest-cache",
          "--resolution",os.environ.get("QN_RESOLUTION","1920,1080"),
          "--fps",os.environ.get("QN_FPS","30"),"--workers",os.environ.get("QN_WORKERS","2"),
          "--shards",os.environ.get("QN_SHARDS","1"),"--shard-index",os.environ.get("QN_INDEX","0"),
          "--scene",os.environ.get("QN_SCENE",""),"--narration",os.environ.get("QN_NARRATION","original"),"--retries","1","--timeout","3600",
          "--no-zip","--allow-partial"]
    if os.environ.get("QN_LESSON","").strip(): args += ["--lesson",os.environ["QN_LESSON"]]
    if os.environ.get("QN_FORCE")=="true": args.append("--force")
    if os.environ.get("QN_DESTINATION")=="descriptions": args.append("--descriptions-only")
    return render.main(args)

if __name__=="__main__": sys.exit(main())
