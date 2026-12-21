import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from plantbuilder.__main__ import main
from plantbuilder.advisor import propose
from plantbuilder.agent import solve
from plantbuilder.engine import grow, gusts
from plantbuilder.references import apply
from plantbuilder.spec import read, validate

ROOT = Path(__file__).resolve().parents[1]


class TestBuild(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "examples/profiles/wheat.json"
        self.p = read(self.path)

    def test_profiles(self):
        for file in sorted((ROOT / "examples/profiles").glob("*.json")):
            with self.subTest(profile=file.name):
                _, r = solve(read(file), seed=42)
                self.assertEqual(r["status"], "passed")

    def test_replay(self):
        def sample(seed):
            return grow(self.p, seed)["leaf"].vertices

        self.assertEqual(sample(1), sample(1))
        self.assertNotEqual(sample(1), sample(2))

    def test_validation(self):
        for changes in [
            {"branches": [{"count": 12, "nodes": 12, "length_pct": 50, "angle_deg": 50}] * 3},
            {"wind_m_s": float("nan")},
            {"branches": [{}]},
            {"nodes": True},
            {"leaf": "other"},
            {"height_cm": -1},
            {"script": "unexpected"},
        ]:
            with self.assertRaises(ValueError):
                validate(dict(self.p, **changes))

    def test_repairs(self):
        design = dict(self.p, bare_pct=0, leaf_length_cm=60, leaf_angle_deg=12, droop_deg=80)
        _, r = solve(design)
        self.assertEqual(r["status"], "passed")
        self.assertTrue(r["actions"])
        self.assertEqual(r["requested"], design)
        design["locked"] = ["leaf_angle_deg", "bare_pct", "droop_deg"]
        _, r = solve(design)
        self.assertEqual(r["status"], "review")
        self.assertEqual(r["resolved"], design)

    def test_wind(self):
        poses, _ = solve(self.p)
        self.assertNotEqual(poses[0]["leaf"].vertices, poses[1]["leaf"].vertices)
        still, _ = solve(dict(self.p, wind_m_s=0))
        self.assertEqual(still[0], still[2])
        self.assertEqual(len(gusts()), 97)

    def test_protected(self):
        proposal = json.loads((ROOT / "examples/fitting/review.json").read_text())
        self.assertEqual(apply(self.p, proposal)["droop_deg"], 105)
        for key in ["height_cm", "stiffness", "locked", "execute"]:
            with self.assertRaises(ValueError):
                apply(self.p, dict(proposal, changes={key: 1}))

    @patch("plantbuilder.advisor.http.client.HTTPConnection")
    def test_mock_advisor(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps(
            {"response": (ROOT / "examples/fitting/review.json").read_text()}
        ).encode()
        image = ROOT / "docs/images/wheat.png"
        result = propose(self.p, image, image, "mock", "simulated")
        self.assertEqual(result["reference"], "simulated")

    def test_obj_and_existing_directory(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "new"
            args = ["build", str(self.path), "--out", str(folder)]
            self.assertEqual(main(args), 0)
            self.assertEqual(main(args), 1)
            self.assertTrue((folder / "plant.obj").stat().st_size > 2000)
            self.assertTrue((folder / "plant.mtl").exists())

    def test_no_candidate_export_when_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "test.json"
            out = Path(d) / "out"
            f.write_text(
                json.dumps(
                    dict(self.p, bare_pct=0, leaf_length_cm=60, leaf_angle_deg=12, droop_deg=80)
                )
            )
            self.assertEqual(main(["build", str(f), "--out", str(out), "--rounds", "0"]), 2)
            self.assertFalse((out / "plant.obj").exists())
