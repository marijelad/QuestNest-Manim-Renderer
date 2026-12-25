import copy
import datetime as dt
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import auto_publish as a

class FakeAPI:
    def __init__(self, enabled=True):
        self.state={"version":1,"enabled":enabled,"accepted":[],"pending":None,"last_accepted_at":None}
        self.sha=0
        self.active=False
        self.writes=[]
    def read(self):
        return copy.deepcopy(self.state),self.sha
    def write(self,s,sha,msg):
        assert sha==self.sha
        self.state=copy.deepcopy(s)
        self.sha+=1
        self.writes.append(msg)
    def manual_active(self):
        return self.active

class AutoTests(unittest.TestCase):
    def setUp(self):
        self.api=FakeAPI()
        self.now=dt.datetime(2026,12,25,9,0,tzinfo=a.UTC)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(self.root)
        (self.root/"videos").mkdir()
        p=self.root/"videos"/"one.mp4"
        p.write_bytes(b"mock media; no external network")
        self.sha=hashlib.sha256(p.read_bytes()).hexdigest()
        self.row={"status":"rendered","sha256":self.sha,"file":"videos/one.mp4","narration":"original","audio_streams":1,"lesson_number":1,
                  "social":{"lesson_id":"Y06-001","grade":6,"series":"Real-Life Mathematics","title":"A lesson","description":"Maths description #Maths"}}
        self.write_report()
        self.env=patch.dict(os.environ,{"FACEBOOK_PAGE_ID":"123","META_PAGE_ACCESS_TOKEN":"not-a-real-token"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def write_report(self):
        (self.root/"report.json").write_text(json.dumps({"counts":{"failed":0},"results":[self.row]}))

    def output(self,t=None):
        out={}
        a.plan(self.api,t or self.now,lambda **kw:out.update(kw))
        return out

    def receipt(self,root,opts,env):
        self.assertEqual(opts["platforms"],["facebook"])
        self.assertIsNotNone(self.api.state["pending"])
        return {"results":[{"platform":"facebook","status":"accepted","sha256":self.sha}]}

    def publish(self,runner=None,now=None,sleeper=lambda _:None):
        return a.publish(self.api,1,self.root,"42",runner or self.receipt,now or (lambda:self.now),sleeper)

    def test_order(self):
        self.assertEqual(a.lesson(1),(6,1,"Y06-001"))
        self.assertEqual(a.lesson(75),(6,75,"Y06-075"))
        self.assertEqual(a.lesson(76),(7,1,"Y07-001"))
        self.assertEqual(a.lesson(525),(12,75,"Y12-075"))
        self.api.state["accepted"]=[1,3]
        self.assertEqual(a.next_index(self.api.state),2)

    def test_window_dst(self):
        for date,offset in [((2026,12,25),1),((2026,7,25),2)]:
            for hour,minute,expected in [(8,59,False),(9,0,True),(20,59,True),(21,0,False)]:
                now=dt.datetime(*date,hour-offset,minute,tzinfo=a.UTC)
                self.assertEqual(a.in_window(now),expected)
    def test_plan_enabled(self):
        self.assertEqual(self.output()["source"],"real-life-courses/Year_06.zip")
        self.assertEqual(self.output()["lesson"],1)

    def test_plan_disabled(self):
        self.api.state["enabled"]=False
        self.assertEqual(self.output()["should_run"],"false")
    def test_plan_manual(self):
        self.api.active=True
        self.assertEqual(self.output()["should_run"],"false")
    def test_plan_pending(self):
        self.api.state["pending"]={"index":1,"run_id":"42"}
        self.assertEqual(self.output()["should_run"],"false")
    def test_plan_finished(self):
        self.api.state["accepted"]=list(range(1,526))
        self.assertEqual(self.output()["should_run"],"false")
    def test_accepted_and_dedupe(self):
        self.assertEqual(self.publish(),"accepted")
        self.assertEqual(self.api.state["accepted"],[1])
        self.assertIsNone(self.api.state["pending"])
        self.assertEqual(self.publish(),"skipped")
        self.assertEqual(self.output()["lesson"],2)
    def test_uncertain_stops(self):
        with self.assertRaises(a.SchedulerError):
            self.publish(lambda *_:{"results":[{"platform":"facebook","status":"failed","sha256":self.sha}]})
        self.assertFalse(self.api.state["enabled"])
        self.assertEqual(self.api.state["pending"],{"index":1,"run_id":"42"})
        self.assertEqual(self.publish(),"skipped")
    def test_duplicate_ambiguous_stops(self):
        with self.assertRaises(a.SchedulerError):
            self.publish(lambda *_:{"results":[{"platform":"facebook","status":"blocked_duplicate","sha256":self.sha}]})
        self.assertFalse(self.api.state["enabled"])
        self.assertTrue(self.api.state["pending"])
    def test_silent_rejected(self):
        self.row["narration"]="silent"
        self.write_report()
        with self.assertRaises(a.SchedulerError):
            self.publish()
        self.assertFalse(self.api.state["enabled"])
        self.assertIsNone(self.api.state["pending"])
    def test_wrong_id_rejected(self):
        self.row["social"]["lesson_id"]="Y06-002"
        self.write_report()
        with self.assertRaises(a.SchedulerError):
            self.publish()
        self.assertFalse(self.api.state["enabled"])
    def test_late_no_post(self):
        self.assertEqual(self.publish(now=lambda:dt.datetime(2026,12,25,20,0,tzinfo=a.UTC)),"skipped")
        self.assertEqual(self.api.writes,[])
    def test_spacing_enforced(self):
        self.api.state["last_accepted_at"]=self.now.isoformat()
        times=[self.now]
        sleeps=[]
        def sleep(seconds):
            sleeps.append(seconds)
            times[0]+=dt.timedelta(seconds=seconds)
        self.assertEqual(self.publish(now=lambda:times[0],sleeper=sleep),"accepted")
        self.assertGreaterEqual(sleeps[0],900)
    def test_manual_midflight_no_post(self):
        self.api.active=True
        self.assertEqual(self.publish(),"skipped")
        self.assertEqual(self.api.writes,[])
    def test_gate_closes_after_last_accepted(self):
        self.api.state["accepted"]=list(range(2,526))
        self.assertEqual(self.publish(),"accepted")
        self.assertFalse(self.api.state["enabled"])
        self.assertEqual(self.api.state["status"],"complete")
        
if __name__=="__main__":
    unittest.main()
