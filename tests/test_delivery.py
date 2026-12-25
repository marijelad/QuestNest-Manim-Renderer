import base64,hashlib,json,os,tempfile,unittest
from pathlib import Path
import describe,drive_upload,publish_results,render,merge,prepare_existing,zipfile

class Call:
    def __init__(self,result):self.result=result
    def execute(self,num_retries=0):return self.result
class Chunk:
    def __init__(self,result):self.result=result
    def next_chunk(self,num_retries=0):return None,self.result
class FakeDrive:
    def __init__(self):self.remote={};self.next=1;self.created=0
    def files(self):return self
    def list(self,**kw):
        import re
        q=kw["q"]
        key=re.search(r"key='([^']+)' and value='([^']+)'",q)
        found=[f for f in self.remote.values() if key and f.get("appProperties",{}).get(key.group(1))==key.group(2)]
        return Call({"files":found})
    def generateIds(self,**kw):
        self.next+=1;return Call({"ids":["id-"+str(self.next)]})
    def create(self,body,fields,media_body=None):
        self.created+=1
        if media_body is None:
            self.next+=1;result=dict(body,id="folder-"+str(self.next));self.remote[result["id"]]=result;return Call(result)
        data=Path(media_body).read_bytes()
        result=dict(body,size=str(len(data)),md5Checksum=hashlib.md5(data).hexdigest())
        self.remote[result["id"]]=result
        return Chunk(result)
    def get(self,fileId,**kw):return Call(self.remote[fileId])
class FakeGitHub:
    def __init__(self):self.calls=[]
    def call(self,path,method="GET",data=None):
        self.calls.append((path,method,data))
        if path.startswith("/git/commits/"):return {"tree":{"sha":"b"*40}}
        if path=="/git/blobs":return {"sha":"c"*40}
        if path=="/git/trees":return {"sha":"d"*40}
        if path=="/git/commits":return {"sha":"e"*40}
        if path=="/git/refs":return {"ref":data["ref"]}
        raise AssertionError(path)
class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name);self.merged=self.d/"merged";self.merged.mkdir();(self.merged/"videos").mkdir()
    def fixture(self):
        script=self.d/"lesson.py"
        script.write_text("LESSON={'title':'Coordinates in four quadrants','grade':7,'unit':'02 Graphs','learning':{'concept':'Read the x and y coordinates in all four quadrants.'},'demonstration':{'question':'Plot (2, -3).'},'examples':[{}]}\nfrom manim import Scene\nclass Example(Scene): pass\n")
        desc=describe.describe(script,"Example")
        path=self.merged/"videos"/"lesson.mp4";path.write_bytes(b"mock verified media")
        row={"source":"lesson.py","scene":"Example","status":"rendered","file":"videos/lesson.mp4","sha256":render.digest(path),"social":desc,"narration":"original"}
        render.write_report(self.merged,[row],{})
        return desc,row,path
    def test_script_based_description(self):
        d,_,_=self.fixture()
        self.assertIn("Coordinates in four quadrants",d["title"])
        self.assertIn("x and y coordinates",d["description"])
        self.assertIn("Plot (2, -3)",d["description"])
        self.assertIn("#Year7Maths",d["hashtags"]);self.assertIn("coordinate",d["tags"].lower())
        self.assertLessEqual(len(d["title"]),100);self.assertLessEqual(len(d["tags"]),470)
        self.assertEqual(d["source_method"],"LESSON literal")
    def test_drive_verified_and_retry_dedup(self):
        _,_,path=self.fixture()
        fake=FakeDrive();result=drive_upload.deliver(fake,self.merged,"123","Example",lambda p,**kw:p)
        self.assertEqual(result["status"],"success")
        self.assertTrue(any(f["name"]=="lesson.mp4" for f in result["files"]))
        created=fake.created
        again=drive_upload.deliver(fake,self.merged,"123","Example",lambda p,**kw:p)
        self.assertEqual(again["status"],"success");self.assertEqual(created,fake.created)
        self.assertTrue(all(f["status"]=="already_uploaded" for f in again["files"]))
        path.write_bytes(b"tampered")
        bad=drive_upload.deliver(fake,self.merged,"124","Example",lambda p,**kw:p)
        self.assertEqual(bad["status"],"failed");self.assertFalse(bad["files"])
    def test_results_branch(self):
        self.fixture();dist=self.d/"dist";dist.mkdir()
        (dist/"drive_result.json").write_text(json.dumps({"status":"success","folder_id":"abc_1","files":[{"name":"lesson.mp4"}],"errors":[]}))
        payload=publish_results.payloads(self.merged,dist,"drive")
        summary=json.loads(payload["qn_result/summary.json"])
        self.assertEqual(summary["drive"]["folder_id"],"abc_1")
        self.assertEqual(summary["count"],1)
        public=json.loads(publish_results.payloads(self.merged,dist,"drive",private=False)["qn_result/summary.json"])
        self.assertEqual(public["drive"]["folder_id"],"")
        mock=FakeGitHub();ref=publish_results.publish(mock,"a"*40,"12","1",payload)
        self.assertEqual(ref,"refs/heads/qn-results/12-1")
        self.assertEqual(len([c for c in mock.calls if c[0]=="/git/blobs"]),2)
    def test_description_only_no_render(self):
        inp=self.d/"input";inp.mkdir()
        (inp/"lesson.py").write_text("from manim import Scene\nclass Example(Scene):\n def construct(self):\n  raise RuntimeError('must not execute')\n")
        rc=render.main([str(inp),"--output",str(self.d/"out"),"--cache",str(self.d/"cache"),"--descriptions-only","--no-zip"])
        self.assertEqual(rc,0);report=json.loads((self.d/"out/report.json").read_text());self.assertEqual(report["counts"]["described"],1)
        self.assertFalse(list((self.d/"out/videos").glob("*.mp4")))
    def test_existing_zip_unpack_without_render(self):
        _,row,path=self.fixture()
        final=self.d/"final";final.mkdir()
        (final/"report.json").write_text((self.merged/"report.json").read_text())
        with zipfile.ZipFile(final/"QuestNest-MP4.zip","w") as z:z.write(path,"videos/lesson.mp4")
        output=self.d/"existing"
        prepare_existing.prepare(final,self.d/"fallback",self.d/"shards",output)
        self.assertEqual(render.digest(output/"videos/lesson.mp4"),row["sha256"])
        self.assertTrue((output/"social_metadata.html").is_file())
    def test_description_only_merge(self):
        artifacts=self.d/"artifacts"; shard=artifacts/"questnest-shard-0";shard.mkdir(parents=True)
        d,row,p=self.fixture();row={"scene":"Example","source":"lesson.py","status":"described","social":d}
        render.write_report(shard,[row],{"shard":0,"shards":1})
        dist=self.d/"dist"
        rc=merge.main(["--artifacts",str(artifacts),"--output",str(self.d/"combined"),"--dist",str(dist),"--shards","1","--descriptions-only","--no-zip"])
        self.assertEqual(rc,0);self.assertTrue((dist/"social_metadata.html").exists());self.assertFalse(list(dist.glob("*.zip")))
if __name__=="__main__":unittest.main()
