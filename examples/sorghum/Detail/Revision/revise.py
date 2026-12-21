from pathlib import Path
import bpy, sys, math, json, gzip, numpy as np
from mathutils import Vector, Quaternion

p = Path(__file__).resolve().parent
sys.path.insert(0, str(p))
import branches as P

bpy.ops.wm.open_mainfile(
    filepath=str(p.parent / "Sorghum detailed.blend"), load_ui=False, use_scripts=False
)
D = bpy.data
full = next(s for s in D.scenes if s.name.startswith("02"))
bpy.context.window.scene = full
full.frame_set(1)
with gzip.open(p.parent / "geometry.json.gz", "rt") as f:
    data = json.load(f)
P.prepare(D.meshes["G06 | panicle tier 2"])
for plot in "G10 G13 G16 G22 G26 G28 G30 G32".split():
    r = data[plot]["profile"]
    for j in range(4):
        name = f"{plot} | panicle tier {j + 1}"
        old = D.meshes[name]
        new = P.build(r, j)
        old.user_remap(new)
        D.meshes.remove(old)
        new.name = name
    data[plot]["tiers"] = [P.traces[plot, j] for j in range(4)]
Z = Vector((0, 0, 1))
parents = {
    o.parent
    for o in full.objects
    if o.get("organ") == "panicle" and o.get("parent_plant_id", "").startswith("G06_")
}
for ob in parents:
    heads = sorted(
        [o for o in ob.children if o.get("organ") == "panicle"], key=lambda o: o["tier"]
    )
    assert len(heads) == 4
    start = heads[0].location.copy()
    for c, delta in zip(heads, [4, 17, 26, 31]):
        v = c.rotation_quaternion @ Z
        turn = min(math.radians(delta), math.radians(174) - v.angle(Z))
        c.location = start
        c.rotation_quaternion = (
            Quaternion(Z.cross(v).normalized(), turn) @ c.rotation_quaternion
        )
        start = start + (c.rotation_quaternion @ Z) * (0.29 * c.scale.z / 4)
    ob["revision"] = (
        "Distal axis bend adjusted, original head_bend_deg retained as input"
    )
bpy.context.view_layer.update()
main = {o["plant_id"]: o for o in parents if o.get("class") == "sorghum"}
assert len(main) == 32
data["G06"]["matrices"] = [
    [
        np.array(c.matrix_world).tolist()
        for c in sorted(
            [o for o in main[pid].children if o.get("organ") == "panicle"],
            key=lambda o: o["tier"],
        )
    ]
    for pid in data["G06"]["ids"]
]
with gzip.open(p / "geometry.json.gz", "wt", compresslevel=2) as f:
    json.dump(data, f, separators=(",", ":"))
bpy.context.window.scene = next(s for s in D.scenes if s.name.startswith("01"))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(p / "Sorghum revised.blend"), compress=True)
