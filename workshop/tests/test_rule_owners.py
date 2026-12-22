"""A rule with one owner is stated there; other files point to it."""

import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"
LIMITS = re.compile(r"at most five|one or two (?:questions )?per turn|at most two questions")


def canonical_markdown():
    """Shared references and each skill's own files, never the generated copies."""
    for path in sorted(SKILLS.rglob("*.md")):
        parts = path.relative_to(SKILLS).parts
        if parts[0] != "_shared" and "_shared" in parts:
            continue
        yield path


class RuleOwnerTests(unittest.TestCase):
    def test_question_limits_live_in_stop_and_ask(self):
        owner = SKILLS / "_shared" / "references" / "stop-and-ask.md"
        found = []
        for path in canonical_markdown():
            if path == owner:
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if LIMITS.search(line) and not line.lstrip().startswith(">"):
                    found.append(f"{path.relative_to(SKILLS)}:{number}")
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
