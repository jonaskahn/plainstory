"""A picture someone asks for: drawn into the working folder, then kept where it belongs."""

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kitlib import frontmatter, illustration

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills/ps-craft/scripts"
FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"
spec = importlib.util.spec_from_file_location("draw_request", SCRIPTS / "draw_request.py")
draw = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = draw
spec.loader.exec_module(draw)

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><title>Pay</title></svg>\n'
ALT = "Refund request (AC-001-1, AC-001-2)"


class DrawRequestTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name) / "refund"
        shutil.copytree(FIXTURE, self.base)
        self.work = self.base / draw.WORK
        self.feature = self.base / "features/general/FEAT-001.md"

    def drawn(self, name, cites):
        self.work.mkdir(parents=True, exist_ok=True)
        (self.work / f"{name}.svg").write_text(SVG)
        (self.work / f"{name}.json").write_text(json.dumps({"title": "Pay", "spec_ids": cites}))
        return self.work / f"{name}.svg"

    def accept(self):
        text = self.feature.read_text()
        self.feature.write_text(frontmatter.update(text, {"status": "ready-to-publish"}))

    def test_the_target_says_what_saving_does(self):
        found = draw.target(self.base, "REF", ["FEAT-001"])
        self.assertEqual((found["kind"], found["save"]), ("feature", "embed"))
        found = draw.target(self.base, "REF", ["AC-001-1", "AC-001-2"])
        self.assertEqual((found["kind"], found["item"]), ("criteria", "FEAT-001"))
        self.assertEqual(draw.target(self.base, "REF", ["project"])["save"], "ask")
        self.accept()
        self.assertEqual(draw.target(self.base, "REF", ["FEAT-001"])["save"], "change")

    def test_a_target_that_is_not_there_is_refused(self):
        for refs in (["refunds please"], ["AC-001-1", "AC-002-1"], ["FEAT-001", "FEAT-002"]):
            with self.assertRaises(draw.Refused):
                draw.target(self.base, "REF", refs)

    def test_a_draft_features_picture_is_saved_and_shown(self):
        picture = self.drawn("FEAT-001.flow", ["AC-001-1", "AC-001-2"])
        result = draw.save(self.base, "REF", picture, alt=ALT)
        self.assertTrue(result["embedded"])
        self.assertTrue((self.base / "diagrams/FEAT-001.flow.json").is_file())
        self.assertFalse(picture.exists())
        chip = illustration.state(self.base, "FEAT-001")
        self.assertEqual(chip["chip"], illustration.ILLUSTRATED)

    @unittest.skipUnless(draw.raster.candidates(), "nothing here makes a PNG")
    def test_a_kept_picture_comes_with_a_png(self):
        result = draw.save(self.base, "REF", self.drawn("project.map", ["FEAT-001"]))
        self.assertEqual(result["png"], "diagrams/project.map.png")
        self.assertEqual((self.base / result["png"]).read_bytes()[:8], draw.raster.PNG_MAGIC)

    def test_without_a_png_program_the_svg_is_kept_and_the_person_is_told(self):
        with mock.patch.object(draw.raster, "candidates", return_value=[]):
            picture = self.drawn("FEAT-001.flow", ["AC-001-1", "AC-001-2"])
            result = draw.save(self.base, "REF", picture, alt=ALT)
        self.assertTrue(result["embedded"])
        self.assertIsNone(result["png"])
        self.assertIn("Only the SVG was saved", result["note"])
        self.assertTrue((self.base / "diagrams/FEAT-001.flow.svg").is_file())

    def test_a_picture_that_cannot_be_shown_goes_back_to_the_working_folder(self):
        picture = self.drawn("FEAT-001.flow", ["AC-001-1", "AC-002-1"])
        with self.assertRaises(ValueError):
            draw.save(self.base, "REF", picture, alt=ALT)
        self.assertTrue(picture.is_file())
        self.assertFalse((self.base / "diagrams/FEAT-001.flow.svg").exists())

    def test_an_accepted_features_picture_is_kept_beside_it(self):
        self.accept()
        before = self.feature.read_text()
        result = draw.save(self.base, "REF", self.drawn("FEAT-001.flow", ["AC-001-1"]), alt=ALT)
        self.assertFalse(result["embedded"])
        self.assertIn("record.py change", result["next"])
        self.assertEqual(self.feature.read_text(), before)

    def test_a_project_picture_goes_where_the_person_says(self):
        picture = self.drawn("project.process", ["AC-001-1", "AC-002-1"])
        elsewhere = Path(self.base.parent) / "for-the-meeting"
        result = draw.save(self.base, "REF", picture, to=str(elsewhere))
        self.assertFalse(result["embedded"])
        self.assertTrue((elsewhere / "project.process.svg").is_file())
        self.assertEqual(illustration.state(self.base, "FEAT-001")["pictures"], [])

    def test_a_third_picture_of_a_feature_asks_which_it_replaces(self):
        for kind in ("flow", "state"):
            draw.save(self.base, "REF", self.drawn(f"FEAT-001.{kind}", ["AC-001-1"]), alt=ALT)
        with self.assertRaisesRegex(draw.Refused, "replaces"):
            draw.save(self.base, "REF", self.drawn("FEAT-001.sequence", ["AC-001-1"]), alt=ALT)

    def test_only_a_picture_from_the_working_folder_is_saved(self):
        (self.base / "loose.svg").write_text(SVG)
        with self.assertRaises(draw.Refused):
            draw.save(self.base, "REF", self.base / "loose.svg")
        picture = self.drawn("FEAT-001.flow", ["AC-001-1"])
        with self.assertRaises(draw.Refused):
            draw.save(self.base, "REF", picture, to="analysis")


if __name__ == "__main__":
    unittest.main()
