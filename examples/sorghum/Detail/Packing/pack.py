from pathlib import Path
import numpy as np, ctypes as ct
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

p = Path(__file__).resolve().parent
lib = ct.CDLL(str(p / "solve.dylib")).solve
I, P = ct.c_int, ct.c_void_p
lib.argtypes = [I, I, P, P, P, P, I, P, P, P]
lib.restype = None
d = np.load(p.parent / "Overlap/revised.npz")
out = {}
for j in range(1, 34):
    key = f"G{j:02}"
    parts = [d[key + str(i)].astype(float) * 1000 for i in range(4)]
    v = np.concatenate(parts)
    a = v[:, :9].mean(1)
    # Guard against float rounding by slightly expanding only the test volumes.
    v = v + 0.003 * (v - v.mean(1, keepdims=True))
    radius = np.linalg.norm(v - a[:, None], axis=2).max(1)
    tier = np.repeat(np.arange(4), list(map(len, parts)))
    frames = d[key].astype(float)
    frames[:, :, :3, 3] *= 1000
    rel = np.linalg.inv(frames)[:, :, None] @ frames[:, None, :]
    maps = np.ascontiguousarray(
        np.concatenate([rel[:, :, :, :3, :3], rel[:, :, :, :3, 3, None]], axis=4)
        .swapaxes(-1, -2)
        .reshape(-1, 4, 3)
    )
    maps[:, :3] = maps[:, :3].transpose(0, 2, 1).copy()
    links = []
    for idx in range(-1, 32):
        if idx < 0:
            w, r = a, radius
        else:
            mat = frames[idx]
            w = (mat[tier, :3, :3] @ a[:, :, None])[:, :, 0] + mat[tier, :3, 3]
            r = radius * np.linalg.svd(mat[:, :3, :3], compute_uv=False)[tier, 0]
        i, h = cKDTree(w).query_pairs(2 * r.max(), output_type="ndarray").T
        keep = (tier[i] == tier[h]) == (idx < 0)
        i, h = i[keep], h[keep]
        keep = np.linalg.norm(w[i] - w[h], axis=1) <= r[i] + r[h]
        i, h = i[keep], h[keep]
        links.append(
            np.stack(
                [
                    i,
                    h,
                    idx * 16 + tier[i] * 4 + tier[h],
                    idx * 16 + tier[h] * 4 + tier[i],
                ],
                axis=1,
            )
        )
    links = np.ascontiguousarray(np.concatenate(links), np.int32)

    def unit(z):
        return z / np.linalg.norm(z, axis=1)[:, None]

    axis = unit(v[:, -9:].mean(1) - a)
    u = unit(np.cross(axis, v[:, 0] - a))
    b = np.cross(axis, u)
    rot = [np.tile(np.eye(3), (len(a), 1, 1))]
    for angle, m in [(8, 6), (16, 9), (26, 12), (36, 15), (46, 18)]:
        for t in np.arange(m) * 2 * np.pi / m + angle:
            rot.append(
                Rotation.from_rotvec(
                    (u * np.cos(t) + b * np.sin(t)) * np.deg2rad(angle)
                ).as_matrix()
            )
    rot = np.ascontiguousarray(np.stack(rot, axis=1))
    pose = np.zeros(len(a), np.int32)
    stats = np.zeros(3, np.int32)
    assert all(
        x.dtype == np.float64 and x.flags.c_contiguous for x in (v, a, rot, maps)
    )
    assert np.allclose(maps[:, :3], rel[:, :, :, :3, :3].reshape(-1, 3, 3))
    lib(
        len(a),
        len(rot[0]),
        v.ctypes.data,
        a.ctypes.data,
        rot.ctypes.data,
        maps.ctypes.data,
        len(links),
        links.ctypes.data,
        pose.ctypes.data,
        stats.ctypes.data,
    )
    assert stats[2] == 0
    out[key + "stats"] = stats
    out[key + "rot"] = rot[np.arange(len(v)), pose.clip(min=0)]
    out[key + "pose"] = pose
    print(key, len(v), stats, (pose > 0).sum(), (pose < 0).sum(), flush=True)
    np.savez(p / "plan.npz", **out)
