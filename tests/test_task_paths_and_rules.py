"""Rules get graph nodes when cited, and IDs survive a backup.

Covers two defects found while writing a greenfield tasks file:

- Rules (BR/NFR/FR) live only as registry rows, so every edge to one stayed "unresolved" and
  L-048 refused a task that cited the rule it implements.
- `record.py backup` writes `.metadata/run/history/<artifact>/<rev>-<sha>.bak`, a folder whose name
  ends in `.md`; `taken_ids` read it as a document and every later ID allocation crashed.
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "_shared" / "scripts"))

from kitlib import graph, ids, schema, tables  # noqa: E402

REGISTRY = (
    "# id registry\n\n| "
    + " | ".join(schema.REGISTRY_COLUMNS)
    + " |\n| "
    + " | ".join("---" for _ in schema.REGISTRY_COLUMNS)
    + " |\n"
    + "| GL:BR-001 | br | — | — | — | — | — | — | — | Refund window | — | — |\n"
    + "| GL:BR-002 | br | — | — | — | — | — | — | — | Not cited anywhere | — | — |\n"
    + "| GL:FEAT-001 | feature | — | — | — | — | — | — | reserved | Refunds | — | — |\n"
)


class RuleNodes(unittest.TestCase):
    def test_only_cited_rules_get_nodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / ".metadata").mkdir(parents=True)
            path = base / ".metadata/id-registry.md"
            path.write_text(REGISTRY)
            registry = tables.parse(path.read_text()).table
            self.assertEqual(len(registry.rows), 3)
            g = graph.Graph()
            g.edges.append(
                graph.Edge("GL:FEAT-001", "governed_by", "GL:BR-001", "declared", "x", 1)
            )
            graph._rule_nodes(g, base, "GL", registry, path)
            self.assertIn("GL:BR-001", g.nodes)
            self.assertEqual(g.nodes["GL:BR-001"].kind, "br")
            self.assertEqual(g.nodes["GL:BR-001"].title, "Refund window")
            self.assertNotIn("GL:BR-002", g.nodes)
            self.assertNotIn("GL:FEAT-001", g.nodes)


class BackupFolders(unittest.TestCase):
    def test_a_folder_named_like_a_document_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            feature_doc = base / "features/general/FEAT-001.md"
            feature_doc.parent.mkdir(parents=True)
            feature_doc.write_text("id: FEAT-001\n")
            backup = base / ".metadata/run/history/features/general/FEAT-001.md"
            backup.mkdir(parents=True)
            (backup / "r1-abc.bak").write_text("id: FEAT-009\n")
            found = ids.taken_ids(base)
            self.assertIn("FEAT-001", found)
            self.assertNotIn("FEAT-009", found)


if __name__ == "__main__":
    unittest.main()
