"""Reject invalid or unbounded plans before allocating geometry."""

import json
import math
from pathlib import Path

LIMITS = {
    "height_cm": (3, 1500),
    "radius_cm": (0.02, 80),
    "nodes": (2, 40),
    "bare_pct": (0, 90),
    "divergence_deg": (0, 360),
    "leaf_length_cm": (0.1, 300),
    "leaf_width_cm": (0.05, 160),
    "leaf_angle_deg": (0, 85),
    "droop_deg": (0, 160),
    "head_cm": (0.1, 150),
    "wind_m_s": (0, 10),
    "stiffness": (0.2, 10),
    "variation_pct": (0, 30),
}
OPTIONS = {
    "leaf": ["blade", "ovate", "trifoliate", "needle"],
    "arrangement": ["alternate", "opposite", "whorled"],
    "tip": ["none", "panicle", "spike", "berry", "daisy"],
}
BRANCH = {"count": (1, 12), "length_pct": (5, 90), "angle_deg": (5, 120), "nodes": (2, 15)}
REQUIRED = set(LIMITS) | set(OPTIONS) | {"name", "source", "branches", "locked"}


def check_numbers(obj, limits):
    for k, (lo, hi) in limits.items():
        v = obj[k]
        if type(v) not in (int, float) or not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(f"{k} must be a number between {lo} and {hi}")
        if k in ("count", "nodes") and type(v) != int:
            raise ValueError(k + " requires an integer")


def validate(p):
    if not isinstance(p, dict) or set(p) != REQUIRED:
        raise ValueError("Expected exactly these fields: " + ", ".join(sorted(REQUIRED)))
    for key in ("name", "source"):
        if not isinstance(p[key], str) or not p[key].strip() or len(p[key]) > 500:
            raise ValueError("Provide a short " + key)
    check_numbers(p, LIMITS)
    for key, values in OPTIONS.items():
        if p[key] not in values:
            raise ValueError(f"{key} must be one of {values}")
    if p["radius_cm"] * 2 >= p["height_cm"]:
        raise ValueError("Stem diameter exceeds axis length")
    if not isinstance(p["locked"], list) or any(x not in LIMITS for x in p["locked"]):
        raise ValueError("locked must list numeric fields")
    if not isinstance(p["branches"], list) or len(p["branches"]) > 3:
        raise ValueError("At most three branch levels")
    axes = 1
    for b in p["branches"]:
        if not isinstance(b, dict) or set(b) != set(BRANCH):
            raise ValueError("Invalid branch rule")
        check_numbers(b, BRANCH)
        axes *= b["count"]
    if axes > 60 or (p["tip"] == "panicle" and axes > 6):
        raise ValueError("Too many terminal axes for this budget")
    n = p["branches"][-1]["nodes"] if p["branches"] else p["nodes"]
    leaves = axes * n * {"alternate": 1, "opposite": 2, "whorled": 4}[p["arrangement"]]
    if leaves * (3 if p["leaf"] == "trifoliate" else 1) > 950:
        raise ValueError("Design exceeds 950 blade budget")
    return p


def read(path):
    return validate(json.loads(Path(path).read_text(encoding="utf8")))
