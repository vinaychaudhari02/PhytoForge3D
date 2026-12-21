from solve import *
import sys

coeff = np.load(p / "modes.npy")
arr = np.load(p / "control.npy", mmap_mode="r")
out = np.empty((1000000, 2), np.int32)
lib.leaves.argtypes = [P, P, I, P, I]
lib.leaves.restype = I
n = 0
cuts = []
for i in ids:
    v = len(grids[i][0])
    cuts.append(slice(n, n + v))
    n += v
baseline = [
    r
    for r in csv.DictReader(open(src / "blade_contacts.csv"))
    if r["version"] == "after"
]


def check(t):
    xyz = arr[0].astype(float)
    for k, w in enumerate(coeff[t]):
        if w != 0:
            xyz += w * arr[k + 3]
    ref = [
        x + a * (y - x) + b * (z - x) for (x, y, z), (a, b) in zip(grids, weights[t])
    ]
    lengths = []
    pinned = 0
    span = 0
    for j, (i, cut, T) in enumerate(zip(ids, cuts, mat[t])):
        a, b = weights[t, i]
        local = xyz[cut]
        local += a * arr[1, cut] + b * arr[2, cut]
        w = widths[j * 11]
        old = ref[i].reshape(11, -1, w, 3)
        new = local.reshape(old.shape)
        pinned = max(pinned, np.max(abs(new[:, 0] - old[:, 0])))

        def length(v):
            return np.linalg.norm(np.diff(v[:, :, w // 2], axis=1), axis=-1).sum(1)

        lengths.append(abs(length(new) / length(old) - 1) * 100)
        local[:] = local @ T[:3, :3].T + T[:3, 3]
    c = lib.leaves(
        xyz.ctypes.data, widths.ctypes.data, len(widths), out.ctypes.data, len(out)
    )
    assert c >= 0 and pinned < 1.0e-6
    np.save(p / f"pairs-{t + 1}.npy", out[:c])
    lengths = np.concatenate(lengths)
    return [
        t + 1,
        baseline[t]["blade_pairs"],
        c,
        len(np.unique(out[:c])),
        int((out[:c, 0] // 11 == out[:c, 1] // 11).sum()),
        pinned * 1000,
        np.mean(lengths),
        np.percentile(lengths, 99),
        np.max(lengths),
    ]


if __name__ == "__main__":
    batch = int(sys.argv[1])
    step = int(sys.argv[2])
    with open(p / f"batch-{batch}.csv", "w", newline="") as f:
        wr = csv.writer(f)
        for t in range(batch, 145, step):
            r = check(t)
            wr.writerow(r)
            f.flush()
            if t % 12 < step:
                print(r, flush=True)
