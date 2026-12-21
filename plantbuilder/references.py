"""Review proposals are bounded data, never Python or URLs to fetch."""

import json
from pathlib import Path

from .spec import LIMITS, OPTIONS, validate


def apply(profile, proposal):
    validate(profile)
    if not isinstance(proposal, dict) or set(proposal) != {
        "reference",
        "observation",
        "limitation",
        "changes",
    }:
        raise ValueError("A review needs reference, observation, limitation and changes")
    for key in ("reference", "observation", "limitation"):
        if not isinstance(proposal[key], str) or not 0 < len(proposal[key].strip()) <= 1200:
            raise ValueError("Supply a short " + key)
    edits = proposal["changes"]
    if not isinstance(edits, dict) or not 1 <= len(edits) <= 5:
        raise ValueError("Expected one to five edits")
    allowed = (
        (set(LIMITS) | set(OPTIONS))
        - set(profile["locked"])
        - {"wind_m_s", "stiffness", "height_cm", "radius_cm", "nodes"}
    )
    if set(edits) - allowed:
        raise ValueError("Protected or unsupported edit")
    return validate({**profile, **edits})


def load_review(path):
    return json.loads(Path(path).read_text(encoding="utf8"))
