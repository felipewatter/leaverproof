import json
import random
import unittest
from pathlib import Path

from leaverproof.engine import audit, merged, duration, concurrency
from leaverproof.model import load, utc, instant

EX = Path(__file__).resolve().parents[1] / "examples"


class Scenarios(unittest.TestCase):
    def setUp(self):
        self.p = load(EX/"policy.json")
        self.s = load(EX/"compliant.json")

    def test_compliant(self):
        r = audit(self.p,self.s)
        self.assertEqual((r["decision"], r["summary"]["exposureUs"]),("PASS",480_000_000))

    def test_golden(self):
        r = audit(self.p,load(EX/"incident.json"))
        self.assertEqual(r,load(EX/"report.json"))
        self.assertEqual(r["summary"],dict(required=4,verified=4,openControls=1,
                         exposureUs=1560_000_000,overdueUs=1260_000_000,peakControls=4))

    def test_partial(self):
        r = audit(self.p,load(EX/"partial.json"))
        self.assertEqual(r["decision"],"INCOMPLETE")
        self.assertEqual(r["summary"]["verified"],1)
        self.assertEqual(sorted(c["reasons"][0] for c in r["controls"] if "reasons" in c),
                         ["missing","sequence-gap","stale"])

    def test_empty_streams(self):
        self.s["streams"] = []
        r = audit(self.p,self.s)
        self.assertEqual((r["decision"],r["summary"]["verified"]),("INCOMPLETE",0))

    def test_false_complete(self):
        self.s["streams"][0]["complete"] = False
        self.assertEqual(audit(self.p,self.s)["codes"],["LP01"])

    def test_internal_gap(self):
        st=self.s["streams"][0]
        st["lastSeq"]=st["events"][0]["seq"]=2
        self.assertEqual(audit(self.p,self.s)["decision"],"INCOMPLETE")

    def test_observation(self):
        self.p["observationSeconds"]+=1
        self.assertEqual(audit(self.p,self.s)["codes"],["LP05"])

    def test_block_precedence(self):
        self.s["streams"].pop()
        self.p["controls"][0]["slaSeconds"]=0
        r=audit(self.p,self.s)
        self.assertEqual((r["decision"],r["codes"]),("BLOCK",["LP01","LP03"]))

    def test_late_microsecond(self):
        self.s["streams"][2]["events"][0]["at"]="2026-12-30T10:05:00.000001Z"
        self.assertEqual(audit(self.p,self.s)["summary"]["overdueUs"],1)

    def test_open_during_grace(self):
        self.p["controls"][0]["slaSeconds"]=3600
        self.s["streams"][0].update(events=[],lastSeq=0)
        self.assertEqual(audit(self.p,self.s)["codes"],["LP02"])

    def test_endpoint_open(self):
        self.s["streams"][0].update(lastSeq=2)
        self.s["streams"][0]["events"].append(dict(at=self.p["asOf"],action="open",seq=2,ref="r1"))
        r=audit(self.p,self.s)
        self.assertEqual(r["codes"],["LP02","LP04"])
        self.assertEqual(r["summary"]["openControls"],1)

    def test_short_regrant(self):
        st=self.s["streams"][0]
        st["lastSeq"]=3
        for i,op in enumerate(["open","close"],2):
            st["events"].append(dict(seq=i,action=op,at="2026-12-30T10:03:00Z",ref="r1"))
        self.assertEqual(audit(self.p,self.s)["codes"],["LP04"])

    def test_multiple_refs_one_control(self):
        st=self.s["streams"][0]
        st["initial"].append("r2")
        st["lastSeq"]=2
        st["events"].append(dict(seq=2,action="close",at="2026-12-30T10:04:00Z",ref="r2"))
        r=audit(self.p,self.s)
        self.assertEqual(r["summary"]["peakControls"],4)
        self.assertEqual(r["controls"][1]["exposureUs"],240_000_000)

    def test_empty_complete(self):
        for st in self.s["streams"]:
            st.update(initial=[],lastSeq=0,events=[])
        r=audit(self.p,self.s)
        self.assertEqual((r["decision"],r["summary"]["exposureUs"]),("PASS",0))

    def test_order_independence(self):
        r=audit(self.p,self.s)
        self.s["streams"].reverse()
        self.p["controls"].reverse()
        self.assertEqual(audit(self.p,self.s),r)

    def test_offset_equivalence(self):
        r=audit(self.p,self.s)
        self.s["cutoff"]="2026-12-30T07:00:00-03:00"
        self.assertEqual(audit(self.p,self.s),r)

    def test_private_ids(self):
        self.p["case"]=self.s["case"]="PRIVATE_CASE"
        st=self.s["streams"][0]
        st["initial"]=["PRIVATE_REF"]
        st["events"][0]["ref"]="PRIVATE_REF"
        self.assertNotIn("PRIVATE",json.dumps(audit(self.p,self.s)))


class Differential(unittest.TestCase):
    def test_union_2000(self):
        rng=random.Random(1776)
        for _ in range(2000):
            spans=[tuple(sorted(rng.sample(range(31),2))) for _ in range(rng.randrange(12))]
            sample=[sum(a<=i<b for a,b in spans) for i in range(30)]
            self.assertEqual(duration(merged(spans)),sum(bool(x) for x in sample))
            self.assertEqual(concurrency(spans,0),max(sample))

    def test_replay_500(self):
        rng=random.Random(213)
        base=instant("2026-12-30T10:00:00Z")
        for _ in range(500):
            p=load(EX/"policy.json")
            p.update(observationSeconds=20,asOf=utc(base+20_000_000))
            s=load(EX/"compliant.json")
            states=[]
            for i,st in enumerate(s["streams"]):
                limit=rng.randrange(21)
                p["controls"][i]["slaSeconds"]=limit
                events=[]
                refs=set(st["initial"])
                samples=[]
                for tick in range(20):
                    samples.append((bool(refs),bool(refs) and tick>=limit))
                    if rng.random()<0.4:
                        ref=rng.choice(["r1","r2","r3","r4"])
                        op="close" if ref in refs else "open"
                        refs.symmetric_difference_update({ref})
                        events.append(dict(seq=len(events)+1,at=utc(base+(tick+1)*1_000_000),
                                           action=op,ref=ref))
                states.append([*samples,(bool(refs),False)])
                st.update(events=events,through=p["asOf"],lastSeq=len(events))
            actual=audit(p,s)["summary"]
            times=list(zip(*states))
            self.assertEqual(actual["peakControls"],max(sum(a for a,b in t) for t in times))
            for j,key in enumerate(["exposureUs","overdueUs"]):
                expected=sum(any(x[j] for x in t) for t in times[:-1])
                self.assertEqual(actual[key],expected*1_000_000)
