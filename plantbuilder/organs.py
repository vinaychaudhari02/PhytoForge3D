"""Organ constructors. Each receives a typed design and a deterministic random stream."""

from math import cos, pi, radians, sin, tau

from .geometry import X, Z, add, cross, frame, mul, radial, sub, unit


def foliage(mesh, p, base, direction, scale, wind):
    length = p["leaf_length_cm"] * 0.01 * scale
    width = p["leaf_width_cm"] * 0.01 * scale
    if p["leaf"] == "trifoliate":
        end = add(base, mul(unit(add(direction, mul(Z, 0.38))), length * 0.36))
        mesh["stem"].tube([base, end], width * 0.025, width * 0.016, 6)
        for side in (-1, 0, 1):
            v = unit(add(direction, mul(cross(Z, direction), 1.5 * side)))
            blade(mesh, p, end, v, length * (0.5 if side else 0.64), width * 0.52, wind)
    else:
        blade(mesh, p, base, direction, length, width, wind)


def blade(mesh, p, base, direction, length, width, wind):
    side = unit(cross(Z, direction))
    pts = [base]
    rows = []
    for j in range(21):
        t = j / 20
        pitch = radians(p["leaf_angle_deg"] - p["droop_deg"] * t**1.4)
        tangent = unit(
            add(add(mul(direction, cos(pitch)), mul(Z, sin(pitch))), mul(X, wind * 0.32 * t))
        )
        if j:
            pts.append(add(pts[-1], mul(tangent, length / 20)))
        normal = unit(cross(tangent, side))
        across = unit(add(side, mul(normal, 0.23 * sin(t * 4))))
        shape = {
            "ovate": sin(pi * t) ** 0.8,
            "trifoliate": sin(pi * t) ** 0.8,
            "blade": (1 - t**2.4) ** 0.8,
            "needle": 1 - t**4,
        }[p["leaf"]]
        w = width * 0.5 * max(0.009, shape) * min(1, 0.29 + t * 5)
        rows.append(
            [
                add(
                    add(pts[-1], mul(across, u * w)),
                    mul(normal, w * (0.13 * u * u + 0.035 * abs(u) * sin(30 * t))),
                )
                for u in (-1, -0.6, -0.12, 0, 0.12, 0.6, 1)
            ]
        )
    if p["leaf"] in ("ovate", "trifoliate"):
        for i in range(3, 16, 3):
            for edge in (1, 5):
                mesh["rib"].tube(
                    [pts[i], rows[i + 2][2 if edge == 1 else 4], rows[i + 4][edge]],
                    width * 0.004,
                    width * 0.0008,
                    5,
                )
    mesh["leaf"].strip(rows, False)
    mesh["rib"].tube(pts, width * 0.018, width * 0.0015, 5)


def terminal(mesh, p, base, axis, rng, wind):
    kind = p["tip"]
    size = p["head_cm"] * 0.01
    if kind == "none":
        return
    basis = frame(axis)
    if kind == "berry":
        mesh["fruit"].oval(add(base, mul(Z, -0.39 * size)), Z, 0.5 * size, 0.45 * size)
        return
    if kind == "daisy":
        axis = unit(add(axis, (0.44, -1.45, 0)))
        basis = frame(axis)
        mesh["seed"].oval(base, axis, size * 0.24, size * 0.085)
        for i in range(152):
            r = (i / 152) ** 0.5
            v = radial(basis, i * 2.399963)
            c = add(
                add(base, mul(v, size * 0.224 * r)),
                mul(axis, size * 0.08 * (1 - (0.92 * r) ** 2) ** 0.5),
            )
            mesh["floret"].oval(c, axis, size * 0.015, size * 0.013)
        for i in range(28):
            v = unit(add(radial(basis, i * tau / 28), mul(axis, rng.uniform(-0.16, 0.13))))
            mesh["petal"].oval(
                add(base, mul(v, size * 0.31)), v, size * 0.055, size * rng.uniform(0.175, 0.21)
            )
        return
    tip = add(base, mul(axis, size))
    mesh["rib"].tube([base, tip], size * 0.017, size * 0.004)
    for i in range(38):
        t = i / 39
        start = add(base, mul(axis, t * size))
        out = radial(basis, i * 2.39996)
        if kind == "spike":
            v = unit(add(axis, mul(out, 0.65)))
            mesh["seed"].oval(add(start, mul(v, size * 0.06)), v, size * 0.043, size * 0.091)
            mesh["rib"].tube(
                [start, add(start, mul(v, size * 0.41))], size * 0.004, size * 0.001, 5
            )
        else:
            extent = size * (1 - t * 0.77) * rng.uniform(0.17, 0.26)
            end = add(start, mul(add(add(out, mul(axis, 0.66)), mul(X, 0.33 * wind)), extent))
            mid = add(add(start, mul(sub(end, start), 0.5)), mul(axis, 0.13 * extent))
            mesh["rib"].tube([start, mid, end], size * 0.005, size * 0.0015, 6)
            for j in range(1, 7):
                anchor = add(mid, mul(sub(end, mid), j / 6))
                v = unit(add(axis, mul(radial(basis, j * 2.4), 0.74)))
                point = add(anchor, mul(v, size * 0.028))
                mesh["rib"].tube([anchor, point], size * 0.002, size * 0.001, 5)
                mesh["seed"].oval(point, v, size * 0.016, size * 0.022)
