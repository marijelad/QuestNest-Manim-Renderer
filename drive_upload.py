"""Upload validated MP4s to user-owned Google Drive. Run only in isolated delivery job."""
from __future__ import annotations
import argparse, hashlib, json, mimetypes, os, re, sys
from pathlib import Path
from render import digest

SCOPE="https://www.googleapis.com/auth/drive.file"
FOLDER="application/vnd.google-apps.folder"
FIELDS="id,name,size,md5Checksum,webViewLink"
def md5(path):
    h=hashlib.md5(usedforsecurity=False)
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()
def esc(s):return str(s).replace("\\","\\\\").replace("'","\\'")
def lookup(service,q):
    result=service.files().list(q=q,spaces="drive",fields=f"files({FIELDS}),nextPageToken",page_size=100).execute(num_retries=3)
    return result.get("files",[])
def folder_for(service,run_id,title):
    q=f"trashed=false and mimeType='{FOLDER}' and appProperties has {{ key='qnRunId' and value='{esc(run_id)}' }}"
    found=lookup(service,q)
    if found:return found[0]["id"]
    clean=re.sub(r"[\x00-\x1f\x7f]"," ",title).strip()[:90] or "Render"
    res=service.files().create(body={"name":f"QuestNest - {clean} - run {run_id}","mimeType":FOLDER,
        "appProperties":{"qnRunId":run_id}},fields="id,name").execute(num_retries=2)
    return res["id"]
def series_folder(service,key,name,parent=None):
    q=f"trashed=false and mimeType='{FOLDER}' and appProperties has {{ key='rlSeriesRoute' and value='{esc(key)}' }}"
    if parent:q+=f" and '{esc(parent)}' in parents"
    found=lookup(service,q)
    if found:return found[0]["id"]
    body={"name":name,"mimeType":FOLDER,"appProperties":{"rlSeriesRoute":key}}
    if parent:body["parents"]=[parent]
    return service.files().create(body=body,fields="id,name").execute(num_retries=2)["id"]
def series_route(service,grade,orientation,run_id,cache):
    key=(grade,orientation)
    if key in cache:return cache[key]
    root=cache.get("root")
    if not root:root=cache["root"]=series_folder(service,"real-life-mathematics","Real-Life Mathematics")
    year=cache.get(grade)
    if not year:year=cache[grade]=series_folder(service,f"year-{grade}",f"Year {grade}",root)
    ori=series_folder(service,f"year-{grade}-{orientation}",orientation.title(),year)
    run=series_folder(service,f"year-{grade}-{orientation}-run-{run_id}",f"Run {run_id}",ori)
    cache[key]=run
    return run
def verify(remote,path,wanted):
    if str(remote.get("size"))!=str(path.stat().st_size) or remote.get("md5Checksum")!=wanted:
        raise RuntimeError("Drive size/checksum verification failed")
def transfer(service,folder,path,key,media_factory):
    wanted=md5(path)
    q=f"trashed=false and '{esc(folder)}' in parents and appProperties has {{ key='qnFileKey' and value='{esc(key)}' }}"
    for obj in lookup(service,q):
        try:
            verify(obj,path,wanted)
            return {"id":obj["id"],"name":path.name,"bytes":path.stat().st_size,"status":"already_uploaded"}
        except RuntimeError:
            continue
    # Pre-generated ID prevents a retried create from creating a second copy.
    fid=service.files().generateIds(count=1,space="drive",type="files").execute(num_retries=3)["ids"][0]
    mime=mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    req=service.files().create(body={"id":fid,"name":path.name,"parents":[folder],"appProperties":{"qnFileKey":key}},
                               media_body=media_factory(str(path),mimetype=mime,resumable=True,chunksize=8*1024*1024),fields=FIELDS)
    try:
        response=None
        while response is None:
            _,response=req.next_chunk(num_retries=3)
        verify(response,path,wanted)
    except Exception:
        # A lost final response can leave a successfully uploaded file.
        response=service.files().get(fileId=fid,fields=FIELDS).execute(num_retries=2)
        verify(response,path,wanted)
    return {"id":response["id"],"name":path.name,"bytes":path.stat().st_size,"status":"uploaded"}

def error_label(e):
    code=getattr(getattr(e,"resp",None),"status",None)
    return type(e).__name__+(f" (HTTP {code})" if code else "")
def deliver(service,merged,run_id,title,media_factory):
    if not re.fullmatch(r"[0-9]+",run_id):raise ValueError("Invalid run id")
    report=json.loads((merged/"report.json").read_text(encoding="utf-8"))
    result={"status":"failed","run_id":run_id,"folder_id":"","files":[],"errors":[]}
    candidates=[]
    routes={}
    for row in report.get("results",[]):
        if row.get("status") not in {"rendered","cached"}:continue
        rel=Path(row.get("file") or "")
        if len(rel.parts)!=2 or rel.parts[0]!="videos" or rel.suffix.lower()!=".mp4":
            result["errors"].append("Invalid MP4 path in report");continue
        path=merged/rel
        if not path.is_file() or path.is_symlink() or digest(path)!=row.get("sha256"):
            result["errors"].append("MP4 checksum mismatch: "+rel.name);continue
        candidates.append((path,str(rel)))
        meta=row.get("social") if isinstance(row.get("social"),dict) else {}
        if meta.get("series")=="Real-Life Mathematics" and isinstance(meta.get("grade"),int) and 6<=meta["grade"]<=12:
            orientation="mobile" if int(row.get("height") or 0)>int(row.get("width") or 0) else "landscape"
            routes[str(rel)]=(meta["grade"],orientation)
    if not candidates:
        result["errors"].append("No validated MP4s to send");return result
    # Only generated reports and validated video files, never user source or credentials.
    for name in ("social_metadata.json","social_metadata.csv","social_metadata.html","report.json","failed_lessons.txt"):
        path=merged/name
        if path.is_file() and not path.is_symlink():candidates.append((path,name))
    # Original jobs retain their existing folder behavior. New series uses year/orientation hierarchy.
    route_cache={}
    if routes:
        first=next(iter(routes.values()));first_folder=series_route(service,*first,run_id,route_cache)
        report_folder=series_folder(service,f"reports-{run_id}",f"Reports - run {run_id}",route_cache["root"])
        folder=report_folder
        result["folder_id"]=route_cache["root"]
    else:
        folder=folder_for(service,run_id,title)
        result["folder_id"]=folder
    seen=set()
    for path,rel in candidates:
        key=hashlib.sha256((rel+"\0"+digest(path)).encode()).hexdigest()
        if key in seen:continue
        seen.add(key)
        try:
            target_folder=series_route(service,*routes[rel],run_id,route_cache) if rel in routes else folder
            item=transfer(service,target_folder,path,key,media_factory)
            if rel in routes:item["series_year"],item["orientation"]=routes[rel]
            result["files"].append(item)
            print("Drive verified:",path.name,flush=True)
        except Exception as e:
            result["errors"].append(path.name+": "+error_label(e))
    result["status"]="success" if not result["errors"] else ("partial" if result["files"] else "failed")
    return result
def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--merged",default="merged");p.add_argument("--result",default="dist/drive_result.json")
    p.add_argument("--run-id",default=os.getenv("GITHUB_RUN_ID",""));p.add_argument("--title",default="QuestNest")
    a=p.parse_args(argv);out=Path(a.result);out.parent.mkdir(parents=True,exist_ok=True)
    result={"status":"failed","run_id":a.run_id,"folder_id":"","files":[],"errors":[]}
    try:
        vals=[os.environ.get(k) for k in ("GOOGLE_DRIVE_CLIENT_ID","GOOGLE_DRIVE_CLIENT_SECRET","GOOGLE_DRIVE_REFRESH_TOKEN")]
        if not all(vals):
            result["errors"].append("Missing Google Drive repository secrets");raise RuntimeError("Drive is not configured")
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        creds=Credentials(token=None,refresh_token=vals[2],token_uri="https://oauth2.googleapis.com/token",client_id=vals[0],client_secret=vals[1],scopes=[SCOPE])
        service=build("drive","v3",credentials=creds,cache_discovery=False)
        result=deliver(service,Path(a.merged),a.run_id,a.title,MediaFileUpload)
    except Exception as e:
        if not result["errors"]:result["errors"].append(error_label(e)+": Google Drive delivery failed; check secrets, API, permissions, quota or token expiration.")
    if os.getenv("QN_PRIVATE_REPO") != "true":
        # In public Actions, neither account-specific Drive IDs nor share URLs belong in reports.
        result["folder_id"] = ""
        for item in result["files"]:
            item.pop("id", None)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Google Drive:",result["status"],len(result["files"]),"verified files.")
    return 0 if result["status"]=="success" else 1
if __name__=="__main__":sys.exit(main())
