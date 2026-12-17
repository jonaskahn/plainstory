"""A station's finish steps must only write data kinds that station owns.

`finish.py` declares, per skill, which data kinds it exports. `dataformat.write_kind` refuses a
writer the kind does not list, so a declared kind the skill may not write turns every finish run
into a failed step that no station can fix.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "_shared" / "scripts"))

from kitlib import dataformat  # noqa: E402


def _finish_conf():
    """Load `finish.py`'s CONF table without running its CLI."""
    path = ROOT / "skills" / "_shared" / "scripts" / "finish.py"
    spec = importlib.util.spec_from_file_location("kit_finish_under_test", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.CONF


class FinishDataSteps(unittest.TestCase):
    def test_every_declared_data_kind_is_writable_by_that_station(self):
        for skill, conf in _finish_conf().items():
            for kind in conf.get("data") or []:
                with self.subTest(skill=skill, kind=kind):
                    self.assertIn(kind, dataformat.KINDS, f"{skill}: unknown data kind {kind}")
                    allowed = (dataformat.KINDS[kind].owner, *dataformat.KINDS[kind].writers)
                    self.assertIn(
                        skill,
                        allowed,
                        f"{skill} declares data kind {kind}, which only {allowed} may write",
                    )


if __name__ == "__main__":
    unittest.main()
