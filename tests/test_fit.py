import unittest
from pathlib import Path

from plantbuilder.engine import grow
from plantbuilder.spec import read

try:
    from plantbuilder.fit import Image, iou, normalize, project, search
except ImportError:
    Image = None


@unittest.skipIf(Image is None, "Install the fit extra")
class TestFit(unittest.TestCase):
    def test_blank(self):
        with self.assertRaises(ValueError):
            normalize(Image.new("L", (32, 32)))

    def test_recovery_and_lock(self):
        p = read(Path(__file__).resolve().parents[1] / "examples/profiles/wheat.json")
        true = grow(dict(p, leaf_length_cm=28.8), 42)
        goal = project(true, 30, 0)
        result, r = search(p, goal, 42, [30], 0, 1)
        self.assertEqual(result["leaf_length_cm"], 28.8)
        self.assertGreater(r["proposed_iou"], r["start"])
        self.assertEqual(iou(project(grow(result, 42), 105, 0), project(true, 105, 0)), 1)
        q = dict(p, locked=["leaf_length_cm"])
        result, _ = search(q, goal, 42, [30], 0, 1)
        self.assertEqual(result["leaf_length_cm"], 24)
