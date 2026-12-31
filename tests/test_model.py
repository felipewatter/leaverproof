import json
import tempfile
import unittest
from pathlib import Path

from leaverproof.engine import audit
from leaverproof.model import Invalid, LIMIT, decode, instant, load, utc

EX = Path(__file__).resolve().parents[1] / "examples"


class BoundaryTests(unittest.TestCase):
    def test_offset_and_microseconds(self):
        self.assertEqual(utc(instant("2026-12-30T07:00:00.000001-03:00")),
                         "2026-12-30T10:00:00.000001Z")

    def test_pre_epoch(self):
        self.assertEqual(instant("1969-12-31T23:59:59.999999Z"), -1)

    def test_empty_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertRaises(Invalid, load, tmp)
            self.assertRaises(Invalid, load, Path(tmp)/"missing")

    def test_bad_json(self):
        for data in [b'{', b'\xff', b'{"a":1,"a":2}', b'1.5', b'NaN', b'Infinity',
                     b'['*2000, b' '*(LIMIT+1)]:
            with self.subTest(length=len(data)):
                self.assertRaises(Invalid, decode, data)

    def test_required_keys(self):
        data = [load(EX/"policy.json"),load(EX/"incident.json")]
        for root in [*data,data[0]["controls"][0],data[1]["streams"][0],
                     data[1]["streams"][0]["events"][0]]:
            for key in list(root):
                val = root.pop(key)
                self.assertRaises(Invalid,audit,*data)
                root[key] = val

    def test_repeated_stream(self):
        snapshot = load(EX/"incident.json")
        snapshot["streams"] *= 2
        self.assertRaises(Invalid,audit,load(EX/"policy.json"),snapshot)

    def test_duplicate_controls(self):
        p = load(EX/"policy.json")
        p["controls"] *= 2
        self.assertRaises(Invalid,audit,p,load(EX/"incident.json"))

    def test_too_many_events_and_initial(self):
        p = load(EX/"policy.json")
        snapshot = load(EX/"incident.json")
        p["controls"] = []
        snapshot["streams"] = []
        for i in range(6):
            p["controls"].append(dict(system="sys"+str(i),kind="token",slaSeconds=0))
            snapshot["streams"].append(dict(system="sys"+str(i),kind="token",complete=True,
                through=p["asOf"],initial=[str(j) for j in range(10000)],lastSeq=0,events=[]))
        self.assertRaises(Invalid,audit,p,snapshot)


def reject(path, value):
    def test(self):
        data = [load(EX/"policy.json"),load(EX/"incident.json")]
        obj = data
        for key in path[:-1]:
            obj = obj[key]
        obj[path[-1]] = value
        self.assertRaises(Invalid,audit,*data)
    return test


p, s = [0,"controls",0], [1,"streams",0]
e = s+["events",0]
for name,path,value in [
    ("version",[0,"version"],True), ("unknown",[0,"other"],None),
    ("empty",[0,"controls"],[]), ("bad_time",[0,"cutoff"],"2026-11-31T00:00:00Z"),
    ("naive",[0,"asOf"],"2026-12-30T10:30:00"),
    ("unknown_offset",[0,"asOf"],"2026-12-30T10:30:00-00:00"),
    ("offset",[0,"asOf"],"2026-12-30T10:30:00+00:60"),
    ("nano",[0,"asOf"],"2026-12-30T10:30:00.0000001Z"),
    ("horizon",[0,"asOf"],"2027-03-30T10:30:00Z"),
    ("negative",[0,"asOf"],"2026-12-29T10:30:00Z"),
    ("observation",[0,"observationSeconds"],0), ("name",p+["system"],"A\n"),
    ("kind",p+["kind"],"group"), ("sla",p+["slaSeconds"],-1),
    ("sla_bool",p+["slaSeconds"],False), ("version2",[1,"version"],2),
    ("case",[1,"case"],"unrelated"), ("case_type",[1,"case"],None),
    ("cutoff",[1,"cutoff"],"2026-12-30T10:00:01Z"),
    ("unknown_stream",s+["system"],"other"), ("future",s+["through"],"2027-01-01T00:00:00Z"),
    ("early",s+["through"],"2026-12-30T09:59:59Z"), ("flag",s+["complete"],1),
    ("duplicate_ref",s+["initial"],["r1","r1"]), ("ref_type",s+["initial"],[{}]),
    ("initial_limit",s+["initial"],["r"]*10001), ("last",s+["lastSeq"],0),
    ("seq",e+["seq"],0), ("action",e+["action"],"disable"), ("ref",e+["ref"],"s"*65),
    ("close_unknown",e+["ref"],"wrong"), ("already_open",e+["action"],"open"),
    ("cutoff_event",e+["at"],"2026-12-30T10:00:00Z"),
    ("future_event",e+["at"],"2026-12-30T10:31:00Z"),
    ("duplicate_seq",[1,"streams",3,"events",1,"seq"],1),
    ("order",[1,"streams",3,"events",1,"at"],"2026-12-30T10:03:59Z"),
]:
    setattr(BoundaryTests,"test_invalid_"+name,reject(path,value))
