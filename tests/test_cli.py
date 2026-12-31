import io
import json
import re
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from leaverproof import __version__
from leaverproof.__main__ import main

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT/"examples"


class CliTests(unittest.TestCase):
    def invoke(self, file, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code=main([str(EX/"policy.json"),str(EX/file),*args])
        return code,out.getvalue(),err.getvalue()

    def test_pass(self):
        code,out,err=self.invoke("compliant.json")
        self.assertEqual((code,err),(0,""))
        self.assertIn("PASS",out)

    def test_incident(self):
        code,out,err=self.invoke("incident.json")
        self.assertEqual((code,err),(1,""))
        self.assertIn("overdue: 1260s",out)
        self.assertIn("drive/entitlement open=1",out)

    def test_incomplete(self):
        code,out,err=self.invoke("partial.json")
        self.assertEqual((code,err),(3,""))
        self.assertIn("UNKNOWN sequence-gap",out)

    def test_reference(self):
        code,out,err=self.invoke("incident.json","--json")
        self.assertEqual((code,err),(1,""))
        self.assertEqual(json.loads(out),json.loads((EX/"report.json").read_bytes()))

    def test_absent(self):
        code,out,err=self.invoke("missing-private.json","--json")
        self.assertEqual((code,out),(2,""))
        self.assertNotIn("private",err)

    def test_error_redaction(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"SECRET.json"
            path.write_text((EX/"incident.json").read_text().replace("demo-17","SECRET"))
            code,out,err=self.invoke(path,"--json")
            self.assertEqual((code,out),(2,""))
            self.assertNotIn("SECRET",err)

    def test_stable_json(self):
        self.assertEqual(self.invoke("partial.json","--json"),self.invoke("partial.json","--json"))


class ReleaseTests(unittest.TestCase):
    def test_versions(self):
        meta=tomllib.loads((ROOT/"pyproject.toml").read_text("utf-8"))
        self.assertEqual(meta["project"]["version"],__version__)
        self.assertEqual((ROOT/"RELEASE_NOTES.md").read_text("utf-8").splitlines()[0],
                         "# LeaverProof v"+__version__)

    def test_figure(self):
        svg=ET.parse(ROOT/"docs/images/timeline.svg")
        self.assertIn("21 min", list(svg.getroot().itertext()))
        for name in ["README.md","README.en.md"]:
            data=(ROOT/name).read_text("utf-8")
            self.assertIn("docs/images/timeline.svg",data)
            self.assertIn("```mermaid",data)

    def test_links(self):
        for path in [*ROOT.glob("*.md"),*(ROOT/"docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)",path.read_text("utf-8")):
                if not link.startswith(("https://","#")):
                    if link.startswith(".github/") and not (ROOT/".git").exists():
                        continue
                    self.assertTrue((path.parent/link).exists(),(path,link))
