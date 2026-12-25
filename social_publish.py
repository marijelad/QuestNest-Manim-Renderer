"""Opt-in official API publishing, only from trusted delivery jobs.
No platform tokens or private/unlisted post identifiers are written to public logs.
A permanent Git ref reservation prevents repeat submission of the same MP4/platform.
"""
from __future__ import annotations
import argparse, base64, hashlib, json, os, re, subprocess, tempfile, time
from pathlib import Path
from urllib.parse import urlparse
from render import digest

PLATFORMS = ("youtube","facebook","instagram","pinterest")
META_VERSION = "v27.0"
MAX_FILES = 10
SAFE_SUBPROCESS_ENV={"PATH":os.environ.get("PATH",os.defpath),"LANG":"C.UTF-8"}
SCOPE = ["https://www.googleapis.com/auth/youtube.upload","https://www.googleapis.com/auth/youtube.readonly"]
PLAYLIST_SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"
class SafeError(Exception): pass

def required(env, *names):
    vals=[env.get(k,"").strip() for k in names]
    if not all(vals): raise SafeError("Missing Actions secret(s): "+", ".join(k for k,v in zip(names,vals) if not v))
    return vals

def ident(value, pattern=r"[0-9]{1,40}"):
    if not re.fullmatch(pattern,str(value)): raise SafeError("Invalid account or response identifier")
    return str(value)

def clean(s,n):
    return str(s or "").replace("<","").replace(">","").replace("\x00","")[:n].strip()

def options(raw):
    o=json.loads(raw or "{}")
    if not isinstance(o,dict) or o.get("confirm") is not True: raise SafeError("Explicit publishing confirmation required")
    p=o.get("platforms")
    if not isinstance(p,list) or not p or len(p)!=len(set(p)) or any(x not in PLATFORMS for x in p): raise SafeError("Choose eligible networks")
    try: limit=int(o.get("limit",1))
    except (ValueError,TypeError): raise SafeError("Invalid publish limit")
    if not 1<=limit<=MAX_FILES: raise SafeError("Publish limit must be 1–10")
    try: start=int(o.get("start",1))
    except (ValueError,TypeError): raise SafeError("Invalid first video")
    if not 1<=start<=10000: raise SafeError("First video must be 1–10000")
    if "youtube" in p and (o.get("privacy") not in ("private","unlisted","public") or o.get("audience") not in ("kids","not_kids")): raise SafeError("Choose YouTube visibility and audience")
    if (o.get("title") or o.get("description")) and limit!=1: raise SafeError("Metadata override is only allowed for one video")
    return dict(o,platforms=p,limit=limit,start=start)

def metadata(row,o):
    social=row.get("social") or {}
    if not isinstance(social,dict): social={}
    title=clean(o.get("title") or social.get("title"),100)
    desc=clean(o.get("description") or social.get("description"),4900)
    # Never silently post anonymous old artifacts.
    if not title or not desc: raise SafeError("No source description; enter title and description for one video")
    caption=clean(o.get("description") or social.get("caption") or desc,1850)
    hashtags=clean(social.get("hashtags"),300)
    tags=[];size=0
    for x in str(social.get("tags","")).split(","):
        x=clean(x,60)
        if x and size+len(x)+3<=470:
            tags.append(x);size+=len(x)+3
    result={"title":title,"description":desc,"caption":(caption+"\n"+hashtags).strip(),"tags":tags}
    if o.get("route_series") is True and social.get("series")=="Real-Life Mathematics" and isinstance(social.get("grade"),int) and 6<=social["grade"]<=12:
        result["series_year"]=social["grade"]
    return result

def candidates(root):
    r=json.loads((root/"report.json").read_text())
    for row in r.get("results",[]):
        if row.get("status") not in ("rendered","cached"):continue
        if row.get("narration")=="quick" or "SILENT_QUICK" in str(row.get("file","")).upper():continue
        if (row.get("social") or {}).get("series")=="Real-Life Mathematics" and (row.get("narration")!="original" or not row.get("audio_streams")):continue
        rel=Path(row.get("file") or "")
        if len(rel.parts)!=2 or rel.parts[0]!="videos" or rel.suffix.lower()!=".mp4":continue
        p=root/rel
        if p.is_file() and not p.is_symlink() and not p.parent.is_symlink() and digest(p)==row.get("sha256"):yield row,p

def http(method,url,token=None,**kwargs):
    import requests
    headers=kwargs.pop("headers",{})
    if token: headers["Authorization"]="Bearer "+token
    # No automatic redirects: do not forward credentials to a different origin.
    try:
        res=requests.request(method,url,headers=headers,allow_redirects=False,timeout=kwargs.pop("timeout",(20,600)),**kwargs)
    except requests.RequestException as exc: raise SafeError("Network failure; check account before retry") from None
    if not 200<=res.status_code<300:
        label="Provider HTTP "+str(res.status_code)
        # Meta may return sensitive strings or identifiers; record numeric codes only.
        if urlparse(url).hostname in ("graph.facebook.com","graph-video.facebook.com","rupload.facebook.com"):
            try:
                e=res.json().get("error",{})
                for key in ("code","error_subcode"):
                    value=e.get(key)
                    if type(value) is int:label+="; "+key+"="+str(value)
            except (ValueError,AttributeError):pass
        raise SafeError(label)
    if not res.content:return {}
    try: d=res.json()
    except ValueError:raise SafeError("Invalid provider response") from None
    if isinstance(d,dict) and d.get("error"):raise SafeError("Provider returned an error")
    return d

def reserve(env,platform,sha,request=http):
    repo,token=required(env,"GITHUB_REPOSITORY","QN_SOCIAL_GH_TOKEN")
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+",repo):raise SafeError("Invalid renderer repository")
    if not re.fullmatch(r"[a-f0-9]{64}",sha):raise SafeError("Invalid content hash")
    base="https://api.github.com/repos/"+repo
    ref=f"heads/qn-social-lock/{platform}/{sha}"
    headers={"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2026-03-10"}
    try:
        request("GET",base+"/git/ref/"+ref,token,headers=dict(headers));return False
    except SafeError as e:
        if str(e)!="Provider HTTP 404":raise
    parent=subprocess.check_output(["git","rev-parse","HEAD"],text=True,env=SAFE_SUBPROCESS_ENV).strip()
    try:
        request("POST",base+"/git/refs",token,headers=dict(headers),json={"ref":"refs/"+ref,"sha":ident(parent,r"[a-f0-9]{40}")})
        return True
    except SafeError as e:
        if str(e) in ("Provider HTTP 422","Provider HTTP 409"):
            # Only treat a proven existing reservation as duplicate.
            request("GET",base+"/git/ref/"+ref,token,headers=dict(headers));return False
        raise

def youtube_client(env,route=False):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    client,secret,refresh,expected=required(env,"YOUTUBE_CLIENT_ID","YOUTUBE_CLIENT_SECRET","YOUTUBE_REFRESH_TOKEN","YOUTUBE_CHANNEL_ID")
    creds=Credentials(token=None,token_uri="https://oauth2.googleapis.com/token",refresh_token=refresh,client_id=client,client_secret=secret,scopes=[PLAYLIST_SCOPE] if route else SCOPE)
    svc=build("youtube","v3",credentials=creds,cache_discovery=False)
    channels=svc.channels().list(part="id",mine=True).execute()
    if not any(x.get("id")==expected for x in channels.get("items",[])):raise SafeError("YouTube token does not match configured channel")
    return svc

def youtube_playlist(svc,year,privacy):
    if not isinstance(year,int) or not 6<=year<=12:raise SafeError("Invalid series year")
    if privacy not in ("private","unlisted","public"):raise SafeError("Invalid playlist privacy")
    title=f"Year {year} Real-Life Maths"+(" (Private)" if privacy=="private" else " (Unlisted)" if privacy=="unlisted" else "")
    token=None
    while True:
        opts={"part":"snippet,status","mine":True,"maxResults":50}
        if token:opts["pageToken"]=token
        response=svc.playlists().list(**opts).execute()
        for row in response.get("items",[]):
            if row.get("snippet",{}).get("title")==title and row.get("status",{}).get("privacyStatus")==privacy:
                return ident(row.get("id"),r"[A-Za-z0-9_-]{1,200}")
        token=response.get("nextPageToken")
        if not token:break
    row=svc.playlists().insert(part="snippet,status",body={"snippet":{"title":title,"description":f"Year {year} original real-life maths lessons."},"status":{"privacyStatus":privacy}}).execute()
    return ident(row.get("id"),r"[A-Za-z0-9_-]{1,200}")

def youtube(svc,p,m,o,media_factory=None):
    if media_factory is None:
        from googleapiclient.http import MediaFileUpload
        media_factory=MediaFileUpload
    body={"snippet":{"title":m["title"],"description":m["description"].encode("utf-8")[:5000].decode("utf-8","ignore"),"tags":m["tags"],"categoryId":"27"},
          "status":{"privacyStatus":o["privacy"],"selfDeclaredMadeForKids":o["audience"]=="kids"}}
    # Resolve the playlist before upload, so missing playlist permission fails before sending video.
    playlist_id=youtube_playlist(svc,m["series_year"],o["privacy"]) if m.get("series_year") else None
    req=svc.videos().insert(part="snippet,status",body=body,notifySubscribers=False,media_body=media_factory(str(p),mimetype="video/mp4",chunksize=8*1024*1024,resumable=True))
    result=None
    while result is None: _,result=req.next_chunk(num_retries=2)
    if not result.get("id"):raise SafeError("No YouTube upload receipt")
    # The lock must remain if the upload is accepted but playlist assignment fails.
    if playlist_id:
        try:
            item=svc.playlistItems().insert(part="snippet",body={"snippet":{"playlistId":playlist_id,"resourceId":{"kind":"youtube#video","videoId":ident(result["id"],r"[A-Za-z0-9_-]{1,100}")}}}).execute()
            if not item.get("id"):raise SafeError("No playlist receipt")
        except Exception:return "accepted_needs_playlist"
    # An upload receipt is not a guarantee that transcoding/public availability has finished.
    return "accepted"

def facebook(env,p,m,request=http):
    token,page=required(env,"META_PAGE_ACCESS_TOKEN","FACEBOOK_PAGE_ID");ident(page)
    from requests_toolbelt.multipart.encoder import MultipartEncoder
    with p.open("rb") as f:
        form=MultipartEncoder(fields={"title":m["title"],"description":m["description"],"published":"true","source":(p.name,f,"video/mp4")})
        res=request("POST",f"https://graph-video.facebook.com/{META_VERSION}/{page}/videos",token,headers={"Content-Type":form.content_type},data=form)
    if not res.get("id"):raise SafeError("No Facebook video receipt")
    return "accepted"

def probe_video(p):
    try:
        raw=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,codec_name","-of","json",str(p)],stderr=subprocess.DEVNULL,timeout=60,env=SAFE_SUBPROCESS_ENV)
        info=json.loads(raw)
        dur=float(info["format"]["duration"])
        if not 0<dur<24*3600 or not any(x.get("codec_type")=="video" for x in info.get("streams",[])):raise ValueError()
        return dur
    except Exception:raise SafeError("Invalid video according to FFprobe") from None

def meta_reel_file(p,row,temp):
    # Re-encode only social copy (never alter original); faststart, H.264/AAC at 30 FPS.
    duration=float(row.get("duration_seconds") or 0)
    if not 3<=duration<=900:raise SafeError("Instagram requires 3 seconds to 15 minutes")
    target=temp/"instagram.mp4"
    args=["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(p),"-map","0:v:0","-map","0:a:0?","-vf","scale=min(1920\\,iw):-2:force_original_aspect_ratio=decrease,fps=30","-c:v","libx264","-preset","fast","-crf","23","-maxrate","2000k","-bufsize","4000k","-pix_fmt","yuv420p","-g","60","-flags","+cgop","-c:a","aac","-b:a","128k","-ar","48000","-ac","2","-movflags","+faststart","-use_editlist","0",str(target)]
    try: subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=1800,env=SAFE_SUBPROCESS_ENV)
    except Exception:raise SafeError("Instagram compatible encoding failed") from None
    if not target.is_file() or target.stat().st_size>300_000_000:raise SafeError("Instagram social copy exceeds 300 MB")
    return target

def instagram(env,p,m,request=http,sleep=time.sleep):
    token,account=required(env,"META_PAGE_ACCESS_TOKEN","INSTAGRAM_USER_ID");ident(account)
    root=f"https://graph.facebook.com/{META_VERSION}/"
    obj=request("POST",root+account+"/media",token,data={"media_type":"REELS","upload_type":"resumable","caption":m["caption"][:2200],"share_to_feed":"true"})
    cid=ident(obj.get("id",""))
    with p.open("rb") as f:
        result=request("POST",f"https://rupload.facebook.com/ig-api-upload/{META_VERSION}/{cid}",headers={"Authorization":"OAuth "+token,"offset":"0","file_size":str(p.stat().st_size),"Content-Type":"application/octet-stream"},data=f)
    if result.get("success") is not True:raise SafeError("Instagram did not acknowledge upload")
    for n in range(5):
        if n:sleep(60)
        status=request("GET",root+cid,token,params={"fields":"status_code"}).get("status_code")
        if status=="FINISHED":break
        if status in ("ERROR","EXPIRED"):raise SafeError("Instagram processing failed")
    else:raise SafeError("Instagram still processing; check account before retry")
    res=request("POST",root+account+"/media_publish",token,data={"creation_id":cid})
    if not res.get("id"):raise SafeError("No Instagram media receipt")
    return "accepted"

def cover(p,temp):
    target=temp/"cover.jpg"
    try:subprocess.run(["ffmpeg","-v","error","-y","-ss","1","-i",str(p),"-frames:v","1","-vf","scale=720:-2",str(target)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=60,env=SAFE_SUBPROCESS_ENV)
    except Exception:raise SafeError("Could not extract Pinterest cover") from None
    if not target.is_file():raise SafeError("No Pinterest cover")
    return base64.b64encode(target.read_bytes()).decode()

def pinterest_board(env,year,request=http):
    token,=required(env,"PINTEREST_ACCESS_TOKEN")
    if not isinstance(year,int) or not 6<=year<=12:raise SafeError("Invalid series year")
    name=f"Year {year} Real-Life Maths";root="https://api.pinterest.com/v5/";bookmark=None
    while True:
        params={"page_size":100}
        if bookmark:params["bookmark"]=bookmark
        res=request("GET",root+"boards",token,params=params)
        for row in res.get("items",[]):
            if row.get("name")==name and row.get("privacy","PUBLIC")=="PUBLIC":return ident(row.get("id"))
        bookmark=res.get("bookmark")
        if not bookmark:break
    res=request("POST",root+"boards",token,json={"name":name,"description":f"Original real-life mathematics for Year {year}.","privacy":"PUBLIC"})
    return ident(res.get("id"))

def pinterest(env,p,m,cover_data,request=http,sleep=time.sleep):
    token,=required(env,"PINTEREST_ACCESS_TOKEN")
    if m.get("series_year"):board=pinterest_board(env,m["series_year"],request=request)
    else:board,=required(env,"PINTEREST_BOARD_ID");ident(board)
    from requests_toolbelt.multipart.encoder import MultipartEncoder
    root="https://api.pinterest.com/v5/"
    obj=request("POST",root+"media",token,json={"media_type":"video"})
    mid=ident(obj.get("media_id",""));url=obj.get("upload_url","");u=urlparse(url)
    # Only use Pinterest's documented AWS upload destination; never send bearer token there.
    if u.scheme!="https" or not re.fullmatch(r"pinterest-media-upload\.s3(?:-accelerate|[.-][a-z0-9-]+)?\.amazonaws\.com",u.hostname or ""):raise SafeError("Unexpected Pinterest media upload host")
    fields=obj.get("upload_parameters")
    if not isinstance(fields,dict) or any(not isinstance(v,str) for v in fields.values()):raise SafeError("Invalid Pinterest upload parameters")
    with p.open("rb") as f:
        form=MultipartEncoder(fields=list(fields.items())+[("file",(p.name,f,"video/mp4"))])
        request("POST",url,headers={"Content-Type":form.content_type},data=form)
    for n in range(20):
        if n:sleep(15)
        st=request("GET",root+"media/"+mid,token).get("status")
        if st=="succeeded":break
        if st=="failed":raise SafeError("Pinterest processing failed")
    else:raise SafeError("Pinterest still processing; check account")
    res=request("POST",root+"pins",token,json={"board_id":board,"title":m["title"],"description":m["caption"][:500],"media_source":{"source_type":"video_id","media_id":mid,"cover_image_content_type":"image/jpeg","cover_image_data":cover_data}})
    if not res.get("id"):raise SafeError("No Pinterest pin receipt")
    return "accepted"

def run(root,o,env,lock=reserve,publishers=None):
    rows=[]; chosen=sorted(candidates(root),key=lambda item:(item[0].get("lesson_number") if isinstance(item[0].get("lesson_number"),int) else 99999,str(item[0].get("source","")),item[1].name))
    # For single-video override require unambiguous target by limiting results.
    if (o.get("title") or o.get("description")) and len(chosen)!=1:raise SafeError("Metadata override requires exactly one valid video")
    if not chosen:raise SafeError("No verified full MP4 to publish (quick diagnostics excluded)")
    auth={}
    for plat in o["platforms"]:
        try:
            if publishers is not None: auth[plat]=True
            elif plat=="youtube":auth[plat]=youtube_client(env,route=o.get("route_series") is True and any((row.get("social") or {}).get("series")=="Real-Life Mathematics" for row,_ in chosen))
            elif plat=="facebook":required(env,"META_PAGE_ACCESS_TOKEN","FACEBOOK_PAGE_ID");auth[plat]=True
            elif plat=="instagram":required(env,"META_PAGE_ACCESS_TOKEN","INSTAGRAM_USER_ID");auth[plat]=True
            elif plat=="pinterest":required(env,"PINTEREST_ACCESS_TOKEN");auth[plat]=True
        except Exception as e:
            rows.append({"platform":plat,"status":"not_configured","detail":str(e) if isinstance(e,SafeError) else type(e).__name__})
    selected=chosen[o.get("start",1)-1:o.get("start",1)-1+o["limit"]]
    if not selected:raise SafeError("No video in the selected range")
    for row,path in selected:
        for plat in o["platforms"]:
            if plat not in auth:continue
            entry={"platform":plat,"sha256":row["sha256"],"status":"failed"}
            try:
                m=metadata(row,o)
                with tempfile.TemporaryDirectory() as td:
                    temp=Path(td);send=path;thumb=None
                    if publishers is None:
                        verified_duration=probe_video(path)
                        if plat=="instagram":send=meta_reel_file(path,dict(row,duration_seconds=verified_duration),temp)
                        if plat=="pinterest":thumb=cover(path,temp)
                        if plat in ("facebook","pinterest") and path.stat().st_size>200_000_000:raise SafeError("Automatic upload limited to 200 MB; upload larger file manually")
                    if not lock(env,plat,row["sha256"]):entry.update(status="blocked_duplicate",detail="Already reserved; check platform before retry")
                    else:
                        if publishers is not None:status=publishers[plat](path,m,o)
                        elif plat=="youtube":status=youtube(auth[plat],send,m,o)
                        elif plat=="facebook":status=facebook(env,send,m)
                        elif plat=="instagram":status=instagram(env,send,m)
                        else:status=pinterest(env,send,m,thumb)
                        entry["status"]=status
                        if status=="accepted_needs_playlist":entry["detail"]="Video accepted; playlist assignment failed. Find the existing upload in YouTube Studio and add it; do not re-upload."
            except Exception as e:
                # Provider exceptions may echo tokens or URLs: only safe local labels printed.
                entry["detail"]=str(e) if isinstance(e,SafeError) else type(e).__name__+"; check provider dashboard before retry"
            rows.append(entry)
    return {"count":len(chosen),"selected":len(selected),"not_selected":len(chosen)-len(selected),"results":rows}

def main():
    p=argparse.ArgumentParser();p.add_argument("--merged",default="merged");p.add_argument("--result",default="social-dist/social_delivery.json");a=p.parse_args()
    out=Path(a.result);out.parent.mkdir(parents=True,exist_ok=True)
    try:result=run(Path(a.merged),options(os.getenv("QN_SOCIAL_OPTIONS","")),os.environ)
    except Exception as e:result={"results":[],"error":str(e) if isinstance(e,SafeError) else type(e).__name__}
    out.write_text(json.dumps(result,indent=2))
    counts={}
    for row in result.get("results",[]): counts[row["platform"]+" / "+row["status"]]=counts.get(row["platform"]+" / "+row["status"],0)+1
    print("Social publishing results:",json.dumps(counts))
    summary=os.getenv("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary,"a") as f:
            print("## Social delivery (API receipts, not playback confirmation)",file=f)
            for k,v in counts.items():print(f"- {k}: {v}",file=f)
            if result.get("error"):print("- "+result["error"],file=f)
            print("- Not selected by batch limit: "+str(result.get("not_selected",0)),file=f)
            print("Review the account's Studio/dashboard. No private post links are included in public logs.",file=f)
    return 1 if result.get("error") or not result.get("results") or any(x["status"]!="accepted" and x["status"]!="blocked_duplicate" for x in result["results"]) else 0

if __name__=="__main__":raise SystemExit(main())
