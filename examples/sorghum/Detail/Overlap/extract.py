from pathlib import Path
import bpy, numpy as np, gzip, json

p = Path(__file__).resolve().parent
for version, folder, name in [
    ("original", p.parent, "Sorghum detailed.blend"),
    ("revised", p.parent / "Revision", "Sorghum revised.blend"),
]:
    bpy.ops.wm.open_mainfile(
        filepath=str(folder / name), load_ui=False, use_scripts=False
    )
    s = next(s for s in bpy.data.scenes if s.name.startswith("02"))
    bpy.context.window.scene = s
    s.frame_set(1)
    bpy.context.view_layer.update()
    obs = {
        o["plant_id"]: o
        for o in s.objects
        if o.get("class") == "sorghum" and o.get("plant_id")
    }
    data = json.load(gzip.open(folder / "geometry.json.gz"))
    out = {}
    for key, d in data.items():
        mats = []
        for pid in d["ids"]:
            parts = sorted(
                [c for c in obs[pid].children if c.get("organ") == "panicle"],
                key=lambda c: c["tier"],
            )
            assert [c.data.name for c in parts] == [
                f"{key} | panicle tier {i}" for i in range(1, 5)
            ]
            mats.append([np.array(o.matrix_world) for o in parts])
        assert np.allclose(mats, d["matrices"], atol=1e-5)
        out[key] = np.array(mats)
        for i, c in enumerate(parts):
            mesh = c.data
            v = np.empty(3 * len(mesh.vertices), "f")
            mesh.vertices.foreach_get("co", v)
            n = np.empty(len(mesh.polygons), "i")
            mesh.polygons.foreach_get("loop_total", n)
            ix = np.array(
                [mesh.polygons[int(j)].vertices[0] for j in np.flatnonzero(n == 9)]
            )
            assert len(ix) == mesh["kernel_count"] == len(d["tiers"][i]["grains"])
            units = v.reshape(-1, 3)[ix[:, None] - 45 + np.arange(54)]
            knots = np.array(d["tiers"][i]["grains"])[:, :3]
            assert np.max(abs(units[:, :9].mean(1) - knots)) < 1e-6
            out[key + str(i)] = units
            out[key + "rac" + str(i)] = np.repeat(
                np.arange(len(d["tiers"][i]["racemes"])),
                [len(r) for r in d["tiers"][i]["racemes"]],
            )
    np.savez(p / (version + ".npz"), **out)
    print(version, len(obs), flush=True)
