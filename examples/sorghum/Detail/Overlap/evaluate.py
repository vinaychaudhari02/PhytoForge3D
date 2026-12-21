from pathlib import Path
import csv, ctypes as ct
import numpy as np
from scipy.spatial import cKDTree

p = Path(__file__).resolve().parent
check = ct.CDLL(str(p / "intersect.dylib")).check
check.argtypes = [ct.c_void_p, ct.c_void_p, ct.c_int, ct.c_void_p]
check.restype = None


def hits(v, ij):
    if not len(ij):
        return np.empty((0, 2), np.int64)
    v = np.ascontiguousarray(v, dtype="d")
    ij = np.ascontiguousarray(ij, dtype=np.int64)
    out = np.empty(len(ij), np.uint8)
    check(v.ctypes.data, ij.ctypes.data, len(ij), out.ctypes.data)
    return ij[out.astype(bool)]


def candidates(v, tiers=None):
    lo = v.min(1)
    hi = v.max(1)
    center = (lo + hi) / 2
    radius = np.sqrt(((v - center[:, None]) ** 2).sum(2).max(1))
    pairs = cKDTree(center).query_pairs(2 * radius.max(), output_type="ndarray")
    if tiers is not None:
        pairs = pairs[tiers[pairs[:, 0]] != tiers[pairs[:, 1]]]
    i, j = pairs.T
    return pairs[((lo[i] < hi[j]) & (lo[j] < hi[i])).all(1)]


def run(d, key):
    parts = [d[key + str(i)].astype(float) * 1000 for i in range(4)]
    tier = np.repeat(np.arange(4), list(map(len, parts)))
    rac = np.concatenate([d[key + "rac" + str(i)] for i in range(4)])
    assert len(tier) == len(rac)
    within = []
    offset = 0
    for a in parts:
        within.append(hits(a, candidates(a)) + offset)
        offset += len(a)
    same = np.vstack(within)
    adj = (rac[same[:, 0]] == rac[same[:, 1]]).sum()
    for idx, mat in enumerate(d[key]):
        # Affine transforms preserve intersection within each tier.
        v = np.concatenate(
            [
                a @ m[:3, :3].T + 1000 * (m[:3, 3] - mat[0, :3, 3])
                for a, m in zip(parts, mat)
            ]
        )
        cross = hits(v, candidates(v, tier))
        pairs = np.vstack([same, cross])
        yield dict(
            plot=key,
            plant=f"{key}_R{idx // 8 + 1}_P{idx % 8 + 1:02}",
            grains=len(v),
            involved=len(np.unique(pairs)),
            pairs=len(pairs),
            same_raceme=int(adj),
            other_raceme_same_tier=len(same) - int(adj),
            across_tiers=len(cross),
        )


if __name__ == "__main__":
    old, new = [np.load(p / f"{s}.npz") for s in ("original", "revised")]
    allrows = []
    summary = []
    for i in range(1, 34):
        key = f"G{i:02}"
        a = list(run(old, key))
        b = (
            a
            if all(np.array_equal(old[k], new[k]) for k in old if k.startswith(key))
            else list(run(new, key))
        )
        r = {"plot": key}
        for name, rows in [("original", a), ("revised", b)]:
            allrows.extend([dict(version=name, **x) for x in rows])
            r[name + "_grains"] = rows[0]["grains"]
            r[name + "_percent"] = round(
                100 * sum(x["involved"] for x in rows) / sum(x["grains"] for x in rows),
                3,
            )
            r[name + "_pairs_per_head"] = round(np.mean([x["pairs"] for x in rows]), 2)
        r["change_pp"] = round(r["revised_percent"] - r["original_percent"], 3)
        summary.append(r)
        print(key, r["original_percent"], r["revised_percent"], flush=True)
    for name, rows in [("heads", allrows), ("comparison", summary)]:
        with open(p / (name + ".csv"), "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
