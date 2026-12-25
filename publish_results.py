"""Publish small result JSON to a unique Git branch for direct web-panel copy buttons."""
from __future__ import annotations
import argparse, base64, json, os, re, subprocess, urllib.request, urllib.error
from pathlib import Path
from describe import social_rows
class GitHub:
    def __init__(self,repo,token):
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+",repo):raise ValueError("Invalid repository")
        self.base="https://api.github.com/repos/"+repo
        self.token=token
    def call(self,path,method="GET",data=None):
        body=json.dumps(data).encode() if data is not None else None
        req=urllib.request.Request(self.base+path,data=body,method=method,
             headers={"Authorization":"Bearer "+self.token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2026-03-10","Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
        except urllib.error.HTTPError as e:raise RuntimeError(f"GitHub result publishing HTTP {e.code}") from None

def payloads(merged,dist,destination,private=True):
    report=json.loads((merged/"report.json").read_text(encoding="utf-8"))
    rows=social_rows(report.get("results",[]))
    drive=json.loads((dist/"drive_result.json").read_text()) if (dist/"drive_result.json").exists() else {"status":"not_requested"}
    folder=drive.get("folder_id","")
    # No arbitrary URLs from an artifact become a link.
    if not private or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",folder):folder=""
    summary={"version":3,"count":len(rows),"pages":(len(rows)+49)//50,"counts":report.get("counts",{}),
             "destination":destination,"drive":{"status":drive.get("status"),"folder_id":folder,
                 "uploaded":sum(1 for f in drive.get("files",[]) if f.get("name","").lower().endswith(".mp4")),
                 "errors":[str(e)[:300] for e in drive.get("errors",[])[:15]]}}
    output={"qn_result/summary.json":json.dumps(summary,ensure_ascii=False)}
    for i in range(0,len(rows),50):
        output[f"qn_result/page-{i//50+1}.json"]=json.dumps(rows[i:i+50],ensure_ascii=False)
    return output
def publish(api,base,run,attempt,payload):
    if not re.fullmatch(r"[0-9]+",run) or not re.fullmatch(r"[0-9]+",attempt) or not re.fullmatch(r"[a-f0-9]{40}",base):raise ValueError("Invalid run reference")
    commit=api.call("/git/commits/"+base)
    tree=[]
    for path,content in payload.items():
        blob=api.call("/git/blobs","POST",{"content":base64.b64encode(content.encode("utf-8")).decode(),"encoding":"base64"})
        tree.append({"path":path,"mode":"100644","type":"blob","sha":blob["sha"]})
    t=api.call("/git/trees","POST",{"base_tree":commit["tree"]["sha"],"tree":tree})
    c=api.call("/git/commits","POST",{"message":"QuestNest delivery result "+run+" attempt "+attempt,"tree":t["sha"],"parents":[base]})
    ref="refs/heads/qn-results/"+run+"-"+attempt
    api.call("/git/refs","POST",{"ref":ref,"sha":c["sha"]})
    return ref
def main():
    p=argparse.ArgumentParser();p.add_argument("--destination",default="artifact");p.add_argument("--merged",default="merged");p.add_argument("--dist",default="dist");a=p.parse_args()
    api=GitHub(os.environ["GITHUB_REPOSITORY"],os.environ["QN_RESULT_TOKEN"])
    base=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    ref=publish(api,base,os.environ["GITHUB_RUN_ID"],os.environ["GITHUB_RUN_ATTEMPT"],payloads(Path(a.merged),Path(a.dist),a.destination,private=os.getenv("QN_PRIVATE_REPO")=="true"))
    print("Published dashboard results:",ref)
    return 0
if __name__=="__main__":raise SystemExit(main())
