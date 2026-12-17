"""Agent-style checks. No workspace needed."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "_shared" / "scripts"))

import style_check  # noqa: E402


class Style(unittest.TestCase):
    def test_flags_hedge_and_vague_but_not_quotes_or_measured_lines(self):
        text = (
            "---\nid: x\n---\nIt should probably be fast.\n"
            'Responds in 2 s, fast.\nShow "Please retry".\n'
        )
        found = style_check.check_text(text, "f.md")
        words = {(f["line"], f["word"]) for f in found}
        self.assertIn((4, "should probably"), words)
        self.assertIn((4, "fast"), words)
        self.assertNotIn((5, "fast"), words)
        self.assertFalse(any(f["line"] == 6 for f in found))


if __name__ == "__main__":
    unittest.main()
