from pathlib import Path
import numpy as np, csv, ctypes as ct

p = Path(__file__).resolve().parent
lib = ct.CDLL(str(p / "leaf.dylib")).leaves
I, P = ct.c_int, ct.c_void_p
lib.argtypes = [P, P, I, P, I]
lib.restype = I
rows = list(csv.DictReader(open(p / "plants.csv")))
g = np.load(p / "grids.npz")
grids = [g[str(i)].astype(float) for i in range(len(g.files))]
meshes = [int(r["mesh"]) for r in rows]
widths = np.repeat(
    np.array([7 if len(grids[m][0]) == 1771 else 5 for m in meshes], np.int32), 11
)
assert len(widths) == 30305
out = np.empty((1000000, 2), np.int32)
stats = []
for label in ("before", "after"):
    d = np.load(p / (label + ".npz"))
    for frame, mat, weights in zip(range(1, 146), d["mat"], d["weights"]):
        verts = [
            x + a * (y - x) + b * (z - x) for (x, y, z), (a, b) in zip(grids, weights)
        ]
        points = np.ascontiguousarray(
            np.vstack([verts[m] @ t[:3, :3].T + t[:3, 3] for m, t in zip(meshes, mat)]),
            dtype=float,
        )
        assert len(points) == sum(161 if j == 7 else 65 for j in widths)
        count = lib(
            points.ctypes.data,
            widths.ctypes.data,
            len(widths),
            out.ctypes.data,
            len(out),
        )
        assert count >= 0
        i, j = out[:count].T
        stats.append(
            [
                label,
                frame,
                count,
                int((i // 11 != j // 11).sum()),
                int((i // 11 == j // 11).sum()),
                len(np.unique(out[:count])),
            ]
        )
        print(stats[-1], flush=True)
        np.save(p / f"{label}-{frame}.npy", out[:count])
with open(p / "blade_contacts.csv", "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(
        [
            "version",
            "frame",
            "blade_pairs",
            "across_shoots",
            "same_shoot",
            "blades_involved",
        ]
    )
    wr.writerows(stats)
