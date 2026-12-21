"""Limit the equilibrium bend on any shoot with an internal contact in the first audit."""

from sample import *

mode = np.load(p / "modes.npy")
equilibrium = np.load(p / "equilibrium.npy")
gusts = [np.load(p / f"bend{i}.npy") for i in frames]
lib.leaves.argtypes = [P, P, I, P, I]
lib.leaves.restype = I
bad = set()
for f in range(1, 146):
    ij = np.load(p / f"pairs-{f}.npy")
    for a, b in ij[ij[:, 0] // 11 == ij[:, 1] // 11]:
        bad.add(a // 11)


def passes(j, response):
    m = ids[j]
    w = widths[11 * j : 11 * j + 11]
    x, y, z = [bend(a, response)[0] for a in grids[m]]
    offsets = []
    for g, fr in zip(gusts, frames):
        a, b = weights[fr - 1, m]
        r = x + a * (y - x) + b * (z - x)
        offsets.append(bend(r, g[j])[0] - r)
    out = np.empty((60, 2), np.int32)
    for (a, b), u in zip(weights[:, m], mode):
        q = np.ascontiguousarray(
            x + a * (y - x) + b * (z - x) + np.tensordot(u, offsets, axes=1)
        )
        if lib.leaves(q.ctypes.data, w.ctypes.data, 11, out.ctypes.data, 60):
            return False
    return True


changes = []
for j in sorted(bad):
    for factor in [0.95, 0.90, 0.85, 0.8, 0.7, 0.6, 0.5, 0.25, 0.0]:
        if passes(j, equilibrium[j] * factor):
            equilibrium[j] *= factor
            changes.append([rows[j]["object"], factor])
            break
    else:
        raise ValueError(j)
print(changes)
np.save(p / "guarded.npy", equilibrium)
with open(p / "adjustments.csv", "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["object", "scale"])
    wr.writerows(changes)
