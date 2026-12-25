#!/usr/bin/env python3
"""Deterministic QuestNest renderer. Run only Python scripts you trust."""
from __future__ import annotations
import argparse, ast, concurrent.futures, csv, hashlib, html, json, os, re, shutil
import stat, subprocess, sys, tempfile, time, tokenize, zipfile, uuid
from pathlib import Path, PurePosixPath
from fractions import Fraction

from describe import describe, write_social

VERSION = "3.0-drive-social"
MAX_EXTRACT = 8 * 1024**3
MAX_FILES = 25000
SCENE_BASES = {"Scene", "ThreeDScene", "MovingCameraScene", "ZoomedScene",
               "VectorScene", "LinearTransformationScene", "SpecialThreeDScene",
               "GraphScene", "SampleSpaceScene", "ReconfigurableScene"}
SKIP_DIRS = {"__pycache__", ".git", ".venv", "venv", "media", ".questnest-cache", "__MACOSX"}
ROOT = Path(__file__).resolve().parent

def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def safe_extract(archive, destination):
    destination.mkdir(parents=True, exist_ok=True)
    total = 0
    seen = set()
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        if len(infos) > MAX_FILES:
            raise ValueError("ZIP ima previše stavki")
        for item in infos:
            raw = item.filename.replace("\\", "/")
            path = PurePosixPath(raw)
            mode = (item.external_attr >> 16) & 0xFFFF
            if (path.is_absolute() or not path.parts or ".." in path.parts
                or any(":" in part for part in path.parts)
                or stat.S_ISLNK(mode)):
                raise ValueError(f"Nebezbedna ZIP putanja: {item.filename}")
            key = str(path).casefold()
            if key in seen:
                raise ValueError(f"Duplirana ZIP putanja: {item.filename}")
            seen.add(key)
            total += item.file_size
            if total > MAX_EXTRACT:
                raise ValueError("ZIP premašuje ograničenje raspakovanih 8 GiB")
        for item in infos:
            path = destination.joinpath(*PurePosixPath(item.filename.replace("\\", "/")).parts)
            if item.is_dir():
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with z.open(item) as src, path.open("xb") as dst:
                    shutil.copyfileobj(src, dst)

def course_root(path):
    """Recognize an intact QuestNest course structure without importing user code."""
    for root in path.parents:
        if (root/"shared"/"base_scene.py").is_file() and (root/"lessons").is_dir():
            return root
    return None

def course_lesson(path, root):
    if not root or path.name != "lesson.py":
        return None
    try:
        rel = path.relative_to(root/"lessons")
    except ValueError:
        return None
    if len(rel.parts) != 3:
        return None
    match = re.match(r"^(\d+)_", path.parent.name)
    return int(match.group(1)) if match else None

def scene_names(path):
    with tokenize.open(path) as f:
        tree = ast.parse(f.read(), filename=str(path))
    known = set(SCENE_BASES)
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for name in node.names:
                if (mod.startswith("manim") and (name.name in SCENE_BASES or name.name.endswith("Scene"))) or (mod == "shared.base_scene" and name.name == "LessonSceneBase"):
                    known.add(name.asname or name.name)
    def base_name(base):
        if isinstance(base, ast.Name): return base.id
        if isinstance(base, ast.Attribute): return base.attr
        if isinstance(base, ast.Subscript): return base_name(base.value)
        return ""
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    found = set()
    changed = True
    while changed:
        changed = False
        for node in classes:
            if node.name not in found and any(base_name(b) in known or base_name(b) in found for b in node.bases):
                found.add(node.name); changed = True
    # Common custom/imported Scene base with an explicitly implemented construct.
    return [n.name for n in classes if n.name in found or
            any(isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name == "construct" for m in n.body)]

def walk(root):
    if not root.is_dir():
        return [root] if root.is_file() and not root.is_symlink() else []
    files = []
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (Path(base)/d).is_symlink())
        files.extend(Path(base)/n for n in sorted(names) if not (Path(base)/n).is_symlink())
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())

def append_script(scripts,label,path,asset_root):
    root = course_root(path)
    if root is not None:
        # Course helper / test / authoring files are not standalone lesson scenes.
        if course_lesson(path,root) is None:
            return
        asset_root = root
    scripts.append((label,path,asset_root))

def collect(sources, scratch):
    scripts, errors = [], []
    for i, source in enumerate(sources):
        prefix = f"{i+1:02d}/{source.name}"
        if not source.exists():
            errors.append({"source":str(source),"scene":"","status":"failed","error":"Ulaz ne postoji"}); continue
        if source.is_symlink():
            errors.append({"source":str(source),"scene":"","status":"failed","error":"Simbolički link nije podržan"}); continue
        files = walk(source)
        for f in files:
            rel = f.relative_to(source).as_posix() if source.is_dir() else ""
            label = prefix + ("/"+rel if rel else "")
            if f.suffix.lower() == ".py":
                append_script(scripts,label,f,source if source.is_dir() else source.parent)
            elif f.suffix.lower() == ".zip":
                dst = scratch / hashlib.sha256(label.encode()).hexdigest()[:16]
                try:
                    safe_extract(f,dst)
                    for p in walk(dst):
                        if p.suffix.lower()==".py":
                            append_script(scripts,label+"/"+p.relative_to(dst).as_posix(),p,dst)
                except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as e:
                    errors.append({"source":label,"scene":"","status":"failed","error":str(e)})
    return sorted(scripts), errors

def fingerprint(sources, args):
    h = hashlib.sha256()
    h.update(json.dumps([VERSION,args.resolution,args.fps,args.scene,args.renderer,args.lesson,args.narration,sys.version,
                         os.name], sort_keys=True).encode())
    for path in (ROOT/"render.py", ROOT/"describe.py", ROOT/"requirements.txt",ROOT/"constraints.txt"):
        h.update(digest(path).encode())
    try:
        from importlib.metadata import version
        h.update(version("manim").encode())
    except Exception:
        h.update(b"manim-not-installed")
    # Conservative invalidation: changing any source or companion asset invalidates cache.
    for source in sources:
        base = source if source.is_dir() else (course_root(source) or source.parent)
        paths = walk(source) if source.is_dir() or source.suffix.lower()==".zip" else walk(base)
        for path in paths:
            if not path.is_file(): continue
            # Ignore previous outputs if using ordinary input/; keep cache/output outside source.
            h.update(path.relative_to(base).as_posix().encode()+b"\0")
            h.update(digest(path).encode())
    return h.hexdigest()

def video_info(path, resolution, fps, decode=True, require_audio=False):
    p = subprocess.run(["ffprobe","-v","error","-show_chapters",
        "-show_entries","stream=codec_type,width,height,avg_frame_rate,codec_name:format=duration:chapter=id",
        "-of","json",str(path)],capture_output=True,text=True,timeout=60)
    if p.returncode: raise ValueError(p.stderr.strip() or "ffprobe error")
    data = json.loads(p.stdout)
    streams = data.get("streams",[])
    stream = next((x for x in streams if x.get("codec_type")=="video"),None)
    audio = [x for x in streams if x.get("codec_type")=="audio"]
    subtitles = [x for x in streams if x.get("codec_type")=="subtitle"]
    if stream is None: raise ValueError("MP4 nema video tok")
    if require_audio and not audio: raise ValueError("QuestNest originalni režim zahteva audio tok, ali MP4 je bez zvuka.")
    duration = float(data["format"]["duration"])
    actual_fps = float(Fraction(stream["avg_frame_rate"]))
    size = f'{stream["width"]},{stream["height"]}'
    if duration <= 0 or size != resolution or abs(actual_fps-fps) > 0.05:
        raise ValueError(f"Neodgovarajući video: {size}, {actual_fps:.3f} FPS, {duration:.3f}s; očekivano {resolution}, {fps} FPS")
    if decode:
        p = subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:v:0","-map","0:a?","-f","null","-"],
                           capture_output=True,text=True,timeout=900)
        if p.returncode: raise ValueError("Dekodiranje nije uspelo: "+p.stderr[-500:])
    return {"duration_seconds":round(duration,3),"width":stream["width"],"height":stream["height"],
            "fps":round(actual_fps,3),"codec":stream["codec_name"],"bytes":path.stat().st_size,
            "audio_streams":len(audio),"subtitle_streams":len(subtitles),"chapters":len(data.get("chapters",[])),
            "sha256":digest(path)}

def safe_name(value):
    return re.sub(r"[^A-Za-z0-9_.-]+","_",value).strip("._")[:75] or "lesson"

def description_entry(label,path,scene):
    try: return describe(path,scene)
    except Exception: return None

def run_job(job, args, output, cache, scratch):
    label,path,asset_root,scene = job
    token = hashlib.sha256((label+"\0"+scene).encode()).hexdigest()[:16]
    root = course_root(path)
    lesson_no = course_lesson(path,root)
    grade = re.fullmatch(r"Grade(\d+)Lesson",scene)
    meta=description_entry(label,path,scene)
    neutral=isinstance(meta,dict) and meta.get("series")=="Real-Life Mathematics" and re.fullmatch(r"Y(?:06|07|08|09|10|11|12)-[0-9]{3}",str(meta.get("lesson_id","")))
    title = (safe_name(meta["lesson_id"]+"_"+meta["lesson_title"]) if neutral else f"QuestNest_Y{grade.group(1)}_{lesson_no:02d}" if grade and lesson_no is not None else safe_name(path.stem))
    if neutral:
        width,height=map(int,args.resolution.split(","))
        title += "_Mobile" if height>width else "_Landscape"
    mode_suffix = "_SILENT_QUICK" if lesson_no is not None and args.narration=="quick" else ("_SILENT" if lesson_no is not None and args.narration=="silent" else "")
    name = f"{title}{mode_suffix}__{safe_name(scene)}__{token}"
    require_audio = lesson_no is not None and args.narration=="original"
    dest = output/"videos"/(name+".mp4")
    log = output/"logs"/(name+".log")
    entry = {"source":label,"scene":scene,"status":"failed","log":f"logs/{log.name}",
             "lesson_number":lesson_no,"narration":args.narration if lesson_no is not None else "script",
             "social":meta}
    if lesson_no is None and args.narration!="original":
        error="Silent/quick režim podržan je samo za kompletne prepoznate QuestNest pakete."
        log.write_text(error,encoding="utf-8")
        return dict(entry,error=error)
    if lesson_no is None and "shared.base_scene" in path.read_text(encoding="utf-8",errors="replace"):
        error="Ova skripta zavisi od shared/base_scene.py. Učitaj ceo kurs ZIP ili folder sa shared resursima."
        log.write_text(error,encoding="utf-8")
        return dict(entry,error=error)
    cache_file = cache/(token+".mp4")
    if not args.force and cache_file.is_file():
        try:
            info = video_info(cache_file,args.resolution,args.fps,require_audio=require_audio)
            shutil.copy2(cache_file,dest)
            log.write_text("Validiran checkpoint; render nije ponovljen.\n",encoding="utf-8")
            return dict(entry,status="cached",file=f"videos/{dest.name}",**info)
        except Exception:
            cache_file.unlink(missing_ok=True)
    errors = []
    with log.open("w",encoding="utf-8",errors="replace") as out:
        for i in range(args.retries+1):
            media = scratch / (name+f"-{i}")
            media.mkdir(parents=True)
            cmd = [sys.executable,"-m","manim","render","--renderer",args.renderer,
                   "--format","mp4","-r",args.resolution,"--fps",str(args.fps),
                   "--media_dir",str(media),"--disable_caching","-o",name,str(path),scene]
            cwd = root if root is not None else (path.parent if i == 0 or asset_root == path.parent else asset_root)
            # Preserve caller environment; add script and asset roots for local imports.
            env = dict(os.environ)
            env["PYTHONPATH"] = os.pathsep.join([str(asset_root),str(path.parent),env.get("PYTHONPATH","")])
            if root is not None:
                width,height=args.resolution.split(",")
                env.update(QN_PIXEL_WIDTH=width,QN_PIXEL_HEIGHT=height,QN_FPS=str(args.fps),
                           QN_SILENT_PREVIEW="0" if args.narration=="original" else "1",
                           QN_QUICK="1" if args.narration=="quick" else "0")
                env.pop("QN_QA_DIR",None)
                # Preserve generated original narration clips across compatible cloud reruns.
                env.setdefault("GCSE_VOICE_CACHE",str((cache.parent/"voice-v7").resolve()))
            # No GitHub credentials are needed by user scripts.
            for key in list(env):
                if key in {"GITHUB_TOKEN","GH_TOKEN","ACTIONS_RUNTIME_TOKEN","ACTIONS_ID_TOKEN_REQUEST_TOKEN"}:
                    env.pop(key,None)
            out.write(f"Attempt {i+1}; working directory: {cwd}\n{cmd!r}\n"); out.flush()
            try:
                result = subprocess.run(cmd,cwd=cwd,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=args.timeout)
                if result.returncode: raise ValueError(f"Manim exit code {result.returncode}; pogledaj log")
                candidates = [p for p in media.rglob("*.mp4")
                              if "partial_movie_files" not in p.parts and p.stem == name]
                if len(candidates)!=1:
                    raise ValueError(f"Očekivan tačno jedan finalni MP4; pronađeno {len(candidates)}")
                info = video_info(candidates[0],args.resolution,args.fps,require_audio=require_audio)
                shutil.copy2(candidates[0],dest)
                tmp = cache_file.with_name(cache_file.name + "." + uuid.uuid4().hex + ".tmp")
                shutil.copy2(dest,tmp); tmp.replace(cache_file)
                return dict(entry,status="rendered",file=f"videos/{dest.name}",attempts=i+1,**info)
            except (Exception,) as e:
                error = f"{type(e).__name__}: {e}"
                errors.append(error); out.write(error+"\n"); out.flush()
            finally:
                shutil.rmtree(media,ignore_errors=True)
    return dict(entry,error=" | ".join(errors),attempts=args.retries+1)

def write_report(output, rows, metadata):
    output.mkdir(parents=True,exist_ok=True)
    counts = {s:sum(r["status"]==s for r in rows) for s in ("rendered","cached","failed","skipped","described")}
    report = {"version":VERSION,**metadata,"counts":counts,"results":rows}
    (output/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    write_social(output,rows)
    columns = ["source","scene","status","file","duration_seconds","width","height","fps","codec","audio_streams","subtitle_streams","chapters","lesson_number","narration","bytes","sha256","log","error"]
    with (output/"video_manifest.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=columns,extrasaction="ignore"); writer.writeheader();writer.writerows(rows)
    (output/"failed_lessons.txt").write_text("\n".join(f'{r["source"]} :: {r["scene"]} :: {r.get("error","")}' for r in rows if r["status"]=="failed"),encoding="utf-8")
    with (output/"checksums.sha256").open("w",encoding="utf-8") as f:
        for r in rows:
            if r.get("sha256") and r.get("file"): f.write(f'{r["sha256"]}  {r["file"]}\n')
    table = "".join("<tr>"+"".join("<td>"+html.escape(str(r.get(k,"")))+"</td>" for k in ("source","scene","status","file","error"))+"</tr>" for r in rows)
    (output/"render_report.html").write_text(f"""<!doctype html><html lang="sr"><meta charset="utf-8"><title>QuestNest Render Studio</title><style>
body{{font:15px system-ui;margin:2rem;background:#101827;color:#e8eef7}}h1{{color:#76e3cc}} table{{width:100%;border-collapse:collapse}}td,th{{padding:.65rem;text-align:left;border-bottom:1px solid #48556a;overflow-wrap:anywhere}} th{{background:#27354a}}
</style><h1>QuestNest Render Studio</h1><p>{html.escape(str(counts))}</p><p>GitHub Actions: pokretanje, prekid, ponavljanje i preuzimanje artefakata.</p><table><thead><tr><th>Izvor</th><th>Scena</th><th>Status</th><th>Video</th><th>Greška</th></tr></thead><tbody>{table}</tbody></table></html>""",encoding="utf-8")
    return report

def package(output, target):
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists(): raise FileExistsError(f"ZIP already exists: {target}")
    with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for p in sorted(output.rglob("*")):
            if p.is_file() and p != target: z.write(p,p.relative_to(output).as_posix())
    with zipfile.ZipFile(target) as z:
        if z.testzip(): raise ValueError("ZIP CRC validacija nije uspela")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources",nargs="*",default=["input"])
    p.add_argument("--output",default="output")
    p.add_argument("--cache",default=".questnest-cache")
    p.add_argument("--resolution",default="1920,1080")
    p.add_argument("--fps",type=int,choices=(15,24,25,30,50,60),default=30)
    p.add_argument("--renderer",choices=("cairo","opengl"),default="cairo")
    p.add_argument("--scene",default="")
    p.add_argument("--lesson",type=int,default=None,help="Render one numbered lesson from QuestNest course")
    p.add_argument("--narration",choices=("original","silent","quick"),default="original",
                   help="original follows script (may use Edge TTS); silent/quick only supported for QuestNest course")
    p.add_argument("--workers",type=int,default=2)
    p.add_argument("--retries",type=int,default=1)
    p.add_argument("--timeout",type=int,default=1800)
    p.add_argument("--shards",type=int,default=1)
    p.add_argument("--shard-index",type=int,default=0)
    p.add_argument("--force",action="store_true")
    p.add_argument("--no-zip",action="store_true")
    p.add_argument("--descriptions-only",action="store_true")
    p.add_argument("--allow-partial",action="store_true")
    args=p.parse_args(argv)
    if not re.fullmatch(r"[1-9][0-9]{1,3},[1-9][0-9]{1,3}",args.resolution): p.error("Format: WIDTH,HEIGHT")
    if any(int(x)%2 for x in args.resolution.split(",")): p.error("Dimenzije moraju biti parne")
    if not (1<=args.workers<=16 and 0<=args.retries<=3 and 1<=args.shards<=8 and 0<=args.shard_index<args.shards and args.timeout>0): p.error("Neispravni limiti")
    if args.scene and not args.scene.isidentifier(): p.error("Naziv scene mora biti Python identifikator")
    if args.lesson is not None and not 1<=args.lesson<=999: p.error("Broj lekcije mora biti 1–999")
    output=Path(args.output).resolve()
    sources=[Path(x).resolve() for x in args.sources]
    cache_base=Path(args.cache).resolve()
    # Never recursively scan output/cache directories or wipe user data.
    for src in sources:
        base=src if src.is_dir() else src.parent
        if output==base or base in output.parents or cache_base==base or base in cache_base.parents:
            p.error("Output i cache moraju biti izvan ulaznog foldera (npr. input/).")
    if not args.no_zip and output.with_name(output.name+".zip").exists(): p.error("ZIP već postoji. Izaberi drugi --output.")
    if output.exists() and any(output.iterdir()): p.error("Izaberi novi/prazan --output folder; postojeći se ne briše.")
    (output/"videos").mkdir(parents=True,exist_ok=True)
    (output/"logs").mkdir(parents=True,exist_ok=True)
    began=time.time()
    with tempfile.TemporaryDirectory(prefix="questnest-") as tmp:
        scratch=Path(tmp)
        scripts, rows=collect(sources,scratch)
        jobs=[]
        for label,path,asset_root in scripts:
            try:
                if args.lesson is not None and course_lesson(path,course_root(path)) != args.lesson:
                    continue
                scenes=scene_names(path)
                if args.scene:
                    scenes=[args.scene] if (args.scene in scenes or len(scripts)==1) else []
                if not scenes:
                    rows.append({"source":label,"scene":"","status":"skipped","error":"Nema automatski detektovane scene; po potrebi navedi --scene."})
                jobs.extend((label,path,asset_root,scene) for scene in scenes)
            except (SyntaxError,UnicodeError,OSError) as e:
                rows.append({"source":label,"scene":"","status":"failed","error":str(e)})
        if not jobs and not any(r["status"]=="failed" for r in rows):
            rows.append({"source":"input","scene":"","status":"failed","error":"Nije pronađena nijedna Manim scena za izabrani ulaz/broj lekcije."})
        # Discovery failures reported by shard 0 only. Stable round-robin scene distribution.
        rows=rows if args.shard_index==0 else []
        jobs=jobs[args.shard_index::args.shards]
        cache=cache_base/fingerprint(sources,args) if not args.descriptions_only else cache_base
        if not args.descriptions_only: cache.mkdir(parents=True,exist_ok=True)
        if args.descriptions_only:
            for label,path,asset_root,scene in jobs:
                social=description_entry(label,path,scene)
                lesson_no=course_lesson(path,course_root(path))
                rows.append({"source":label,"scene":scene,"status":"described" if social else "failed","narration":"not-rendered","lesson_number":lesson_no,"social":social,**({} if social else {"error":"Static description generation failed"})})
        elif jobs and (not shutil.which("ffprobe") or not shutil.which("ffmpeg")):
            rows.extend({"source":j[0],"scene":j[3],"status":"failed","error":"FFmpeg/FFprobe nisu na PATH."} for j in jobs)
        else:
            # Voiceover cache uses fixed per-utterance temporary names. Avoid concurrent
            # processes writing the same cache within this runner.
            course_voiced = args.narration=="original" and any(course_root(j[1]) for j in jobs)
            effective_workers = 1 if course_voiced else args.workers
            if effective_workers != args.workers: print("QuestNest original: 1 worker per runner to protect shared voice cache",flush=True)
            with concurrent.futures.ThreadPoolExecutor(max_workers=effective_workers) as pool:
                pending={pool.submit(run_job,j,args,output,cache,scratch):j for j in jobs}
                for f in concurrent.futures.as_completed(pending):
                    j=pending[f]
                    try: row=f.result()
                    except Exception as e: row={"source":j[0],"scene":j[3],"status":"failed","error":str(e)}
                    rows.append(row); print(row["status"],row["source"],row["scene"],flush=True)
    rows.sort(key=lambda r:(r["source"],r["scene"]))
    report=write_report(output,rows,{"shard":args.shard_index,"shards":args.shards,"resolution":args.resolution,"fps":args.fps,"lesson":args.lesson,"narration":args.narration,"elapsed_seconds":round(time.time()-began,2)})
    if not args.no_zip: package(output,output.with_name(output.name+".zip"))
    print(json.dumps(report["counts"],ensure_ascii=False))
    return 0 if args.allow_partial or not report["counts"]["failed"] else 1

if __name__=="__main__":
    sys.exit(main())
