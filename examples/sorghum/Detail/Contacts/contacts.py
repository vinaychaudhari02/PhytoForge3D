from evaluate import *

p = Path(__file__).resolve().parent
import os

folder = p / os.environ.get("SORGHUM_VARIANT", ".")
touch = ct.CDLL(str(p / "contact.dylib")).touch
touch.argtypes = [ct.c_void_p] * 3 + [ct.c_int] * 2 + [ct.c_void_p]
touch.restype = None


def contact(v, s, pairs):
    if not len(pairs):
        return pairs
    v = np.ascontiguousarray(v, dtype="d")
    s = np.ascontiguousarray(s, dtype="d")
    pairs = np.ascontiguousarray(pairs, np.int64)
    result = np.zeros(len(pairs), np.uint8)
    touch(
        v.ctypes.data,
        s.ctypes.data,
        pairs.ctypes.data,
        len(pairs),
        s.shape[1],
        result.ctypes.data,
    )
    return pairs[result.astype(bool)]


def faces(kind):
    if kind == "glume":
        quads = [
            [a, a + 1, a + 4, a + 3] for a in range(24) if a % 3 != 2 and a % 12 < 9
        ]
    else:
        n = 9 if kind == "axis" else 5
        quads = [[a, (a + 1) % n, (a + 1) % n + n, a + n] for a in range(n)]
    return np.array(quads)[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3)


def box(a):
    return a.min(1), a.max(1)


def overlaps(lo, hi, x, y):
    return ((lo < y) & (hi > x)).all(1)


def filter_pairs(lo, hi, x, y, pairs):
    i, j = pairs.T
    return pairs[overlaps(lo[i], hi[i], x[j], y[j])]


def support(a, kind):
    x, y = box(a)
    return x, y, (x + y) * 0.5, np.linalg.norm(y - x, axis=1) * 0.5, a[:, faces(kind)]


def test(g, s, kind, ids, si, ti, offset, rac, tags, save):
    lo, hi = box(g)
    x, y, c, r, tris = s
    valid = np.flatnonzero(overlaps(x, y, lo.min(0), hi.max(0)))
    if not len(valid):
        return
    if kind == "axis":
        pairs = np.stack([np.flatnonzero(overlaps(lo, hi, x[0], y[0]))] * 2, 1)
        pairs[:, 1] = 0
    else:
        a = (lo + hi) / 2
        radius = np.linalg.norm(hi - lo, axis=1) * 0.5
        pair = cKDTree(a).sparse_distance_matrix(
            cKDTree(c[valid]), radius.max() + r[valid].max(), output_type="coo_matrix"
        )
        pairs = filter_pairs(lo, hi, x, y, np.column_stack([pair.row, valid[pair.col]]))
        if kind == "glume" and si == ti:
            pairs = pairs[ids[pairs[:, 0]] != pairs[:, 1]]
    for i, j in contact(g, tris, pairs):
        label = kind
        if kind == "tube":
            code, owner, k = tags[j]
            label = ["primary", "pedicel", "raceme"][code]
            if code and si == ti and owner == rac[ids[i]]:
                label = "own_support"
        save[label].add(offset + int(ids[i]))


def save_csv(name, rows):
    with open(folder / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def audit():
    data = np.load(p / "parts.npz")
    frames = np.load(folder / "frames.npz")
    matrices = frames["matrices"]
    index = list(csv.DictReader(open(folder / "index.csv")))
    rows = []
    for plot in sorted(set(x["plot"] for x in index)):
        parts = [
            {
                k: data[plot + str(t) + k]
                for k in ["unit", "tube", "axis", "tags", "rac"]
            }
            for t in range(4)
        ]
        kernels = [a["unit"][:, :54].astype(float) * 1000 for a in parts]
        surf = [
            {
                kind: support(x.astype(float) * 1000, kind)
                for kind, x in [
                    ("glume", a["unit"][:, 54:]),
                    ("tube", a["tube"]),
                    ("axis", a["axis"][None]),
                ]
            }
            for a in parts
        ]
        bounds = [
            (
                np.vstack([s[0] for s in a.values()]).min(0),
                np.vstack([s[1] for s in a.values()]).max(0),
            )
            for a in surf
        ]
        centres = [g.mean(1) for g in kernels]
        radii = [
            np.linalg.norm(g - c[:, None], axis=2).max(1)
            for g, c in zip(kernels, centres)
        ]
        offs = np.cumsum([0] + list(map(len, kernels)))
        base = {
            k: set()
            for k in [
                "grain",
                "glume",
                "primary",
                "pedicel",
                "raceme",
                "axis",
                "own_support",
            ]
        }
        for i, g in enumerate(kernels):
            for kind, s in surf[i].items():
                test(
                    g,
                    s,
                    kind,
                    np.arange(len(g)),
                    i,
                    i,
                    offs[i],
                    parts[i]["rac"],
                    parts[i]["tags"],
                    base,
                )
            base["grain"].update((hits(g, candidates(g)) + offs[i]).ravel())
        tier = np.repeat(np.arange(4), list(map(len, kernels)))
        for h, row in enumerate(index):
            if row["plot"] != plot:
                continue
            found = {k: v.copy() for k, v in base.items()}
            mats = matrices[h].astype(float)
            mats[:, :3, 3] -= mats[0, :3, 3].copy()
            mats[:, :3, 3] *= 1000
            rel = np.linalg.inv(mats)[:, None] @ mats[None]
            world = np.concatenate(
                [g @ m[:3, :3].T + m[:3, 3] for m, g in zip(mats, kernels)]
            )
            found["grain"].update(hits(world, candidates(world, tier)).ravel())
            for i, g in enumerate(kernels):
                for j in range(4):
                    if i == j:
                        continue
                    m = rel[j, i]
                    x, y = bounds[j]
                    a = centres[i] @ m[:3, :3].T + m[:3, 3]
                    r = radii[i] * np.linalg.norm(m[:3, :3], 2)
                    ids = np.flatnonzero(overlaps(a - r[:, None], a + r[:, None], x, y))
                    if not len(ids):
                        continue
                    q = g[ids] @ m[:3, :3].T + m[:3, 3]
                    for kind, s in surf[j].items():
                        test(
                            q,
                            s,
                            kind,
                            ids,
                            i,
                            j,
                            offs[i],
                            parts[i]["rac"],
                            parts[j]["tags"],
                            found,
                        )
            other = set().union(*(v for k, v in found.items() if k != "own_support"))
            rows.append(
                dict(
                    **row,
                    grains=offs[-1],
                    **{k: len(v) for k, v in found.items()},
                    any_other=len(other),
                )
            )
        print(plot, len(rows), flush=True)
        save_csv("head_contacts.csv", rows)


if __name__ == "__main__":
    audit()
