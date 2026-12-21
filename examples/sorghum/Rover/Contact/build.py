from pathlib import Path
import bpy, numpy as np, json, math
from mathutils import Vector, Matrix

p = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(
    filepath=str(p.parents[1] / "Detail/Leaves/Sorghum leaves.blend"),
    load_ui=False,
    use_scripts=False,
)
D = bpy.data
s = next(a for a in D.scenes if a.name.startswith("01"))
bpy.context.window.scene = s
s.frame_set(1)
data = json.load(open(p / "G06.json"))
motion = json.load(open(p / "motion.json"))
Q = np.array([x["q"] for x in motion])
groups = {}
for i, leaf in enumerate(data["leaves"]):
    if abs(Q[:, i]).max() > 0:
        groups.setdefault(leaf["name"], []).append((i, leaf["rank"]))


def coords(key):
    a = np.empty((len(key.data), 3), "f")
    key.data.foreach_get("co", a.ravel())
    return a.astype(float)


def bend(blade, q, rib=None):
    n, w, _ = blade.shape
    mid = blade[:, w // 2].copy()
    c = mid[0]
    v = Vector(q)
    for j in range(1, n):
        R = np.array(
            Matrix.Rotation(
                v.length * (1 - math.exp(-30 * j / (n - 1))), 3, v.normalized()
            )
        )
        c = c + R @ (mid[j] - mid[j - 1])
        blade[j] = (blade[j] - mid[j]) @ R.T + c
        if rib is not None:
            rib[j] = (rib[j] - mid[j]) @ R.T + c


# Separate animation actions so response keys cannot drive linked plants.
obs = {}
for name in groups:
    o = s.objects[name]
    o.data = o.data.copy()
    key = o.data.shape_keys
    ad = key.animation_data
    handle = ad.action_slot_handle
    ad.action = ad.action.copy()
    ad.action_slot_handle = handle
    obs[name] = (o, np.stack([coords(k) for k in key.key_blocks]))
states = {}
for t in range(145):
    s.frame_set(t + 1)
    for name, (o, xyz) in obs.items():
        b = o.data.shape_keys.key_blocks
        w = np.array([key.value for key in b])[1:]
        v = xyz[0] + np.tensordot(w, xyz[1:] - xyz[0], axes=1)
        states[name, t] = (v, np.array(o.matrix_world.to_quaternion().to_matrix()))
for name, (o, xyz) in obs.items():
    key = o.data.shape_keys
    ad = key.animation_data
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    for t in range(145):
        if max(np.linalg.norm(Q[t, i]) for i, l in groups[name]) < 1e-7:
            continue
        orig, R = states[name, t]
        v = orig.copy()
        for i, l in groups[name]:
            if np.linalg.norm(Q[t, i]) < 1e-8:
                continue
            if len(v) == 4561:
                bend(
                    v[2031:3802].reshape(11, 23, 7, 3)[l],
                    R.T @ Q[t, i],
                    v[3802:].reshape(11, 23, 3, 3)[l],
                )
            else:
                bend(v[-715:].reshape(11, 13, 5, 3)[l], R.T @ Q[t, i])
        k = o.shape_key_add(name=f"Rover {t + 1:03}", from_mix=False)
        k.data.foreach_set("co", (xyz[0] + v - orig).astype("f").ravel())
        curve = bag.fcurves.new(data_path=k.path_from_id("value"), index=0)
        curve.keyframe_points.add(3)
        curve.keyframe_points.foreach_set(
            "co", np.array([t, 0, t + 1, 1, t + 2, 0], dtype="f")
        )
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
        curve.update()
print("Animated shoots", len(obs), flush=True)
s.frame_set(1)
coll = D.collections.new("Rover | central pass")
for scene in D.scenes:
    if scene.name.startswith(("01", "02")):
        scene.collection.children.link(coll)


def mat(name, c, metal=0, rough=0.48):
    m = D.materials.new(name)
    m.diffuse_color = (*c, 1)
    m.use_nodes = True
    sh = m.node_tree.nodes.get("Principled BSDF")
    sh.inputs["Base Color"].default_value = (*c, 1)
    sh.inputs["Metallic"].default_value = metal
    sh.inputs["Roughness"].default_value = rough
    return m


rub = mat("Tyre graphite", (0.012, 0.016, 0.019))
orange = mat("Ochre enamel", (0.95, 0.295, 0.026), 0.22, 0.28)
alloy = mat("Machined alloy", (0.28, 0.33, 0.35), 0.7, 0.25)
dark = mat("Basalt shell", (0.047, 0.072, 0.085), 0.35)
glass = mat("Camera glass", (0.009, 0.062, 0.093), 0.75, 0.12)


def empty(n, parent=None):
    o = D.objects.new(n, None)
    coll.objects.link(o)
    o.parent = parent
    o.empty_display_size = 0.1
    return o


rover = empty("Rover | prescribed track")


def part(n, pos, size, m, b=0.0, parent=rover, cyl=False):
    if cyl:
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1, depth=2)
    else:
        bpy.ops.mesh.primitive_cube_add()
    o = bpy.context.object
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    o.name = n
    o.data.transform(Matrix.Diagonal((*[v / 2 for v in size], 1)))
    o.parent = parent
    o.location = pos
    o.data.materials.append(m)
    if b:
        mod = o.modifiers.new("Fillet", "BEVEL")
        mod.width = b
        mod.segments = 4
    return o


part("Lower tub", (0, 0, 0.169), (0.258, 0.42, 0.126), dark, 0.038)
part("Battery", (0, 0, 0.275), (0.318, 0.452, 0.144), orange, 0.042)
part("Seal", (0, 0, 0.342), (0.315, 0.451, 0.02), rub, 0.008)
part("Top cover", (0, 0, 0.387), (0.31, 0.455, 0.082), orange, 0.036)
part("Equipment deck", (0, 0, 0.432), (0.222, 0.35, 0.018), dark, 0.008)
for j in range(7):
    part(
        "Cooling rib", (0, -0.14 + 0.023 * j, 0.446), (0.17, 0.01, 0.017), alloy, 0.004
    )
for side in (-1, 1):
    part("Guard rail", (0, 0.249 * side, 0.235), (0.235, 0.028, 0.048), dark, 0.012)
    for k in (-1, 1):
        hub = empty("Drive axle", rover)
        hub.location = (side * 0.139, k * 0.144, 0.109)
        for n, diam, wid, m, off in [
            ("Tyre", 0.2, 0.066, rub, 0),
            ("Rim", 0.143, 0.071, alloy, 0),
            ("Hub cap", 0.095, 0.074, dark, 0),
            ("Axle", 0.04, 0.078, orange, 0),
        ]:
            o = part(n, (off, 0, 0), (diam, diam, wid), m, 0.005, hub, True)
            o.rotation_euler.y = math.pi / 2
        for l in range(24):
            a = math.tau * l / 24
            o = part(
                "Tread",
                (0, 0.103 * math.sin(a), 0.103 * math.cos(a)),
                (0.065, 0.018, 0.012),
                rub,
                0.003,
                hub,
            )
            o.rotation_euler.x = -a
        for t, r in enumerate(motion):
            hub.rotation_euler.x = -(r["car"][1] - motion[0]["car"][1]) / 0.109
            hub.keyframe_insert("rotation_euler", index=0, frame=t + 1)
part("Mast", (0, 0.12, 0.5), (0.034, 0.034, 0.13), alloy, 0.004, rover, True)
part("Vision pod", (0, 0.12, 0.57), (0.056, 0.041, 0.042), dark, 0.008)
o = part("Lens", (0, 0.142, 0.57), (0.029, 0.029, 0.014), glass, 0.002, rover, True)
o.rotation_euler.x = math.pi / 2
cam = D.objects.new("Rover | onboard RGB", D.cameras.new("Row RGB"))
coll.objects.link(cam)
cam.parent = rover
cam.location = (0, 0.152, 0.57)
cam.data.lens = 18
cam.data.clip_start = 0.01
cam.rotation_euler = Vector((0, 1, -0.16)).to_track_quat("-Z", "Y").to_euler()
follow = D.objects.new("Rover | follow", D.cameras.new("Follow"))
coll.objects.link(follow)
follow.parent = rover
follow.location = (0.12, -0.92, 0.83)
follow.data.lens = 23
follow.data.clip_start = 0.02
follow.rotation_euler = (
    (Vector((0, 0.12, 0.23)) - follow.location).to_track_quat("-Z", "Y").to_euler()
)
for t, r in enumerate(motion):
    rover.location = Vector(r["car"]) + Vector(data["offset"])
    rover.keyframe_insert("location", frame=t + 1)
    rover["normal_load_N"] = sum(r["force"])
    rover.keyframe_insert(data_path='["normal_load_N"]', frame=t + 1)
s.camera = follow
s.frame_set(36)
s.render.resolution_x = 1100
s.render.resolution_y = 730
s.render.resolution_percentage = 100
s["Rover physics"] = (
    "G06 only | prescribed path | estimated blade springs, friction and contact envelope | baked at 24 fps"
)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(p / "Sorghum rover.blend"), compress=True)
