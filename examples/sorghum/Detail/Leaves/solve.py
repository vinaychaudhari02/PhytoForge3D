from pathlib import Path
import csv, ctypes as ct, numpy as np

p = Path(__file__).resolve().parent
src = p.parent / "Wind"
rows = list(csv.DictReader(open(src / "plants.csv")))
data = np.load(src / "after.npz")
weights = data["weights"]
mat = data["mat"].astype(float)
g = np.load(src / "grids.npz")
grids = [g[str(i)].astype(float) for i in range(len(g.files))]
ids = [int(r["mesh"]) for r in rows]
widths = np.repeat(
    np.array([7 if len(grids[i][0]) == 1771 else 5 for i in ids], np.int32), 11
)
lib = ct.CDLL(str(p / "bend.dylib"))
P = ct.c_void_p
I = ct.c_int
lib.relax.argtypes = [P, P, I, P, I, I]
lib.relax.restype = I
lib.deform.argtypes = [P, P, I, P, P, P]
lib.deform.restype = None


def bend(v, angles, rib=None):
    v = np.ascontiguousarray(v, dtype=float)
    q = np.empty_like(v)
    r = np.empty_like(rib) if rib is not None else None
    assert angles.dtype == float and angles.flags.c_contiguous and angles.size == 22
    lib.deform(
        v.ctypes.data,
        q.ctypes.data,
        7 if len(v) == 1771 else 5,
        angles.ctypes.data,
        rib.ctypes.data if rib is not None else None,
        r.ctypes.data if r is not None else None,
    )
    return q, r


def solve(points, mode, passes):
    a = np.zeros((len(ids), 11, 2))
    print("starting", mode, flush=True)
    n = lib.relax(
        points.ctypes.data, widths.ctypes.data, len(widths), a.ctypes.data, mode, passes
    )
    print("remaining", n, "changed", np.sum(np.linalg.norm(a, axis=2) > 0), flush=True)
    return a


def at(frame, rest=None):
    verts = [
        x + a * (y - x) + b * (z - x)
        for (x, y, z), (a, b) in zip(grids, weights[frame])
    ]
    out = []
    for j, (m, t) in enumerate(zip(ids, mat[frame])):
        v = verts[m] if rest is None else bend(verts[m], rest[j])[0]
        out.append(v @ t[:3, :3].T + t[:3, 3])
    return np.ascontiguousarray(np.vstack(out), dtype=float)


if __name__ == "__main__":
    equilibrium = solve(at(0), 0, 3)
    np.save(p / "equilibrium.npy", equilibrium)
    gust = solve(at(36, equilibrium), 1, 2)
    np.save(p / "gust.npy", gust)
