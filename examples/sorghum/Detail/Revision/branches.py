"""Detail derivative of the project panicle builder. Record geometry for the plates."""

import bpy, random, numpy as np
from math import sin, cos, tau, pi
from mathutils import Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
traces = {}


def prepare(mesh):
    global mats, stem, straw, chaff, husk, grains
    mats = list(mesh.materials)
    stem, straw, chaff = 0, 1, 2
    husk = {
        m.name.split()[-1]: i for i, m in enumerate(mats) if m.name.startswith("Glume")
    }
    grains = {
        k: [i for i, m in enumerate(mats) if m.name.startswith("Kernel | " + k + " ")]
        for k in ["cream", "brown", "russet", "gold"]
    }
    assert all(len(a) == 4 for a in grains.values())


def basis(d):
    u = d.cross(Z if abs(d.z) < 0.94 else X).normalized()
    return u, d.cross(u)


rings = {
    n: [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]
    for n in [3, 4, 5, 6, 7, 8, 9, 10]
}


class Mesh:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.colors = []
        self.kernels = 0

    def tube(self, points, radii, color, n=4):
        offset = len(self.verts)
        d = (points[-1] - points[0]).normalized()
        u, v = basis(d)
        for i, (p, r) in enumerate(zip(points, radii)):
            if len(points) > 2:
                d = (
                    points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
                ).normalized()
                v = d.cross(u).normalized()
                u = v.cross(d)
            self.verts.extend(tuple(p + r * (x * u + y * v)) for x, y in rings[n])
            if i:
                base = offset + (i - 1) * n
                for a in range(n):
                    b = (a + 1) % n
                    self.faces.append((base + a, base + b, base + b + n, base + a + n))
                self.colors.extend([color] * n)

    def grain(self, p, d, u, r, color, glume, high):
        self.kernels += 1
        sample = self.kernels == 1
        start_grain = len(self.verts)
        record["grains"].append([*p, *d, r])
        v = d.cross(u)
        n = 9 if high else 5
        offset = len(self.verts)
        sections = (
            [
                (0, 0.12),
                (0.47, 0.69),
                (1.35, 1),
                (2.05, 0.89),
                (2.45, 0.53),
                (2.55, 0.06),
            ]
            if high
            else [(0, 0.19), (0.9, 0.89), (1.91, 0.94), (2.45, 0.3)]
        )
        for i, (z, w) in enumerate(sections):
            center = p + d * (z * r)
            self.verts.extend(
                tuple(center + (u * x + v * (y * 0.88)) * (r * w)) for x, y in rings[n]
            )
            if i:
                base = offset + (i - 1) * n
                for a in range(n):
                    b = (a + 1) % n
                    self.faces.append((base + a, base + b, base + b + n, base + a + n))
                self.colors.extend([color if i > 1 else glume] * n)
        base = len(self.verts) - n
        self.faces.append(tuple(range(base, base + n)))
        self.colors.append(color)
        for sign in [-1, 1]:
            a = len(self.verts)
            for z, w, h in [
                (0, 0.08, 0.08),
                (0.9, 0.78, 0.64),
                (1.65, 0.72, 0.91),
                (2.31, 0.016, 0.67),
            ]:
                mid = p + d * (z * r) + v * (sign * h * r)
                self.verts.extend(
                    (
                        tuple(mid - u * (w * r) - v * (sign * w * r * 0.43)),
                        tuple(mid + v * (sign * 0.09 * r)),
                        tuple(mid + u * (w * r) - v * (sign * w * r * 0.43)),
                    )
                )
            for j in range(3):
                for k in range(2):
                    b = a + 3 * j + k
                    face = (b, b + 1, b + 4, b + 3)
                    self.faces.append(face if sign == -1 else face[::-1])
                    self.colors.append(glume)

        if sample:
            record["unit"] = self.verts[start_grain:]

    def finish(self, name):
        m = bpy.data.meshes.new(name)
        m.from_pydata(self.verts, [], self.faces)
        for mat in mats:
            m.materials.append(mat)
        m.polygons.foreach_set("material_index", np.array(self.colors, dtype=np.int32))
        m.polygons.foreach_set("use_smooth", np.ones(len(self.faces), dtype=bool))
        m["kernel_count"] = self.kernels
        m.update()
        return m


def build(r, section):
    plot = r["plot"]
    high = True
    rng = random.Random(720 * int(plot[1:]) + section)
    rand = rng.uniform
    color = grains[r["model_palette"]]
    glume = husk[
        {
            "Black": "dark",
            "Red": "red",
            "Purple": "purple",
            "Purple / Red": "purple",
            "Straw": "straw",
            "Sienna": "red",
        }.get(r["grin_glume"], "dark" if plot == "G04" else "tan")
    ]
    awn = {"Short": 0.005, "Long": 0.015}.get(r["grin_awn"], 0)
    L = float(r["model_panicle_cm"]) / 100
    R = float(r["model_spread_radius_cm"]) / 100
    form = r["model_form"]
    loose = form in ["effuse", "drooping", "open", "loose oval"]
    droop = form in ["drooping", "effuse"]
    compact = plot in ("G13", "G16", "G26")
    pyramid = plot == "G32"
    if compact:
        loose = False
    global record
    record = {"branches": [], "grains": [], "racemes": [], "stalks": []}
    traces[plot, section] = record
    m = Mesh()
    h = L * 0.25
    m.tube(
        [-Z * 0.001, Z * (h + 0.0004)],
        [0.0036 - 0.00069 * section, 0.00291 - 0.00069 * section],
        stem,
        9,
    )
    levels = 4 if L >= 0.33 or plot == "G06" else 3
    for level in range(levels):
        tier = levels * section + level
        branches = rng.randint(3, 5) if loose else rng.randint(4, 6)
        if plot == "G06":
            branches = 6
        if compact:
            branches = 6 if plot != "G26" else 7
        if pyramid:
            branches = 7 if section < 2 else 5
        if droop:
            branches = rng.randint(2, 6)
        cluster = rand(0.04, 0.72)
        for b in range(branches):
            t = (tier + rand(0.02, 0.54)) / (4 * levels)
            if droop:
                t = (tier + cluster + rand(-0.035, 0.16)) / (4 * levels)
            a = (
                0.20 * sin(tier * 2.13)
                + tier * 2.39996
                + tau * (b + rand(-0.12, 0.12)) / branches
            )
            if droop:
                a += rand(-0.38, 0.38)
            radial = Vector((cos(a), sin(a), 0))
            lateral = Vector((-sin(a), cos(a), 0))
            origin = Z * (L * t - section * h)
            width = {
                "oval": 0.37 + 0.63 * sin(pi * t) ** 0.62,
                "loose oval": 0.44 + 0.56 * sin(pi * t) ** 0.7,
                "pendant": 0.61 + 0.39 * sin(pi * t) ** 0.75,
                "column": 0.93 - 0.22 * t,
                "pyramid": 1.04 - 0.91 * t,
                "tapered": 0.94 - 0.69 * t,
                "open": 1 - 0.52 * t,
            }.get(form, 1 - 0.65 * t)
            length = R * width * rand(0.66, 1.02) * min(1, (1 - t) * 8 + 0.12)
            forward = min(L * rand(0.12, 0.28), L * (1 - t) * 0.79)
            if form == "pendant":
                length *= 0.73 + 0.17 * sin(pi * t)
                forward *= 0.77
            if droop:
                forward *= 0.44
            hang = length * rand(0.78, 1.62) if droop else length * rand(0.04, 0.24)
            side = rand(-0.31, 0.31) * length

            if compact:
                envelope = max(0, 1 - (2 * t - 1) ** 2) ** 0.68
                width_factor = {"G13": 1.00, "G16": 1.01, "G26": 1.27}[plot]
                length = R * width_factor * (0.23 + 0.77 * envelope) * rand(0.7, 1.04)
                forward = L * min((1 - t) * 0.65, rand(0.048, 0.15))
                hang = length * rand(0, 0.09)
                side = rand(-0.15, 0.15) * length
            if pyramid:
                length = R * (1.12 - t) * rand(0.77, 1.0)
                forward = L * min((1 - t) * 0.6, rand(0.12, 0.21))
                hang = length * rand(0.01, 0.12)
            if droop:
                spread, sag = {
                    "G10": (1.0, 1.54),
                    "G22": (1.39, 1.32),
                    "G28": (1.38, 0.78),
                    "G30": (1.08, 1.03),
                }[plot]
                length = R * spread * (1 - 0.54 * t) * rand(0.6, 1.13)
                forward = length * rand(0.22, 0.58)
                hang = length * sag * rand(0.92, 1.57)
                side = rand(-0.38, 0.38) * length

                if plot in ("G28", "G30"):
                    hang *= rand(0.52, 1.26)
                    forward *= rand(0.62, 1.42)
                    length *= rand(0.74, 1.18)
            curve = rand(0.82, 1.72) if plot in ("G28", "G30") else 1.56

            def point(f):
                return (
                    origin
                    + radial
                    * length
                    * (sin(f * curve) / sin(curve) if droop else f * (1.43 - 0.43 * f))
                    + Z * (forward * f - hang * f * f)
                    + lateral * side * f * f
                )

            pts = [point(k / 8) for k in range(9)]
            record["branches"].append([tuple(x) for x in pts])
            m.tube(
                pts,
                [0.00081 - 0.00048 * k / 8 for k in range(9)],
                stem if t < 0.6 else straw,
                5,
            )
            start = rand(2, 5) if droop else 2
            if pyramid:
                start = 1
            for j in range(int(start), 9):
                p = pts[j]
                d = (p - pts[j - 1]).normalized()
                side = (-1) ** j
                shoot = (
                    d * 0.79
                    + side * lateral * rand(0.23, 0.84)
                    + radial * rand(0.04, 0.47)
                    + Z * rand(-0.17, 0.22)
                ).normalized()
                if droop:
                    shoot = (
                        d * 0.76 - Z * (j / 10) + lateral * side * rand(0.1, 0.44)
                    ).normalized()
                if compact:
                    shoot = (
                        shoot * 0.56 + Z * 0.68 - radial * max(0, t - 0.52)
                    ).normalized()
                if j == 8 and not compact:
                    shoot = d
                q = p + shoot * rand(0.002, 0.008)
                m.tube([p, q], [0.00043, 0.00031], straw, 5)
                u, v = basis(shoot)
                spin = rand(0, tau)
                count = rng.randint(4, 6) if not loose else rng.randint(3, 5)
                if plot == "G06":
                    count += 1
                if droop:
                    count += rng.randint(1, 3)
                if pyramid and t < 0.55:
                    count += 1
                step = rand(0.0028, 0.0041)
                axis_pts = [
                    q + shoot * (step * k) + lateral * (0.00033 * sin(k * 1.5))
                    for k in range(count)
                ]
                record["racemes"].append([tuple(x) for x in axis_pts])
                record["stalks"].append([tuple(p), tuple(q)])
                m.tube(
                    axis_pts,
                    [0.00036 - 0.00016 * k / (count - 1) for k in range(count)],
                    straw,
                    5,
                )
                for k in range(count):
                    knot = axis_pts[k]
                    spin += rand(2.64, 3.44)
                    outward = u * cos(spin) + v * sin(spin)
                    axis = (
                        (shoot + outward * rand(0.5, 1.02)).normalized()
                        if k < count - 1
                        else shoot
                    )
                    cross = axis.cross(outward).normalized()
                    rad = rand(0.00135, 0.00190)
                    m.grain(knot, axis, cross, rad, rng.choice(color), glume, high)
                    if awn and rng.random() < 0.76:
                        m.tube(
                            [
                                knot + axis * rad,
                                knot + axis * (0.004 + awn * rand(0.74, 1.26)),
                            ],
                            [0.000105, 0.000025],
                            glume,
                            3,
                        )
                    if high or k == count - 1:
                        for direction in [-1, 1] if k == count - 1 else [-1]:
                            tip = knot + (outward * direction * 0.002 + shoot * 0.0018)
                            m.tube([knot, tip], [0.00022, 0.00015], straw, 3)
                            m.tube(
                                [
                                    tip,
                                    tip + shoot * 0.0017,
                                    tip + shoot * 0.0042 + outward * direction * 0.0006,
                                ],
                                [0.00013, 0.00049, 0.000025],
                                chaff if glume == husk["tan"] else glume,
                                4,
                            )
    return m.finish(plot + " | panicle tier " + str(section + 1))
