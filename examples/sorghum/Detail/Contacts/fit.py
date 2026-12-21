from pathlib import Path
import numpy as np, bpy, csv, gzip, json
from mathutils import Matrix

p = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(
    filepath=str(p.parent / "Packing/Sorghum packed.blend"),
    load_ui=False,
    use_scripts=False,
)
scene = next(x for x in bpy.data.scenes if x.name.startswith("02"))
scene.frame_set(1)
idx = list(csv.DictReader(open(p / "index.csv")))
rows = list(csv.DictReader(open(p / "head_contacts.csv")))
assert [x["object"] for x in idx] == [x["object"] for x in rows]
local = np.load(p / "frames.npz")["local"].astype(float)
lengths = {
    k: float(x["profile"]["model_panicle_cm"]) / 400
    for k, x in json.load(gzip.open(p.parent / "Packing/geometry.json.gz")).items()
}


def norm(v):
    return np.linalg.norm(v, axis=-1)


def unit(v):
    return v / norm(v)[..., None]


z = unit(local[:, :, :3, 2])
x = unit(np.cross(z[:, 0], z[:, 3]))
basis = np.stack([x, np.cross(z[:, 0], x), z[:, 0]], axis=2)
size = norm(local[:, :, :3, 2]).sum(1)
report = []
for i, r in enumerate(idx):
    if not int(r["tiller"]) or not int(rows[i]["grain"]):
        continue
    key = r["plot"]
    h = lengths[key]
    pool = np.array(
        [
            j
            for j, s in enumerate(idx)
            if s["plot"] == key and s["tiller"] == "0" and rows[j]["grain"] == "0"
        ]
    )
    scale = size[i] / size[pool]
    rot = basis[i] @ basis[pool].transpose(0, 2, 1)
    candidate = (rot[:, None] @ local[pool, :, :3, :3]) * scale[:, None, None, None]
    delta = np.cumsum(candidate[:, :, :, 2] - local[i, :, :3, 2], axis=1) * h
    path_diff = np.mean(norm(delta) ** 2, axis=1)
    radius_diff = 0.05 * (
        norm(candidate.transpose(0, 1, 3, 2)[:, :, :2, :])
        - norm(local[i, :, :3, :2].transpose(0, 2, 1))
    )
    score = path_diff + np.mean(radius_diff**2, axis=(1, 2))
    best = np.argmin(score)
    j = pool[best]
    ob = scene.objects[r["object"]]
    parts = sorted(
        [c for c in ob.children if c.get("organ") == "panicle"], key=lambda c: c["tier"]
    )
    pos = local[i, 0, :3, 3].copy()
    for c, m in zip(parts, candidate[best]):
        assert np.max(abs(np.array(c.matrix_parent_inverse) - np.eye(4))) < 1e-6
        c.matrix_basis = Matrix.Translation(tuple(pos)) @ Matrix(m.tolist()).to_4x4()
        pos += m[:, 2] * h
    ob["packing_reference"] = idx[j]["parent_plant"]
    report.append(
        [
            r["object"],
            idx[j]["parent_plant"],
            round(1000 * norm(delta[best, -1]), 4),
            round(float(scale[best]), 6),
        ]
    )
with open(p / "Fitted/changes.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["tiller", "source", "local_tip_shift_mm", "scale"])
    w.writerows(report)
print(len(report), flush=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(
    filepath=str(p / "Fitted/Sorghum fitted.blend"), compress=True
)
