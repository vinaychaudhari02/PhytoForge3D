from pathlib import Path
import numpy as np, csv
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.transform import Rotation

p = Path(__file__).resolve().parent
base = p.parent / "Contacts/Fitted"
index = list(csv.DictReader(open(base / "index.csv")))
d = np.load(base / "parts.npz")
f = np.load(base / "frames.npz")
w = f["world"]
m = f["local"].astype(float)
N = len(index)
root = w[0, :, :3, 3]
assert np.max(abs(w[:, :, :3, 3] - root)) < 1e-6
W = w[:, :, :3, :3]


# Convex envelopes from actual kernel vertices. Reduce each shared section before combining.
def hull(v):
    return v[ConvexHull(v).vertices]


parts = {
    k: [
        hull(d[k + str(i) + "unit"][:, :54].astype(float).reshape(-1, 3))
        for i in range(4)
    ]
    for k in sorted(set(x["plot"] for x in index))
}
body = [
    hull(
        np.concatenate(
            [a @ M[:3, :3].T + M[:3, 3] for a, M in zip(parts[r["plot"]], m[i])]
        )
    )
    for i, r in enumerate(index)
]
centers = np.array([(v.max(0) + v.min(0)) / 2 for v in body])
c = (W @ centers[None, :, :, None])[..., 0] + root
A = W.mean(0)
C = c.mean(0)
ext = np.array(
    [np.max(abs((v - centers[i]) @ A[i].T), axis=0) for i, v in enumerate(body)]
) + np.max(abs(c - C), axis=0)
i, j = (
    cKDTree(C)
    .query_pairs(2 * np.linalg.norm(ext, axis=1).max() + 0.30, output_type="ndarray")
    .T
)
keep = (np.abs(C[i] - C[j]) < (ext[i] + ext[j] + 0.22)).all(1)
i, j = i[keep], j[keep]
print(len(i), "potential neighbours", flush=True)
# Choose a stable separating direction from a spherical grid, favouring efficient lateral motion.
z = np.linspace(-1, 1, 242)
angle = np.arange(len(z)) * 2.39996323
normals = np.column_stack(
    [np.sqrt(1 - z * z) * np.cos(angle), np.sqrt(1 - z * z) * np.sin(angle), z]
)
normals = np.vstack([normals, -normals, np.eye(3), -np.eye(3)])
used = np.unique(np.r_[i, j])
support = {l: (body[l] @ A[l].T @ normals.T).max(0) for l in used}
negative = {l: (body[l] @ A[l].T @ normals.T).min(0) for l in used}
gaps = np.array(
    [negative[y] - support[x] + normals @ (root[y] - root[x]) for x, y in zip(i, j)]
)
score = gaps / np.where(
    gaps < 0, np.maximum(np.linalg.norm(normals[:, :2], axis=1), 0.035), 1.0
)
best = score.argmax(1)
gap = gaps[np.arange(len(i)), best]
n = normals[best]
# Keep additional neighbours near the contact zone to prevent secondary contacts.
moving = np.max(abs(((c[:, j] - c[:, i]) - (C[j] - C[i])) * n).sum(2), axis=0)
active = gap - moving < 0.012
for _ in range(3):
    ids = np.unique(np.r_[i[active], j[active]])
    active |= (np.isin(i, ids) | np.isin(j, ids)) & (gap - moving < 0.155)
i, j, n = i[active], j[active], n[active]
print(len(i), "constraints", flush=True)
print("baseline", np.min(gap), np.max(moving), flush=True)


# Rotation vectors about horizontal axes. Unit inverse angular inertia for each stem.
def support_points(rot):
    def side(indices, direction):
        out = np.empty((len(indices), 3))
        for l in np.unique(indices):
            where = np.flatnonzero(indices == l)
            a = body[l] @ rot[l].T
            out[where] = a[(a @ direction[where].T).argmax(0)]
        return out

    return side(i, n), side(j, -n)


from scipy.ndimage import gaussian_filter1d


def rotation(u):
    return (
        Rotation.from_rotvec(u.reshape(-1, 3)).as_matrix().reshape(*u.shape[:-1], 3, 3)
    )


def support_all(rot, indices, direction):
    out = np.empty((len(w), len(indices), 3))
    for l in np.unique(indices):
        idx = np.flatnonzero(indices == l)
        vec = direction[idx] @ rot[:, l]
        pick = (vec @ body[l].T).argmax(2)
        out[:, idx] = body[l][pick] @ rot[:, l].transpose(0, 2, 1)
    return out


def project(u, margin):
    rot = rotation(u) @ W
    a = support_all(rot, i, n)
    b = support_all(rot, j, -n)
    penetration = margin - ((b - a + root[j] - root[i]) * n).sum(2)
    ia = np.cross(a, n)
    ib = np.cross(b, n)
    ia[:, :, 2] = 0
    ib[:, :, 2] = 0
    factor = np.maximum(0, penetration) / np.maximum((ia * ia + ib * ib).sum(2), 0.02)
    shift = np.zeros_like(u)
    for q in np.flatnonzero(factor.max(0) > 0):
        shift[:, i[q]] -= ia[:, q] * factor[:, q, None]
        shift[:, j[q]] += ib[:, q] * factor[:, q, None]
    return u + shift * 0.83, penetration.max()


# Smooth spring-like return to the wind trajectory between projections.
u = np.zeros((len(w), N, 3))
for step in range(14):
    if step < 9:
        u = gaussian_filter1d(u * 0.94, 1.4, axis=0, mode="nearest")
    u, err = project(u, 0.002)
    print(step, err, np.degrees(np.linalg.norm(u, axis=2)).max(), flush=True)
    if step > 8 and err < 0.0001:
        break
np.save(p / "response.npy", u)
print(
    "changed",
    sum(np.linalg.norm(u, axis=2).max(0) > 1e-8),
    "peak step",
    np.rad2deg(np.linalg.norm(np.diff(u, axis=0), axis=2)).max(),
)


# Dynamic deflection relative to the pre-existing gust response.
# Angular spring per unit inertia, semi-implicit time stepping and
# unilateral constraints linearized around the quasistatic fit above.
def spring_motion(static):
    dt = 1 / 96
    omega = (
        2
        * np.pi
        * np.clip((1.8 / np.maximum(C[:, 2], 0.4)) ** 0.62, 0.55, 1.65)[:, None]
    )
    damping = 0.33
    rot = rotation(static) @ W
    a = support_all(rot, i, n)
    b = support_all(rot, j, -n)
    ja = -np.cross(a, n)
    jb = np.cross(b, n)
    ja[:, :, 2] = 0
    jb[:, :, 2] = 0
    gap = ((b - a + root[j] - root[i]) * n).sum(2)
    rhs = 0.002 - gap + (ja * static[:, i] + jb * static[:, j]).sum(2)
    ix = np.where(gap.min(0) < 0.05)[0]
    first = i[ix]
    second = j[ix]
    state = static[0].copy()
    v = np.zeros_like(state)
    history = []
    for t in range(1, len(w)):
        for sub in range(1, 5):
            alpha = sub / 4

            def lerp(arr):
                return arr[t - 1, ix] * (1 - alpha) + arr[t, ix] * alpha

            left, right, target = lerp(ja), lerp(jb), lerp(rhs)
            inv = 1 / np.maximum((left * left + right * right).sum(1), 0.02)
            v -= dt * (omega**2 * state + 2 * damping * omega * v)
            prev = state
            state = state + dt * v
            for _ in range(9):
                missed = target - (left * state[first] + right * state[second]).sum(1)
                if missed.max() < 1e-6:
                    break
                lam = np.maximum(missed, 0) * inv * 0.83
                np.add.at(state, first, lam[:, None] * left)
                np.add.at(state, second, lam[:, None] * right)
            v = (state - prev) / dt
        history.append(state.copy())
    # Return to the same settled initial configuration over the last half-second.
    motion = np.concatenate([static[:1], history])
    fade = np.clip((np.arange(len(w)) - 132) / 12, 0, 1)[:, None, None]
    motion += fade**2 * (3 - 2 * fade) * (static - motion)
    for _ in range(6):
        motion, err = project(motion, 0.002)
        if err < 0.00002:
            break
    return motion


u = spring_motion(u)
print(
    "dynamic",
    np.rad2deg(np.linalg.norm(u, axis=2)).max(),
    np.rad2deg(np.linalg.norm(np.diff(u, axis=0), axis=2)).max(),
    flush=True,
)
np.save(p / "response.npy", u)
