"""Controlled positive test. The two projections share a mesh generator and seed."""

import json
from pathlib import Path

from plantbuilder.engine import grow
from plantbuilder.fit import iou, project, search
from plantbuilder.spec import read


def run():
    p = read(Path(__file__).resolve().parents[2] / "examples/profiles/wheat.json")
    rows = []
    for seed in [7, 42, 93]:
        for factor in [0.8, 1.2]:
            hidden = dict(p, leaf_length_cm=p["leaf_length_cm"] * factor)
            target = grow(hidden, seed)
            start = grow(p, seed)
            fitted, report = search(p, project(target, 30, 0), seed, [30], 0, 2)
            a = project(target, 105, 0)
            rows.append(
                {
                    "seed": seed,
                    "target_cm": hidden["leaf_length_cm"],
                    "fitted_cm": fitted["leaf_length_cm"],
                    "start": report["start"],
                    "end": report["proposed_iou"],
                    "other_view_before": iou(a, project(start, 105, 0)),
                    "other_view_after": iou(a, project(grow(fitted, seed), 105, 0)),
                }
            )
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
