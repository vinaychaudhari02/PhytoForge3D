"""Observe, propose, evaluate, accept or stop. No unrestricted code execution."""

from copy import deepcopy
from math import isfinite

from .engine import grow
from .geometry import cross, norm, sub
from .spec import LIMITS, validate


def inspect(mesh):
    z = []
    faces = 0
    for name, m in mesh.items():
        if not m.vertices or not m.faces:
            raise ValueError("Empty organ " + name)
        for point in m.vertices:
            if not all(map(isfinite, point)):
                raise ValueError("Non-finite geometry")
            z.append(point[2])
        for face in m.faces:
            if min(face) < 0 or max(face) >= len(m.vertices):
                raise ValueError("Bad face index")
            a, b, c = [m.vertices[i] for i in face[:3]]
            if norm(cross(sub(b, a), sub(c, a))) == 0:
                raise ValueError("Degenerate face")
        faces += len(m.faces)
    return {
        "vertices": len(z),
        "faces": faces,
        "lowest_mm": round(min(z) * 1000, 6),
        "top_cm": round(max(z) * 100, 4),
    }


def evaluate(p, seed):
    poses = [grow(p, seed, v) for v in (0, 1, -1)]
    for pose in poses[1:]:
        for name, m in poses[0].items():
            if pose[name].faces != m.faces or len(pose[name].vertices) != len(m.vertices):
                raise ValueError("Topology changed across gusts")
        if pose["stem"].vertices[:10] != poses[0]["stem"].vertices[:10]:
            raise ValueError("Root drift")
    reports = [inspect(m) for m in poses]
    return poses, reports, max(0, -min(x["lowest_mm"] for x in reports) - 0.5)


def solve(profile, seed=1, rounds=3):
    """Choose the smallest remaining ground violation from candidate edits."""
    p = deepcopy(validate(profile))
    trace = []
    poses, reports, loss = evaluate(p, seed)
    for _ in range(rounds):
        if loss == 0:
            break
        best = loss
        winner = None
        scores = {}
        for field, delta in [("leaf_angle_deg", 12), ("bare_pct", 10), ("droop_deg", -20)]:
            if field in p["locked"]:
                continue
            lo, hi = LIMITS[field]
            q = dict(p)
            q[field] = min(hi, max(lo, p[field] + delta))
            if q[field] == p[field]:
                continue
            ms, stats, cost = evaluate(q, seed)
            scores[field] = cost
            if cost < best:
                best = cost
                winner = (field, q, ms, stats)
            if best == 0:
                break
        event = {"initial_violation_mm": loss, "candidate_violation_mm": scores}
        trace.append(event)
        if not winner:
            event["decision"] = "stop: no safe improvement"
            break
        field, q, poses, reports = winner
        event.update(decision=field, before=p[field], after=q[field])
        p = q
        loss = best
    return poses, {
        "status": "review" if loss else "passed",
        "seed": seed,
        "requested": profile,
        "resolved": p,
        "actions": trace,
        "poses": dict(zip(("rest", "positive", "negative"), reports)),
        "ground_violation_mm": loss,
    }
