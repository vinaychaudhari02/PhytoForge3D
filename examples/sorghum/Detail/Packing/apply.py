import bpy, numpy as np, json, gzip
from pathlib import Path

p = Path(__file__).resolve().parent
base = p.parent / "Revision"
bpy.ops.wm.open_mainfile(
    filepath=str(base / "Sorghum revised.blend"), load_ui=False, use_scripts=False
)
plan = np.load(p / "plan.npz")
data = json.load(gzip.open(base / "geometry.json.gz"))


def arr(seq, prop, cols=1, dtype=np.int32):
    a = np.empty(len(seq) * cols, dtype)
    seq.foreach_get(prop, a)
    return a


for key, d in data.items():
    pose = plan[key + "pose"]
    rot = plan[key + "rot"]
    offset = 0
    for tier, t in enumerate(d["tiers"]):
        m = bpy.data.meshes[f"{key} | panicle tier {tier + 1}"]
        xyz = arr(m.vertices, "co", 3, np.float32).reshape(-1, 3)
        n = arr(m.polygons, "loop_total")
        colors = arr(m.polygons, "material_index")
        lv = arr(m.loops, "vertex_index")
        starts = np.cumsum(n) - n
        caps = np.flatnonzero(n == 9)
        bases = lv[starts[caps]] - 45
        assert len(bases) == m["kernel_count"] == len(t["grains"])
        # 54 ring vertices + 24 glume vertices. The next tube is an awn if it uses a glume material.
        after = caps + 13
        assert np.all(lv[starts[after]] == bases + 78)
        awn = colors[after] != 1
        assert all(
            m.materials[i].name.startswith("Glume")
            for i in np.unique(colors[after[awn]])
        )
        keep = np.ones(len(xyz), bool)
        grains = []
        rac = []
        unit = None
        racids = np.repeat(np.arange(len(t["racemes"])), [len(v) for v in t["racemes"]])
        for i, b in enumerate(bases):
            s = slice(b, b + 78 + 6 * int(awn[i]))
            if pose[offset + i] < 0:
                keep[s] = False
                continue
            g = np.array(t["grains"][i])
            R = rot[offset + i]
            xyz[s] = (xyz[s] - g[:3]) @ R.T + g[:3]
            g[3:6] = R @ g[3:6]
            if unit is None:
                unit = xyz[b : b + 78].tolist()
            grains.append(g.tolist())
            rac.append(int(racids[i]))
        offset += len(bases)
        t.update(grains=grains, unit=unit, grain_raceme=rac)
        loops = keep[lv]
        faces = loops[starts]
        assert np.array_equal(loops, np.repeat(faces, n))
        remap = np.cumsum(keep, dtype="i") - 1
        indices = remap[lv[loops]]
        index_starts = np.cumsum(n[faces], dtype="i") - n[faces]
        m.clear_geometry()
        m.vertices.add(int(keep.sum()))
        m.vertices.foreach_set("co", xyz[keep].ravel())
        m.loops.add(len(indices))
        m.loops.foreach_set("vertex_index", indices)
        m.polygons.add(len(index_starts))
        m.polygons.foreach_set("loop_start", index_starts)
        m.polygons.foreach_set("material_index", colors[faces])
        m.polygons.foreach_set("use_smooth", np.ones(len(index_starts), bool))
        m.update(calc_edges=True)
        m["kernel_count"] = len(grains)
        assert not m.validate()
    assert offset == len(pose)
    print(key, offset, int((pose >= 0).sum()), flush=True)
with gzip.open(p / "geometry.json.gz", "wt", compresslevel=2) as f:
    json.dump(data, f, separators=(",", ":"))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(p / "Sorghum packed.blend"), compress=True)
