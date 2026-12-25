import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import describe,drive_upload,social_publish as sp,render
from test_delivery import FakeDrive
class Call:
 def __init__(self,result):self.result=result
 def execute(self):return self.result
class PlaylistAPI:
 def __init__(self,fail=False):self.calls=[];self.fail=fail
 def playlists(self):return self
 def playlistItems(self):return self
 def videos(self):return self
 def list(self,**kw):self.calls.append(("list",kw));return Call({"items":[]})
 def insert(self,**kw):
  self.calls.append(("insert",kw))
  if "media_body" in kw:
   class U:
    def next_chunk(self,num_retries=0):return None,{"id":"uploadID"}
   return U()
  if "resourceId" in kw["body"]["snippet"] and self.fail:raise RuntimeError("bad playlist")
  return Call({"id":"plABC"})
class RealLife(unittest.TestCase):
 def test_unbranded_describe(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"lesson.py";p.write_text("LESSON="+repr({"title":"Bus fares","grade":10,"series":"Real-Life Mathematics","tier":"GCSE Higher","lesson_id":"Y10-001","unit":"Ratio","learning":{"concept":"Compare rates of change.","q1":"What is the cost?"},"demonstration":{"question":"Two buses use different fares."}})+"\nfrom manim import Scene\nclass RealLifeLesson(Scene): pass")
   r=describe.describe(p,"RealLifeLesson")
   self.assertNotIn("QuestNest",json.dumps(r));self.assertEqual(r["route_key"],"Y10");self.assertIn("#GCSEMaths",r["hashtags"])
 def test_routed_youtube_and_partial_receipt(self):
  m={"title":"Video","description":"Description","tags":[],"series_year":10};o={"privacy":"private","audience":"not_kids"}
  svc=PlaylistAPI()
  self.assertEqual(sp.youtube(svc,Path("v.mp4"),m,o,media_factory=lambda *a,**k:None),"accepted")
  lists=[k for action,k in svc.calls if action=="insert"]
  self.assertEqual(lists[0]["body"]["snippet"]["title"],"Year 10 Real-Life Maths (Private)")
  self.assertEqual(lists[-1]["body"]["snippet"]["resourceId"]["videoId"],"uploadID")
  self.assertEqual(sp.youtube(PlaylistAPI(True),Path("v.mp4"),m,o,media_factory=lambda *a,**k:None),"accepted_needs_playlist")
 def test_pinterest_board(self):
  calls=[]
  def http(method,url,token=None,**kw):
   calls.append((method,url,kw))
   return {"items":[]} if method=="GET" else {"id":"123"}
  self.assertEqual(sp.pinterest_board({"PINTEREST_ACCESS_TOKEN":"fake"},6,request=http),"123")
  self.assertEqual(calls[-1][2]["json"]["name"],"Year 6 Real-Life Maths")
 def test_drive_year_orientation(self):
  service=FakeDrive();cache={}
  one=drive_upload.series_route(service,6,"mobile","123",cache)
  again=drive_upload.series_route(service,6,"mobile","123",cache)
  two=drive_upload.series_route(service,6,"landscape","123",cache)
  self.assertEqual(one,again);self.assertNotEqual(one,two)
  names=[f.get("name") for f in service.remote.values()]
  self.assertIn("Real-Life Mathematics",names);self.assertIn("Year 6",names);self.assertIn("Mobile",names);self.assertIn("Landscape",names)
 def test_neutral_preview_not_publishable(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/"videos").mkdir();p=root/"videos"/"a.mp4";p.write_bytes(b"media")
   row={"status":"rendered","file":"videos/a.mp4","sha256":render.digest(p),"social":{"series":"Real-Life Mathematics"},"narration":"silent","audio_streams":0}
   (root/"report.json").write_text(json.dumps({"results":[row]}))
   self.assertFalse(list(sp.candidates(root)))
if __name__=="__main__":unittest.main()
