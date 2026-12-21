from contacts import *

folder = Path(__file__).resolve().parent


def write_results(name, rows):
    with open(folder / name, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


data = np.load(p / "parts.npz")
f = np.load(folder / "frames.npz")
w = f["world"]
local = f["local"].astype(float)
index = list(csv.DictReader(open(p / "Fitted/index.csv")))
grain = {
    k: [data[k + str(j) + "unit"][:, :54].astype(float) for j in range(4)]
    for k in sorted(set(x["plot"] for x in index))
}
low = []
high = []
centers = []
radius = []
for row, ms in zip(index, local):
    v = np.concatenate(
        [a @ m[:3, :3].T + m[:3, 3] for a, m in zip(grain[row["plot"]], ms)]
    )
    low.append(v.min((0, 1)))
    high.append(v.max((0, 1)))
    c = v.mean(1)
    centers.append(c)
    radius.append(np.linalg.norm(v - c[:, None], axis=2).max())
lo = np.array(low)
hi = np.array(high)
mid = (lo + hi) * 0.5
W = w[:, :, :3, :3]
origin = w[:, :, :3, 3]
C = (W @ mid[None, :, :, None])[..., 0] + origin
R = (np.abs(W) @ ((hi - lo) * 0.5)[None, :, :, None])[..., 0]
print(
    "max displacement (mm)", np.linalg.norm(C - C[0], axis=2).max() * 1000, flush=True
)
pairs = []
for i, (c, r) in enumerate(zip(C, R)):
    a, b = (
        cKDTree(c)
        .query_pairs(2 * np.linalg.norm(r, axis=1).max(), output_type="ndarray")
        .T
    )
    keep = (abs(c[a] - c[b]) <= r[a] + r[b]).all(1)
    pairs.append(np.stack([a[keep], b[keep]], axis=1))
print(
    len(set(tuple(q) for group in pairs for q in group)),
    sum(map(len, pairs)),
    flush=True,
)
from functools import lru_cache


@lru_cache(maxsize=64)
def localbody(i):
    return np.concatenate(
        [a @ m[:3, :3].T + m[:3, 3] for a, m in zip(grain[index[i]["plot"]], local[i])]
    )


def collision(fr, i, j):
    def subset(i, j):
        y = centers[i] @ W[fr, i].T + origin[fr, i]
        r = radius[i] * np.linalg.norm(W[fr, i], 2)
        ids = np.flatnonzero((abs(y - C[fr, j]) <= R[fr, j] + r).all(1))
        return y[ids], ids, r

    a, ii, ra = subset(i, j)
    if not len(ii):
        return 0
    b, jj, rb = subset(j, i)
    if not len(jj):
        return 0
    q = cKDTree(a).sparse_distance_matrix(cKDTree(b), ra + rb, output_type="coo_matrix")
    if not len(q.data):
        return 0
    u, h = np.unique(ii[q.row], return_inverse=True)
    v, k = np.unique(jj[q.col], return_inverse=True)
    verts = np.concatenate(
        [
            localbody(ix)[which] @ W[fr, ix].T + origin[fr, ix]
            for ix, which in [(i, u), (j, v)]
        ]
    )
    return len(hits(1000 * (verts - C[fr, i]), np.column_stack([h, k + len(u)])))


events = []
frames = []
for fr, group in enumerate(pairs):
    contacts = 0
    count = 0
    for i, j in group:
        n = collision(fr, i, j)
        if n:
            contacts += 1
            count += n
            events.append(
                dict(
                    frame=fr + 1,
                    plot1=index[i]["plot"],
                    plot2=index[j]["plot"],
                    first=index[i]["object"],
                    second=index[j]["object"],
                    pairs=n,
                )
            )
    frames.append(dict(frame=fr + 1, head_pairs=contacts, grain_pairs=count))
    if fr % 30 == 0:
        print(fr, contacts, count, flush=True)
write_results("wind_frames.csv", frames)
if events:
    write_results("wind_events.csv", events)
write_results(
    "motion.csv",
    [
        dict(
            **r,
            max_center_motion_mm=round(
                np.linalg.norm(C[:, i] - C[0, i], axis=1).max() * 1000, 3
            ),
        )
        for i, r in enumerate(index)
    ],
)
