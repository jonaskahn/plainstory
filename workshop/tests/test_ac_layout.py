"""A criterion written as `- **Given** …` bullets reads exactly like the plain three-line form."""

import importlib.util
import re
import sys
import unittest
from pathlib import Path

from kitlib import illustration

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills/ps-craft/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


lint_spec = importlib.util.spec_from_file_location(
    "plainstory_lint_layout", ROOT / "skills/_shared/scripts/ps_lint.py"
)
lint = importlib.util.module_from_spec(lint_spec)
sys.modules[lint_spec.name] = lint
lint_spec.loader.exec_module(lint)

FIXTURES = ROOT / "workshop/fixtures/lint"
DRAW = (FIXTURES / "illustration-draw.md").read_text()
GOOD = (FIXTURES / "good-feature.md").read_text()


def bulleted(text: str) -> str:
    return re.sub(r"(?m)^(Given|When|Then|And|But)\b", r"- **\1**", text)


class LayoutTests(unittest.TestCase):
    def test_the_bulleted_form_differs_from_the_plain_one(self):
        self.assertIn("- **Given** ", bulleted(GOOD))
        self.assertNotEqual(bulleted(GOOD), GOOD)

    def test_the_illustration_count_does_not_change(self):
        self.assertEqual(
            illustration.count_signals(bulleted(DRAW)), illustration.count_signals(DRAW)
        )

    def findings(self, text):
        return lint.lint_document(
            lint.Doc.from_text("features/general/FEAT-001.md", text),
            lint.Context(
                Path("."), docs=[], gate="review", definitions=lint.definitions_for([], "REF")
            ),
        )

    def test_lint_still_finds_the_three_steps_in_order(self):
        for text in (GOOD, bulleted(GOOD)):
            self.assertNotIn("L-007", {f.rule for f in self.findings(text)})
        broken = bulleted(GOOD).replace("- **Given**", "- **Then**", 1)
        self.assertIn("L-007", {f.rule for f in self.findings(broken)})


if __name__ == "__main__":
    unittest.main()
