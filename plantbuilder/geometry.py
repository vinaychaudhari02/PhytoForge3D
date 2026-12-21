"""Small dependency-free mesh primitives. Coordinates and radii are in metres."""

from dataclasses import dataclass, field
from math import cos, sin, sqrt, tau

Z = (0.0, 0.0, 1.0)
X = (1.0, 0.0, 0.0)
Y = (0.0, 1.0, 0.0)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def mul(a, k):
    return tuple(x * k for x in a)


def sub(a, b):
    return add(a, mul(b, -1))


def norm(a):
    return sqrt(sum(x * x for x in a))


def unit(a):
    return mul(a, 1 / max(1e-12, norm(a)))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def frame(axis):
    u = unit(cross(axis, X if abs(axis[0]) < 0.85 else Y))
    return u, cross(axis, u)


def radial(basis, theta):
    return add(mul(basis[0], cos(theta)), mul(basis[1], sin(theta)))


@dataclass
class Mesh:
    vertices: list = field(default_factory=list)
    faces: list = field(default_factory=list)

    def strip(self, rows, wrap=True):
        start = len(self.vertices)
        n = len(rows[0])
        for row in rows:
            self.vertices.extend(row)
        for j in range(len(rows) - 1):
            for k in range(n if wrap else n - 1):
                a = start + j * n + k
                b = start + j * n + (k + 1) % n
                self.faces.append((a, b, b + n, a + n))
        if wrap:
            self.faces.append(tuple(reversed(range(start, start + n))))
            self.faces.append(tuple(range(len(self.vertices) - n, len(self.vertices))))

    def tube(self, points, r0, r1, sides=8):
        rows = []
        u = None
        for i, pt in enumerate(points):
            axis = unit(sub(points[min(len(points) - 1, i + 1)], points[max(0, i - 1)]))
            if u is None:
                u = frame(axis)[0]
            u = unit(cross(cross(axis, u), axis))
            v = cross(axis, u)
            radius = r0 + (r1 - r0) * i / (len(points) - 1)
            rows.append(
                [add(pt, mul(radial((u, v), tau * k / sides), radius)) for k in range(sides)]
            )
        self.strip(rows)

    def oval(self, center, axis, r, h):
        basis = frame(axis)
        self.strip(
            [
                [
                    add(
                        add(center, mul(axis, h * z)),
                        mul(radial(basis, tau * k / 8), r * sqrt(1 - z * z)),
                    )
                    for k in range(8)
                ]
                for z in (-0.99, -0.75, -0.36, 0, 0.36, 0.75, 0.99)
            ]
        )
