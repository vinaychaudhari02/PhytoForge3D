import bpy, numpy as np, csv
from pathlib import Path
from mathutils import Quaternion, Vector

p = Path(__file__).resolve().parent
src = p.parent / "Contacts/Fitted"
bpy.ops.wm.open_mainfile(
    filepath=str(src / "Sorghum fitted.blend"), load_ui=False, use_scripts=False
)
s = next(x for x in bpy.data.scenes if x.name.startswith("02"))
u = np.load(p / "response.npy")
rows = list(csv.DictReader(open(src / "index.csv")))
obs = [s.objects[r["object"]] for r in rows]
ix = {o: i for i, o in enumerate(obs)}
frames = np.load(src / "frames.npz")["world"]
active = set(np.flatnonzero(np.linalg.norm(u, axis=2).max(0) > 1e-9))
ids = sorted(
    active | {i for i, o in enumerate(obs) if o.parent and ix[o.parent] in active}
)
from mathutils import Matrix


def delta(t, i):
    v = Vector(u[t, i])
    return Quaternion(v.normalized(), v.length) if v.length else Quaternion()


for i in ids:
    o = obs[i]
    assert tuple(o.delta_rotation_euler) == (0.0, 0.0, 0.0)
    for t in range(len(u)):
        q = delta(t, i)
        if o.parent:
            j = ix[o.parent]
            parent = delta(t, j) @ Matrix(frames[t, j]).to_quaternion()
            q = parent.inverted() @ q @ delta(t, j).inverted() @ parent
        o.delta_rotation_euler = q.to_euler("XYZ")
        o.keyframe_insert(
            data_path="delta_rotation_euler", frame=t + 1, group="Head contact"
        )
    o["max_response_deg"] = float(np.rad2deg(np.linalg.norm(u[:, i], axis=1).max()))
s["head_response"] = (
    "Baked angular springs and envelope constraints, 96 Hz, damping 0.33, 2 mm target, uncalibrated"
)
for scene in bpy.data.scenes:
    scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(p / "Sorghum wind.blend"), compress=True)
