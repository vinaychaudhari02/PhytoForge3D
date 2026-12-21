from pathlib import Path

root = Path(__file__).resolve().parents[1]
output = root / "Rebuilt"
output.mkdir(exist_ok=True)
import bpy, csv, collections, math
from mathutils import Vector

a = bpy.context.scene
s = next(sc for sc in bpy.data.scenes if sc.name.startswith("02"))
print("Opens on", a.name, a.camera.name, len(a.objects))
print(
    "viewport",
    [
        (
            v.spaces.active.region_3d.view_perspective,
            v.spaces.active.camera.name if v.spaces.active.camera else "-",
        )
        for v in bpy.context.screen.areas
        if v.type == "VIEW_3D"
    ],
)
plants = {o["plant_id"]: o for o in s.objects if o.get("class") == "sorghum"}
rows = list(
    csv.DictReader(bpy.data.texts["Panicle designs.csv"].as_string().splitlines())
)
assert len(rows) == len({r["plant_id"] for r in rows}) == len(plants) == 1056 and all(
    abs(plants[r["plant_id"]]["head_length_cm"] - float(r["proposed_length_cm"]))
    < 0.0001
    for r in rows
)
tillers = [o for o in s.objects if o.get("class") == "tiller"]
assert len(tillers) == 1699
heads = collections.defaultdict(list)
for o in s.objects:
    if o.get("organ") == "panicle":
        assert o.parent and o.pass_index == o.parent.pass_index
        heads[o.parent].append(o)
assert len(heads) == 1056 + sum(int(t["headed_tillers"]) for t in rows)
assert all(len(v) == 4 for v in heads.values())
print(
    "heads",
    len(heads),
    "plots",
    len(set(o["plot"] for o in plants.values())),
    "images",
    [(i.name, bool(i.packed_file)) for i in bpy.data.images],
)
print("leaf shape keys", len(bpy.data.shape_keys))
bpy.context.window.scene = s
for f in [1, 40, 84, 145]:
    s.frame_set(f)
    roots = {p: o.matrix_world.translation.copy() for p, o in plants.items()}
    tips = {p: heads[o][3].matrix_world.translation.copy() for p, o in plants.items()}
    if f == 1:
        initial = roots
        rest = tips
    drift = max((initial[p] - roots[p]).length for p in roots)
    motion = [(tips[p] - rest[p]).length for p in tips]
    print(
        "Frame",
        f,
        "roots",
        drift,
        "motion",
        max(motion),
        "moving",
        sum(x > 0.0001 for x in motion),
    )
    assert drift < 0.00001
    if f == 145:
        assert max(motion) < 0.00001
    for parent, parts in heads.items():
        parts.sort(key=lambda x: x["tier"])
        end = 1751 if parent.get("class") == "sorghum" else 706
        origin = sum((v.co for v in parent.data.vertices[end - 9 : end]), Vector()) / 9
        assert (
            parent.matrix_world @ origin - parts[0].matrix_world.translation
        ).length < 0.00001
        for m, n in zip(parts, parts[1:]):
            h = m.data.vertices[9].co.z - 0.0004
            assert (
                m.matrix_world @ Vector((0, 0, h)) - n.matrix_world.translation
            ).length < 0.00002
print("Verified all panicle joints")
bpy.context.window.scene = a
