"""Regression probes for stage 0/4 and local engine discovery. No network."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_reference_scan import validate
from scan_references import catalog, load, rank, save, scan
from probe_toolchain import check, inspect


class SearchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="叙幕 test ")
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        self.board = self.project / "02_story/storyboard.json"
        save(self.board, {"shots": [{"shot_id": "S%02d" % i} for i in range(1, 8)]})
        self.a = load(ROOT / "templates/reference_scan_stage0.example.json")
        self.b = load(ROOT / "templates/selection/scan_coverage.example.json")

    def test_two_real_passes_and_edit_detection(self):
        ranks = []
        for stage, decisions in (("0", self.a), ("4", self.b)):
            with self.subTest(stage=stage):
                out = scan(self.project, stage, decisions=decisions)
                self.assertFalse(validate(out, self.project, stage))
                self.assertEqual(len(out["ranked"]), 340)
                ranks.append(out["ranked"])
                self.assertTrue(validate(out, self.project, "4" if stage == "0" else "0"))
                changed = deepcopy(out)
                changed["ranked"].pop()
                self.assertTrue(validate(changed, self.project, stage))
                changed = deepcopy(out)
                changed["query"] = "换一个问题"
                self.assertTrue(validate(changed, self.project, stage))
                changed = deepcopy(out)
                changed["scanned_by_category"]["P02"] += 1
                self.assertTrue(validate(changed, self.project, stage))
                changed = deepcopy(out)
                changed["reference_translations"] = [out["reference_translations"][0]] * 3
                self.assertTrue(validate(changed, self.project, stage))
        self.assertNotEqual(ranks[0], ranks[1])

    def test_shot_and_scheme_integrity(self):
        b = scan(self.project, "4", decisions=self.b)
        b["reference_translations"][0]["applied_to_shots"] = ["S999"]
        self.assertTrue(validate(b, self.project))
        a = scan(self.project, "0", decisions=self.a)
        a["reference_translations"][0]["applied_to_schemes"] = ["S01"]
        self.assertTrue(validate(a, self.project))
        b = scan(self.project, "4", decisions=self.b)
        self.board.write_text(self.board.read_text("utf8") + " ", encoding="utf8")
        self.assertTrue(validate(b, self.project))

    def test_draft_and_metadata_cannot_claim_adoption(self):
        draft = scan(self.project, "0", "WebGL Blender 3D 接触", ["方案甲"])
        self.assertTrue(validate(draft, self.project))
        self.assertTrue(validate(self.b, self.project))
        self.b["reference_translations"][0]["decision"] = "adapt"
        self.assertTrue(validate(scan(self.project, "4", decisions=self.b), self.project))

    def test_three_references_per_scheme(self):
        partial=deepcopy(self.a)
        missing=partial["per_scheme_refs"][0]["reference_ids"].pop()
        for item in partial["reference_translations"]:
            if item["ref_id"]==missing:
                item["applied_to_schemes"].remove(partial["targets"][0])
        actual=scan(self.project,"0",decisions=partial)
        self.assertIn("per scheme"," ".join(validate(actual,self.project,"0")))
        for item in self.a["reference_translations"]:item["decision"]="reject"
        self.assertFalse(validate(scan(self.project,"0",decisions=self.a),self.project,"0"))

    def test_director_can_reject_everything(self):
        for item in self.b["reference_translations"]:
            item["decision"] = "reject"
        self.assertFalse(validate(scan(self.project, "4", decisions=self.b), self.project))

    def test_case_finding_and_timecodes(self):
        rows = catalog()
        case = dict(ref_id="VK-052", case_id="D001", source="synthetic-example", level="demo",
                    locator="00:02–00:04", mechanism="回执缺口", limit="test fixture")
        self.assertEqual(rank(rows, "回执缺口", [case])[0]["id"], "VK-052")
        item = self.b["reference_translations"][0]
        item.update(level="demo", decision="borrow_mechanism", case_id="D001", source=case["source"])
        self.assertFalse(validate(scan(self.project, "4", decisions=self.b, cases=[case]), self.project))
        with self.assertRaises(ValueError):
            rank(rows, "回执缺口", [{**case, "locator": "no time"}])

    def test_local_probe_does_not_execute_discoveries(self):
        tools = self.project / "fixture/tools"
        tools.mkdir(parents=True)
        (tools / "blender.exe").write_bytes(b"not executable")
        package = self.project / "fixture/viewer/node_modules/three/package.json"
        save(package, {"name": "three", "version": "0.test"})
        with patch("probe_toolchain.version", return_value={"status": "verified", "version": "path tool"}) as run:
            output = inspect(self.project)
            self.assertFalse(any(str(tools) in str(call) for call in run.call_args_list))
        self.assertTrue(any(t["status"] == "candidate" for t in output["tools"]["blender"]))
        self.assertTrue(any(t["version"] == "0.test" for t in output["tools"]["threejs"]))
        output["project_root"] = str(tools)
        save(self.project / "02_story/capabilities.json", output)
        with self.assertRaisesRegex(ValueError, "different project"):
            check(self.project)


if __name__ == "__main__":
    unittest.main()
