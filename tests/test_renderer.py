import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
import render
import merge

ROOT=Path(__file__).resolve().parents[1]

class DiscoveryTests(unittest.TestCase):
    def test_scene_alias_and_inheritance(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.py"
            p.write_text("from manim import Scene as S\nclass Lesson(S): pass\nclass More(Lesson): pass\nclass Helper: pass\n")
            self.assertEqual(render.scene_names(p),["Lesson","More"])
    def test_zip_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); p=d/"bad.zip"
            with zipfile.ZipFile(p,"w") as z: z.writestr("../escape.py","bad")
            with self.assertRaises(ValueError): render.safe_extract(p,d/"destination")
            self.assertFalse((d/"escape.py").exists())
    def test_zip_windows_path_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); p=d/"bad.zip"
            with zipfile.ZipFile(p,"w") as z: z.writestr("C:\\evil.py","bad")
            with self.assertRaises(ValueError): render.safe_extract(p,d/"destination")
    def test_zip_resources(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); p=d/"good.zip"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("Year9/test.py","from manim import Scene\nclass Lesson(Scene): pass")
                z.writestr("Year9/images/a.svg","<svg/>")
            scripts,errors=render.collect([p],d/"scratch")
            self.assertFalse(errors);self.assertEqual(len(scripts),1)
            self.assertTrue((scripts[0][1].parent/"images/a.svg").is_file())

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.ctx=tempfile.TemporaryDirectory(); self.addCleanup(self.ctx.cleanup)
        self.root=Path(self.ctx.name); self.input=self.root/"input";self.input.mkdir()
        self.fake=self.root/"fake";self.fake.mkdir()
        # Test adapter stands in for Manim only. FFmpeg generates a real MP4 for validation.
        (self.fake/"manim.py").write_text("""
import subprocess,sys
from pathlib import Path
args=sys.argv[1:]
def val(k): return args[args.index(k)+1]
if args[-1]=='Fail': raise SystemExit(3)
media=Path(val('--media_dir')); media.mkdir(exist_ok=True)
out=media/(val('-o')+'.mp4'); size=val('-r').replace(',','x')
subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=blue:s='+size+':r='+val('--fps'),'-t','0.5','-c:v','libx264','-pix_fmt','yuv420p',str(out)],check=True)
""")
        self.env=dict(os.environ,PYTHONPATH=str(self.fake))
    def launch(self,name,source=None,*extras):
        output=self.root/name
        args=[sys.executable,str(ROOT/"render.py"),str(source or self.input),"--resolution","160,90","--fps","30","--workers","1","--retries","0","--output",str(output),"--cache",str(self.root/"cache"),*extras]
        q=subprocess.run(args,env=self.env,capture_output=True,text=True)
        self.assertTrue((output/"report.json").exists(),q.stdout+q.stderr)
        return q,json.loads((output/"report.json").read_text())
    def test_single_cache_zip(self):
        source=self.input/"lesson.py"
        source.write_text("from manim import Scene\nclass Example(Scene): pass\n")
        q,r=self.launch("out-one",source)
        self.assertEqual(q.returncode,0,q.stdout+q.stderr);self.assertEqual(r["counts"]["rendered"],1)
        self.assertTrue((self.root/"out-one.zip").is_file())
        with zipfile.ZipFile(self.root/"out-one.zip") as z:
            self.assertIsNone(z.testzip());self.assertIn("report.json",z.namelist())
        q,r=self.launch("out-two",source)
        self.assertEqual(r["counts"]["cached"],1)
        source.write_text(source.read_text()+"# modification\n")
        q,r=self.launch("out-three",source)
        self.assertEqual(r["counts"]["rendered"],1)
    def test_batch_partial_and_shard_merge(self):
        (self.input/"both.py").write_text("from manim import Scene\nclass Good(Scene): pass\nclass Fail(Scene): pass\n")
        artifacts=self.root/"artifacts";artifacts.mkdir()
        for i in range(2):
            q,r=self.launch("artifacts/questnest-shard-"+str(i),None,"--shards","2","--shard-index",str(i),"--allow-partial","--no-zip")
            self.assertEqual(q.returncode,0,q.stdout+q.stderr)
        rc=merge.main(["--artifacts",str(artifacts),"--output",str(self.root/"merged"),"--dist",str(self.root/"dist"),"--shards","2"])
        self.assertEqual(rc,1)
        report=json.loads((self.root/"dist/report.json").read_text())
        self.assertEqual(report["counts"]["rendered"],1)
        self.assertEqual(report["counts"]["failed"],1)
        self.assertTrue((self.root/"dist/QuestNest-MP4.zip").exists())
    def test_zip_batch_and_manual_scene(self):
        source=self.input/"year.zip"
        with zipfile.ZipFile(source,"w") as z:
            z.writestr("Year9/algebra.py","from manim import Scene\nclass Algebra(Scene): pass\n")
            z.writestr("Year9/helper.py","def helper(): return 1\n")
            z.writestr("Year9/geometry.py","from manim import Scene\nclass Geometry(Scene): pass\n")
        q,r=self.launch("out-zip",source)
        self.assertEqual(q.returncode,0,q.stdout+q.stderr)
        self.assertEqual(r["counts"]["rendered"],2)
        self.assertEqual(r["counts"]["skipped"],1)
        q,r=self.launch("out-scene",source,"--scene","Geometry")
        self.assertEqual(q.returncode,0,q.stdout+q.stderr)
        self.assertEqual(r["counts"]["rendered"],1)
    def test_questnest_course_detection_and_selection(self):
        source=self.input/"course.zip"
        with zipfile.ZipFile(source,"w") as z:
            z.writestr("course/shared/base_scene.py","from manim import Scene\nclass LessonSceneBase(Scene): pass")
            z.writestr("course/lessons/01_unit/01_first/lesson.py","from shared.base_scene import LessonSceneBase\nclass Grade9Lesson(LessonSceneBase): pass")
            z.writestr("course/lessons/01_unit/02_second/lesson.py","from shared.base_scene import LessonSceneBase as Parent\nclass Grade9Lesson(Parent): pass")
            z.writestr("course/validation/diagnostic.py","from manim import Scene\nclass Diagnostic(Scene): pass")
        scratch=self.root/"discovery"
        scripts,errors=render.collect([source],scratch)
        self.assertFalse(errors);self.assertEqual(len(scripts),2)
        self.assertEqual([render.scene_names(x[1]) for x in scripts],[["Grade9Lesson"],["Grade9Lesson"]])
        self.assertTrue(all((x[2]/"shared/base_scene.py").is_file() for x in scripts))
        q,r=self.launch("out-quick",source,"--lesson","2","--narration","quick")
        self.assertEqual(q.returncode,0,q.stdout+q.stderr);self.assertEqual(r["counts"]["rendered"],1)
        self.assertEqual(r["results"][0]["lesson_number"],2)
        self.assertEqual(r["results"][0]["narration"],"quick")
        q,r=self.launch("out-original",source,"--lesson","2")
        self.assertEqual(q.returncode,1);self.assertEqual(r["counts"]["failed"],1)
        self.assertIn("audio",r["results"][0]["error"])
    def test_invalid_mp4(self):
        path=self.root/"invalid.mp4";path.write_bytes(b"not an MP4")
        with self.assertRaises(ValueError):render.video_info(path,"160,90",30)

if __name__=="__main__": unittest.main()
