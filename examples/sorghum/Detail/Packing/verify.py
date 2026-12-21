from evaluate import *

p = Path(__file__).resolve().parent
from scipy.spatial import ConvexHull
from scipy.optimize import linprog
from collections import Counter


# Independent test using the maximum radius of a ball contained in both hulls.
def reference(a, b):
    eq = np.vstack([ConvexHull(v).equations for v in (a, b)])
    res = linprog(
        [0, 0, 0, -1],
        A_ub=np.column_stack([eq[:, :3], np.ones(len(eq))]),
        b_ub=-eq[:, 3],
        bounds=(None, None),
        method="highs",
    )
    assert res.success
    return res.x[3]


rng = np.random.default_rng(1701)
counts = Counter()
checks = []
for version in ("packed",):
    d = np.load(p / (version + ".npz"))
    for plot in range(1, 34):
        key = f"G{plot:02}"
        mat = d[key][rng.integers(32)]
        parts = [d[key + str(i)].astype(float) * 1000 for i in range(4)]
        tier = np.repeat(np.arange(4), list(map(len, parts)))
        v = np.concatenate(
            [
                a @ m[:3, :3].T + 1000 * (m[:3, 3] - mat[0, :3, 3])
                for a, m in zip(parts, mat)
            ]
        )
        ij = candidates(v)
        same = tier[ij[:, 0]] == tier[ij[:, 1]]
        for label, mask in [("within", same), ("cross", ~same)]:
            pairs = ij[mask]
            selected = pairs[rng.choice(len(pairs), min(10, len(pairs)), replace=False)]
            result = set(map(tuple, hits(v, selected)))
            for i, j in selected:
                r = reference(v[i], v[j])
                detected = (i, j) in result
                counts[label, detected] += 1
                checks.append(
                    [version, key, label, i, j, detected, r, int(detected == (r > 0))]
                )
with open(p / "crosscheck.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "version",
            "plot",
            "group",
            "index1",
            "index2",
            "intersects",
            "signed_radius_mm",
            "agree",
        ]
    )
    w.writerows(checks)
print(counts, len(checks), sum(x[-1] for x in checks), flush=True)
assert all(x[-1] for x in checks)
