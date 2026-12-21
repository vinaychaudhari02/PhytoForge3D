"""Build an attached branching tree and two opposite gust poses."""

import random
from collections import defaultdict
from math import cos, radians, sin, tau

from .geometry import Mesh, X, Z, add, frame, mul, radial, unit
from .organs import foliage, terminal
from .spec import validate


def grow(p, seed, wind=0):
    validate(p)
    rng = random.Random(seed)
    mesh = defaultdict(Mesh)
    variation = p["variation_pct"] * 0.01

    def jitter():
        return rng.uniform(1 - variation, 1 + variation)

    wind *= min(0.58, 0.018 * p["wind_m_s"] ** 2 / p["stiffness"])

    def axis(base, initial, length, radius, nodes, level):
        pts = [base]
        tangents = [initial]
        # Integrate unit tangents so bending does not stretch the centreline.
        for i in range(1, nodes * 3 + 1):
            t = i / (nodes * 3)
            direction = unit(
                add(
                    initial,
                    add(mul(X, wind * t * t * (0.74 + 0.18 * level)), mul(Z, 0.19 * t * level)),
                )
            )
            if i == 1:
                direction = initial
            pts.append(add(pts[-1], mul(direction, length / (nodes * 3))))
            tangents.append(direction)
        mesh["stem"].tube(pts, radius, radius * 0.38, 10)
        phase = rng.uniform(0, tau)
        if level < len(p["branches"]):
            rule = p["branches"][level]
            for i in range(rule["count"]):
                fraction = 0.26 + 0.70 * (i + 1) / rule["count"]
                j = round(fraction * nodes * 3)
                out = radial(frame(tangents[j]), phase + i * radians(p["divergence_deg"]))
                a = radians(rule["angle_deg"] * jitter())
                v = unit(add(mul(tangents[j], cos(a)), mul(out, sin(a))))
                axis(
                    pts[j],
                    v,
                    (1 - 0.48 * i / rule["count"] if p["leaf"] == "needle" else 1)
                    * length
                    * rule["length_pct"]
                    * 0.01
                    * jitter(),
                    radius * 0.42,
                    rule["nodes"],
                    level + 1,
                )
        else:
            group = {"alternate": 1, "opposite": 2, "whorled": 4}[p["arrangement"]]
            for i in range(nodes):
                j = round(3 * nodes * (p["bare_pct"] / 100 + (1 - p["bare_pct"] / 100) * i / nodes))
                if p["leaf"] != "needle":
                    r = radius * (1 - 0.62 * j / (nodes * 3))
                    v = tangents[j]
                    mesh["rib"].tube(
                        [add(pts[j], mul(v, r * t)) for t in (-0.33, 0.33)], r * 1.14, r * 1.1, 10
                    )
                offset = (jitter() - 1) * 2.45
                local = dict(
                    p,
                    leaf_angle_deg=p["leaf_angle_deg"] * jitter(),
                    droop_deg=p["droop_deg"] * jitter() * (1.19 - 0.44 * i / nodes),
                )
                for k in range(group):
                    a = phase + offset + i * radians(p["divergence_deg"]) + k * tau / group
                    foliage(
                        mesh,
                        local,
                        pts[j],
                        (cos(a), sin(a), 0),
                        jitter() * (1 - 0.28 * (i / nodes) ** 2),
                        wind,
                    )
            terminal(mesh, p, pts[-1], tangents[-1], rng, wind)

    axis((0.0, 0.0, 0.0), Z, p["height_cm"] * 0.01, p["radius_cm"] * 0.01, p["nodes"], 0)
    return dict(mesh)


def gusts():
    """Assumed dimensionless damped mode, integrated at 96 Hz and sampled at 24 fps."""
    w = tau * 1.24
    x = v = 0.0
    values = []
    for step in range(385):
        t = step / 96
        if step % 4 == 0:
            values.append(x)
        force = sin(t * tau * 0.65) * sin(t * tau / 6) ** 2 if t < 3 else 0.0
        v += (w * w * (force - x) - 2 * 0.48 * w * v) / 96
        x += v / 96
    return values
