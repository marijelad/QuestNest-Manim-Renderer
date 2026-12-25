import base64,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import social_publish as sp
try:
 import requests_toolbelt
 HAS_MULTIPART=True
except ImportError: HAS_MULTIPART=False
class Social(unittest.TestCase):
 def option(self,platforms=("youtube",),**kwargs):
  return sp.options(json.dumps(dict(confirm=True,platforms=list(platforms),privacy="private",audience="not_kids",limit=1,**kwargs)))
 def test_explicit_confirmation(self):
  for v in [{},dict(confirm=False,platforms=["youtube"]),dict(confirm=True,platforms=["youtube"]),dict(confirm=True,platforms=["x"]),dict(confirm=True,platforms=["tiktok"])]:
   with self.assertRaises(sp.SafeError):sp.options(json.dumps(v))
 def test_integrity_limit_and_duplicate(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/"videos").mkdir(); rows=[]
   for n in range(1,5):
    p=root/"videos"/f"{n}.mp4";p.write_bytes(f"fixture-{n}".encode())
    rows.append(dict(source=f"{n}.py",lesson_number=n,status="rendered",file=f"videos/{n}.mp4",sha256=sp.digest(p),narration="quick" if n==4 else "original",social={"title":f"Lesson {n}","description":"A verified fixture"}))
   rows[2]["sha256"]="0"*64
   (root/"report.json").write_text(json.dumps({"results":rows}))
   calls=[];seen=set()
   def lock(env,p,h):
    if (p,h) in seen:return False
    seen.add((p,h));return True
   def publish(p,m,o):calls.append((p.name,m["title"]));return "accepted"
   opts=self.option(start=2)
   out=sp.run(root,opts,{},lock=lock,publishers={"youtube":publish})
   self.assertEqual(out["count"],2);self.assertEqual(calls,[("2.mp4","Lesson 2")])
   again=sp.run(root,opts,{},lock=lock,publishers={"youtube":publish})
   self.assertEqual(again["results"][0]["status"],"blocked_duplicate");self.assertEqual(len(calls),1)
 def test_youtube_receipt_and_kids(self):
  class Chunk:
   def next_chunk(self,num_retries=0):return None,{"id":"fake"}
  class Service:
   def videos(self):return self
   def insert(self,**kw):self.kw=kw;return Chunk()
  svc=Service()
  self.assertEqual(sp.youtube(svc,Path("test.mp4"),{"title":"Lesson","description":"Description","tags":["Maths"]},self.option(),media_factory=lambda *a,**k:None),"accepted")
  self.assertEqual(svc.kw["body"]["status"],{"privacyStatus":"private","selfDeclaredMadeForKids":False})
  self.assertFalse(svc.kw["notifySubscribers"])
 @unittest.skipUnless(HAS_MULTIPART,"social upload dependency absent")
 def test_facebook(self):
  calls=[]
  def request(method,url,token=None,**kw):
   calls.append((method,url,token,kw["headers"]));return {"id":"1"}
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"v.mp4";p.write_bytes(b"mock")
   self.assertEqual(sp.facebook({"META_PAGE_ACCESS_TOKEN":"fake","FACEBOOK_PAGE_ID":"123"},p,{"title":"A","description":"B"},request=request),"accepted")
  self.assertEqual(calls[0][1],"https://graph-video.facebook.com/v27.0/123/videos")
 def test_instagram_container_poll_publish(self):
  calls=[]
  def request(method,url,token=None,**kw):
   calls.append((method,url,token,kw))
   if url.endswith("/media"):return {"id":"99"}
   if "rupload.facebook.com" in url:return {"success":True}
   if method=="GET":return {"status_code":"FINISHED"}
   if url.endswith("/media_publish"):return {"id":"7"}
   raise AssertionError(url)
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"v.mp4";p.write_bytes(b"mock")
   self.assertEqual(sp.instagram({"META_PAGE_ACCESS_TOKEN":"fake","INSTAGRAM_USER_ID":"123"},p,{"caption":"A"},request=request,sleep=lambda _:None),"accepted")
  self.assertEqual(len(calls),4);self.assertEqual(calls[1][3]["headers"]["Authorization"],"OAuth fake")
  self.assertEqual(calls[-1][3]["data"]["creation_id"],"99")
 @unittest.skipUnless(HAS_MULTIPART,"social upload dependency absent")
 def test_pinterest_media_then_pin(self):
  calls=[]
  def request(method,url,token=None,**kw):
   calls.append((method,url,token,kw))
   if url.endswith("/media"):return {"media_id":"22","upload_url":"https://pinterest-media-upload.s3-accelerate.amazonaws.com/","upload_parameters":{"key":"test","policy":"fake"}}
   if "amazonaws.com" in url:return {}
   if url.endswith("/media/22"):return {"status":"succeeded"}
   if url.endswith("/pins"):return {"id":"7"}
   raise AssertionError(url)
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"v.mp4";p.write_bytes(b"mock")
   self.assertEqual(sp.pinterest({"PINTEREST_ACCESS_TOKEN":"fake","PINTEREST_BOARD_ID":"123"},p,{"title":"A","caption":"B"},"cover",request=request,sleep=lambda _:None),"accepted")
  self.assertIsNone(calls[1][2]);self.assertEqual(calls[-1][3]["json"]["media_source"]["media_id"],"22")
 def test_lock_fails_closed_and_receives_no_provider_credentials(self):
  calls=[]
  def request(method,url,token=None,**kw):
   calls.append((method,url,token,kw))
   if method=="GET":raise sp.SafeError("Provider HTTP 404")
   return {"ref":kw["json"]["ref"]}
  env={"GITHUB_REPOSITORY":"marijelad/QuestNest-Manim-Renderer","QN_SOCIAL_GH_TOKEN":"test","YOUTUBE_REFRESH_TOKEN":"not-sent"}
  with patch.object(sp.subprocess,"check_output",return_value="a"*40):
   self.assertTrue(sp.reserve(env,"youtube","b"*64,request=request))
  self.assertIn("qn-social-lock/youtube/",calls[-1][3]["json"]["ref"])
  self.assertNotIn("not-sent",str(calls))
 def test_metadata_override(self):
  m=sp.metadata({"social":{"title":"Original","description":"Source","caption":"Old"}},{"title":"Mine","description":"New"})
  self.assertEqual(m["title"],"Mine");self.assertEqual(m["caption"],"New")
if __name__=="__main__":unittest.main()
