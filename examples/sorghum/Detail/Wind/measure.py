import bpy, numpy as np, csv, sys
from pathlib import Path
from mathutils import Quaternion, Vector

p = Path(__file__).resolve().parent
src = p.parent / "Contacts/Fitted"
rows = list(csv.DictReader(open(src / "index.csv")))
u = np.load(p / "response.npy")
frames = np.load(src / "frames.npz")
base = frames["world"]
for which, path in [
    ("before", src / "Sorghum fitted.blend"),
    ("after", p / "Sorghum wind.blend"),
]:
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    s = next(x for x in bpy.data.scenes if x.name.startswith("02"))
    bpy.context.window.scene = s
    world = []
    obs = [s.objects[r["object"]] for r in rows]
    plants = sorted(
        [o for o in s.objects if o.get("class") in ["sorghum", "tiller"]],
        key=lambda o: o.name,
    )
    models = sorted(set(o.data.name for o in plants))
    keys = [bpy.data.meshes[m].shape_keys.key_blocks for m in models]
    if which == "before":
        grids = {}
        for i, blocks in enumerate(keys):
            v = []
            for key in blocks:
                a = np.empty(len(key.data) * 3, "f")
                key.data.foreach_get("co", a)
                a = a.reshape(-1, 3)
                v.append(a[2031:3802] if len(a) == 4561 else a[-715:])
            grids[str(i)] = np.array(v)
        np.savez(p / "grids.npz", **grids)
        with open(p / "plants.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["object", "mesh", "class"])
            w.writerows(
                [[o.name, models.index(o.data.name), o["class"]] for o in plants]
            )
    matrices = []
    weights = []
    err = 0
    for frame in range(1, 146):
        s.frame_set(frame)
        if which == "after":
            a = np.array([np.asarray(o.matrix_world) for o in obs], float)
            world.append(a)
            t = frame - 1
            for i in np.flatnonzero(np.linalg.norm(u[t], axis=1) > 1e-9):
                v = Vector(u[t, i])
                rot = Quaternion(v.normalized(), v.length).to_matrix()
                err = max(
                    err, np.max(abs(np.array(rot) @ base[t, i, :3, :3] - a[i, :3, :3]))
                )
        if 1 <= frame <= 145:
            matrices.append(np.array([np.asarray(o.matrix_world) for o in plants]))
            weights.append([[b[1].value, b[2].value] for b in keys])
    print(which, err, flush=True)
    np.savez(p / (which + ".npz"), mat=matrices, weights=weights)
    if which == "after":
        np.savez(p / "frames.npz", world=world, local=frames["local"])
        assert err < 1e-5
