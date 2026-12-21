from pathlib import Path
import bpy, numpy as np, json, gzip, csv

p = Path(__file__).resolve().parent / "Fitted"
folder = p.parent.parent / "Packing"
bpy.ops.wm.open_mainfile(
    filepath=str(p / "Sorghum fitted.blend"), load_ui=False, use_scripts=False
)
s = next(x for x in bpy.data.scenes if x.name.startswith("02"))
bpy.context.window.scene = s
s.frame_set(1)
bpy.context.view_layer.update()
data = json.load(gzip.open(folder / "geometry.json.gz"))
groups = {}
for ob in s.objects:
    if ob.get("organ") == "panicle":
        assert (
            not ob.modifiers
            and not ob.data.shape_keys
            and not ob.animation_data
            and not ob.constraints
        )
        groups.setdefault(ob.parent, []).append(ob)
parents = sorted(
    groups,
    key=lambda x: (groups[x][0]["parent_plant_id"], groups[x][0]["is_tiller"], x.name),
)
heads = [sorted(groups[o], key=lambda x: x["tier"]) for o in parents]
print("Heads", len(heads), s.frame_start, s.frame_end, flush=True)
assert all(len(g) == 4 for g in heads)
info = []
for o, g in zip(parents, heads):
    key = g[0]["parent_plant_id"][:3]
    assert [c.data.name for c in g] == [
        f"{key} | panicle tier {i}" for i in range(1, 5)
    ]
    info.append([key, g[0]["parent_plant_id"], int(g[0]["is_tiller"]), o.name])
with open(p / "index.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["plot", "parent_plant", "tiller", "object"])
    w.writerows(info)


def arr(seq, prop, n, dtype="i"):
    a = np.empty(len(seq) * n, dtype)
    seq.foreach_get(prop, a)
    return a.reshape(-1, n) if n > 1 else a


out = {}
for key, d in data.items():
    for j, t in enumerate(d["tiers"]):
        m = bpy.data.meshes[f"{key} | panicle tier {j + 1}"]
        v = arr(m.vertices, "co", 3, "f")
        sizes = arr(m.polygons, "loop_total", 1)
        starts = arr(m.polygons, "loop_start", 1)
        lv = arr(m.loops, "vertex_index", 1)
        caps = np.flatnonzero(sizes == 9)
        assert len(caps) == len(t["grains"])
        start = lv[starts[caps]] - 45
        unit = v[start[:, None] + np.arange(78)]
        assert np.allclose(unit[:, :9].mean(1), np.array(t["grains"])[:, :3], atol=1e-6)
        # Five-sided tubes begin each ring interval with four consecutive quads and one wrap.
        quads = lv[starts[sizes == 4, None] + np.arange(4)]
        five = quads[quads[:, 3] - quads[:, 0] == 5]
        a = five[::5, 0]
        assert len(a) * 5 == len(five)
        refs = []
        tags = []
        for label in ["branches", "stalks", "racemes"]:
            for i, line in enumerate(t[label]):
                for k in range(len(line) - 1):
                    refs.append(line[k : k + 2])
                    tags.append([["branches", "stalks", "racemes"].index(label), i, k])
        assert len(a) == len(refs), (key, len(a), len(refs))
        tube = v[a[:, None] + np.arange(10)]
        mids = tube.reshape(-1, 2, 5, 3).mean(2)
        # Sort by both endpoints via nearest neighbour in Blender's KD tree.
        from mathutils.kdtree import KDTree

        tree = KDTree(len(mids))
        for i, q in enumerate(mids):
            tree.insert(tuple(q.mean(0)), i)
        tree.balance()
        indices = [tree.find(tuple(q.mean(0)))[1] for q in np.array(refs)]
        assert np.allclose(mids[indices], refs, atol=1e-6)
        pre = key + str(j)
        out[pre + "unit"] = unit
        out[pre + "tube"] = tube[indices]
        out[pre + "tags"] = np.array(tags)
        out[pre + "rac"] = np.array(t["grain_raceme"])
        out[pre + "axis"] = v[:18]
        assert np.allclose(v[:9].mean(0), [0, 0, -0.001], atol=1e-6)
np.savez(p / "parts.npz", **out)
print("Exported", flush=True)
frames = []
base = None
for fr in range(s.frame_start, s.frame_end + 1):
    s.frame_set(fr)
    if fr == 1:
        matrices = np.array([[np.asarray(c.matrix_world) for c in g] for g in heads])
        local = np.array([[np.asarray(c.matrix_local) for c in g] for g in heads])
    world = np.array([np.asarray(o.matrix_world) for o in parents], dtype=float)
    frames.append(world)
    if fr in [1, 37, 73, 109, 145]:
        actual = np.array([[np.asarray(c.matrix_world) for c in g] for g in heads])
        assert np.max(abs(world[:, None] @ local - actual)) < 1e-5
    if fr % 30 == 0:
        print(fr, flush=True)
np.savez(p / "frames.npz", world=np.array(frames), local=local, matrices=matrices)
