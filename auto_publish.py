"""Persistent, sequential Facebook-only scheduler for the trusted built-in catalog.

Public state contains only lesson numbers, run IDs and timestamps; credentials
are injected into the publisher job only. A write-ahead reservation is never
automatically retried if the outcome of the external upload is uncertain.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

STATE_PATH = "AUTO_PUBLISH_STATE.json"
TOTAL = 525
SERBIA = ZoneInfo("Europe/Belgrade")
UTC = dt.timezone.utc
MIN_INTERVAL = 900
REPO_RE = r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+"

class SchedulerError(Exception):
    pass

def clock_now():
    return dt.datetime.now(UTC)

def in_window(now):
    return 9 <= now.astimezone(SERBIA).hour < 21

def lesson(index):
    if type(index) != int or not 1 <= index <= TOTAL:
        raise SchedulerError("Invalid lesson index")
    year, number = 6 + (index - 1) // 75, 1 + (index - 1) % 75
    return year, number, f"Y{year:02d}-{number:03d}"

def validate(state):
    if not isinstance(state, dict) or state.get("version") != 1 or type(state.get("enabled")) != bool:
        raise SchedulerError("Invalid scheduler state")
    done = state.get("accepted")
    if not isinstance(done, list) or any(type(x) != int or not 1 <= x <= TOTAL for x in done) or len(set(done)) != len(done):
        raise SchedulerError("Invalid accepted lessons")
    if state.get("pending") is not None:
        p = state["pending"]
        if not isinstance(p, dict) or type(p.get("index")) != int or not 1 <= p["index"] <= TOTAL or not isinstance(p.get("run_id"), str):
            raise SchedulerError("Invalid pending reservation")
    ts = state.get("last_accepted_at")
    if ts:
        try:
            if dt.datetime.fromisoformat(ts).tzinfo is None:
                raise ValueError()
        except (TypeError, ValueError):
            raise SchedulerError("Invalid last accepted timestamp") from None
    return state

def next_index(state):
    accepted = set(validate(state)["accepted"])
    return next((i for i in range(1, TOTAL + 1) if i not in accepted), None)

def gap_remaining(state, now):
    ts = state.get("last_accepted_at")
    if not ts:
        return 0
    return max(0, MIN_INTERVAL - (now - dt.datetime.fromisoformat(ts)).total_seconds())

class GitHub:
    def __init__(self, env=os.environ):
        self.repo = env.get("GITHUB_REPOSITORY", "")
        self.token = env.get("GH_TOKEN", "")
        self.branch = env.get("QN_DEFAULT_BRANCH", "main")
        if not re.fullmatch(REPO_RE,self.repo) or not self.token or self.branch != "main":
            raise SchedulerError("Invalid scheduler repository configuration")
        self.base = "https://api.github.com/repos/" + self.repo

    def request(self, path, body=None):
        req = urllib.request.Request(
            self.base + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization":"Bearer "+self.token,
                     "Accept":"application/vnd.github+json",
                     "X-GitHub-Api-Version":"2026-03-10",
                     "Content-Type":"application/json"},
            method="PUT" if body is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            raise SchedulerError(f"GitHub HTTP {exc.code}") from None
        except (OSError, ValueError):
            raise SchedulerError("GitHub API unavailable") from None

    def read(self):
        obj = self.request("/contents/" + STATE_PATH + "?ref=" + self.branch)
        return validate(json.loads(base64.b64decode(obj["content"]))), obj["sha"]

    def write(self, state, sha, message):
        validate(state)
        self.request("/contents/" + STATE_PATH, {
            "branch":self.branch, "sha":sha, "message":message,
            "content":base64.b64encode((json.dumps(state, indent=2)+"\n").encode()).decode()
        })

    def manual_active(self):
        paths = {".github/workflows/render.yml", ".github/workflows/social_existing.yml"}
        for status in ("in_progress", "queued", "waiting", "requested", "pending"):
            runs = self.request("/actions/runs?status="+status+"&per_page=100")
            if runs.get("total_count", 0) > 100:
                raise SchedulerError("Too many active runs to verify")
            for run in runs.get("workflow_runs", []):
                if run.get("path","").split("@",1)[0] in paths:
                    return True
        return False

def write_outputs(**values):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        for k,v in values.items():
            print(f"{k}={v}",file=f)

def plan(api, now=None, emit=write_outputs):
    state,_ = api.read()
    now = now or clock_now()
    idx = next_index(state)
    reason = None
    if not state["enabled"]: reason = "Paused"
    elif state.get("pending"): reason = "Pending upload requires review"
    elif idx is None: reason = "All 525 lessons accepted"
    elif not in_window(now): reason = "Outside 09:00–21:00 Europe/Belgrade"
    elif api.manual_active(): reason = "Manual render or social publication is active"
    if reason:
        print(reason)
        emit(should_run="false")
        return
    year,number,ident = lesson(idx)
    print("Selected " + ident)
    emit(should_run="true", index=idx, year=year, lesson=number, lesson_id=ident,
         source=f"real-life-courses/Year_{year:02d}.zip")

def pause(api, idx, reason, run_id):
    state,sha = api.read()
    # Do not overwrite an externally changed selection or a pending reservation.
    if next_index(state) != idx or state.get("pending"):
        return
    state.update(enabled=False, status=reason, last_run_id=run_id)
    api.write(state,sha,"Pause automatic Facebook queue")

def verified_candidate(root, idx):
    import social_publish as social
    year,number,ident = lesson(idx)
    report=json.loads((root/"report.json").read_text())
    if report.get("counts",{}).get("failed"):
        raise SchedulerError("Render reported a failure")
    candidates=list(social.candidates(root))
    if len(candidates)!=1:
        raise SchedulerError("Expected exactly one full narrated MP4")
    row,path=candidates[0]
    meta=row.get("social",{})
    if meta.get("lesson_id")!=ident or meta.get("grade")!=year or row.get("lesson_number")!=number or meta.get("series")!="Real-Life Mathematics" or row.get("narration")!="original" or not row.get("audio_streams"):
        raise SchedulerError("Wrong lesson or missing original narration")
    if not meta.get("title") or not meta.get("description") or meta.get("needs_review"):
        raise SchedulerError("Lesson metadata unavailable")
    return row,path

def publish(api, idx, root, run_id, social_runner=None, now=clock_now, sleeper=time.sleep):
    import social_publish as social
    state,sha=api.read()
    if not state["enabled"] or state.get("pending") or next_index(state)!=idx:
        print("Queue changed or paused; no post")
        return "skipped"
    if not in_window(now()) or api.manual_active():
        print("Outside publishing window or manual run active; retry next slot")
        return "skipped"
    try:
        row,_=verified_candidate(root,idx)
        social.required(os.environ,"META_PAGE_ACCESS_TOKEN","FACEBOOK_PAGE_ID")
    except (SchedulerError,social.SafeError,ValueError,OSError):
        pause(api,idx,"render_or_configuration_failed",run_id)
        raise SchedulerError("Verified video or Facebook configuration not available") from None
    wait=gap_remaining(state,now())
    if wait:
        if wait > MIN_INTERVAL:
            raise SchedulerError("Invalid last published time")
        sleeper(wait+1)
    # Re-check live state, window and other active workflows just before reservation.
    state,sha=api.read()
    if not state["enabled"] or state.get("pending") or next_index(state)!=idx or not in_window(now()) or gap_remaining(state,now()) or api.manual_active():
        print("Queue or publishing window changed; no post")
        return "skipped"
    _,_,ident=lesson(idx)
    state.update(pending={"index":idx,"run_id":run_id},status="upload_reserved",last_run_id=run_id)
    api.write(state,sha,"Reserve automatic Facebook lesson "+ident)
    # No retry after the reservation. Even a crash leaves it in place.
    runner=social_runner or social.run
    result=None
    try:
        opts=social.options(json.dumps({"confirm":True,"platforms":["facebook"],"limit":1,"start":1,"route_series":True}))
        result=runner(root,opts,os.environ)
        entries=result.get("results",[])
        accepted=(len(entries)==1 and entries[0].get("platform")=="facebook" and entries[0].get("status")=="accepted" and entries[0].get("sha256")==row["sha256"])
        out=Path("social-dist/social_delivery.json")
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(result,indent=2))
    except Exception:
        accepted=False
    current,sha=api.read()
    if current.get("pending")!={"index":idx,"run_id":run_id}:
        raise SchedulerError("Reservation changed; inspect Facebook before continuing")
    if accepted:
        current["accepted"]=sorted(set(current["accepted"]+[idx]))
        current.update(pending=None,last_accepted_at=now().isoformat(),status="accepted",last_run_id=run_id)
        if len(current["accepted"])==TOTAL:
            current.update(enabled=False,status="complete")
        api.write(current,sha,"Record accepted Facebook lesson "+ident)
        print(f"Facebook accepted {ident}; {len(current['accepted'])}/{TOTAL}")
        return "accepted"
    current.update(enabled=False,status="upload_needs_review")
    api.write(current,sha,"Pause queue after uncertain Facebook upload")
    raise SchedulerError("Facebook did not return a verified acceptance; queue paused. Inspect Page before retrying.")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=["plan","publish","pause"])
    parser.add_argument("--index",type=int)
    parser.add_argument("--root",default="merged")
    args=parser.parse_args()
    api=GitHub()
    run_id=os.environ.get("GITHUB_RUN_ID","")
    if args.command=="plan":
        plan(api)
    elif args.command=="pause":
        pause(api,args.index,"render_failed",run_id)
    else:
        publish(api,args.index,Path(args.root),run_id)

if __name__=="__main__":
    try:
        main()
    except SchedulerError as exc:
        print("Scheduler:",str(exc),file=sys.stderr)
        raise SystemExit(1)
